// ค้นหาแบบเข้าใจคำใกล้เคียง: ตัดคำไทย ไม่สนวรรณยุกต์ พิมพ์ผิดได้ มีคำพ้อง และเรียงตามความตรง
const SYN=[['ไฟต้นไม้','ไฟส่องต้นไม้','ไฟสนาม','ไฟส่องสวน','ไฟปักดิน','สปอตไลท์','สปอร์ตไลท์','spotlight'],['พาวเวอร์แบงก์','พาวเวอร์แบงค์','แบตสำรอง','powerbank','power bank'],['หูฟัง','earbuds','headphone','เอียร์บัด'],['สายชาร์จ','หัวชาร์จ','ที่ชาร์จ','charger'],['โทรศัพท์','มือถือ','smartphone'],['ครีมกันแดด','กันแดด','sunscreen'],['ลิปสติก','ลิป','lipstick'],['น้ำหอม','perfume'],['รองเท้าแตะ','แตะ','sandals'],['รองเท้าผ้าใบ','ผ้าใบ','sneaker'],['กระเป๋าสตางค์','wallet'],['นาฬิกา','watch'],['ลำโพง','speaker'],['เมาส์','mouse'],['คีย์บอร์ด','แป้นพิมพ์','keyboard'],['แก้วเก็บความเย็น','แก้วน้ำ','tumbler'],['หม้อทอด','หม้อทอดไร้น้ำมัน','air fryer'],['ทิชชู่','กระดาษทิชชู่','tissue'],['ผ้าอ้อม','แพมเพิส','diaper'],['อาหารแมว','ขนมแมว'],['กล้องวงจรปิด','cctv','ip camera'],['หลอดไฟ','โคมไฟ','ไฟ led']];
const norm=s=>String(s).toLowerCase().normalize('NFC').replace(/ํา/g,'ำ').replace(/[็-๎]/g,'').replace(/[^a-z0-9ก-๙]+/g,' ').trim();
const sq=s=>norm(s).replace(/ /g,'');
const seg=typeof Intl!=='undefined'&&Intl.Segmenter?new Intl.Segmenter('th',{granularity:'word'}):null;
const fix=q=>q.trim().replace(/[เแโใไ]+(?=\s|$)/g,'');            // สระหน้าที่พิมพ์ค้างท้ายคำ
const words=q=>{const o=[];for(const w of q.split(/\s+/)){const x=seg&&/[ก-๙]/.test(w)?[...seg.segment(w)].filter(z=>z.isWordLike).map(z=>z.segment):[w];o.push(...x.map(sq).filter(Boolean))}return [...new Set(o)]};
const grams=s=>{const o=new Set;for(let i=0;i<s.length-1;i++)o.add(s.slice(i,i+2));return o};
const cache=new WeakMap,doc=(p,cat)=>{let d=cache.get(p);if(!d){const n=norm(p.name+' '+(p.kw||''));d={n,s:n.replace(/ /g,''),c:sq(cat||'')};d.w=n.split(' ').map(grams);cache.set(p,d)}return d};
const has=(d,t)=>/^[a-z0-9]{1,3}$/.test(t)?(' '+d.n).includes(' '+t):d.s.includes(t);
export function rank(items,query,names={}){
 const q=fix(query),full=sq(q);if(!full)return{exact:[],near:[]};
 const ts=words(q),tot=ts.reduce((a,t)=>a+t.length,0)||1,tg=ts.map(grams);
 const alt=[...new Set(SYN.filter(g=>g.some(w=>{const x=sq(w);return x===full||(full.length>=4&&x.length>=4&&(full.includes(x)||x.includes(full)))})).flat().map(sq))].filter(x=>x!==full);
 const exact=[],near=[];
 for(const p of items){const d=doc(p,names[p.cat]);let s=0,all=true;
  if(d.s.includes(full))s=3;
  else{let hit=0;ts.forEach((t,i)=>{
    if(has(d,t)){hit+=t.length;return}
    all=false;
    if(d.c.includes(t)&&t.length>2){hit+=t.length*.8;return}
    if(tg[i].size>=3){let b=0;for(const w of d.w){let k=0;for(const g of tg[i])if(w.has(g))k++;b=Math.max(b,k/tg[i].size)}if(b>=.7)hit+=t.length*b*.7}});
   s=all?2:hit/tot;if(!all&&alt.some(a=>has(d,a)))s=Math.max(s,1)}
  if(s>=2)exact.push([s,p]);else if(s>=.55)near.push([s,p])}
 const by=(a,b)=>b[0]-a[0]||(b[1].sales||0)-(a[1].sales||0);
 return{exact:exact.sort(by).map(x=>x[1]),near:near.sort(by).slice(0,60).map(x=>x[1])}}
export const shopeeSearch=(q,aff)=>'https://s.shopee.co.th/an_redir?'+new URLSearchParams({origin_link:'https://shopee.co.th/search?keyword='+encodeURIComponent(q),affiliate_id:aff,sub_id:'jkshop-search'});
// คำแนะนำพร้อมรูปตอนพิมพ์
export function suggest(form,input,{all,pic,link,go,names,aff}){
 const box=document.createElement('div');box.className='sg';box.hidden=true;form.append(box);let n=0,t;
 const row=(href,text,img,sub,ext)=>{const a=document.createElement('a');a.href=href;if(ext){a.target='_blank';a.rel='sponsored noopener'}const i=document.createElement('span');i.className='si';if(img)i.append(pic(img));else i.textContent='🔎';const b=document.createElement('span');b.className='sx';b.textContent=text;a.append(i,b);if(sub){const e=document.createElement('em');e.textContent=sub;a.append(e)}return a};
 const run=async()=>{const q=input.value.trim(),k=++n;if(q.length<2){box.hidden=true;return}
  const items=await all();if(k!==n)return;const r=rank(items,q,names()),x=[...r.exact,...r.near].slice(0,6);
  box.replaceChildren(row(go(q),'ค้นหา "'+q+'" ในร้าน','',r.exact.length+r.near.length+' ชิ้น'),...x.map(p=>row(link(p),p.name,p.image,p.price?'฿'+Number(p.price).toLocaleString('th-TH'):'',1)),row(shopeeSearch(q,aff()),'ค้นหา "'+q+'" ต่อใน Shopee','','',1));box.hidden=false};
 input.addEventListener('input',()=>{clearTimeout(t);t=setTimeout(()=>run().catch(()=>{box.hidden=true}),180)});
 input.addEventListener('focus',()=>{all().catch(()=>{});if(input.value.trim()&&!new URLSearchParams(location.search).get('q'))run().catch(()=>{})});
 input.addEventListener('keydown',e=>{if(e.key==='Escape')box.hidden=true});
 document.addEventListener('pointerdown',e=>{if(!form.contains(e.target))box.hidden=true})}
