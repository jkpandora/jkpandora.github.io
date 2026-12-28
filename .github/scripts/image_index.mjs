// อ่านรูปสินค้าทุกชิ้นเป็นเวกเตอร์ -> out/vec.json + out/vec.bin (ใช้ของเดิมซ้ำถ้ารูปไม่เปลี่ยน)
import fs from 'node:fs';import{AutoModel,AutoProcessor,RawImage}from'@huggingface/transformers';
const MODEL='Xenova/dinov2-small',DIM=384,items=new Map;
for(const f of fs.readdirSync('data/shop'))if(f.endsWith('.json'))for(const p of JSON.parse(fs.readFileSync('data/shop/'+f)).items||[])if(p.image)items.set(p.id,p.image);
const old=new Map;try{const j=JSON.parse(fs.readFileSync('old/vec.json')),b=fs.readFileSync('old/vec.bin');if(j.model===MODEL)j.ids.forEach((id,i)=>old.set(id+'|'+j.img[i],b.subarray(i*DIM,(i+1)*DIM)))}catch{}
const key=u=>u.split('/').pop(),todo=[...items].filter(([id,u])=>!old.has(id+'|'+key(u)));console.log('items',items.size,'new',todo.length);
const processor=await AutoProcessor.from_pretrained(MODEL),model=await AutoModel.from_pretrained(MODEL,{dtype:'q8'});let bad=0,small=0,k=0;
const grab=async u=>{for(const x of u.includes('cf.shopee.co.th')?[u+'_tn',u]:[u])for(let a=0;a<2;a++)try{const r=await fetch(x,{signal:AbortSignal.timeout(20000)});if(!r.ok)break;const i=await RawImage.fromBlob(await r.blob());if(x.endsWith('_tn'))small++;return i.rgb()}catch{await new Promise(r=>setTimeout(r,500))}return null};
await Promise.all(Array.from({length:6},async()=>{while(k<todo.length){const[id,u]=todo[k++],i=await grab(u);if(!i){bad++;continue}
 const q=(await model(await processor(await i.resize(256,256)))).last_hidden_state.data.slice(0,DIM);let m=0;for(const v of q)m=Math.max(m,Math.abs(v));old.set(id+'|'+key(u),Buffer.from(Int8Array.from(q,v=>Math.round(v/m*127)).buffer))}}));
const ids=[],img=[],buf=[];for(const[id,u]of items){const v=old.get(id+'|'+key(u));if(v){ids.push(id);img.push(key(u));buf.push(v)}}
if(ids.length<items.size*.6)throw Error('อ่านรูปได้น้อยเกินไป '+ids.length+'/'+items.size);
fs.mkdirSync('out',{recursive:true});fs.writeFileSync('out/vec.json',JSON.stringify({model:MODEL,dim:DIM,ids,img}));fs.writeFileSync('out/vec.bin',Buffer.concat(buf));
fs.writeFileSync('out/report.json',JSON.stringify({at:new Date().toISOString(),items:items.size,ok:ids.length,fresh:todo.length,bad,small}));console.log(fs.readFileSync('out/report.json','utf8'));
