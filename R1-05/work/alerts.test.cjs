const fs=require('node:fs'),test=require('node:test'),a=require('node:assert/strict')
function setup(enabled=false){
 const source=fs.readFileSync(__dirname+'/platform.js','utf8')
 const messages=[],window={ReactNativeWebView:{postMessage:s=>messages.push(JSON.parse(s))}}
 let timer
 const ctx=new Function('window','localStorage','document','setTimeout','clearTimeout',`
 const LS_KEY='test',storageState='ready',submitting=false,restoreBusy=false
 const checkedCurrent=()=>({store:{}}),dkey=()=> '2026-12-01'
 ${source}
 return {notifySync,alertPlan,enable:v=>{alertConfig.enabled=v}}
 `)(window,{getItem:()=>JSON.stringify({enabled,evening:false,time:'21:00'})},{addEventListener(){}},fn=>{timer=fn},()=>{timer=null})
 ctx.enable(enabled) // The synchronous scheduler fixture bypasses asynchronous startup.
 return {...ctx,flush:()=>timer?.(),messages}
}
test('關閉後若又觸發同步，仍須取消系統排程',()=>{
 const c=setup(true);c.enable(false);c.notifySync(false,true);c.notifySync();c.flush()
 a.equal(c.messages.length,1);a.equal(c.messages[0].enabled,false)
})
test('只有本人明確請求才要求權限，連續同步不能吃掉要求',()=>{
 const c=setup(true);c.notifySync(true,true);c.notifySync();c.flush();a.equal(c.messages[0].ask,true)
 c.notifySync();c.flush();a.equal(c.messages[1].ask,false)
})
test('私人、已完成、過期不排通知，內容不外流',()=>{
 const c=setup(true),now=new Date('2026-12-01T10:00:00'),remind=new Date(+now+60000).toISOString()
 const list=c.alertPlan({store:{'2026-12-01':[{id:1,text:'不傳文字',detail:{remind}},{id:2,done:true,detail:{remind}},{id:3,detail:{priv:true,remind}},{id:4,detail:{remind:now.toISOString()}}]}},now,{enabled:true,time:'21:00',evening:true})
 a.deepEqual(list.map(x=>x.id),['one-1','evening']);a.ok(!JSON.stringify(list).includes('不傳文字'))
})
test('啟用後快速關閉不應彈出授權或留下排程',()=>{
 const c=setup(true);c.notifySync(true,true);c.enable(false);c.notifySync(false,true);c.flush()
 a.deepEqual(c.messages,[{v:2,event:'alerts',enabled:false,ask:false,items:[]}])
})
