"""โพสต์เพจ Jk-shop วันละ 1 โพสต์: ลิงก์หน้าร้าน + แบนเนอร์ของร้านเอง (ไม่ใช้ภาพผู้ขาย ไม่ใช้ชื่อ Shopee)
ใช้: fb_post.py preview [จำนวนวัน] | check | post | reel <โฟลเดอร์วิดีโอ>
reel ต้องเปิด FB_VIDEO=on เพิ่มอีกตัว
post ทำงานจริงเมื่อ FB_LIVE=on เท่านั้น และไม่เกินวันละ 1 ครั้ง (จองวันใน data/fb/log.json ก่อนยิง)"""
import datetime as D, json, os, re, subprocess, sys, urllib.error, urllib.parse, urllib.request
B = 'https://jkpandora.github.io/shop/'; LOG = 'data/fb/log.json'; PAGE = 'Jk-shop'
START = D.date(2027, 1, 1); GIFT_END = D.date(2027, 1, 3)
load = lambda n: json.load(open(f'data/shop/{n}.json', encoding='utf-8'))
today = lambda: (D.datetime.now(D.timezone.utc) + D.timedelta(hours=7)).date()
OPEN = ['กำลังมองหา{n}อยู่ไหม รวมตัวขายดีมาให้เทียบในหน้าเดียว', '{n}ขายดีช่วงนี้มีอะไรบ้าง ดูได้ที่เดียว', 'ก่อนซื้อ{n} แวะเทียบราคากับรีวิวก่อนได้']
tag = lambda s: '#' + re.sub(r'[^0-9A-Za-z\u0e00-\u0e7f]', '', s)

def post_for(day):
    i = (day - START).days; ix = load('index'); end = '\n\n(ลิงก์ Affiliate ร้านอาจได้ค่าคอมมิชชัน ราคาเปลี่ยนได้ ดูราคาจริงก่อนสั่ง)\n\n'
    if day <= GIFT_END and i % 2 == 0:
        return 'new-year-gift.html', '🎁 ยังหาของขวัญปีใหม่ไม่ได้ใช่ไหม\nคัดของขายดี 10 แบบ รีวิว 4.5 ดาวขึ้นไป พร้อมบอกว่าเหมาะกับใคร\n\n👉 ' + B + 'new-year-gift.html' + end + '#ของขวัญปีใหม่2027 #ไอเดียของขวัญ #Jkshop'
    if i % 7 == 6:
        it = load('deals')['items']; off = min(p['off'] for p in it) // 5 * 5
        return 'deals.html', f'🔥 รวมของลดราคาวันนี้ {len(it)} ชิ้น ลด {off}% ขึ้นไป\nเรียงมาให้แล้ว ไม่ต้องไล่หาเอง\n\n👉 {B}deals.html' + end + '#ของลดราคา #โปรวันนี้ #ของดีบอกต่อ #Jkshop'
    if i % 7 == 3:
        n = len(load('best')['items'])
        return 'best.html', f'🏆 {n} อันดับของขายดีจากทุกหมวด\nคะแนนรีวิว 4.5 ขึ้นไป อัปเดตทุกวัน\n\n👉 {B}best.html' + end + '#สินค้าขายดี #ของน่าใช้ #ของดีบอกต่อ #Jkshop'
    cats = [c for c in ix['cats'] if c['id'] not in ('best', 'deals', 'picks') and os.path.exists(f"shop/{c['id']}.html")]
    k = i - (i + 4) // 7 - (i + 1) // 7; c = cats[k * 5 % len(cats)]  # ข้ามทีละ 5 หมวดให้หัวข้อไม่ซ้ำแนว
    it = load(c['id'])['items']; lo = min(p['price'] for p in it if p.get('price')); n = c['name']
    return f"{c['id']}.html", f"🛒 {OPEN[k % len(OPEN)].format(n=n)}\n✅ {len(it)} ชิ้น เริ่มต้น {lo:,.0f} บาท\n✅ คะแนนรีวิว 4.5 ขึ้นไป\n\n👉 {B}{c['id']}.html" + end + f'{tag(n)} #สินค้าขายดี #ของดีบอกต่อ #Jkshop'

def guard(page, msg):
    assert os.path.exists('shop/' + page), 'ไม่มีหน้า ' + page
    assert not re.search('shopee|ช้อปปี้|ชอปปี้', msg, re.I), 'ห้ามใช้ชื่อ Shopee บนเพจ'
    m = re.search(r'og:image" content="([^"]*)', open('shop/' + page, encoding='utf-8').read())
    assert m and m[1].startswith(B), 'รูปพรีวิวต้องเป็นแบนเนอร์ของร้าน'

def api(path, data=None):
    tok = os.environ.get('FB_PAGE_TOKEN', '').strip()
    if not tok: sys.exit('ยังไม่ได้ใส่ FB_PAGE_TOKEN')
    r = urllib.request.Request('https://graph.facebook.com/' + path, urllib.parse.urlencode(data).encode() if data else None, {'Authorization': 'Bearer ' + tok})
    try: return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as x:
        try: g = json.load(x)['error']; sys.exit(f"Facebook ตอบ {x.code}: รหัส {g.get('code')}/{g.get('error_subcode')} {g.get('type')}")
        except (ValueError, KeyError): sys.exit(f'Facebook ตอบ {x.code}')

def check():
    me = api('me?fields=id,name'); assert me.get('name') == PAGE, 'กุญแจนี้ไม่ใช่ของเพจ ' + PAGE
    print('กุญแจถูกต้อง เพจ', me['name']); return me['id']

def save(log, note):
    json.dump(log, open(LOG, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    git = lambda *a: subprocess.run(['git', *a], check=True)
    git('add', LOG); git('commit', '-qm', note)
    for _ in range(4):
        if subprocess.run(['git', 'push', '-q', 'origin', 'HEAD:main']).returncode == 0: return
        git('pull', '-q', '--rebase', 'origin', 'main')
    sys.exit('บันทึกประวัติไม่ได้ จึงหยุดไว้ก่อน')

def reel(d, folder):
    x = json.load(open(folder + '/post.json', encoding='utf-8')); m = x['caption']; f = folder + '/video.mp4'
    assert x['date'] == str(d), 'วิดีโอไม่ใช่ของวันนี้'; assert not re.search('shopee|ช้อปปี้|ชอปปี้', m, re.I)
    if os.environ.get('FB_LIVE') != 'on' or os.environ.get('FB_VIDEO') != 'on': print('ยังไม่เปิดโพสต์วิดีโอจริง คำบรรยาย:\n\n' + m); return
    log = json.load(open(LOG, encoding='utf-8')) if os.path.exists(LOG) else []
    if any(r['date'] == str(d) and r.get('kind') == 'reel' for r in log): print('วันนี้โพสต์วิดีโอหรือจองไว้แล้ว'); return
    pid = check(); log.append({'date': str(d), 'kind': 'reel', 'page': x['cat'], 'status': 'กำลังโพสต์'}); save(log, f'fb: จองวิดีโอ {d}')
    vid = api(f'{pid}/video_reels', {'upload_phase': 'start'})['video_id']; b = open(f, 'rb').read()
    q = urllib.request.Request(f'https://rupload.facebook.com/video-upload/v26.0/{vid}', b, {'Authorization': 'OAuth ' + os.environ['FB_PAGE_TOKEN'].strip(), 'offset': '0', 'file_size': str(len(b)), 'Content-Type': 'application/octet-stream'})
    try: up = json.load(urllib.request.urlopen(q, timeout=180))
    except urllib.error.HTTPError as z: sys.exit(f'อัปโหลดวิดีโอไม่ผ่าน {z.code}')
    assert up.get('success'), 'อัปโหลดวิดีโอไม่สำเร็จ'
    r = api(f'{pid}/video_reels', {'upload_phase': 'finish', 'video_id': vid, 'video_state': 'PUBLISHED', 'description': m}); assert r.get('success'), 'เผยแพร่วิดีโอไม่สำเร็จ'
    log[-1].update(status='ส่งแล้ว', id=vid); save(log, f'fb: ส่งวิดีโอแล้ว {d}'); print('ส่งวิดีโอให้ Facebook แล้ว รหัส', vid)

def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'preview'; d = today()
    if cmd == 'check': check(); return
    if cmd == 'reel': reel(d, sys.argv[2]); return
    if cmd == 'preview':
        for j in range(int(sys.argv[2]) if len(sys.argv) > 2 else 7):
            x = max(d, START) + D.timedelta(days=j); p, m = post_for(x); guard(p, m); print(f'===== {x} · {p}\n{m}\n')
        return
    if cmd != 'post': sys.exit('คำสั่งไม่ถูกต้อง')
    p, m = post_for(max(d, START)); guard(p, m)
    if os.environ.get('FB_LIVE') != 'on': print('ยังไม่เปิดโพสต์จริง (FB_LIVE ไม่ใช่ on) ข้อความที่จะโพสต์:\n\n' + m); return
    log = json.load(open(LOG, encoding='utf-8')) if os.path.exists(LOG) else []
    if any(r['date'] == str(d) and r.get('kind') != 'reel' for r in log): print('วันนี้โพสต์หรือจองไว้แล้ว'); return
    pid = check(); log.append({'date': str(d), 'page': p, 'status': 'กำลังโพสต์'}); log = log[-400:]
    save(log, f'fb: จองโพสต์ {d}')  # จองก่อนยิง ถ้าพังกลางทางจะไม่โพสต์ซ้ำ
    r = api(f'{pid}/feed', {'message': m, 'link': B + p}); log[-1].update(status='สำเร็จ', id=r['id']); save(log, f'fb: โพสต์แล้ว {d}')
    print('โพสต์แล้ว https://www.facebook.com/' + r['id'])

if __name__ == '__main__': main()
