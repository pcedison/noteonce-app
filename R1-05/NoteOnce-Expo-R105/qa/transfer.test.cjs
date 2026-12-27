const test=require('node:test');
const a=require('node:assert/strict');
const vm=require('node:vm'),fs=require('node:fs');
const {transport,LIMIT,CHARS,origin,navigation}=require('../src/transport');
const {makeIO}=require('../src/io');
const code=fs.readFileSync('source/page-bridge.js','utf8');
const encode=str=>Buffer.from(str).toString('base64');
const data=JSON.stringify({app:'noteonce',format:1,uid:20002,store:{'2026-12-17':
 Array.from({length:20001},(_,j)=>({id:j+1,text:j===1?'字'.repeat(5000)+'\n＂👨‍👧\n＂</script>\u2028':'茶🌿'+j,done:!!(j%2)}))},
 routines:[{id:'r1',text:'字'.repeat(5001),freq:'daily'}]});
function connect(io) {
 const signals=[],uploads=[],downloads=[];
 const c=vm.createContext({TextEncoder,TextDecoder,btoa,atob,setTimeout,clearTimeout,
   window:{noteOnceReady:new Promise(()=>{}),ReactNativeWebView:{postMessage:message=>{
      const r=JSON.parse(message);
      if(r.event){signals.push(r);return}
      uploads.push({op:r.op,index:r.index,size:r.data?.length||0});
      queueMicrotask(()=>channel.handle(r));
   }}}});
 const channel=transport({io,busy:()=>{},send:js=>{downloads.push(js.length);queueMicrotask(()=>vm.runInContext(js,c))}});
 vm.runInContext(code,c);
 return {api:c.window.noteOnceFiles,signals,uploads,downloads};
}
test('20,001 rows and 5,001+ units cross both bridges with exact UTF-8, no script execution',async()=>{
 let saved;
 const {api,uploads,downloads}=connect({save:async base64=>{saved=base64;return true},pick:async()=>saved});
 a.equal(await api.save('test.json',data),true);a.equal(saved,encode(data));a.equal(await api.pick(),data);
 a.ok(uploads.length>30);a.ok(uploads.every(m=>m.size<=CHARS));a.ok(downloads.every(n=>n<CHARS+256));
});
test('UTF-8 BOM resolves and invalid UTF-8 rejects without substitution',async()=>{
 let b64=encode('\uFEFF'+data.slice(0,50));
 const {api,signals}=connect({pick:async()=>b64});
 a.equal(await api.pick(),data.slice(0,50));
 for(const bad of [[0xc0,0xaf],[0xed,0xa0,0x80],[0x80],[0xf8],[0xe2,0x82]]){
  b64=Buffer.from(bad).toString('base64');await a.rejects(api.pick())
 }
 a.equal(signals.length,5);
});
test('cancel and callback failures remain distinguishable',async()=>{
 const {api}=connect({pick:async()=>null,save:async()=>false});
 a.equal(await api.pick(),null);a.equal(await api.save('f','{}'),false);
 const broken=connect({pick:async()=>{throw Error('hidden file path')},save:async()=>{throw Error('storage')}});
 await a.rejects(broken.api.pick());await a.rejects(broken.api.save('f','{}'));
 a.ok(!JSON.stringify(broken.signals).includes('hidden file path'));
});
test('overlapping request refused until the active picker resolves',async()=>{
 let close;
 const {api}=connect({pick:()=>new Promise(ok=>{close=ok})});
 const first=api.pick();await a.rejects(api.pick(),/busy/);close(null);a.equal(await first,null);
});
test('malformed chunk, missing chunk and bad byte length cannot save',async()=>{
 let writes=0;
 const replies=[];
 const channel=transport({io:{save:async()=>{writes++;return true}},busy:()=>{},send:v=>replies.push(v)});
 for(const change of [{data:'()'},{index:2},{last:false},{data:'A'.repeat(CHARS+4)}]){
  await channel.handle({v:2,id:1,index:0,op:'put',data:'YQ==',last:true,...change});
 }
 a.equal(writes,0);a.ok(replies.length===4&&replies.every(x=>x.includes('"error"')));
});
test('device limit is checked before dispatching an oversize save',async()=>{
 let writes=0;
 const {api,signals}=connect({save:async()=>{writes++;return true}});
 await a.rejects(api.save('x','a'.repeat(LIMIT+1)));a.equal(writes,0);a.equal(signals[0].limit,true);
});
test('WebView navigation stays on isolated content',()=>{
 for(const url of [origin,origin.slice(0,-1),'about:blank'])a.equal(navigation({url}),true);
 for(const url of ['https://noteonce-r101-device.invalid/',origin+'path','file:///a','tel:123',null])a.equal(navigation({url}),false);
});
function fake({keys=[],source=encode(data),assetSize,folderError,corrupt,unavailable}={}){
 const output=[],calls=[];
 class File {
  constructor(uri,name){this.uri=uri+(name||'');this.base=source;this.size=Buffer.from(source,'base64').length}
  async base64(){return this.base}
  create(opts){a.equal(opts.overwrite,false)}
  async write(bytes,opts){a.equal(opts.encoding,'base64');this.base=corrupt?'x':bytes;output.push(this)}
 }
 const bridge=makeIO({File,Paths:{cache:'file:///cache/'},
  Directory:{async pickDirectoryAsync(){
    if(folderError)throw Error(folderError);
    return {createFile(name,mime){a.equal(mime,'application/json');return new File('file:///test/',name)}}
  }},
  Alert:{alert(title,message,buttons){const i=keys.shift();calls.push('alert'+i);buttons[i].onPress()}},
  Picker:{async getDocumentAsync(opts){
    calls.push('pick');a.equal(opts.copyToCacheDirectory,true);a.equal(opts.multiple,false);
    if(source===null)return {canceled:true};
    return {assets:[{uri:'file:///cache/virtual.json',size:assetSize}]}
  }},
  Share:{isAvailableAsync:async()=>!unavailable,async shareAsync(url,{mimeType}){
   a.equal(mimeType,'application/json');a.match(url,/^file:\/\/\/cache\//);calls.push('share')
  }},notify:()=>calls.push('success')
 });
 return {...bridge,output,calls};
}
test('folder save creates one distinct file and reads back bytes',async()=>{
 const f=fake({keys:[1]});a.equal(await f.save(encode(data)),true);a.equal(f.output.length,1);
 a.match(f.output[0].uri,/\/noteonce-\d{8}T[a-z0-9-]+\.json$/i);a.equal(f.output[0].base,encode(data));
 a.deepEqual(f.calls,['alert1','success']);
});
test('folder cancellation, denied permission and partial write never report success',async()=>{
 for(const opts of [{keys:[0]},{keys:[1],folderError:'Picker Cancelled'}]){
   const f=fake(opts);a.equal(await f.save('YQ=='),false);a.equal(f.output.length,0)
 }
 for(const opts of [{folderError:'permission'},{corrupt:true}]){
   const f=fake({...opts,keys:[1]});await a.rejects(f.save('YQ=='));a.ok(!f.calls.includes('success'))
 }
});
test('share dismissal must be followed by explicit matching re-selection',async()=>{
 for(const mode of ['dismiss','unavailable','wrong','same']){
   const f=fake({keys:[2,mode==='dismiss'?0:1],source:mode==='wrong'?'ZA==':'YQ==',unavailable:mode==='unavailable'});
   if(mode==='dismiss')a.equal(await f.save('YQ=='),false);
   else if(mode==='same'){a.equal(await f.save('YQ=='),true);a.deepEqual(f.calls,['alert2','share','alert1','pick','success'])}
   else await a.rejects(f.save('YQ=='));
   a.equal(f.calls.includes('success'),mode==='same');
 }
});
test('picker cancellation, declared oversize and truncated cache copies',async()=>{
 a.equal(await fake({source:null}).pick(),null);
 await a.rejects(fake({assetSize:LIMIT+1}).pick(),/limit/);
 await a.rejects(fake({assetSize:1}).pick(),/partial/);
});
// 一個小磁碟：路徑對內容。資料夾由路徑推得，和手機上的快取、暫存與使用者自己的檔案分開。
function disk(files,cache='file:///home/Library/Caches/'){
 const all=new Map(Object.entries(files)),part=(folder,uri)=>uri.slice(folder.length).split('/');
 class File{
  constructor(...x){this.uri=x.map(v=>v.uri??v).join('/').replace(/([^:/])\/+/g,'$1/')}
  get name(){return this.uri.split('/').at(-1)}
  get exists(){return all.has(this.uri)}
  get size(){return Buffer.from(all.get(this.uri),'base64').length}
  async base64(){return all.get(this.uri)}
  create(){a.ok(!this.exists);all.set(this.uri,'')}
  async write(data){all.set(this.uri,data)}
  delete(){if(!all.delete(this.uri))throw Error('missing')}
 }
 class Directory{
  constructor(...x){this.uri=x.map(v=>v.uri??v).join('/').replace(/([^:/])\/+/g,'$1/').replace(/\/?$/,'/')}
  get name(){return this.uri.split('/').at(-2)}
  get exists(){return [...all.keys()].some(k=>k.startsWith(this.uri))}
  list(){
   const names=new Map([...all.keys()].filter(k=>k.startsWith(this.uri)).map(k=>part(this.uri,k)).map(x=>[x[0],x.length>1]));
   return [...names].map(([name,folder])=>new (folder?Directory:File)(this.uri+name))
  }
 }
 return {all,File,Directory,Paths:{cache:new Directory(cache)}}
}
const sentNames=d=>[...d.all.keys()].filter(k=>/Caches\/noteonce-\d/.test(k));
function phone(files,{taps=[],picked,onShare=async()=>{},write,cache}={}){
 const d=disk(files,cache),clock={ahead:0};
 if(write)d.File.prototype.write=write;
 const io=makeIO({...d,now:()=>Date.now()+clock.ahead,notify(){},
  Alert:{alert:(title,message,buttons)=>buttons[taps.shift()].onPress()},
  Share:{isAvailableAsync:async()=>true,shareAsync:async uri=>{a.ok(d.all.get(uri));await onShare(d,io,clock)}},
  Picker:{getDocumentAsync:async()=>{
   if(!picked)return {canceled:true};
   // iOS 先放一份在 Inbox，套件再抄一份到快取。
   if(!cache)d.all.set('file:///home/tmp/com.example-Inbox/old.json',picked);
   const uri=d.Paths.cache.uri+'DocumentPicker/1.json';
   d.all.set(uri,picked);return {assets:[{uri,size:Buffer.from(picked,'base64').length}]}
  }}});
 return {io,d,clock}
}
const mine={'file:///home/Documents/noteonce-copies/copy.json':'YQ==','file:///home/Documents/noteonce-20200101T000000000Z-abcde.json':'YQ==',
 'file:///home/Library/Caches/noteonce-list.json':'YQ==','file:///home/Library/Caches/WebKit/page':'YQ==','file:///home/tmp/other/page':'YQ=='};
test('a picked backup leaves no plaintext copy behind, and nothing else is touched',async()=>{
 for(const picked of ['YQ==',undefined]){
  const {io,d}=phone(mine,{picked});
  a.equal(await io.pick(),picked??null);a.deepEqual(Object.fromEntries(d.all),mine);
 }
 // Android 的快取路徑不同，也沒有 Inbox。
 const android=phone({},{picked:'YQ==',cache:'file:///data/user/0/app/cache/'});
 a.equal(await android.io.pick(),'YQ==');a.equal(android.d.all.size,0);
 const broken=phone(mine,{picked:'YQ=='});
 broken.d.File.prototype.base64=async()=>{throw Error('disk')};
 await a.rejects(broken.io.pick());a.deepEqual(Object.fromEntries(broken.d.all),mine);
});
test('a shared file stays while another app may read it, then goes',async()=>{
 // 分享畫面開著，就算離開很久再回來也不能動。
 const open=async(d,io,clock)=>{clock.ahead=9e7;io.tidy();a.equal(sentNames(d).length,1);clock.ahead=0};
 const {io,d,clock}=phone(mine,{taps:[2,0],onShare:open});
 a.equal(await io.save('YQ=='),false);a.equal(sentNames(d).length,1,'the other app may still be uploading it');
 io.tidy();clock.ahead=59*60e3;io.tidy();a.equal(sentNames(d).length,1);
 clock.ahead=61*60e3;io.tidy();a.deepEqual(Object.fromEntries(d.all),mine);
});
test('a shared file goes at once when it was read back unchanged or never left',async()=>{
 const same=phone(mine,{taps:[2,1],picked:'YQ=='});
 a.equal(await same.io.save('YQ=='),true);a.deepEqual(Object.fromEntries(same.d.all),mine);
 const wrong=phone(mine,{taps:[2,1],picked:'Yg=='});
 await a.rejects(wrong.io.save('YQ=='));a.equal(sentNames(wrong.d).length,1);
 wrong.clock.ahead=-2*36e5;wrong.io.tidy();a.deepEqual(Object.fromEntries(wrong.d.all),mine,'a clock set back still expires it');
 const failed=phone(mine,{taps:[2],write:async()=>{throw Error('full')}});
 await a.rejects(failed.io.save('YQ=='));a.deepEqual(Object.fromEntries(failed.d.all),mine);
});
test('leftovers of a killed app go on the next start, and an unreadable cache is ignored',()=>{
 const {io,d}=phone({...mine,'file:///home/Library/Caches/DocumentPicker/1.json':'YQ==','file:///home/tmp/com.example-Inbox/a.json':'YQ==',
  'file:///home/Library/Caches/noteonce-20260101T000000000Z-abcde.json':'YQ=='});
 io.tidy();a.deepEqual(Object.fromEntries(d.all),mine);
 d.Directory.prototype.list=()=>{throw Error('denied')};io.tidy();
 makeIO({}).tidy();
});
test('a malformed file is not reported as too large',async()=>{
 const {sizeOfBase64}=require('../src/transport');
 a.equal(sizeOfBase64(''),0);a.equal(sizeOfBase64('QQ=='),1);a.equal(sizeOfBase64('QUI='),2);
 for(const bad of ['QQ','QQ=','QR==','QUJ=','====','A===','QQ==\n','QQ==QQ==','Q!==',null])a.throws(()=>sizeOfBase64(bad),/format/,String(bad));
 a.throws(()=>sizeOfBase64('A'.repeat(Math.ceil(LIMIT/3)*4+4)),/limit/);
 const out=[],port=transport({io:{pick:async()=>'QQ==\n'},busy(){},send:x=>out.push(x)});await port.handle({v:2,id:1,index:0,op:'pick'});a.match(out[0],/"op":"error"/);
});
