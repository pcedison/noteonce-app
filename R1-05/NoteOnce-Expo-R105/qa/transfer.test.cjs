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
