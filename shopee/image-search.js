// ค้นหาด้วยรูป: ประมวลผลในเครื่องลูกค้า ไม่ส่งรูปออกไปไหน
const LIB='https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.8.1',MODEL='Xenova/dinov2-small',VEC='https://raw.githubusercontent.com/jkpandora/jkpandora.github.io/vectors/';
let M,I;
const model=note=>M??=(async()=>{const t=await import(LIB);t.env.allowLocalModels=false;
 const f={},progress_callback=p=>{if(p.status==='progress'&&p.total>1e6){f[p.file]=[p.loaded,p.total];const v=Object.values(f),a=v.reduce((s,x)=>s+x[0],0),b=v.reduce((s,x)=>s+x[1],0);note('กำลังเตรียมระบบค้นหาด้วยรูป '+Math.round(a/b*100)+'% (โหลดครั้งแรกประมาณ 25 MB)')}};
 const[p,m]=await Promise.all([t.AutoProcessor.from_pretrained(MODEL),t.AutoModel.from_pretrained(MODEL,{dtype:'q8',device:'wasm',progress_callback})]);return{t,p,m}})().catch(e=>{M=null;throw e});
const index=()=>I??=Promise.all([fetch(VEC+'vec.json').then(r=>{if(!r.ok)throw Error('vec '+r.status);return r.json()}),fetch(VEC+'vec.bin').then(r=>{if(!r.ok)throw Error('bin '+r.status);return r.arrayBuffer()})]).then(([j,b])=>({ids:j.ids,dim:j.dim,v:new Int8Array(b)})).catch(e=>{I=null;throw e});
// ย่อรูปใหญ่จากกล้อง และตัดขอบสีเรียบรอบสินค้าออก
async function shrink(file){const u=URL.createObjectURL(file);try{const i=new Image();i.src=u;await i.decode();const k=Math.min(1,640/Math.max(i.naturalWidth,i.naturalHeight)),c=document.createElement('canvas');c.width=Math.max(1,Math.round(i.naturalWidth*k));c.height=Math.max(1,Math.round(i.naturalHeight*k));const x=c.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,c.width,c.height);x.drawImage(i,0,0,c.width,c.height);return c}finally{URL.revokeObjectURL(u)}}
function square(c,mode){const s=mode==='crop'?Math.min(c.width,c.height):Math.max(c.width,c.height),o=document.createElement('canvas');o.width=o.height=256;const x=o.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,256,256);const k=256/s;x.drawImage(c,(256-c.width*k)/2,(256-c.height*k)/2,c.width*k,c.height*k);return o}
export async function similar(file,note=()=>{}){note('กำลังอ่านรูป');const c=await shrink(file),[{t,p,m},ix]=await Promise.all([model(note),index()]);note('กำลังหาสินค้าที่คล้ายกัน');
 const best=new Float32Array(ix.ids.length).fill(-1),modes=Math.abs(c.width/c.height-1)<.08?['crop']:['crop','pad'];
 for(const mode of modes){const o=square(c,mode),d=o.getContext('2d').getImageData(0,0,256,256),img=new t.RawImage(d.data,256,256,4).rgb();
  const out=(await m(await p(img))).last_hidden_state,q=out.data.slice(0,ix.dim);let n=0;for(const v of q)n+=v*v;n=Math.sqrt(n);
  for(let i=0;i<ix.ids.length;i++){let s=0,l=0;for(let j=0;j<ix.dim;j++){const v=ix.v[i*ix.dim+j];s+=v*q[j];l+=v*v}s/=n*Math.sqrt(l)||1;if(s>best[i])best[i]=s}}
 return[...best].map((s,i)=>[ix.ids[i],s]).sort((a,b)=>b[1]-a[1]).slice(0,40)}
export function camera(form,input,onfile){const f=document.createElement('input');f.type='file';f.accept='image/*';f.hidden=true;f.id='imgq';const b=document.createElement('button');b.type='button';b.className='cam';b.setAttribute('aria-label','ค้นหาด้วยรูป');b.innerHTML='<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M4 8h3l1.6-2.5h6.8L17 8h3v11H4z"/><circle cx="12" cy="13" r="3.6"/></svg>';
 b.onclick=()=>f.click();f.onchange=()=>{if(f.files[0])onfile(f.files[0]);f.value=''};input.after(b,f);
 document.addEventListener('paste',e=>{const x=[...(e.clipboardData?.items||[])].find(i=>i.type.startsWith('image/'));if(x){e.preventDefault();onfile(x.getAsFile())}})}
