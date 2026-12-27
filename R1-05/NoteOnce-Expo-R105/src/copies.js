// App 內副本。系統可能把網頁儲存整個清掉，主庫與日誌會一起消失，這裡是另一個位置的同一份完整內容。
// 檔名含代、序號、摘要與大小。一律寫新檔、讀回逐位元核對後才淘汰舊檔，中途終止不會傷到上一份。
// 頁面只能交付內容與它所知的上一份摘要，不能指定路徑。內容不進紀錄。
const {LIMIT,CHARS,sizeOfBase64}=require('./transport');
const NAME=/^copy-(\d{4})-(\d{10})-([a-f0-9]{64})-(\d{1,8})\.json$/,HASH=/^[a-f0-9]{64}$/;
function copyStore({File,Directory,Paths,send}){
 let live=true,work=null,reading=null,line=Promise.resolve();
 const folder=()=>new Directory(Paths.document,'noteonce-copies');
 function entries(){
  const dir=folder();
  if(!dir.exists)return [];
  return dir.list().flatMap(file=>{
   const m=NAME.exec(file.name);
   return m?[{file,name:file.name,gen:+m[1],seq:+m[2],hash:m[3],size:+m[4],whole:file.size===+m[4]}]:[]
  }).sort((x,y)=>y.gen-x.gen||y.seq-x.seq)
 }
 function expect(all,replaces){
  if((all.find(x=>x.whole)?.hash??null)!==replaces)throw Error('conflict')
 }
 async function finish({hash,size,replaces,keep,parts}){
  const b64=parts.join('');
  if(sizeOfBase64(b64)!==size)throw Error('size');
  const all=entries();
  expect(all,replaces);
  const gen=(all[0]?.gen??0)+(keep?1:0),seq=all.reduce((n,x)=>Math.max(n,x.seq),0)+1,dir=folder();
  dir.create({intermediates:true,idempotent:true});
  const file=new File(dir,'copy-'+String(gen).padStart(4,'0')+'-'+String(seq).padStart(10,'0')+'-'+hash+'-'+size+'.json');
  try{
   file.create({overwrite:false});
   await file.write(b64,{encoding:'base64'});
   if(file.size!==size||await file.base64()!==b64)throw Error('verify')
  }catch(e){try{file.delete()}catch{}throw e}
  // Only now may an older version of the same generation go. The one just replaced stays.
  const same=all.filter(x=>x.gen===gen),previous=same.find(x=>x.whole);
  for(const x of same)if(x!==previous)try{x.file.delete()}catch{}
  // 讀不出來的那一代留著，更早的不留。刪掉的記事不能一直留在舊副本裡。
  for(const x of all)if(x.gen<gen-1)try{x.file.delete()}catch{}
 }
 async function answer(r){
  if(r.copy==='list'){
   const all=entries(),items=all.filter(x=>x.whole);
   return {state:'ok',damaged:all.length-items.length,items:items.slice(0,8).map(({name,hash,size})=>({name,hash,size}))}
  }
  if(r.copy==='read'){
   if(!Number.isSafeInteger(r.index)||r.index<0)throw Error('index');
   if(r.index===0){
    const item=entries().find(x=>x.whole&&x.name===r.name);
    if(!item)throw Error('name');
    reading={name:item.name,b64:await item.file.base64()}
   }
   if(reading?.name!==r.name)throw Error('sequence');
   const start=r.index*CHARS,data=reading.b64.slice(start,start+CHARS),last=start+data.length===reading.b64.length;
   if(!data)throw Error('index');
   if(last)reading=null;
   return {state:'ok',data,last}
  }
  if(r.copy==='begin'){
   work=null;
   if(!HASH.test(r.hash)||r.replaces!==null&&!HASH.test(r.replaces)||typeof r.keep!=='boolean'||!Number.isSafeInteger(r.size)||r.size<1)throw Error('begin');
   if(r.size>LIMIT)throw Error('limit');
   expect(entries(),r.replaces);
   work={hash:r.hash,size:r.size,replaces:r.replaces,keep:r.keep,parts:[],length:0};
   return {state:'ok'}
  }
  if(r.copy==='data'){
   const now=work;work=null;
   if(!now||r.index!==now.parts.length||typeof r.last!=='boolean'||typeof r.data!=='string'||!r.data||r.data.length>CHARS||
     !/^[a-zA-Z0-9+/]*={0,2}$/.test(r.data)||!r.last&&r.data.includes('='))throw Error('data');
   now.length+=sizeOfBase64(r.data);
   if(now.length>now.size)throw Error('size');
   now.parts.push(r.data);
   if(!r.last){work=now;return {state:'ok'}}
   await finish(now);
   return {state:'saved'}
  }
  throw Error('request')
 }
 async function handle(r){
  if(!live||r?.v!==2||!Number.isSafeInteger(r.id)||r.id<1)return;
  // The page hands over every block at once and may be suspended right after. Keep strict order.
  const turn=line.then(()=>respond(r));
  line=turn;
  return turn
 }
 async function respond(r){
  if(!live)return;
  let out;
  try{out=await answer(r)}
  catch(e){out={state:['conflict','limit'].includes(e?.message)?e.message:'error'}}
  if(live)send('window.noteOnceCopyReply?.('+JSON.stringify({id:r.id,...out})+');true;')
 }
 return {handle,dispose(){live=false;work=reading=null}}
}
module.exports={copyStore};
