"""ละครคุณธรรม Jk-shop: drama.py check | due <slot> | validate <stories.json> | make <slot 1-3> <โฟลเดอร์> [mock] | post <โฟลเดอร์> <url คลิป>
make = บท -> เสียง ElevenLabs -> ภาพขยับปากตามเสียง (ไม่โพสต์) · post ทำจริงเฉพาะช่องที่เปิดใน data/drama/live.json"""
import base64, datetime as D, io, json, os, re, subprocess, sys, urllib.error, urllib.request, wave
sys.path[:0] = ['.github/scripts', '.github/drama']
HERE = '.github/drama/'; DATA = 'data/drama/'; LOG = DATA + 'log.json'; FPS = 24; SR = 44100
read = lambda p: json.load(open(p, encoding='utf-8'))
today = lambda: str((D.datetime.now(D.timezone.utc) + D.timedelta(hours=7)).date())
BAD = re.compile('shopee|ช้อปปี้|ชอปปี้|ลาซาด้า|ติ๊กต็อก|เฟซบุ๊ก|เฟสบุ๊ค|เรื่องจริง|พนัน|หวย|บาคาร่า|ฆ่าตัว|ข่มขืน|รักษาโรค|หายขาด|นายก|รัฐบาล|พรรค|พระราช|ในหลวง', re.I)
THAI = re.compile(r'^[\u0e01-\u0e3a\u0e40-\u0e4e !?,.…]+$')  # รับเฉพาะตัวอักษรไทย บทจึงพาข้อความหรือลิงก์แปลกมาด้วยไม่ได้

def problems(s):
    e = []; P = read(HERE + 'schema.json')['properties']['stories']['items']; F = P['properties']
    if not isinstance(s, dict) or set(s) != set(P['required']): return ['ช่องข้อมูลไม่ครบ']
    for k, v in F.items():
        if 'enum' in v and s[k] not in v['enum']: e.append(k)
    for k, n in (('title', 18), ('hook', 75), ('product', 16)):
        if not isinstance(s[k], str) or not THAI.match(s[k]) or len(s[k]) > n: e.append(k)
    if s['a'] == s['b']: e.append('ตัวละครซ้ำ')
    L = s['lines']
    if not isinstance(L, list) or not 3 <= len(L) <= 4: return e + ['จำนวนประโยค']
    for l in L:
        if set(l) != {'who', 'text', 'mood', 'react'} or l['who'] not in (0, 1) or not THAI.match(str(l['text'])) or len(l['text']) > 42: e.append('บทพูด'); continue
        en = F['lines']['items']['properties']
        if l['mood'] not in en['mood']['enum'] or l['react'] not in en['react']['enum']: e.append('อารมณ์')
    if sum(len(str(l.get('text', ''))) for l in L) > 125: e.append('บทยาวเกิน')
    if len({l.get('who') for l in L}) < 2: e.append('มีคนพูดคนเดียว')
    if not 1 <= len(s['tags']) <= 4 or any(not re.match(r'^[\u0e01-\u0e3a\u0e40-\u0e4e]{2,24}$', str(t)) for t in s['tags']): e.append('แท็ก')
    if BAD.search(json.dumps(s, ensure_ascii=False)): e.append('คำต้องห้าม')
    return e

def pick(slot):
    done = {x['title'] for x in read(LOG)}; q = f'{DATA}queue/{today()}.json'
    if os.path.exists(q):
        st = read(q)['stories']
        if len(st) >= slot and not problems(st[slot - 1]) and st[slot - 1]['title'] not in done: return st[slot - 1], 'Astra'
    for s in read(DATA + 'backup.json')['stories']:
        if s['title'] not in done and not problems(s): return s, 'บทสำรอง'
    sys.exit('ไม่มีบทใหม่ให้ใช้ (คิววันนี้ว่างและบทสำรองหมด)')

def eleven(path, body=None):
    k = os.environ.get('ELEVENLABS_API_KEY', '').strip()
    if not k: sys.exit('ยังไม่ได้ใส่ ELEVENLABS_API_KEY')
    r = urllib.request.Request('https://api.elevenlabs.io/' + path, json.dumps(body).encode() if body else None, {'xi-api-key': k, 'Content-Type': 'application/json'})
    try: return json.load(urllib.request.urlopen(r, timeout=120))
    except urllib.error.HTTPError as x:
        try: d = json.load(x).get('detail'); d = d.get('status') or d.get('code') if isinstance(d, dict) else ''
        except ValueError: d = ''
        sys.exit(f'ElevenLabs ตอบ {x.code} {d or ""} ที่ {path.split("?")[0].split("/")[1]}')

def model():
    ok = {m['model_id'] for m in eleven('v1/models') if m.get('can_do_text_to_speech') and any(l['language_id'] in ('th', 'tha') for l in m.get('languages') or [])}
    for m in ('eleven_v4', 'eleven_v3'):
        if m in ok: return m
    if ok: return sorted(ok)[0]
    sys.exit('ไม่พบโมเดล ElevenLabs ที่รองรับภาษาไทย')

AGE = {'mom': ('female', 'middle'), 'dad': ('male', 'middle'), 'grandma': ('female', 'old'), 'grandpa': ('male', 'old'), 'boss': ('male', 'middle'), 'seller': ('female', 'middle')}
def voices(a, b):
    """เลือกเสียงจากบัญชีของ Jk ตามเพศและวัย ตัวละครสองตัวไม่ใช้เสียงเดียวกัน · กำหนดเองได้ใน data/drama/voices.json {"mom": "voice_id"}"""
    fix = read(DATA + 'voices.json') if os.path.exists(DATA + 'voices.json') else {}
    V = sorted(eleven('v1/voices')['voices'], key=lambda v: v['voice_id']); out = []
    for r in (a, b):
        g, y = AGE.get(r, ('female' if r in ('daughter', 'girl', 'worker_f', 'friend_f') else 'male', 'young'))
        L = lambda v: {k: str(x).lower() for k, x in (v.get('labels') or {}).items()}
        c = [v for v in V if L(v).get('gender') == g and v['voice_id'] not in [o['voice_id'] for o in out]]
        c.sort(key=lambda v: y not in L(v).get('age', ''))
        m = [v for v in V if v['voice_id'] == fix.get(r)] or c
        if not m: sys.exit(f'ไม่มีเสียงที่เหมาะกับบท {r} ในบัญชี ElevenLabs')
        out.append(m[0])
    return out

def pcm(data, tempo=1.0):
    import numpy as np
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', '-', '-af', f'atempo={tempo:.4f}', '-ar', str(SR), '-ac', '1', '-f', 's16le', '-'], input=data, capture_output=True, check=True)
    return np.frombuffer(r.stdout, '<i2').astype('float32') / 32768

def mock(text, who):
    import numpy as np
    n = int(len(text) * .085 * SR); t = np.arange(n) / SR; f = 150 + 90 * who
    x = sum(np.sin(2 * np.pi * f * k * t) / k for k in (1, 2, 3)) * .2 * (.25 + .75 * np.abs(np.sin(np.pi * t / .19)))
    b = io.BytesIO(); w = wave.open(b, 'wb'); w.setparams((1, 2, SR, 0, 'NONE', '')); w.writeframes((x * 32767).astype('<i2').tobytes()); w.close()
    return b.getvalue(), [i * .085 for i in range(len(text))]

def speak(s, fake):
    v = None if fake else voices(s['a'], s['b']); m = None if fake else model(); out = []
    for l in s['lines']:
        if fake: out.append(mock(l['text'], l['who'])); continue
        r = eleven(f"v1/text-to-speech/{v[l['who']]['voice_id']}/with-timestamps?output_format=mp3_44100_128", {'text': l['text'], 'model_id': m})
        a = r.get('alignment') or {}; ch, at = a.get('characters') or [], a.get('character_start_times_seconds') or []
        out.append((base64.b64decode(r['audio_base64']), at if ''.join(ch) == l['text'] and len(at) == len(l['text']) else None))
    if not fake: print('เสียง:', m, '·', ' / '.join(x['name'] for x in v))
    return out

VIS = {**dict.fromkeys('าะัๅำฃ', 'a'), **dict.fromkeys('เแไใ', 'e'), **dict.fromkeys('ิีึื', 'i'), **dict.fromkeys('โอว', 'o'), **dict.fromkeys('ุู', 'u'), **dict.fromkeys('มบปพผภฟฝ', 'm')}

def sound(s, clips):
    """วางเสียงลงไทม์ไลน์ไม่เกิน 15 วินาที คืนเวลา ระดับเสียง และรูปปากต่อเฟรม"""
    import numpy as np
    def cut(x):
        loud = np.flatnonzero(np.abs(x) > .012)
        if not len(loud): sys.exit('ได้เสียงเงียบจากผู้ให้บริการ')
        a = max(0, loud[0] - int(.03 * SR)); return x[a:loud[-1] + int(.06 * SR)], a / SR
    GAP, HEAD, ROOM = .2, .35, 13.2
    raw = [cut(pcm(c)) for c, _ in clips]; tot = sum(len(x) for x, _ in raw) / SR; free = ROOM - HEAD - GAP * (len(raw) - 1)
    k = max(1.0, tot / free * 1.01)
    if k > 1.3: sys.exit(f'เสียงพูดยาว {tot:.1f} วินาที เกิน 15 วินาทีมากไป')
    if k > 1: raw = [cut(pcm(c, k)) for c, _ in clips]
    t = HEAD; track = np.zeros(15 * SR, 'float32')
    for l, (x, off), (_, at) in zip(s['lines'], raw, clips):
        x = x / max(.05, float(np.abs(x).max())) * .85; i = int(t * SR); track[i:i + len(x)] += x
        l['start'], l['end'] = round(t, 3), round(t + len(x) / SR, 3); l['at'] = [round(t + q / k - off, 3) for q in at] if at else None; t = l['end'] + GAP
    dur = min(15.0, s['lines'][-1]['end'] + 1.8); N = int(dur * FPS); dur = N / FPS
    for l in s['lines']:
        l['env'] = [0.0] * N; e = []
        for n in range(N):
            a = int(n / FPS * SR); e.append(float(np.sqrt(np.mean(track[a:a + SR // FPS] ** 2))) if l['start'] <= n / FPS + .02 <= l['end'] else 0)
        p = sorted(x for x in e if x)[int(.9 * sum(1 for x in e if x))]
        l['env'] = [round(min(1, max(0, x / p - .08) ** .7), 3) for x in e]; l['vis'] = []
        for n in range(N):
            u = n / FPS + .03; j = -1
            if l['at']: j = sum(1 for q in l['at'] if q <= u) - 1
            elif l['start'] <= u <= l['end']: j = int((u - l['start']) / (l['end'] - l['start']) * len(l['text']))
            v = 'n'
            for c in reversed(l['text'][max(0, j - 2):j + 1] if j >= 0 else ''):
                if c in VIS: v = VIS[c]; break
            l['vis'].append(v)
    T = np.arange(int(dur * SR)) / SR; bed = np.zeros_like(T)  # ดนตรีพื้นสังเคราะห์เอง ไม่มีลิขสิทธิ์ผู้อื่น
    for i, ch in enumerate([(261.6, 329.6, 392), (220, 261.6, 329.6), (174.6, 220, 261.6), (196, 246.9, 293.7)] * 3):
        for j, f in enumerate(ch * 2):
            a = i * 2.4 + j * .4; q = T - a; on = q > 0
            bed[on] += np.sin(2 * np.pi * f * (2 if j > 2 else 1) * q[on]) * np.exp(-2.2 * q[on]) * np.minimum(1, q[on] / .01)
    voice = track[:len(T)]; lvl = np.convolve(np.abs(voice), np.ones(4410) / 4410, 'same')
    mix = voice + bed * .07 * (1 - .55 * np.minimum(1, lvl / .08)) * np.minimum(1, (dur - T) / .8)
    return (np.clip(mix, -1, 1) * 32767).astype('<i2').tobytes(), N

def caption(s):
    tags = ' '.join('#' + t for t in s['tags']); end = '\n\n(ละครสมมติ ภาพและเสียงสร้างด้วย AI · ลิงก์ Affiliate ร้านอาจได้ค่าคอมมิชชัน)\n\n' + tags + ' #ละครคุณธรรม #ละครสั้น #Jkshop'
    url = f"https://jkpandora.github.io/shop/{s['cat']}.html"
    return {'facebook': f"{s['hook']}\n\n🛍 ดู{s['product']}ที่ร้าน Jk-shop\n👉 {url}{end}", 'tiktok': f"{s['hook']}\n\n🛍 ดู{s['product']}ได้ที่ลิงก์หน้าโปรไฟล์ Jk-shop{end}"}

def make(slot, out, fake=False):
    from playwright.sync_api import sync_playwright
    from shop_art import FONT
    os.makedirs(out, exist_ok=True); s, src = pick(slot); print(f'เรื่อง: {s["title"]} ({src})')
    assert os.path.exists(f"shop/{s['cat']}.html"), 'ไม่มีหน้าหมวด ' + s['cat']
    cap = caption(s); info = {'date': today(), 'slot': slot, 'title': s['title'], 'cat': s['cat'], 'source': src, 'caption': cap, 'mock': fake}
    wav, N = sound(s, speak(s, fake))
    with wave.open(out + '/v.wav', 'wb') as w: w.setparams((1, 2, SR, 0, 'NONE', '')); w.writeframes(wav)
    s.update(fps=FPS, cta=f"ดู{s['product']}ที่ร้าน Jk-shop", props_at=s['lines'][-1]['start'] + .1, cta_at=s['lines'][-1]['start'] + .5)
    with sync_playwright() as p:
        b = p.chromium.launch(**({'executable_path': os.environ['CHROME']} if os.environ.get('CHROME') else {})); g = b.new_page(viewport={'width': 720, 'height': 1280}, device_scale_factor=1.5)
        err = []; g.on('pageerror', lambda x: err.append(str(x)))
        g.set_content(open(HERE + 'film.html', encoding='utf-8').read().replace('/*FONT*/', FONT)); g.evaluate('document.fonts.ready'); fit = g.evaluate('s=>load(s)', s); assert fit, 'ข้อความป้ายล้นจอ'
        ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', str(FPS), '-i', '-', '-i', out + '/v.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-preset', 'medium', '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-shortest', '-movflags', '+faststart', out + '/video.mp4'], stdin=subprocess.PIPE)
        for n in range(N): g.evaluate('n=>draw(n)', n); ff.stdin.write(g.screenshot(type='jpeg', quality=93))
        ff.stdin.close(); assert ff.wait() == 0 and not err, err; b.close()
    os.remove(out + '/v.wav'); pr = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height:format=duration', '-of', 'json', out + '/video.mp4']))
    assert {x['codec_type'] for x in pr['streams']} == {'video', 'audio'} and float(pr['format']['duration']) <= 15.1, pr
    json.dump(info, open(out + '/post.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"คลิปยาว {float(pr['format']['duration']):.1f} วินาที\n\n{cap['facebook']}")

def save(log, note):
    json.dump(log, open(LOG, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); git = lambda *a: subprocess.run(['git', *a], check=True)
    git('add', LOG); git('commit', '-qm', note)
    for _ in range(4):
        if subprocess.run(['git', 'push', '-q', 'origin', 'HEAD:main']).returncode == 0: return
        git('pull', '-q', '--rebase', 'origin', 'main')
    sys.exit('บันทึกประวัติไม่ได้ จึงหยุดไว้ก่อน')

def to_facebook(x, folder, url):
    import fb_post as fb
    pid = fb.check(); vid = fb.api(f'{pid}/video_reels', {'upload_phase': 'start'})['video_id']; b = open(folder + '/video.mp4', 'rb').read()
    q = urllib.request.Request(f'https://rupload.facebook.com/video-upload/v26.0/{vid}', b, {'Authorization': 'OAuth ' + os.environ['FB_PAGE_TOKEN'].strip(), 'offset': '0', 'file_size': str(len(b)), 'Content-Type': 'application/octet-stream'})
    try: up = json.load(urllib.request.urlopen(q, timeout=180))
    except urllib.error.HTTPError as z: sys.exit(f'อัปโหลดวิดีโอไม่ผ่าน {z.code}')
    assert up.get('success'), 'อัปโหลดวิดีโอไม่สำเร็จ'
    r = fb.api(f'{pid}/video_reels', {'upload_phase': 'finish', 'video_id': vid, 'video_state': 'PUBLISHED', 'description': x['caption']['facebook']}); assert r.get('success'), 'เผยแพร่ไม่สำเร็จ'
    return vid

def to_tiktok(x, folder, url):
    import tiktok_post as tk
    if not os.environ.get('BUFFER_API_KEY'): sys.exit('ยังไม่ตั้ง BUFFER_API_KEY')
    org, ch = tk.channel(); return tk.publish(org, ch, tk.upload(url, org), x['caption']['tiktok'])

def post(folder, url):
    x = read(folder + '/post.json'); live = read(DATA + 'live.json'); assert x['date'] == today() and not x['mock'], 'คลิปนี้ใช้โพสต์ไม่ได้'
    assert not BAD.search(re.sub(r'https?://\S+', '', json.dumps(x['caption'], ensure_ascii=False))), 'แคปชันมีคำต้องห้าม'
    log = read(LOG); bad = 0
    if any(r['date'] == x['date'] and r['slot'] == x['slot'] for r in log): print('รอบนี้ทำไปแล้ว ข้าม'); return
    on = [n for n in ('facebook', 'tiktok') if live.get(n) is True]
    if not on: print('ยังไม่เปิดโพสต์จริง (data/drama/live.json)'); return
    row = {k: x[k] for k in ('date', 'slot', 'title', 'cat', 'source')} | {n: 'กำลังโพสต์' for n in on}; log = (log + [row])[-600:]
    save(log, f"drama: จอง {x['date']} รอบ {x['slot']}")  # จองก่อนยิง พังกลางทางจะไม่โพสต์ซ้ำ
    for n in on:
        try: row[n] = 'สำเร็จ ' + str({'facebook': to_facebook, 'tiktok': to_tiktok}[n](x, folder, url))
        except (SystemExit, Exception) as z: row[n] = 'ไม่สำเร็จ: ' + (str(z) if isinstance(z, (SystemExit, AssertionError)) else type(z).__name__)[:120]; bad = 1
        print(n, row[n])
    save(log, f"drama: ผล {x['date']} รอบ {x['slot']}"); sys.exit(bad)

if __name__ == '__main__':
    c, a = sys.argv[1], sys.argv[2:]
    if c == 'check':
        v = eleven('v1/voices')['voices']; print('ElevenLabs ใช้ได้ โมเดล', model(), '· เสียงในบัญชี', len(v)); [print(' ', r, '->', voices(r, 'boy' if r != 'boy' else 'girl')[0]['name']) for r in ('mom', 'dad', 'grandma', 'grandpa', 'daughter', 'son')]
    elif c == 'validate':
        st = read(a[0]).get('stories') or []; old = {x['title'] for x in read(LOG)}; e = [f"เรื่องที่ {i}: {', '.join(p)}" for i, s in enumerate(st, 1) if (p := problems(s) + (['ชื่อซ้ำของเก่า'] if s.get('title') in old else []))]
        if len(st) != 3: e.append(f'ได้ {len(st)} เรื่อง ต้องการ 3')
        print('\n'.join(e) or 'บทผ่านครบ 3 เรื่อง'); sys.exit(bool(e))
    elif c == 'due':  # ก่อนใช้เครดิตเสียง: ช่องเปิดอยู่ และรอบนี้ยังไม่ได้ทำ
        print('yes' if any(read(DATA + 'live.json').values()) and not any(r['date'] == today() and r['slot'] == int(a[0]) for r in read(LOG)) else 'no')
    elif c == 'make': make(int(a[0]), a[1], a[2:] == ['mock'])
    elif c == 'post': post(a[0], a[1])
    else: sys.exit('คำสั่งไม่ถูกต้อง')
