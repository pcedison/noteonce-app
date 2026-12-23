from pathlib import Path
base=Path(__file__).resolve().parents[1]
hook='''(()=>{const module={};
'''+(base/'src/transport.js').read_text()+'''
document.addEventListener('DOMContentLoaded',()=>{document.querySelector('#trialLine').hidden=false});
const testKey='noteonce.r110.expo.device.20261220';
if(new Date().getDate()===17&&!localStorage.getItem(testKey))localStorage.setItem(testKey,JSON.stringify({v:1,uid:3,store:{'2026-12-17':[{id:1,text:'確認第二批色樣',done:true},{id:2,text:'回覆交期',done:false}]},routines:[],themePref:null,noteTheme:'green',hintShown:true,lastRollAsk:null}));
window.test={events:[],saved:null,writeCount:0,readCount:0,cancel:false,bad:false,wire:[]};
const port=module.exports.transport({
 io:{
   async pick(){test.readCount++;return test.bad?'wK8=':test.cancel?null:test.saved},
   async save(content){test.saved=content;test.writeCount++;return true}
 },
 busy:flag=>test.busy=flag,send:src=>{
   const pre='window.r105Reply(',post=');true;';
   if(!src.startsWith(pre)||!src.endsWith(post))throw Error('unknown dispatch');
   queueMicrotask(()=>window.r105Reply(JSON.parse(src.slice(pre.length,-post.length))));
 }
});
window.ReactNativeWebView={postMessage:raw=>{
 const evt=JSON.parse(raw);
 if(evt.copy){queueMicrotask(()=>window.noteOnceCopyReply({id:evt.id,state:evt.last?'saved':'ok',items:[],damaged:0}));return}
 if(evt.event){test.events.push(evt);return}
 test.wire.push([evt.op,evt.index]);
 queueMicrotask(()=>port.handle(evt));
}};
for(const key of ['noteonce.v1','noteonce.r102.sandbox.20261217','noteonce.r102.expo.device.20261217','noteonce.r101.expo.device.20261217','noteonce.r105.sandbox.20261219','noteonce.r105.expo.device.20261219','noteonce.r110.sandbox.20261220']){
 if(localStorage.getItem(key)===null)localStorage.setItem(key,'protected-marker')
}
})();'''
