"""อ่านแบบฟอร์มจาก issue -> data/shop/picks.json + shop/picks/<id>.jpg"""
import io, json, os, re, sys, time, urllib.parse, urllib.request
OUT = 'data/shop/picks.json'

def fail(m):
    if os.environ.get('GITHUB_ENV'): open(os.environ['GITHUB_ENV'], 'a').write(f'MSG={m}\n')
    sys.exit(m)

def field(body, label):
    m = re.search(rf'^### {re.escape(label)}\s*\n(.*?)(?=^### |\Z)', body.replace('\r', ''), re.S | re.M)
    v = m.group(1).strip() if m else ''
    return '' if v == '_No response_' else v

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None

def shopee(u):
    p = urllib.parse.urlsplit(u); h = p.hostname or ''
    return p.scheme == 'https' and (h == 'shopee.co.th' or h.endswith('.shopee.co.th'))

def ids(link):
    m = re.search(r'https://\S+', link); u = m.group(0) if m else fail('ไม่พบลิงก์สินค้า')
    for _ in range(6):
        if not shopee(u): fail('ลิงก์ต้องเป็นของ shopee.co.th')
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(u).query)
        if 'origin_link' in q: u = q['origin_link'][0]; continue
        path = urllib.parse.urlsplit(u).path
        m = re.search(r'/(\d{4,})/(\d{4,})/?$', path) or re.search(r'-i\.(\d{4,})\.(\d{4,})', path)
        if m: return m.groups()
        try: urllib.request.build_opener(NoRedirect).open(urllib.request.Request(u, method='GET'), timeout=20); break
        except urllib.error.HTTPError as e:
            if e.code not in (301, 302, 303, 307, 308) or not e.headers.get('Location'): break
            u = urllib.parse.urljoin(u, e.headers['Location'])
    fail('อ่านรหัสสินค้าจากลิงก์ไม่ได้')

def image(text, item):
    m = re.search(r'https://(?:github\.com/user-attachments/assets/|user-images\.githubusercontent\.com/)[\w./-]+', text)
    if not m: return None
    from PIL import Image, ImageOps
    try:
        raw = urllib.request.urlopen(m.group(0), timeout=30).read(15_000_000)
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert('RGBA')
        bg = Image.new('RGBA', im.size, 'white'); bg.alpha_composite(im)
        im = ImageOps.pad(bg.convert('RGB'), (600, 600), color='white')
    except Exception: fail('เปิดรูปไม่ได้ ใช้ไฟล์ JPG หรือ PNG')
    os.makedirs('shop/picks', exist_ok=True); im.save(f'shop/picks/{item}.jpg', quality=86)
    return f'https://jkpandora.github.io/shop/picks/{item}.jpg?v={int(time.time())}'

def main():
    body = os.environ['BODY']; one = lambda s, n: ' '.join(s.split())[:n]
    shop, item = ids(field(body, 'ลิงก์สินค้า'))
    name = one(field(body, 'ชื่อสินค้า'), 160) or fail('ยังไม่ได้ใส่ชื่อสินค้า')
    pr = re.sub(r'[฿,\s]|บาท', '', field(body, 'ราคา'))
    if pr and not re.fullmatch(r'\d{1,7}(\.\d{1,2})?', pr): fail('ราคาต้องเป็นตัวเลขอย่างเดียว')
    d = json.load(open(OUT)); old = next((x for x in d['items'] if x['id'] == item), {})
    p = {'id': item, 'shop': shop, 'name': name, 'price': float(pr) if pr else old.get('price'),
         'image': image(field(body, 'รูปสินค้า'), item) or old.get('image') or 'https://jkpandora.github.io/shop/logo.png',
         'cat': 'picks', 'kw': one(field(body, 'คำค้นเพิ่มเติม'), 200) or old.get('kw', '')}
    d['items'] = [p] + [x for x in d['items'] if x['id'] != item]; d['updated_at'] = time.strftime('%Y-%m-%d')
    json.dump(d, open(OUT, 'w'), ensure_ascii=False, indent=1); print('OK', item)
if __name__ == '__main__': main()
