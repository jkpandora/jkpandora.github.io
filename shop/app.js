// ระบบเลือกซื้อแบบแอป: เมนูล่าง รายการที่อยากซื้อ แบนเนอร์เลื่อน และฟีดแนะนำ (เก็บในเครื่องลูกค้าเท่านั้น ไม่ส่งออกไปไหน)
const K='jkshop-list',V='jkshop-seen';
const read=(k,d)=>{try{return JSON.parse(localStorage.getItem(k))??d}catch{return d}},write=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch{}};
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
let list=read(K,[]);if(!Array.isArray(list))list=[];
const ids=()=>new Set(list.map(p=>p.id));
const baht=n=>'฿'+Number(n).toLocaleString('th-TH');
function badge(){document.querySelectorAll('.nb').forEach(b=>{b.textContent=list.length>99?'99+':list.length;b.hidden=!list.length})}
let tm;function toast(t){let b=document.querySelector('.ts');if(!b){b=el('div','ts');b.setAttribute('role','status');document.body.append(b)}b.textContent=t;b.classList.add('on');clearTimeout(tm);tm=setTimeout(()=>b.classList.remove('on'),1800)}
export function toggle(p){const on=ids().has(p.id);list=on?list.filter(x=>x.id!==p.id):[{id:p.id,shop:p.shop,name:p.name,price:p.price,was:p.was,off:p.off,rating:p.rating,sales:p.sales,image:p.image,cat:p.cat,link:p.link},...list].slice(0,200);write(K,list);badge();toast(on?'เอาออกจากรายการแล้ว':'เพิ่มในรายการที่อยากซื้อแล้ว');return !on}
export function heart(p){const b=el('button','hb');b.type='button';const set=on=>{b.classList.toggle('on',on);b.textContent=on?'♥':'♡';b.setAttribute('aria-pressed',on);b.setAttribute('aria-label',(on?'เอาออกจากรายการ: ':'เก็บไว้ซื้อ: ')+p.name)};set(ids().has(p.id));b.onclick=e=>{e.preventDefault();e.stopPropagation();set(toggle(p))};return b}
export const seen=c=>{if(!c)return;const s=read(V,{});s[c]=(s[c]||0)+1;write(V,s)};
export function shell(on=''){const n=el('nav','bn');n.setAttribute('aria-label','เมนูหลัก');
 for(const[k,i,t,h]of[['home','🏠','หน้าแรก','./'],['cats','🗂️','หมวดหมู่','./#cat'],['deals','⚡','ลดราคา','./deals.html'],['best','🏆','ขายดี','./best.html'],['list','🛒','อยากซื้อ','./?list=1']]){const a=el('a',k===on?'on':'');a.href=h;if(k===on)a.setAttribute('aria-current','page');a.append(el('i','',i),el('span','',t));if(k==='list')a.append(el('b','nb'));n.append(a)}
 document.body.append(n);document.body.classList.add('hasbn');badge()}
export function slides(box){if(!box)return;const s=[...box.children],d=el('div','dt');if(s.length<2)return;d.append(...s.map(()=>el('i')));box.after(d);let k=0,hold=0;
 const mark=()=>{k=Math.round(box.scrollLeft/(s[1].offsetLeft-s[0].offsetLeft));[...d.children].forEach((x,i)=>x.classList.toggle('on',i===k))};mark();
 box.addEventListener('scroll',mark,{passive:true});box.addEventListener('pointerdown',()=>hold=Date.now(),{passive:true});
 if(!matchMedia('(prefers-reduced-motion:reduce)').matches)setInterval(()=>{if(document.hidden||Date.now()-hold<9000||box.getBoundingClientRect().bottom<0)return;const n=(k+1)%s.length;box.scrollTo({left:s[n].offsetLeft-s[0].offsetLeft,behavior:'smooth'})},4500)}
// ฟีดแนะนำ: สลับหมวดให้หลากหลาย หมวดที่ลูกค้าเคยเปิดหรือเก็บไว้ขึ้นก่อน
export function feed(box,more,items,card){const s=read(V,{}),w=c=>(s[c]||0)+list.filter(p=>p.cat===c).length*2,g={};
 for(const p of items)if(p.price)(g[p.cat]??=[]).push(p);
 const q=[];for(const c in g){g[c].sort((a,b)=>(b.sales||0)-(a.sales||0));g[c].forEach((p,i)=>q.push([i/(1+Math.min(w(c),6)*.5)+Math.random()*.9,p]))}
 q.sort((a,b)=>a[0]-b[0]);let n=0,auto=0;const add=()=>{box.append(...q.slice(n,n+=20).map(x=>card(x[1])));more.hidden=n>=q.length};add();more.onclick=add;
 new IntersectionObserver(e=>{if(e[0].isIntersecting&&auto<4&&n<q.length){auto++;add()}},{rootMargin:'600px'}).observe(more)}
export async function saved(box,sum,msg,{all,card}){const now=new Map((await all().catch(()=>[])).map(p=>[p.id,p]));
 const draw=()=>{const x=list.map(p=>now.get(p.id)||p);box.replaceChildren(...x.map(p=>{const c=card(p),r=el('button','rm','เอาออก');r.type='button';c.querySelector('.hb')?.remove();r.onclick=e=>{e.preventDefault();toggle(p);draw()};c.querySelector('.b').append(r);return c}));
  const t=x.reduce((a,p)=>a+(p.price||0),0),un=x.filter(p=>!p.price).length;sum.textContent=x.length?x.length+' ชิ้น รวมประมาณ '+baht(t)+(un?' (ไม่รวม '+un+' ชิ้นที่ไม่มีราคา)':'')+' ยังไม่รวมค่าส่ง':'';msg(x.length?'':'ยังไม่มีสินค้าในรายการ','แตะ ♡ ที่รูปสินค้าเพื่อเก็บไว้ซื้อทีหลัง')};draw()}
