#!/usr/bin/env python3
"""สร้างหน้า shop/<หมวด>.html และ sitemap.xml ให้ Google อ่านได้โดยไม่ต้องรัน JavaScript (เรียกจาก web_catalog.py)"""
import calendar, html, json, re, statistics, time, urllib.parse
U = 'https://jkpandora.github.io/shop/'
STATIC = 30   # จำนวนการ์ดที่ฝังในหน้า ที่เหลือโหลดด้วย JS
ARTICLES = ('shopee-code', 'check-shop', 'powerbank', 'tumbler')
MON = 'ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.'.split()
# รหัสหมวด: (คำที่คนใช้ค้นหา, เทคนิคเลือกซื้อ 3 ข้อ)
TIPS = {
'beauty': ('เครื่องสำอางและสกินแคร์', ['เช็กเลขที่จดแจ้งบนฉลาก แล้วค้นในเว็บ อย. ได้', 'ดูวันผลิต วันหมดอายุ และอายุหลังเปิดใช้', 'ผิวแพ้ง่ายให้ลองที่ท้องแขนก่อนใช้กับหน้า']),
'women-clothes': ('เสื้อผ้าผู้หญิง', ['วัดตัวที่ชอบใส่อยู่แล้ว เทียบกับตารางไซส์ของร้าน อย่าเดาจาก S M L', 'ดูรูปจากผู้ซื้อเพื่อเทียบสีและความบางของผ้า', 'อ่านรีวิวของไซส์เดียวกับที่จะสั่ง']),
'men-clothes': ('เสื้อผ้าผู้ชาย', ['เทียบรอบอกและความยาวเสื้อเป็นเซนติเมตร', 'ผ้าฝ้ายใส่สบายแต่อาจหด ผ้าผสมโพลีเอสเตอร์ยับน้อยกว่า', 'แพ็กหลายตัวให้หารราคาต่อตัวก่อนเทียบ']),
'mobile': ('มือถือและแกดเจ็ต', ['ตรวจรุ่นเครื่องให้ตรงก่อนสั่งเคสหรือฟิล์ม', 'หัวชาร์จต้องรองรับมาตรฐานเดียวกับมือถือ จึงจะชาร์จเร็วได้', 'พาวเวอร์แบงก์และหัวชาร์จควรมีเครื่องหมาย มอก.']),
'home': ('ของใช้ในบ้าน', ['วัดพื้นที่วางจริงก่อนสั่งชั้นและเฟอร์นิเจอร์', 'ของเติมและของแพ็ก ให้เทียบราคาต่อหน่วย', 'ดูน้ำหนักที่รับได้และวัสดุในรายละเอียดสินค้า']),
'appliances': ('เครื่องใช้ไฟฟ้า', ['ดูกำลังไฟ (วัตต์) และเครื่องหมาย มอก.', 'เช็กระยะรับประกันและศูนย์บริการในไทย', 'รวมราคาไส้กรองหรืออะไหล่ที่ต้องเปลี่ยนไว้ด้วย']),
'mom-baby': ('ของใช้แม่และเด็ก', ['เลือกไซส์ผ้าอ้อมตามน้ำหนักเด็ก ไม่ใช่อายุ', 'เทียบราคาต่อชิ้นเมื่อซื้อแพ็กใหญ่', 'ของเล่นให้ดูช่วงอายุที่แนะนำและชิ้นส่วนเล็ก']),
'food': ('อาหารและเครื่องดื่ม', ['เช็กเลข อย. และวันหมดอายุ', 'อ่านส่วนผสม ถ้าแพ้อาหารให้ดูคำเตือนบนฉลาก', 'เทียบราคาต่อกรัมหรือต่อขวด']),
'pets': ('ของใช้สัตว์เลี้ยง', ['เลือกอาหารตามชนิด อายุ และน้ำหนักของสัตว์', 'เปลี่ยนอาหารทีละน้อยหลายวัน เพื่อลดปัญหาท้องเสีย', 'แผ่นรองฉี่และทรายแมวให้เทียบราคาต่อแผ่นหรือต่อลิตร']),
'women-shoes': ('รองเท้าผู้หญิง', ['วัดความยาวเท้าเป็นเซนติเมตรตอนเย็น ซึ่งเท้ามักขยาย', 'อ่านรีวิวว่าไซส์เล็กหรือใหญ่กว่าปกติ', 'เดินนานให้ดูความหนาของพื้นและส้นที่ไม่สูงมาก']),
'men-shoes': ('รองเท้าผู้ชาย', ['วัดความยาวเท้าแล้วเทียบตารางของร้านนั้น', 'หน้าเท้ากว้างให้มองหารุ่นหน้ากว้าง (wide)', 'เลือกพื้นตามการใช้ เช่น กันลื่นสำหรับหน้าฝน']),
'women-bags': ('กระเป๋าผู้หญิง', ['ดูขนาดเป็นเซนติเมตร แล้วเทียบกับของที่พกทุกวัน', 'เช็กความยาวสายและซิป', 'ดูรูปจริงจากผู้ซื้อเพื่อเทียบสีและตะเข็บ']),
'men-bags': ('กระเป๋าผู้ชาย', ['ใส่โน้ตบุ๊กให้เทียบขนาดช่องใส่ ไม่ใช่ขนาดกระเป๋า', '“กันน้ำ” หลายรุ่นหมายถึงกันละอองน้ำ ให้อ่านรายละเอียด', 'ดูความกว้างสายสะพาย ถ้าต้องแบกของหนัก']),
'accessories': ('เครื่องประดับ', ['แพ้โลหะให้เลือกสเตนเลส 316L หรือเงินแท้ 925', 'ดูขนาดเป็นมิลลิเมตร รูปถ่ายมักทำให้ดูใหญ่กว่าจริง', 'ถอดก่อนอาบน้ำ เพื่อให้สีชุบอยู่นานขึ้น']),
'watches': ('นาฬิกา', ['ดูเส้นผ่านศูนย์กลางหน้าปัดเทียบกับข้อมือ', 'กันน้ำ 3 ATM เหมาะกับละอองน้ำ ไม่เหมาะกับว่ายน้ำ', 'แบรนด์ดังราคาต่ำผิดปกติ ให้ระวังของปลอม']),
'audio': ('หูฟังและลำโพง', ['ดูชั่วโมงใช้งานแยกระหว่างตัวหูฟังกับรวมเคสชาร์จ', 'ตัดเสียงรบกวน (ANC) ต่างจากตัดเสียงไมค์ (ENC)', 'เล่นเกมให้ดูโหมดหน่วงต่ำ']),
'computers': ('อุปกรณ์คอมพิวเตอร์', ['เช็กพอร์ตและรุ่นที่รองรับก่อนสั่ง', 'แฟลชไดรฟ์ความจุสูงแต่ถูกผิดปกติ มักความจุไม่จริง', 'SSD ให้ดูชนิด SATA หรือ NVMe ให้ตรงกับเครื่อง']),
'gaming': ('เกมและคอนโซล', ['ดูว่าจอยรองรับเครื่องที่ใช้ เช่น PC, Switch หรือมือถือ', 'แผ่นเกมให้เช็กโซนและภาษา', 'เครื่องเกมพกพาให้ดูความจุแบตและประกัน']),
'cameras': ('กล้องและโดรน', ['กล้องวงจรปิดให้ดูว่าเก็บภาพลงการ์ดหรือต้องเสียค่าคลาวด์', 'การ์ดความจำสำหรับวิดีโอ 4K ควรเป็น U3 หรือ V30', 'โดรนที่มีกล้องต้องขึ้นทะเบียนก่อนบินในไทย']),
'sports': ('อุปกรณ์กีฬา', ['ดูน้ำหนักและขนาดให้เหมาะกับระดับที่เล่น', 'เสื้อผ้ากีฬาเลือกผ้าระบายเหงื่อ', 'อุปกรณ์รับน้ำหนัก ให้ดูน้ำหนักสูงสุดที่รองรับ']),
'travel': ('กระเป๋าเดินทาง', ['ถือขึ้นเครื่องให้เช็กขนาดรวมล้อกับกฎของสายการบิน', 'เปลือก PC ยืดหยุ่นกว่า ABS', 'ดูน้ำหนักกระเป๋าเปล่า เพราะนับรวมในโควตา']),
'stationery': ('เครื่องเขียน', ['ดูขนาดหัวปากกา 0.5 หรือ 0.7 มม.', 'ใช้ปากกาหมึกซึมหรือไฮไลต์ ให้เลือกกระดาษหนาขึ้น', 'ของแพ็กให้หารราคาต่อชิ้น']),
'books': ('หนังสือ', ['เช็กปีที่พิมพ์และครั้งที่พิมพ์ โดยเฉพาะหนังสือสอบ', 'เลือกร้านสำนักพิมพ์หรือร้านทางการ เพื่อเลี่ยงของก๊อป', 'ดูจำนวนหน้าและสารบัญในรูปสินค้า']),
'hobbies': ('งานอดิเรกและของสะสม', ['ดูขนาดเป็นเซนติเมตรและสเกลของโมเดล', 'ของสะสมลิขสิทธิ์แท้ มักมีสติกเกอร์รับรองบนกล่อง', 'ของเล่นชิ้นเล็กไม่เหมาะกับเด็กต่ำกว่า 3 ปี']),
'kids-fashion': ('เสื้อผ้าเด็ก', ['เลือกตามส่วนสูงและน้ำหนัก ไม่ใช่อายุ', 'ผ้าฝ้ายระบายอากาศดี เหมาะกับผิวเด็ก', 'เลี่ยงเชือกยาวที่คอและกระดุมที่หลุดง่าย']),
'muslim-fashion': ('แฟชั่นมุสลิม', ['ดูความหนาของผ้าและซับใน', 'วัดความยาวชุดจากไหล่ถึงข้อเท้า', 'ผ้าคลุมให้ดูขนาดผืนและเนื้อผ้าที่ไม่ลื่น']),
'motorcycles': ('อุปกรณ์มอเตอร์ไซค์', ['เช็กรุ่นและปีรถให้ตรงก่อนสั่งอะไหล่', 'หมวกกันน็อกต้องมีเครื่องหมาย มอก. และขนาดพอดีศีรษะ', 'ชิ้นส่วนเบรกและไฟ ควรให้ช่างติดตั้ง']),
'cars': ('อุปกรณ์รถยนต์', ['เช็กรุ่น ปี และขั้วต่อให้ตรงกับรถ', 'กล้องติดรถให้ดูมุมมองและความชัดตอนกลางคืน', 'น้ำยาต่าง ๆ ให้ลองจุดเล็กก่อนใช้ทั้งคัน']),
'best': ('สินค้าขายดีใน Shopee', ['ยอดขายสูงบอกว่าคนซื้อเยอะ แต่ให้ดูรีวิว 1–3 ดาวประกอบ', 'เทียบราคารวมค่าส่งและโค้ดก่อนสั่ง', 'เลือกร้านทางการเมื่อเป็นของแบรนด์']),
'deals': ('สินค้าลดราคาใน Shopee', ['ดูราคาที่จ่ายจริง ไม่ใช่แค่เปอร์เซ็นต์ที่ลด', 'ราคาเต็มเป็นราคาที่ร้านตั้ง ให้เทียบกับร้านอื่นด้วย', 'ราคาลดเปลี่ยนได้ตลอด เช็กหน้าสินค้าก่อนจ่าย'])}
e = lambda s: html.escape(str(s), quote=True)
baht = lambda n: '฿' + f'{n:,.0f}'
def swap(t, mark, new):
    t, n = re.subn(rf'<!--{mark}-->.*?<!--/{mark}-->', lambda m: f'<!--{mark}-->{new}<!--/{mark}-->', t, flags=re.S)
    if n != 1: raise ValueError(f'แม่แบบไม่มีจุดเติม {mark}')
    return t
def link(p, aff):
    return 'https://s.shopee.co.th/an_redir?' + urllib.parse.urlencode({'origin_link': f"https://shopee.co.th/product/{p['shop']}/{p['id']}", 'affiliate_id': aff, 'sub_id': 'jkshop'})
def card(p, aff, rank):
    bits = ' · '.join(x for x in (f"★ {int(p['rating']*100+1e-6)/100:g}" if p.get('rating') else '', f"ขายแล้ว {p['sales']:,}" if p.get('sales') else '') if x)
    return (f'<a class="it" href="{e(link(p, aff))}" target="_blank" rel="sponsored noopener"><div class="ph"><img src="{e(p["image"])}" alt="{e(p["name"])}" loading="{"eager" if rank and rank < 6 else "lazy"}" decoding="async" referrerpolicy="no-referrer" width="300" height="300">'
        + (f'<b class="rk{" t" if rank < 4 else ""}">{rank}</b>' if rank else '') + (f'<b class="of">-{p["off"]}%</b>' if p.get('off') else '')
        + f'</div><div class="b"><h3>{e(p["name"])}</h3><div class="pl"><span class="pr">{baht(p["price"])}</span>' + (f'<s>{baht(p["was"])}</s>' if p.get('was') else '')
        + f'</div><div class="mt">{bits}</div>' + ('<span class="ml">ร้านทางการ</span>' if p.get('mall') else '') + '<span class="go">ซื้อใน Shopee</span></div></a>')
def head(title, desc, url, image, ld):
    return (f'<title>{e(title)}</title>\n<meta name="description" content="{e(desc)}">\n<link rel="canonical" href="{url}">\n<meta property="og:type" content="website"><meta property="og:site_name" content="Jk-shop"><meta property="og:locale" content="th_TH">\n'
        f'<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}">\n<meta property="og:image" content="{e(image)}"><meta name="twitter:card" content="summary_large_image">\n'
        '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('<', '\\u003c') + '</script>')
def guide(slug, kw, items, aff, date, menu):
    pr = sorted(p['price'] for p in items); mid = statistics.median(pr); off = [p['off'] for p in items if p.get('off')]; mall = sum(1 for p in items if p.get('mall'))
    pick = sorted((p for p in items if p.get('rating', 0) >= 4.8 and p['price'] <= mid), key=lambda p: -p['sales'])[:3]
    rows = [('ถูกที่สุด', baht(pr[0])), ('ราคากลาง', baht(mid)), ('แพงที่สุด', baht(pr[-1])), ('ลดเฉลี่ย (เฉพาะชิ้นที่ลด)', f'{statistics.mean(off):.0f}% จาก {len(off)} ชิ้น' if off else 'ไม่มีชิ้นที่ลด'), ('มาจากร้านทางการ', f'{mall} จาก {len(items)} ชิ้น')]
    i = next((k for k, m in enumerate(menu) if m['id'] == slug), -1)
    near = [m for m in (menu[i+1:] + menu[:max(i, 0)])][:6]
    return (f'<h2>เลือก{e(kw)}ยังไงให้คุ้ม</h2><ul>' + ''.join(f'<li>{e(t)}</li>' for t in TIPS[slug][1]) + '</ul>'
        f'<h2>ราคาของ {len(items)} อันดับแรก</h2><p>คิดจากสินค้าในหน้านี้ ข้อมูลวันที่ {date}</p><table>' + ''.join(f'<tr><th scope="row">{e(a)}</th><td>{e(b)}</td></tr>' for a, b in rows) + '</table>'
        + ('<h2>ราคาไม่เกินราคากลาง คะแนน 4.8 ขึ้นไป</h2><p>เรียงตามยอดขาย</p><ul>' + ''.join(f'<li><a href="{e(link(p, aff))}" target="_blank" rel="sponsored noopener">{e(p["name"])}</a> {baht(p["price"])}</li>' for p in pick) + '</ul>' if pick else '')
        + '<h2>ดูต่อ</h2><p class="nx">' + ''.join(f'<a href="./{m["id"]}.html">{e(m["name"])}</a>' for m in near) + '<a href="./shopee-code.html">วิธีใช้โค้ดส่วนลด</a><a href="./check-shop.html">วิธีเช็กร้านก่อนซื้อ</a></p>')
def build(template, files, aff):
    idx = files['data/shop/index.json']; menu = idx['cats']; t = time.strptime(idx['updated_at'], '%Y-%m-%dT%H:%M:%SZ'); t = time.gmtime(calendar.timegm(t) + 7*3600)
    date, month, iso = f'{t.tm_mday} {MON[t.tm_mon-1]} {t.tm_year+543}', f'{MON[t.tm_mon-1]} {t.tm_year+543}', time.strftime('%Y-%m-%d', t)
    cats = ''.join(f'<a class="ct" href="./{m["id"]}.html"><span><img src="{e(m["image"])}" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" width="120" height="120"></span><em>{e(m["name"])}</em></a>' for m in menu)
    template = re.sub(r'href="\./\?c=([\w-]+)"', r'href="./\1.html"', template)
    out = {}
    best = files['data/shop/best.json']['items']
    page = swap(swap(template, 'cats', cats), 'best', ''.join(card(p, aff, k+1) for k, p in enumerate(best[:10])))
    out['shop/index.html'] = page
    for m in [{'id': 'best', 'name': 'ขายดีที่สุด'}, {'id': 'deals', 'name': 'ลดราคาวันนี้'}, *menu]:
        s = m['id']; items = files[f'data/shop/{s}.json']['items']
        if not items: continue
        kw = TIPS[s][0]; url = f'{U}{s}.html'; n = len(items)
        h1 = f'{kw} ลด 20% ขึ้นไป {n} ชิ้น' if s == 'deals' else f'{kw} {n} อันดับ' if s == 'best' else f'{kw}ขายดีใน Shopee {n} อันดับ'
        lo, hi = min(p['price'] for p in items), max(p['price'] for p in items)
        desc = f'รวม{kw} {n} ชิ้น คะแนนรีวิว 4.5 ขึ้นไป ราคา {baht(lo)}–{baht(hi)} พร้อมวิธีเลือกซื้อและราคากลาง อัปเดต {date}'
        ld = [{'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': h1, 'url': url, 'inLanguage': 'th', 'dateModified': iso, 'isPartOf': {'@type': 'WebSite', 'name': 'Jk-shop', 'url': U}},
              {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'Jk-shop', 'item': U}, {'@type': 'ListItem', 'position': 2, 'name': m['name'], 'item': url}]}]
        h = swap(template, 'seo', head(f'{h1} {month} | Jk-shop', desc, url, items[0]['image'], ld))
        h = swap(h, 'lt', e(h1)); h = swap(h, 'ls', f'คะแนนรีวิว 4.5 ขึ้นไป · อัปเดต {date}')
        h = swap(h, 'lg', ''.join(card(p, aff, 0 if s == 'deals' else k+1) for k, p in enumerate(items[:STATIC])))
        h = swap(h, 'guide', guide(s, kw, items, aff, date, menu))
        for a, b in (('data-c=""', f'data-c="{s}"'), ('<div id="home">', '<div id="home" hidden>'), ('<section id="list" class="wrap" hidden>', '<section id="list" class="wrap">'), ('<section id="guide" class="wrap pn guide" hidden>', '<section id="guide" class="wrap pn guide">')):
            if h.count(a) != 1: raise ValueError('แม่แบบไม่มี ' + a)
            h = h.replace(a, b)
        h = swap(h, 'home', '')   # หน้าหมวดไม่ใช้เนื้อหาหน้าแรก
        out[f'shop/{s}.html'] = h
    loc = [('https://jkpandora.github.io/', None), (U, iso)] + [(f'https://jkpandora.github.io/{p}', iso) for p in out if p != 'shop/index.html'] + [(f'{U}{a}.html', None) for a in ARTICLES]
    out['sitemap.xml'] = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>{u}</loc>' + (f'<lastmod>{d}</lastmod>' if d else '') + '</url>\n' for u, d in loc) + '</urlset>\n'
    return out
