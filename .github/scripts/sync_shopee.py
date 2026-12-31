"""ร้านหลักอยู่ที่ shop/: เอาชื่อแบรนด์ Shopee ออกจากส่วนที่ Google อ่าน (เงื่อนไข Affiliate ข้อ 8.5(ง)),
สร้างหน้า 10 อันดับของขวัญ และทำ shopee/ ให้เป็นหน้าเด้งไป shop/ เพื่อให้ลิงก์เก่ายังใช้ได้"""
import glob, html, json, os, re, shutil, time, urllib.parse
B = 'https://jkpandora.github.io/'; e = lambda s: html.escape(str(s), True)
load = lambda n: json.load(open(f'data/shop/{n}.json'))
IX = load('index'); AFF = IX['affiliate_id']
t = time.gmtime(time.mktime(time.strptime(IX['updated_at'], '%Y-%m-%dT%H:%M:%SZ')) - time.timezone + 7*3600)
MON = 'ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.'.split()
DATE, ISO = f'{t.tm_mday} {MON[t.tm_mon-1]} {t.tm_year+543}', time.strftime('%Y-%m-%d', t)

def strip(t):  # ตัดชื่อแบรนด์ออกจากข้อความ ไม่แตะลิงก์ shopee.co.th
    t = re.sub(r'\s*(?:ใน|จาก|ของ)\s*Shopee', '', t); return re.sub(r'(?<=\S) {2,}', ' ', re.sub(r'\s*Shopee', '', t))

def clean(s):
    f = lambda m: m.group(1) + strip(m.group(2)) + m.group(3)
    for r in (r'(<title>)(.*?)(</title>)', r'(<meta (?:name|property)="(?:description|keywords|og:title|og:description|og:image:alt|twitter:title|twitter:description)" content=")([^"]*)(")',
              r'(<script type="application/ld\+json">)(.*?)(</script>)', r'(<h[12][^>]*>)(.*?)(</h[12]>)'):
        s = re.sub(r, f, s, flags=re.S)
    return s.replace('#โค้ดส่วนลดShopee', '#โค้ดส่วนลด')

# (ชนิด, หมวด, คำที่ต้องมี, คำที่ต้องไม่มี, เหมาะกับใคร)
BLOCK = {'40013607777'}  # ลายโลโก้สโมสรฟุตบอล ยืนยันลิขสิทธิ์ไม่ได้
GIFTS = [
 ('แก้วน้ำเก็บความเย็น', ['home'], r'แก้วน้ำสุญญากาศ|กระบอกน้ำเก็บ|แก้วเก็บ', r'กระเป๋า|ถุงใส่', 'ใช้ได้ทุกวัน เหมาะกับจับฉลากที่ทำงานเพราะให้ได้ทุกเพศทุกวัย'),
 ('ผ้าห่ม', ['home'], r'ผ้าห่ม', r'ปลอก|หมอน', 'เข้ากับอากาศช่วงปีใหม่ เหมาะกับพ่อแม่ ญาติผู้ใหญ่ หรือคนนั่งห้องแอร์'),
 ('น้ำหอม', ['beauty'], r'น้ำหอม|perfume', r'สเปรย์ปรับ|ซักผ้า|ผ้านุ่ม', 'เหมาะกับแฟนหรือเพื่อนสนิทที่พอรู้กลิ่นที่ชอบ เลือกกลิ่นอ่อนไว้ก่อนถ้าไม่แน่ใจ'),
 ('พัดลมพกพา', ['mobile', 'appliances'], r'พัดลมพกพา', r'^$', 'เหมาะกับคนเดินทางหรือทำงานกลางแจ้ง พกใส่กระเป๋าได้'),
 ('ก้านไม้หอม', ['home'], r'ก้านไม้|ก้านหอม|เทียนหอม', r'^$', 'เหมาะเป็นของขวัญขึ้นบ้านใหม่หรือวางบนโต๊ะทำงาน'),
 ('โคมไฟตั้งโต๊ะ', ['home', 'computers'], r'โคมไฟตั้งโต๊ะ|โคมไฟแม่เหล็ก|โคมไฟอ่าน', r'^$', 'เหมาะกับนักเรียน นักศึกษา และคนทำงานที่บ้าน'),
 ('หมอนตุ๊กตา', ['home', 'mom-baby'], r'หมอนตุ๊กตา|หมอนผ้าห่ม', r'^$', 'เหมาะกับเด็กและคนชอบของน่ารัก ใช้บนรถได้'),
 ('ลำโพงบลูทูธ', ['audio'], r'ลำโพงบลูทูธ', r'^$', 'เหมาะกับสายปาร์ตี้และครอบครัว เอาไปใช้คืนส่งท้ายปีได้เลย'),
 ('หูฟังบลูทูธ', ['audio'], r'หูฟังบลูทูธ|หูฟังไร้สาย', r'^$', 'เหมาะกับคนเดินทางและออกกำลังกาย เช็กรุ่นมือถือของผู้รับก่อนซื้อ'),
 ('พาวเวอร์แบงก์', ['mobile'], r'power ?bank|พาวเวอร์แบ|แบตสํารอง|แบตสำรอง', r'เคส|[3-9]0,?000|100,?000', 'เหมาะกับคนใช้มือถือทั้งวัน ถ้าต้องขึ้นเครื่องบินให้เช็กความจุตามกฎสายการบิน'),
 # ตัวสำรอง ใช้เมื่อแบบข้างบนไม่มีในรายการขายดีวันนั้น
 ('ร่ม', ['fashion-acc', 'home', 'travel', 'bags'], r'ร่มพับ|ร่มกันแดด|ร่มกันยูวี|ร่มอัตโนมัติ', r'^$', 'ใช้ได้ทั้งแดดและฝน เหมาะกับคนเดินทางด้วยรถสาธารณะ'),
 ('กระเป๋าสตางค์', None, r'กระเป๋าสตางค์|กระเป๋าตัง', r'^$', 'เหมาะกับแฟนหรือคนในครอบครัว เลือกสีเรียบจะใช้ได้นาน'),
 ('นาฬิกา', None, r'นาฬิกาข้อมือ|smart ?watch|สมาร์ทวอทช์', r'สาย|ฟิล์ม|เคส', 'เหมาะกับคนรักสุขภาพหรือคนชอบแต่งตัว เช็กขนาดข้อมือก่อนซื้อ'),
 ('เครื่องนวด', None, r'เครื่องนวด|หมอนนวด|ปืนนวด', r'^$', 'เหมาะกับพ่อแม่และคนนั่งทำงานนาน ผู้มีโรคประจำตัวควรถามแพทย์ก่อนใช้'),
 ('ลิปสติก', ['beauty'], r'ลิป', r'^$', 'เหมาะกับเพื่อนผู้หญิง เลือกโทนธรรมชาติถ้าไม่รู้สีที่ชอบ'),
 ('ผ้าเช็ดตัว', ['home'], r'ผ้าเช็ดตัว|ผ้าขนหนู', r'^$', 'ใช้ได้ทุกบ้าน เหมาะกับจับฉลากงบไม่มาก'),
 ('เครื่องชงหรือกาต้มน้ำ', ['appliances', 'kitchen', 'home'], r'กาต้มน้ำ|กาน้ำร้อน|เครื่องชงกาแฟ', r'^$', 'เหมาะกับคนอยู่หอหรือเพิ่งย้ายบ้านใหม่'),
]
def pick():
    out, used = [], set(); every = [c['id'] for c in IX['cats']]
    for kind, cats, yes, no, why in GIFTS:
        if len(out) == 10: break
        c = [p for n in cats or every if os.path.exists(f'data/shop/{n}.json') for p in load(n)['items']
             if re.search(yes, p['name'], re.I) and not re.search(no, p['name'], re.I) and (p.get('rating') or 0) >= 4.5 and 50 <= p['price'] <= 800 and p['id'] not in used | BLOCK]
        if c: p = max(c, key=lambda p: p['sales']); used.add(p['id']); out.append((kind, why, p))
    return sorted(out, key=lambda x: -x[2]['sales'])

def gift(src):
    G = pick(); n = len(G); assert n >= 5, 'ของขวัญน้อยเกินไป'
    url = B + 'shop/new-year-gift.html'; h1 = f'{n} อันดับของขวัญปีใหม่ 2027 ที่ขายดี'
    lo, hi = min(g[2]['price'] for g in G), max(g[2]['price'] for g in G)
    desc = f'ไอเดียของขวัญปีใหม่ 2027 และของจับฉลาก {n} แบบ ราคา {lo:,.0f}-{hi:,.0f} บาท เรียงตามยอดขาย รีวิว 4.5 ดาวขึ้นไป อัปเดตราคาทุกวัน'
    link = lambda p: 'https://s.shopee.co.th/an_redir?' + urllib.parse.urlencode({'origin_link': f"https://shopee.co.th/product/{p['shop']}/{p['id']}", 'affiliate_id': AFF, 'sub_id': 'jkshop-gift'})
    rows = ''.join(f'''<li class="gf"><a class="gi" href="{e(link(p))}" target="_blank" rel="sponsored noopener"><img src="{e(p['image'])}" alt="{e(k + ' ' + p['name'])}" loading="{'eager' if i < 3 else 'lazy'}" decoding="async" referrerpolicy="no-referrer" width="300" height="300"></a><div><h2>อันดับ {i+1}: {e(k)}</h2><p class="gn">{e(p['name'])}</p><p class="gp"><b>฿{p['price']:,.0f}</b>{f" <s>฿{p['was']:,.0f}</s>" if p.get('was') else ''} <span>★ {p['rating']} · ขายแล้ว {p['sales']:,}</span></p><p>{e(w)}</p><a class="btn" href="{e(link(p))}" target="_blank" rel="sponsored noopener">ดูใน Shopee</a></div></li>''' for i, (k, w, p) in enumerate(G))
    qa = [('ของขวัญจับฉลากงบไม่เกิน 200 บาท ซื้ออะไรดี', 'จากรายการนี้ที่ราคาไม่เกิน 200 บาท ได้แก่ ' + (' '.join(k for k, _, p in G if p['price'] <= 200) or 'ยังไม่มีในวันนี้') + ' ราคาเปลี่ยนได้ โปรดเช็กหน้าสินค้าก่อนสั่ง'),
          ('ควรสั่งก่อนปีใหม่กี่วัน', 'ช่วงปลายปีขนส่งช้ากว่าปกติ ดูวันจัดส่งโดยประมาณในหน้าสินค้า และเลือกร้านที่ส่งในไทยถ้าต้องการให้ทัน'),
          ('จัดอันดับอย่างไร', 'เลือกสินค้าขายดีที่สุด 1 ชิ้นจากของขวัญแต่ละแบบในร้าน Jk-shop คะแนนรีวิว 4.5 ขึ้นไป ราคา 50-800 บาท แล้วเรียงตามยอดขาย ไม่ใช่การจัดอันดับของ Shopee')]
    ld = [{'@context': 'https://schema.org', '@type': 'ItemList', 'name': h1, 'url': url, 'numberOfItems': n, 'itemListElement': [{'@type': 'ListItem', 'position': i+1, 'name': f'{k} {p["name"]}'} for i, (k, _, p) in enumerate(G)]},
          {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'Jk-shop', 'item': B + 'shop/'}, {'@type': 'ListItem', 'position': 2, 'name': h1, 'item': url}]}]
    head = re.search(r'<header.*?</header>', src, re.S).group(0).replace('id="sf"', 'action="./"').replace('id="q"', 'name="q"').replace('พิมพ์ชื่อ หรือแตะกล้องหาด้วยรูป', 'ค้นหาสินค้าทุกหมวด')
    foot = re.search(r'<footer.*?</footer>', src, re.S).group(0)
    links = ''.join(re.findall(r'<link (?!rel="canonical")[^>]*>', src))
    m = lambda k, v, a='property': f'<meta {a}="{k}" content="{e(v)}">'
    return f'''<!DOCTYPE html>
<html lang="th">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{n} อันดับของขวัญปีใหม่ 2027 จับฉลาก งบ {lo:,.0f}-{hi:,.0f} บาท | Jk-shop</title>
{m('description', desc, 'name')}
<link rel="canonical" href="{url}">
{m('og:type','article')}{m('og:site_name','Jk-shop')}{m('og:locale','th_TH')}{m('og:title',h1)}{m('og:description',desc)}{m('og:url',url)}{m('og:image',B+'shop/gift.jpg?v=2')}{m('og:image:type','image/jpeg')}{m('og:image:width','1200')}{m('og:image:height','630')}{m('twitter:card','summary_large_image','name')}
{links}
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace('<', chr(92)+'u003c')}</script>
<style>.gl10{{list-style:none;margin:18px 0;padding:0;display:grid;gap:14px}}.gf{{display:grid;grid-template-columns:200px 1fr;gap:20px;background:#fff;border-radius:18px;padding:16px;align-items:start}}.gi img{{width:100%;height:auto;aspect-ratio:1;object-fit:cover;border-radius:12px;background:#e6eef7;display:block}}.gf h2{{margin:0 0 4px;font-size:22px}}.gf p{{margin:0 0 8px}}.gn{{color:#4d6595;font-size:15px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}}.gd{{color:#4d6595;font-size:14px}}.gp b{{color:#c4161c;font-size:22px}}.gp span,.gp s{{color:#4d6595;font-size:14px}}.ga{{padding-top:22px;padding-bottom:30px}}.ga h1{{font-size:clamp(26px,6vw,40px);line-height:1.3;margin:0 0 8px}}.ga h3{{margin:16px 0 4px}}@media(max-width:640px){{.gf{{grid-template-columns:110px 1fr;gap:12px;padding:12px}}.gf h2{{font-size:18px}}.gf .btn{{font-size:15px;padding:9px 16px}}}}</style>
</head>
<body>
{head}
<main class="wrap ga"><h1>{h1}</h1>
<p>{e(desc)}</p><p class="gd">ราคาและยอดขายเมื่อ {DATE} · ลิงก์ในหน้านี้เป็นลิงก์ Affiliate ร้านอาจได้ค่าคอมมิชชันโดยคุณไม่จ่ายเพิ่ม</p>
<ol class="gl10">{rows}</ol>
<section><h2>คำถามที่พบบ่อย</h2>{''.join(f'<h3>{e(q)}</h3><p>{e(a)}</p>' for q, a in qa)}</section>
<p><a class="btn" href="./">ดูสินค้าขายดีทุกหมวด</a></p></main>
{foot}
<script type="module">import{{shell}}from'./app.js?v=1';shell()</script>
</body>
</html>
'''

def stub(name, x):  # หน้าเด้ง เก็บแท็กพรีวิวไว้ให้ LINE/Telegram/Facebook
    url = B + 'shop/' + ('' if name == 'index.html' else name); g = lambda r, d: (re.search(r, x) or [0, d])[1]
    t, d = g(r'<title>([^<]*)', 'Jk-shop'), g(r'name="description" content="([^"]*)', ''); im = g(r'property="og:image" content="([^"]*)', B + 'shop/share.jpg')
    m = lambda k, v: f'<meta property="{k}" content="{v}">'
    return f'''<!DOCTYPE html>
<html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title><meta name="description" content="{d}"><link rel="canonical" href="{url}">
{m('og:type','website')}{m('og:site_name','Jk-shop')}{m('og:title',t)}{m('og:description',d)}{m('og:url',url)}{m('og:image',im)}{m('og:image:width','1200')}{m('og:image:height','630') if im.split('?')[0].endswith(('share.jpg','gift.jpg')) else ''}
<script>location.replace({json.dumps(url)}+location.search+location.hash)</script><noscript><meta http-equiv="refresh" content="0;url={url}"></noscript></head>
<body><p><a href="{url}">ไปที่ร้าน Jk-shop</a></p></body></html>
'''

pages = {}
for f in sorted(os.listdir('shop')):
    if not f.endswith('.html') or f == 'new-year-gift.html': continue
    old = open(f'shop/{f}', encoding='utf-8').read(); new = clean(old)
    og = f'shop/og/{f[:-5]}.jpg'; og = og if os.path.exists(og) else {'best.html': 'shop/slide-best.jpg', 'deals.html': 'shop/slide-deals.jpg'}.get(f)
    if og: new = re.sub(r'(<meta property="og:image" content=")https://cf\.shopee[^"]*', lambda m: m.group(1) + B + og, new)  # รูปพรีวิวใช้แบนเนอร์ของร้าน ไม่ใช้ภาพผู้ขาย
    if new != old: open(f'shop/{f}', 'w', encoding='utf-8').write(new)
    pages[f] = new
pages['new-year-gift.html'] = gift(pages['index.html']); open('shop/new-year-gift.html', 'w', encoding='utf-8').write(pages['new-year-gift.html'])
shutil.rmtree('shopee', ignore_errors=True); os.makedirs('shopee')
for f, x in pages.items(): open(f'shopee/{f}', 'w', encoding='utf-8').write(stub(f, x))
for f in ('share.jpg', 'gift.jpg'): shutil.copy(f'shop/{f}', f'shopee/{f}')  # รูปพรีวิวของลิงก์ที่แชร์ไปแล้ว
open('sitemap-shopee.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{B}shop/{p}</loc><lastmod>{ISO}</lastmod></url>' for p in ('', 'new-year-gift.html')) + '</urlset>\n')
print('OK', len(pages), [(k, p['price']) for k, _, p in pick()])
