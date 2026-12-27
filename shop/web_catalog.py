#!/usr/bin/env python3
"""เอา catalog.json ขึ้นเว็บ jkpandora.github.io (data/shop/*.json)   ใช้: web_catalog.py [จำนวนต่อหมวด 1-100]"""
import json, os, subprocess, sys, tempfile, time
BASE = os.environ.get('SHOP_DIR', '/root/hermes-shopee')
REPO = os.environ.get('WEB_REPO', '/data/cloud_1tb/jkpandora.github.io')
TOP = max(1, min(100, int(sys.argv[1]) if len(sys.argv) > 1 else 10))
CATS = [  # ลำดับบนหน้าเว็บ: ชื่อในฟีด, รหัสในลิงก์, ชื่อไทย
 ('Beauty','beauty','ความงาม'),('Women Clothes','women-clothes','เสื้อผ้าผู้หญิง'),('Men Clothes','men-clothes','เสื้อผ้าผู้ชาย'),
 ('Mobile & Gadgets','mobile','มือถือและแกดเจ็ต'),('Home & Living','home','บ้านและของใช้'),('Home Appliances','appliances','เครื่องใช้ไฟฟ้า'),
 ('Mom & Baby','mom-baby','แม่และเด็ก'),('Food & Beverages','food','อาหารและเครื่องดื่ม'),('Pets','pets','สัตว์เลี้ยง'),
 ('Women Shoes','women-shoes','รองเท้าผู้หญิง'),('Men Shoes','men-shoes','รองเท้าผู้ชาย'),('Women Bags','women-bags','กระเป๋าผู้หญิง'),
 ('Men Bags','men-bags','กระเป๋าผู้ชาย'),('Fashion Accessories','accessories','เครื่องประดับ'),('Watches','watches','นาฬิกา'),
 ('Audio','audio','หูฟังและเครื่องเสียง'),('Computers & Accessories','computers','คอมพิวเตอร์'),('Gaming & Consoles','gaming','เกมและคอนโซล'),
 ('Cameras & Drones','cameras','กล้องและโดรน'),('Sports & Outdoors','sports','กีฬาและกลางแจ้ง'),('Travel & Luggage','travel','กระเป๋าเดินทาง'),
 ('Stationery','stationery','เครื่องเขียน'),('Books & Magazines','books','หนังสือ'),('Hobbies & Collections','hobbies','งานอดิเรกและของสะสม'),
 ('Baby & Kids Fashion','kids-fashion','แฟชั่นเด็ก'),('Muslim Fashion','muslim-fashion','แฟชั่นมุสลิม'),('Motorcycles','motorcycles','อุปกรณ์มอเตอร์ไซค์'),
 ('Automobiles','cars','อุปกรณ์รถยนต์')]

def git(*a, data=None, env=None, ok=False):
    r = subprocess.run(['git', '-C', REPO, *a], input=data, capture_output=True, env={**os.environ, **(env or {})})
    if r.returncode and not ok: sys.exit(f'git {a[0]}: ' + r.stderr.decode()[-300:])
    return r if ok else r.stdout.decode().strip()

def main():
    with open(os.path.join(BASE, 'catalog.json')) as f: src = json.load(f)
    age = (time.time() - src['generated']) / 3600
    if age > 48: sys.exit(f'catalog.json เก่า {age:.0f} ชั่วโมง ให้ตรวจ cron ของ feed_top.py')
    with open(os.path.join(BASE, '.affiliate_id')) as f: aff = f.read().strip()
    if not aff.isdigit(): sys.exit('.affiliate_id ต้องเป็นตัวเลขล้วน')
    slug = {c: s for c, s, _ in CATS}
    small = lambda p: {**{k: v for k, v in p.items() if v}, 'cat': slug.get(p['cat'], '')}
    known = [p for c, h in src['cats'].items() if c in slug for p in h]
    best = sorted(known, key=lambda p: -p['sales'])
    files, menu = {}, []
    for c, s, th in CATS:
        items = src['cats'].get(c, [])[:TOP]
        if not items: continue
        files[f'data/shop/{s}.json'] = {'id': s, 'name': th, 'items': [small(p) for p in items]}
        menu.append({'id': s, 'name': th, 'count': len(items), 'image': items[0]['image']})
    if len(menu) < 5: sys.exit(f'มีสินค้าแค่ {len(menu)} หมวด ไม่อัปขึ้นเว็บ')
    files['data/shop/deals.json'] = {'id': 'deals', 'name': 'ลดราคา', 'items': [small(p) for p in src['deals'] if p['cat'] in slug][:max(TOP, 20)]}
    files['data/shop/best.json'] = {'id': 'best', 'name': 'ขายดีที่สุด', 'items': [small(p) for p in best[:max(TOP, 20)]]}
    files['data/shop/index.json'] = {'updated_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(src['generated'])), 'affiliate_id': aff, 'top': TOP, 'cats': menu, 'pages': 1}
    for _ in range(4):
        git('fetch', '-q', 'origin', '+refs/heads/main:refs/shop/catalog')
        base = git('rev-parse', 'refs/shop/catalog')
        seo = ''
        try:
            import web_seo
            files.update(web_seo.build(git('show', base + ':shop/index.html') + '\n', files, aff))
        except Exception as x:
            seo = f' | SEO_ERR {type(x).__name__}: {x}'; files['data/shop/index.json'].pop('pages', None)
        with tempfile.TemporaryDirectory() as d:
            env = {'GIT_INDEX_FILE': d + '/index'}
            for k in ('AUTHOR', 'COMMITTER'): env.update({f'GIT_{k}_NAME': 'JK Shop Bot', f'GIT_{k}_EMAIL': 'jkpandora@users.noreply.github.com'})
            git('read-tree', base, env=env)
            for path, obj in files.items():
                blob = git('hash-object', '-w', '--stdin', data=(obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False, separators=(',', ':'))).encode())
                git('update-index', '--add', '--cacheinfo', f'100644,{blob},{path}', env=env)
            tree = git('write-tree', env=env)
            if tree == git('rev-parse', base + '^{tree}'): return print('WEB_OK ข้อมูลเหมือนเดิม ไม่ต้องอัป' + seo)
            commit = git('commit-tree', tree, '-p', base, '-m', f'shop: catalog {len(menu)} categories top {TOP}', env=env)
        r = git('push', '-q', 'origin', commit + ':refs/heads/main', ok=True)
        if not r.returncode: return print('WEB_OK', len(menu), 'หมวด', sum(m['count'] for m in menu), 'ชิ้น', commit[:7] + seo)
        time.sleep(3)
    sys.exit('push: ' + r.stderr.decode()[-300:])

if __name__ == '__main__': main()
