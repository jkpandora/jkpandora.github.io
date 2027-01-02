"""ละครคุณธรรม Jk-shop (คนสมจริง): drama.py check | due <slot> | validate <stories.json> | make <slot 1-3> <โฟลเดอร์> [mock|preview] | post <โฟลเดอร์> <url คลิป>
make = บท Astra -> เสียง ElevenLabs -> วิดีโอ Google Omni -> จับเวลาปากแล้ววางเสียง -> ป้าย AI และป้ายร้าน (ไม่โพสต์)
post ทำจริงเฉพาะช่องที่เปิดใน data/drama/live.json · TikTok ส่งจากที่นี่ · Facebook ให้ n8n DRAMA-1 โพสต์ด้วย credential เดิม"""
import base64, datetime as D, difflib, io, json, os, re, subprocess, sys, time, urllib.error, urllib.request, uuid, wave
sys.path[:0] = ['.github/scripts', '.github/drama']
HERE = '.github/drama/'; DATA = 'data/drama/'; LOG = DATA + 'log.json'; SR = 44100; DUR = 15; CTA = 11.8
read = lambda p: json.load(open(p, encoding='utf-8'))
today = lambda: str((D.datetime.now(D.timezone.utc) + D.timedelta(hours=7)).date())
KID = re.compile('เด็ก|ทารก|นักเรียน|อนุบาล|ประถม|มัธยม|ลูกน้อย|วัยรุ่น')  # คนแสดงเป็นผู้ใหญ่เท่านั้น
BAD = re.compile('shopee|ช้อปปี้|ชอปปี้|ลาซาด้า|ติ๊กต็อก|เฟซบุ๊ก|เฟสบุ๊ค|เรื่องจริง|พนัน|หวย|บาคาร่า|ฆ่าตัว|ข่มขืน|รักษาโรค|หายขาด|นายก|รัฐบาล|พรรค|พระราช|ในหลวง', re.I)
THAI = re.compile(r'^[\u0e01-\u0e3a\u0e40-\u0e4e !?,.…]+$')  # รับเฉพาะตัวอักษรไทย บทจึงพาข้อความหรือลิงก์แปลกมาด้วยไม่ได้

def problems(s):
    e = []; P = read(HERE + 'schema.json')['properties']['stories']['items']; F = P['properties']
    if not isinstance(s, dict) or set(s) != set(P['required']): return ['ช่องข้อมูลไม่ครบ']
    txt = lambda v, n: isinstance(v, str) and bool(THAI.match(v)) and len(v) <= n
    for k, n in (('title', 22), ('hook', 75), ('product', 16), ('place', 90)):
        if not txt(s[k], n): e.append(k)
    if s['cat'] not in F['cat']['enum']: e.append('cat')
    for k in ('a', 'b'):
        c = s[k]
        if set(c) != {'gender', 'age', 'look'} or c['gender'] not in ('female', 'male') or type(c['age']) is not int or not 20 <= c['age'] <= 80 or not txt(c['look'], 110): e.append('ตัวละคร ' + k)
    L = s['shots']
    if not isinstance(L, list) or not 3 <= len(L) <= 4: return e + ['จำนวนฉาก']
    for l in L:
        if set(l) != {'action', 'who', 'text', 'tone'} or l['who'] not in (0, 1) or not txt(l['text'], 36) or not txt(l['action'], 130) or not txt(l['tone'], 40): e.append('ฉาก')
    if sum(len(str(l.get('text', ''))) for l in L) > 95: e.append('บทพูดยาวเกิน 95 ตัวอักษร')
    if len({l.get('who') for l in L}) < 2: e.append('มีคนพูดคนเดียว')
    if not 1 <= len(s['tags']) <= 4 or any(not re.match(r'^[\u0e01-\u0e3a\u0e40-\u0e4e]{2,24}$', str(t)) for t in s['tags']): e.append('แท็ก')
    if BAD.search(json.dumps(s, ensure_ascii=False)): e.append('คำต้องห้าม')
    if KID.search(json.dumps([s['a'], s['b'], s['place'], [l.get('action') for l in L]], ensure_ascii=False)): e.append('มีเด็กในภาพ')
    return e

def pick(slot, queue=True):
    done = {x['title'] for x in read(LOG)}; q = f'{DATA}queue/{today()}.json'
    if queue and os.path.exists(q):
        st = read(q)['stories']
        if len(st) >= slot and not problems(st[slot - 1]) and st[slot - 1]['title'] not in done: return st[slot - 1], 'Astra'
    for s in read(DATA + 'backup.json')['stories']:
        if s['title'] not in done and not problems(s): return s, 'บทสำรอง'
    sys.exit('ไม่มีบทใหม่ให้ใช้ (คิววันนี้ว่างและบทสำรองหมด)')

def eleven(path, body=None, ctype='application/json'):
    k = os.environ.get('ELEVENLABS_API_KEY', '').strip()
    if not k: sys.exit('ยังไม่ได้ใส่ ELEVENLABS_API_KEY')
    r = urllib.request.Request('https://api.elevenlabs.io/' + path, body if isinstance(body, bytes) else json.dumps(body).encode() if body else None, {'xi-api-key': k, 'Content-Type': ctype})
    try: return json.load(urllib.request.urlopen(r, timeout=120))
    except urllib.error.HTTPError as x:
        try: d = json.load(x).get('detail'); d = d.get('status') or d.get('code') if isinstance(d, dict) else ''
        except ValueError: d = ''
        sys.exit(f'ElevenLabs ตอบ {x.code} {d or ""} ที่ {path.split("?")[0].split("/")[1]}')

VOICE = 'eleven_v4'  # ระบุตรงๆ กุญแจจึงไม่ต้องมีสิทธิ์ Models

def voices(a, b):
    """เลือกเสียงจากบัญชีของ Jk ตามเพศและวัย สองคนไม่ใช้เสียงเดียวกัน · กำหนดเองได้ใน data/drama/voices.json {"female_old": "voice_id"}"""
    fix = read(DATA + 'voices.json') if os.path.exists(DATA + 'voices.json') else {}
    V = sorted(eleven('v1/voices')['voices'], key=lambda v: v['voice_id']); out = []
    for c in (a, b):
        y = 'young' if c['age'] < 36 else 'middle' if c['age'] < 56 else 'old'
        L = lambda v: {k: str(x).lower() for k, x in (v.get('labels') or {}).items()}
        m = [v for v in V if L(v).get('gender') == c['gender'] and v['voice_id'] not in [o['voice_id'] for o in out]]
        m.sort(key=lambda v: y not in L(v).get('age', '')); m = [v for v in V if v['voice_id'] == fix.get(f"{c['gender']}_{y}") and v not in out] or m
        if not m: sys.exit(f"ไม่มีเสียง {c['gender']} ในบัญชี ElevenLabs")
        out.append(m[0])
    return out

def pcm(data, tempo=1.0):
    import numpy as np
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', '-', '-af', f'atempo={tempo:.4f}', '-ar', str(SR), '-ac', '1', '-f', 's16le', '-'], input=data, capture_output=True, check=True)
    return np.frombuffer(r.stdout, '<i2').astype('float32') / 32768

def speak(s):
    v = voices(s['a'], s['b']); m = VOICE; print('เสียง:', m, '·', ' / '.join(x['name'] for x in v))
    return [base64.b64decode(eleven(f"v1/text-to-speech/{v[l['who']]['voice_id']}/with-timestamps?output_format=mp3_44100_128", {'text': l['text'], 'model_id': m})['audio_base64']) for l in s['shots']]

def prompt(s):
    who = lambda c: f"{'ผู้หญิง' if c['gender'] == 'female' else 'ผู้ชาย'}ไทยวัย {c['age']} ปี {c['look']}"
    w = [len(l['text']) * .1 + 1.3 for l in s['shots']]; t = 0; o = []
    for i, (l, x) in enumerate(zip(s['shots'], w)):
        n = DUR if i == len(w) - 1 else round(t + x / (sum(w) + 1.5) * DUR, 1)
        o.append(f"[{t:g}-{n:g}s] {l['action']} ตัวละคร {'AB'[l['who']]} พูดภาษาไทยด้วยน้ำเสียง{l['tone']}ว่า \"{l['text']}\""); t = n
    return f"""ละครสั้นคุณธรรมไทย 15 วินาที แนวตั้ง Cinematic Photorealistic ระดับภาพยนตร์ นักแสดงคนไทยสมจริง ผิวมีรายละเอียดธรรมชาติ แสดงอารมณ์ผ่านแววตาและสีหน้า
ตัวละครสมมติ เป็นผู้ใหญ่ทั้งคู่ ไม่เหมือนบุคคลมีชื่อเสียง
ตัวละคร A: {who(s['a'])}
ตัวละคร B: {who(s['b'])}
สถานที่: {s['place']}
{chr(10).join(o)}
หลังประโยคสุดท้ายไม่มีใครพูดอีก ค้างภาพอารมณ์จนจบ
การกำกับ: เห็นใบหน้าและปากของคนพูดชัดเจน ปากขยับตรงคำไทยทุกคำ พูดทีละคน ห้ามสลับเสียงระหว่างตัวละคร แสงธรรมชาติโทนอบอุ่น เลนส์ 50mm ฉากหลังละลาย ใบหน้าและเสื้อผ้าเหมือนเดิมทุกฉาก เสียงบรรยากาศสถานที่จริงเบาๆ ไม่มีดนตรี
ห้ามมี: ซับไตเติล ตัวหนังสือ ลายน้ำ โลโก้ ยี่ห้อสินค้า เสียงบรรยาย ภาพการ์ตูน ผิวพลาสติก นิ้วผิดรูป"""

G = 'https://generativelanguage.googleapis.com/v1beta/'
def google(path, body=None, raw=False):
    k = os.environ.get('GEMINI_API_KEY', '').strip()
    if not k: sys.exit('ยังไม่ได้ใส่ GEMINI_API_KEY')
    r = urllib.request.Request(G + path, json.dumps(body).encode() if body else None, {'x-goog-api-key': k, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(r, timeout=600) as x: return x.read() if raw else json.load(x)
    except urllib.error.HTTPError as x:
        try: d = json.load(x)['error']; d = f"{d.get('status') or d.get('code') or ''} {d.get('message', '')}"[:200]
        except (ValueError, KeyError, TypeError, AttributeError): d = ''
        sys.exit(f'Google ตอบ {x.code} {d}')

VIDEO = 'gemini-omni-1.2-flash'  # โมเดลวิดีโอของ Google ตัวเดียวกับที่ Flow ใช้ (Flow เองไม่มี API)
def film(s):
    r = google('interactions', {'model': VIDEO, 'input': prompt(s), 'response_format': {'type': 'video', 'aspect_ratio': '9:16', 'resolution': '720p', 'duration': f'{DUR}s', 'delivery': 'uri'}})
    for _ in range(60):
        if r.get('status') not in ('in_progress', 'queued', 'pending'): break
        time.sleep(10); r = google('interactions/' + r['id'])
    v = next((c for t in r.get('steps') or [] if t.get('type') == 'model_output' for c in t.get('content') or [] if c.get('type') == 'video'), None)
    if not v: sys.exit(f"Google ไม่ส่งวิดีโอ (สถานะ {r.get('status')}) อาจติดตัวกรองเนื้อหา")
    if v.get('data'): return base64.b64decode(v['data'])
    f = re.search(r'files/[\w-]+', v.get('uri') or '')
    if not f: sys.exit('Google ส่งที่อยู่วิดีโอแบบที่ไม่รู้จัก')
    for _ in range(60):
        st = google(f[0]).get('state')
        if st == 'ACTIVE': return google(f[0] + ':download?alt=media', raw=True)
        if st == 'FAILED': break
        time.sleep(5)
    sys.exit('Google เตรียมไฟล์วิดีโอไม่สำเร็จ')

def hear(mp4):
    """ถอดเสียงพูดในคลิป คืน [(ตัวอักษร, เริ่ม, จบ)]"""
    a = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-vn', '-ac', '1', '-ar', '16000', '-f', 'wav', '-'], capture_output=True, check=True).stdout
    b = uuid.uuid4().hex; f = ''.join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k, v in (('model_id', 'scribe_v2'), ('language_code', 'tha'), ('tag_audio_events', 'false')))
    body = (f + f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\nContent-Type: audio/wav\r\n\r\n').encode() + a + f'\r\n--{b}--\r\n'.encode()
    out = []
    for w in eleven('v1/speech-to-text', body, 'multipart/form-data; boundary=' + b).get('words') or []:
        c = TH(w.get('text', '')) if w.get('type') == 'word' else ''; n = len(c)
        for i, q in enumerate(c): d = w['end'] - w['start']; out.append((q, w['start'] + d * i / n, w['start'] + d * (i + 1) / n))
    return out

TH = lambda t: re.sub(r'[^\u0e01-\u0e3a\u0e40-\u0e4e]', '', t)
def align(s, heard):
    """หาช่วงเวลาที่ปากพูดแต่ละประโยค คืน (ช่วงเวลา หรือ None, สัดส่วนที่ตรงบท)"""
    want = [TH(l['text']) for l in s['shots']]; hit = {}
    for m in difflib.SequenceMatcher(None, ''.join(want), ''.join(h[0] for h in heard), autojunk=False).get_matching_blocks():
        for i in range(m.size): hit[m.a + i] = heard[m.b + i]
    p = 0; out = []
    for w in want:
        k = [i for i in range(p, p + len(w)) if i in hit]
        if len(k) < len(w) * .5: return None, len(hit) / sum(map(len, want))
        a = hit[k[0]][1] - (k[0] - p) * .07; b = hit[k[-1]][2] + (p + len(w) - 1 - k[-1]) * .07; p += len(w)
        out.append((max(out[-1][1] if out else 0, a), min(DUR, b)))
    return (out if all(b - a > .25 for a, b in out) else None), len(hit) / sum(map(len, want))

def mix(mp4, clips, at):
    """ตัดเสียงพูดเดิมของคลิปออกเฉพาะช่วงพูด แล้ววางเสียง ElevenLabs ให้ยาวเท่าช่วงที่ปากขยับ"""
    import numpy as np
    def cut(x):
        loud = np.flatnonzero(np.abs(x) > .012)
        if not len(loud): sys.exit('ได้เสียงเงียบจาก ElevenLabs')
        return x[max(0, loud[0] - int(.02 * SR)):loud[-1] + int(.05 * SR)]
    N = DUR * SR; room = np.zeros(N, 'float32'); x = pcm(open(mp4, 'rb').read())[:N]; room[:len(x)] = x; gate = np.ones(N, 'float32'); voice = np.zeros(N, 'float32')
    for i, (c, (a, b)) in enumerate(zip(clips, at)):
        x = cut(pcm(c)); k = min(1.35, max(.8, len(x) / SR / (b - a))); x = cut(pcm(c, k)) if abs(k - 1) > .02 else x
        x = x / max(.05, float(np.abs(x).max())) * .85; j = int(a * SR); end = min(N, int(at[i + 1][0] * SR) if i + 1 < len(at) else N); x = x[:end - j].copy()
        f = min(len(x), int(.03 * SR)); x[-f:] *= np.linspace(1, 0, f); voice[j:j + len(x)] += x; gate[max(0, int((a - .12) * SR)):int((b + .15) * SR)] = 0
    gate = np.convolve(gate, np.ones(2205) / 2205, 'same'); T = np.arange(N) / SR; bed = np.zeros(N)  # ดนตรีพื้นสังเคราะห์เอง ไม่มีลิขสิทธิ์ผู้อื่น
    for i, ch in enumerate([(261.6, 329.6, 392), (220, 261.6, 329.6), (174.6, 220, 261.6), (196, 246.9, 293.7)] * 2):
        for j, f in enumerate(ch * 2):
            q = T - i * 2.4 - j * .4; on = q > 0; bed[on] += np.sin(2 * np.pi * f * (2 if j > 2 else 1) * q[on]) * np.exp(-2.2 * q[on]) * np.minimum(1, q[on] / .01)
    lvl = np.convolve(np.abs(voice), np.ones(4410) / 4410, 'same')
    y = voice + room * gate * .7 + bed * .07 * (1 - .5 * np.minimum(1, lvl / .08)) * np.minimum(1, (DUR - T) / .8)
    return (np.clip(y, -1, 1) * 32767).astype('<i2').tobytes()

def labels(s, out):
    from playwright.sync_api import sync_playwright
    from shop_art import FONT
    css = '<style>' + FONT + "*{box-sizing:border-box;margin:0}body{width:1080px;height:1920px;position:relative;text-align:center;color:#fff}body,b{font-family:inherit}div{position:absolute;left:50%;transform:translateX(-50%);white-space:nowrap}.ai{top:150px;font-size:30px;padding:8px 24px;border-radius:30px;background:#0008}.c{top:1290px;background:#c8102e;border-radius:28px;padding:24px 44px;font-size:54px;font-weight:700;box-shadow:0 8px 30px #0007}.c p{font-size:34px;font-weight:400;margin-top:6px}</style>"
    fam = re.search(r"font-family:\s*['\"]?([^;'\"}]+)", FONT); css = css.replace('inherit', f"'{fam[1]}'") if fam else css
    with sync_playwright() as p:
        b = p.chromium.launch(**({'executable_path': os.environ['CHROME']} if os.environ.get('CHROME') else {})); g = b.new_page(viewport={'width': 1080, 'height': 1920})
        for n, h in (('ai', '<div class=ai>ละครสมมติ · ภาพและเสียงสร้างด้วย AI</div>'), ('cta', f"<div class=c>ดู{s['product']}ที่ร้าน Jk-shop<p>กดลิงก์ในแคปชันหรือหน้าโปรไฟล์</p></div>")):
            g.set_content(css + h); g.evaluate('document.fonts.ready'); assert g.evaluate("document.querySelector('div').offsetWidth") <= 1000, 'ข้อความป้ายล้นจอ'
            g.screenshot(path=f'{out}/{n}.png', omit_background=True)
        b.close()

def caption(s):
    tags = ' '.join('#' + t for t in s['tags']); end = '\n\n(ละครสมมติ ภาพและเสียงสร้างด้วย AI · ลิงก์ Affiliate ร้านอาจได้ค่าคอมมิชชัน)\n\n' + tags + ' #ละครคุณธรรม #ละครสั้น #Jkshop'
    url = f"https://jkpandora.github.io/shop/{s['cat']}.html"
    return {'facebook': f"{s['hook']}\n\n🛍 ดู{s['product']}ที่ร้าน Jk-shop\n👉 {url}{end}", 'tiktok': f"{s['hook']}\n\n🛍 ดู{s['product']}ได้ที่ลิงก์หน้าโปรไฟล์ Jk-shop{end}"}

def make(slot, out, how=''):
    os.makedirs(out, exist_ok=True); s, src = pick(slot, how == ''); print(f'เรื่อง: {s["title"]} ({src})'); fake = how == 'mock'
    assert os.path.exists(f"shop/{s['cat']}.html"), 'ไม่มีหน้าหมวด ' + s['cat']
    raw = out + '/raw.mp4'; cap = caption(s); labels(s, out); note = ''
    if fake:
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', f'testsrc2=s=720x1280:r=24:d={DUR}', '-f', 'lavfi', '-i', f'sine=300:d={DUR}', '-pix_fmt', 'yuv420p', raw], check=True)
        tone = lambda n: subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', f'sine=180:d={n}', '-f', 'wav', '-'], capture_output=True, check=True).stdout
        clips = [tone(len(l['text']) * .085) for l in s['shots']]; at = [(.6 + i * 3.2, .6 + i * 3.2 + len(l['text']) * .09) for i, l in enumerate(s['shots'])]
    else:
        clips = speak(s)  # เสียงก่อน เพราะถูกกว่า ถ้ากุญแจเสียงพังจะไม่เสียค่าวิดีโอ
        for n in range(1 if how == 'preview' else 2):  # รอบโพสต์ลองใหม่ได้ 1 ครั้ง ค่าใช้จ่ายจึงไม่เกิน 2 คลิปต่อรอบ
            open(raw, 'wb').write(film(s)); at, ok = align(s, hear(raw)); print(f'ปากพูดตรงบท {ok:.0%}')
            if at: break
    if at:
        with wave.open(out + '/v.wav', 'wb') as w: w.setparams((1, 2, SR, 0, 'NONE', '')); w.writeframes(mix(raw, clips, at))
    else:
        if how != 'preview': sys.exit('วิดีโอพูดไทยไม่ตรงบท ไม่โพสต์รอบนี้')
        note = 'เสียงในคลิปนี้เป็นเสียงของ Google เพราะพูดไม่ตรงบท จับเวลาไม่ได้'; print(note)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', raw, '-i', out + '/v.wav' if at else raw, '-i', out + '/ai.png', '-i', out + '/cta.png', '-filter_complex',
        f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1[a];[a][2:v]overlay[b];[b][3:v]overlay=enable='gte(t,{CTA})'[v]", '-map', '[v]', '-map', '1:a', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11',
        '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-preset', 'medium', '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-t', str(DUR), '-movflags', '+faststart', out + '/video.mp4'], check=True)
    pr = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height:format=duration', '-of', 'json', out + '/video.mp4'])); d = float(pr['format']['duration'])
    assert {x['codec_type'] for x in pr['streams']} == {'video', 'audio'} and 8 <= d <= 15.1, pr
    for f in ('v.wav', 'raw.mp4', 'ai.png', 'cta.png'):
        if os.path.exists(f'{out}/{f}'): os.remove(f'{out}/{f}')
    json.dump({'date': today(), 'slot': slot, 'title': s['title'], 'cat': s['cat'], 'source': src, 'caption': cap, 'mock': how in ('mock', 'preview'), 'note': note}, open(out + '/post.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"คลิปยาว {d:.1f} วินาที\n\n{cap['facebook']}")

def save(log, note):
    json.dump(log, open(LOG, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); git = lambda *a: subprocess.run(['git', *a], check=True)
    git('add', LOG); git('commit', '-qm', note)
    for _ in range(4):
        if subprocess.run(['git', 'push', '-q', 'origin', 'HEAD:main']).returncode == 0: return
        git('pull', '-q', '--rebase', 'origin', 'main')
    sys.exit('บันทึกประวัติไม่ได้ จึงหยุดไว้ก่อน')

def to_tiktok(x, folder, url):
    import tiktok_post as tk
    if not os.environ.get('BUFFER_API_KEY'): sys.exit('ยังไม่ตั้ง BUFFER_API_KEY')
    org, ch = tk.channel(); return tk.publish(org, ch, tk.upload(url, org), x['caption']['tiktok'])

def post(folder, url):
    x = read(folder + '/post.json'); live = read(DATA + 'live.json'); assert x['date'] == today() and not x['mock'], 'คลิปนี้ใช้โพสต์ไม่ได้'
    assert not BAD.search(re.sub(r'https?://\S+', '', json.dumps(x['caption'], ensure_ascii=False))), 'แคปชันมีคำต้องห้าม'
    log = read(LOG); bad = 0
    if any(r['date'] == x['date'] and r['slot'] == x['slot'] for r in log): print('รอบนี้ทำไปแล้ว ข้าม'); return
    on = [n for n in ('facebook', 'tiktok') if live.get(n) is True or x.get('manual') is True]  # manual = Jk อนุมัติคลิปนี้ทีละคลิป (แบบ A)
    if not on: print('ยังไม่เปิดโพสต์จริง (data/drama/live.json)'); return
    row = {k: x[k] for k in ('date', 'slot', 'title', 'cat', 'source')} | {n: 'กำลังโพสต์' for n in on if n != 'facebook'}; log = (log + [row])[-600:]
    save(log, f"drama: จอง {x['date']} รอบ {x['slot']}")  # จองก่อนยิง พังกลางทางจะไม่โพสต์ซ้ำ
    for n in on:
        if n == 'facebook': row |= {n: 'n8n', 'clip': url, 'text': x['caption']['facebook']}; continue  # n8n โพสต์ต่อด้วย credential ของเพจ
        try: row[n] = 'สำเร็จ ' + str(to_tiktok(x, folder, url))
        except (SystemExit, Exception) as z: row[n] = 'ไม่สำเร็จ: ' + (str(z) if isinstance(z, (SystemExit, AssertionError)) else type(z).__name__)[:120]; bad = 1
        print(n, row[n])
    save(log, f"drama: ผล {x['date']} รอบ {x['slot']}"); sys.exit(bad)

if __name__ == '__main__':
    c, a = sys.argv[1], sys.argv[2:]
    if c == 'check':
        bad = 0
        def talk():  # ลองพูดแล้วถอดกลับ ใช้เครดิตไม่กี่ตัวอักษร
            V = voices(*[{'gender': g, 'age': 30} for g in ('female', 'male')]); t = 'เอาไปกินข้าวนะลูก'
            open('/tmp/talk.mp3', 'wb').write(base64.b64decode(eleven(f"v1/text-to-speech/{V[0]['voice_id']}/with-timestamps?output_format=mp3_44100_128", {'text': t, 'model_id': VOICE})['audio_base64']))
            return f"ElevenLabs: {VOICE} · {' / '.join(v['name'] for v in V)} · พูด \"{t}\" ได้ยินเป็น \"{''.join(h[0] for h in hear('/tmp/talk.mp3'))}\""
        for f in (lambda: 'Google วิดีโอ: กุญแจใช้ได้ พบ ' + google('models/' + VIDEO)['name'], talk):
            try: print(f())
            except SystemExit as z: print(z); bad = 1
        sys.exit(bad)
    elif c == 'validate':
        st = read(a[0]).get('stories') or []; old = {x['title'] for x in read(LOG)}; e = [f"เรื่องที่ {i}: {', '.join(p)}" for i, s in enumerate(st, 1) if (p := problems(s) + (['ชื่อซ้ำของเก่า'] if s.get('title') in old else []))]
        if len(st) != 3: e.append(f'ได้ {len(st)} เรื่อง ต้องการ 3')
        print('\n'.join(e) or 'บทผ่านครบ 3 เรื่อง'); sys.exit(bool(e))
    elif c == 'due':  # ก่อนใช้เครดิตเสียง: ช่องเปิดอยู่ และรอบนี้ยังไม่ได้ทำ
        print('yes' if any(read(DATA + 'live.json').values()) and not any(r['date'] == today() and r['slot'] == int(a[0]) for r in read(LOG)) else 'no')
    elif c == 'make': make(int(a[0]), a[1], (a[2:] or [''])[0])
    elif c == 'post': post(a[0], a[1])
    else: sys.exit('คำสั่งไม่ถูกต้อง')
