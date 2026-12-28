"""ทดสอบหน้าเว็บจริงในเบราว์เซอร์: อัปโหลดรูปสินค้าที่ดัดแปลงแล้ว ต้องเจอชิ้นเดิม"""
import io,json,random,subprocess,sys,time,urllib.request
from PIL import Image,ImageEnhance
from playwright.sync_api import sync_playwright
random.seed(7);srv=subprocess.Popen([sys.executable,'-m','http.server','8099'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
v=json.load(open('out/vec.json'));pick=random.sample(list(zip(v['ids'],v['img'])),12);res=[]
with sync_playwright() as p:
    b=getattr(p,sys.argv[1]).launch();g=b.new_page(viewport={'width':390,'height':844});log=[];g.on('pageerror',lambda e:log.append(str(e)));g.on('console',lambda m:log.append(m.text[:300]) if m.type in('error','warning') else None)
    for n in('vec.json','vec.bin'): g.route('**/vectors/'+n,lambda r,n=n:r.fulfill(path='out/'+n,headers={'access-control-allow-origin':'*'}))
    g.goto('http://localhost:8099/shopee/');g.wait_for_selector('.cam')
    for i,(id,im) in enumerate(pick):
        if im.endswith('.jpg') or '?' in im: continue
        a=Image.open(io.BytesIO(urllib.request.urlopen('https://cf.shopee.co.th/file/'+im,timeout=30).read())).convert('RGB');w,h=a.size
        a=ImageEnhance.Brightness(a.crop((int(w*.07),int(h*.05),int(w*.95),int(h*.93)))).enhance(.85)
        if i%2: c=Image.new('RGB',(a.width,int(a.width*1.6)),(235,235,235));c.paste(a,(0,(c.height-a.height)//2));a=c
        f=io.BytesIO();a.save(f,'JPEG',quality=70);t=time.time()
        g.evaluate("document.getElementById('lg').removeAttribute('data-top')")
        g.set_input_files('#imgq',{'name':'q.jpg','mimeType':'image/jpeg','buffer':f.getvalue()})
        try: g.wait_for_function("document.getElementById('lg').dataset.top||!document.getElementById('msg').hidden",timeout=120000)
        except Exception as e: res.append({'err':str(e)[:100]});break
        h=[x.get_attribute('href') or '' for x in g.locator('#lg a.it').all()[:5]];r=next((k+1 for k,x in enumerate(h) if id in x),0)
        res.append({'rank':r,'top':g.evaluate("document.getElementById('lg').dataset.top"),'sec':round(time.time()-t,1),'kind':'phone' if i%2 else 'crop'})
    g.screenshot(path=f'out/{sys.argv[1]}.jpg',type='jpeg',quality=60);b.close()
srv.kill();o={'browser':sys.argv[1],'n':len(res),'top1':sum(x.get('rank')==1 for x in res),'top5':sum(x.get('rank',0)>0 for x in res),'res':res,'log':log[:8]};json.dump(o,open(f'out/test-{sys.argv[1]}.json','w'),ensure_ascii=False,indent=1);print(json.dumps(o,ensure_ascii=False))
# 1798439812
