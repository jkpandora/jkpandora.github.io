"""ภาพและวิดีโอของร้าน Jk-shop วาดจากกราฟิกของร้านเองเท่านั้น (shop/real) ไม่ใช้ภาพหรือคลิปของผู้ขาย
ใช้: shop_art.py banners | video <โฟลเดอร์ผลลัพธ์> [YYYY-MM-DD]"""
import base64, datetime as D, glob, html, json, os, re, subprocess, sys
from playwright.sync_api import sync_playwright
W, H, FPS = 1080, 1920, 24
load = lambda n: json.load(open(f'data/shop/{n}.json', encoding='utf-8')); e = lambda s: html.escape(str(s))
uri = lambda p, t: f'data:{t};base64,' + base64.b64encode(open(p, 'rb').read()).decode()
pic = lambda n: uri(f'shop/real/{n}.webp', 'image/webp')
FONT = ''.join(f"@font-face{{font-family:K;font-weight:{w};src:url({uri(f'.github/assets/kanit-{s}-{w}-normal.woff2', 'font/woff2')});unicode-range:{r}}}"
               for w in (500, 800) for s, r in (('thai', 'U+0E01-0E5B,U+200C-200D,U+25CC'), ('latin', 'U+0000-00FF,U+2000-206F,U+2122')))
# หมวด: ชนิดสินค้า=คำที่ต้องมี!คำที่ต้องไม่มี (ใช้ชื่อกลาง ไม่เอายี่ห้อหรือคำโฆษณาของผู้ขาย)
# หมวดที่ไม่อยู่ในนี้จะไม่ถูกนำมาทำวิดีโอ เพราะอ่านชนิดจากชื่อแล้วผิดบ่อย
KINDS = {l.split(':', 1)[0]: [(k.split('=')[0], *(k.split('=')[1] + '!^$').split('!')[:2]) for k in l.split(':', 1)[1].split(';')] for l in """beauty:ขนตาปลอม=ขนตาปลอม!กาวติด|ที่คีบ;คลีนซิ่ง=คลีนซิ่ง|คลิ่นซิ่ง|cleansing;กันแดด=กันแดด|sunscreen!หมวก|ร่ม|แว่น|เสื้อ|ปลอก;ลิปสติก=ลิปสติก|ลิปทินท์|ลิปมัน|ลิปแมท;เซรั่ม=เซรั่ม|serum;น้ำหอม=น้ำหอม|perfume!ผ้า
mobile:ฟิล์มกระจก=ฟิล์มกระจก;เคสมือถือ=เคสใส|เคสไอโฟน|เคสโทรศัพท์|เคสกันกระแทก|เคสซิลิโคน;สายชาร์จ=สายชาร์จ!หัวชาร์จ|พาวเวอร์|power ?bank;พาวเวอร์แบงก์=power ?bank|พาวเวอร์แบ!เคส|กระเป๋า
pets:ทรายแมว=ทรายแมว!ห้องน้ำ|กระบะ|ที่ตัก|พรม;อาหารแมว=อาหารแมว|อาหารเม็ดแมว!ชาม|ที่ให้|เครื่อง|ถัง;อาหารสุนัข=อาหารสุนัข!ชาม|ที่ให้|เครื่อง|ถัง;ขนมแมวเลีย=แมวเลีย|ขนมแมว!ฟรีแมวเลีย|ฟรีขนม|ทรายแมว
appliances:พัดลม=^.{0,25}พัดลม!ใบพัด|ตะแกรง|ผ้าคลุม|อะไหล่;หม้อหุงข้าว=หม้อหุงข้าว!อะไหล่|ชั้นใน|หม้อใน;หม้อทอดไร้น้ำมัน=หม้อทอด!กระดาษ|ถาด|อุปกรณ์|แผ่น;กาต้มน้ำ=กาต้มน้ำ|กาน้ำร้อน;เครื่องดูดฝุ่น=เครื่องดูดฝุ่น!อะไหล่|ถุง|ไส้กรอง|แปรง;ไดร์เป่าผม=ไดร์เป่าผม!ที่แขวน|ที่วาง
audio:หูฟัง=^.{0,30}หูฟัง!เคส|จุก|ฟองน้ำ|ที่แขวน|กล่องใส่|สายหูฟัง;ลำโพง=^.{0,35}ลำโพง!ขาตั้ง|สายลำโพง|ดอกลำโพง|ไมโครโฟน;ไมโครโฟน=^.{0,25}ไมโครโฟน!ขาตั้ง|ฟองน้ำ|หูฟัง|สายไมค์
mom-baby:ผ้าอ้อมเด็ก=ผ้าอ้อมสำเร็จ|กางเกงผ้าอ้อม|แพมเพิส!ถัง|กระเป๋า|ผ้ารอง|ถุง|ผู้ใหญ่;ทิชชู่เปียก=ทิชชู่เปียก!เครื่อง|กล่อง|ฝา;สำลี=^.{0,35}สำลี!กล่อง;น้ำยาซักผ้าเด็ก=ซักผ้าเด็ก
women-bags:กระเป๋าสตางค์=กระเป๋าสตางค์|กระเป๋าตัง;กระเป๋าสะพาย=กระเป๋าสะพาย!สายสะพาย|กระเป๋าสตางค์;กระเป๋าผ้า=กระเป๋าผ้า!กระเป๋าสะพาย|กระเป๋าสตางค์;กระเป๋าเป้=กระเป๋าเป้!กระเป๋าสะพาย
women-shoes:รองเท้าแตะ=รองเท้าแตะ!ถุงเท้า|แผ่น;รองเท้าผ้าใบ=รองเท้าผ้าใบ|sneaker!น้ำยา|เชือก|แผ่น|ถุงเท้า;รองเท้าส้นสูง=รองเท้าส้นสูง|ส้นสูง!แผ่น|กันกัด|ถุงเท้า|ที่ครอบ;ถุงเท้า=^.{0,30}ถุงเท้า!รองเท้า""".split('\n')}

def top3(cat):
    seen = {}
    for p in sorted(load(cat)['items'], key=lambda p: -p['sales']):
        hit = [k for k, y, n in KINDS.get(cat, []) if re.search(y, p['name'], re.I) and not re.search(n, p['name'], re.I)]
        if len(hit) == 1 and hit[0] not in seen and p['price'] and (p.get('rating') or 0) >= 4.5: seen[hit[0]] = p  # ตรงหลายชนิด = ไม่แน่ใจ ข้าม
        if len(seen) == 3: break
    return list(seen.items())

def choose(day):
    ok = [c for c in load('index')['cats'] if len(top3(c['id'])) == 3]
    assert ok, 'ไม่มีหมวดที่มีสินค้าครบ 3 ชนิด'
    c = ok[day.toordinal() % len(ok)]; return c, top3(c['id'])

def browser(p): return p.chromium.launch()

def banners():
    os.makedirs('shop/og', exist_ok=True)
    with sync_playwright() as p:
        b = browser(p); g = b.new_page(viewport={'width': 1200, 'height': 630})
        for c in load('index')['cats']:
            n = c['name']; size = 92 if len(n) <= 9 else 74 if len(n) <= 14 else 58 if len(n) <= 19 else 50
            g.set_content(f'''<style>{FONT}*{{margin:0;box-sizing:border-box}}body{{width:1200px;height:630px;overflow:hidden;font-family:K;font-weight:800;color:#0b2f86;background:radial-gradient(circle at 70% 45%,#f2faff,#bfe3fb 45%,#7cc2f2 80%);position:relative}}img{{position:absolute;filter:drop-shadow(0 14px 18px rgba(11,47,134,.22))}}
.t{{position:absolute;left:64px;top:92px;width:610px}}.t i{{font-style:normal;display:inline-block;background:#1450d2;color:#fff;border-radius:40px;padding:8px 30px;font-size:36px}}h1{{font-size:{size}px;line-height:1.3;margin-top:22px;white-space:nowrap}}h2{{font-size:78px;line-height:1.3;color:#d01219}}p{{font-weight:500;font-size:34px;margin-top:18px}}</style>
<img src="{pic('podium')}" style="left:660px;top:440px;width:500px"><img src="{pic('bag')}" style="left:775px;top:88px;width:270px"><img src="{pic('gift')}" style="left:672px;top:318px;width:180px"><img src="{pic('box')}" style="left:968px;top:322px;width:178px"><img src="{pic('coin')}" style="left:700px;top:120px;width:66px"><img src="{pic('coin')}" style="left:1090px;top:200px;width:60px">
<div class="t"><i>Jk-shop</i><h1>{e(n)}</h1><h2>ขายดี {len(load(c['id'])['items'])} อันดับ</h2><p>คะแนนรีวิว 4.5 ขึ้นไป อัปเดตทุกวัน</p></div>''')
            g.evaluate('document.fonts.ready'); g.wait_for_timeout(60); g.screenshot(path=f"shop/og/{c['id']}.jpg", type='jpeg', quality=84)
        b.close()

def video(out, day):
    os.makedirs(out, exist_ok=True); c, items = choose(day); T = 13.0
    scenes = [f'''<section><b class="pill">Jk-shop</b><h1>3 ไอเทม<br><em>ขายดี</em></h1><h2>{e(c['name'])}</h2></section>''']
    for r, (k, p) in list(zip((1, 2, 3), items))[::-1]:
        scenes.append(f'''<section><b class="rank r{r}">{r}</b><h3 style="font-size:{104 if len(k) <= 11 else 82 if len(k) <= 16 else 64}px">{e(k)}</h3><div class="card"><span>ราคา</span><strong>{p['price']:,.0f} <small>บาท</small></strong></div><p>ขายแล้ว {p['sales']:,} ชิ้น</p><p>คะแนนรีวิว {p['rating']:.1f} จาก 5</p></section>''')
    scenes.append(f'''<section><b class="pill">Jk-shop</b><h1 style="font-size:128px">ดูครบ<br><em>{len(load(c['id'])['items'])} อันดับ</em></h1><h2>ที่หน้าร้าน Jk-shop</h2><p class="s">ลิงก์ Affiliate ร้านอาจได้ค่าคอมมิชชัน<br>ราคา ณ วันที่ {day.day}/{day.month}/{day.year + 543} เปลี่ยนได้</p></section>''')
    doc = f'''<style>{FONT}*{{margin:0;box-sizing:border-box}}body{{width:{W}px;height:{H}px;overflow:hidden;font-family:K;font-weight:800;color:#0b2f86;background:linear-gradient(#7cc2f2,#d9effd 55%,#f4fbff);position:relative}}
section{{position:absolute;left:70px;right:70px;top:210px;text-align:center;opacity:0}}h1{{font-size:170px;line-height:1.24;margin-top:34px}}em{{font-style:normal;color:#d01219}}h2{{font-size:68px;line-height:1.4;margin-top:14px}}h3{{line-height:1.4;margin-top:20px;white-space:nowrap}}p{{font-weight:500;font-size:50px;line-height:1.5;margin-top:10px}}.s{{font-size:36px;margin-top:26px}}
.pill{{display:inline-block;background:#1450d2;color:#fff;border-radius:60px;padding:12px 48px;font-size:54px}}.rank{{display:inline-block;width:210px;height:210px;line-height:210px;border-radius:50%;font-size:140px;color:#fff;background:#1450d2;box-shadow:0 14px 34px rgba(11,47,134,.3)}}.r1{{background:#d01219}}.card{{display:inline-block;background:#fff;border-radius:44px;padding:14px 70px 20px;margin:22px 0 14px;box-shadow:0 14px 34px rgba(11,47,134,.16)}}.card span{{display:block;font-weight:500;font-size:44px}}.card strong{{font-size:130px;line-height:1.15;color:#d01219}}.card small{{font-size:60px}}
#st{{position:absolute;left:0;right:0;bottom:0;height:820px}}#st img{{position:absolute;filter:drop-shadow(0 20px 24px rgba(11,47,134,.22))}}</style>
<div id="st"><img src="{pic('podium')}" style="left:140px;top:400px;width:800px"><img class="f" src="{pic('bag')}" style="left:360px;top:40px;width:360px"><img class="f" src="{pic('gift')}" style="left:170px;top:330px;width:240px"><img class="f" src="{pic('box')}" style="left:680px;top:330px;width:240px"><img class="f" src="{pic('coin')}" style="left:180px;top:120px;width:110px"><img class="f" src="{pic('coin')}" style="left:810px;top:90px;width:120px"></div>{''.join(scenes)}
<script>const S=[...document.querySelectorAll('section')],F=[...document.querySelectorAll('.f')],C=[0,2.2,4.8,7.4,10.2,{T}],E=x=>1-Math.pow(1-Math.min(1,Math.max(0,x)),3);
window.draw=t=>{{S.forEach((s,i)=>{{const a=E((t-C[i])/.45),z=i==S.length-1?0:E((t-C[i+1]+.25)/.25);s.style.opacity=t<C[i]?0:Math.max(0,(i||t>.4?a:1)-z);s.style.transform=`translateY(${{(1-a)*(i?90:0)-z*60}}px) scale(${{.94+.06*a}})`}});F.forEach((f,i)=>f.style.transform=`translateY(${{Math.sin(t*1.7+i*1.3)*12}}px) rotate(${{Math.sin(t*1.1+i)*1.6}}deg)`)}}</script>'''
    mp4 = f'{out}/video.mp4'
    with sync_playwright() as p:
        b = browser(p); g = b.new_page(viewport={'width': W, 'height': H}); g.set_content(doc); g.evaluate('document.fonts.ready')
        assert not g.evaluate("[...document.querySelectorAll('section')].some(s=>s.scrollWidth>s.clientWidth+2)"), 'ข้อความล้นจอ'
        ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', str(FPS), '-i', '-', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-shortest', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-preset', 'medium', '-c:a', 'aac', '-movflags', '+faststart', mp4], stdin=subprocess.PIPE)
        for i in range(int(T * FPS)):
            g.evaluate('t=>draw(t)', i / FPS); ff.stdin.write(g.screenshot(type='jpeg', quality=92))
        ff.stdin.close(); assert ff.wait() == 0; b.close()
    names = ' · '.join(f'{i}. {k} {q["price"]:,.0f} บาท' for i, (k, q) in enumerate(items, 1)); url = f"https://jkpandora.github.io/shop/{c['id']}.html"
    tag = '#' + re.sub(r'[^0-9A-Za-z\u0e00-\u0e7f]', '', c['name'])
    cap = f'3 ไอเทมขายดี หมวด{c["name"]}\n{names}\n\nดูครบ {len(load(c["id"])["items"])} อันดับ\n{url}\n\n(ลิงก์ Affiliate ร้านอาจได้ค่าคอมมิชชัน ราคาเปลี่ยนได้)\n\n{tag} #สินค้าขายดี #ของดีบอกต่อ #Jkshop'
    assert not re.search('shopee|ช้อปปี้', cap, re.I)
    json.dump({'date': str(day), 'cat': c['id'], 'caption': cap}, open(f'{out}/post.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    open(f'{out}/README.md', 'w', encoding='utf-8').write(f'# วิดีโอวันที่ {day}\n\n**[⬇️ ดาวน์โหลดวิดีโอ](https://raw.githubusercontent.com/jkpandora/jkpandora.github.io/videos/video.mp4)**\n\nคำบรรยาย (กดปุ่มคัดลอกมุมขวา):\n\n```\n{cap}\n```\n')
    print(day, c['name'], names)

if __name__ == '__main__':
    if sys.argv[1] == 'banners': banners()
    else: video(sys.argv[2], D.date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else (D.datetime.now(D.timezone.utc) + D.timedelta(hours=7)).date())
