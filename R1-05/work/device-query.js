// The user explicitly requests one on-device parse. No notes leave the page.
let activeQuery=null
function cancelDeviceQuery(){
 if(!activeQuery)return
 clearTimeout(activeQuery.timer)
 activeQuery=null
}
window.noteOncePlan=(key,raw)=>{
 if(!activeQuery||activeQuery.key!==key)return
 const {finish}=activeQuery
 cancelDeviceQuery()
 finish(raw)
}
function deviceQuery(question,finish){
 cancelDeviceQuery()
 if(question.length>200||!window.ReactNativeWebView?.postMessage)return finish(null)
 const key=crypto.randomUUID()
 activeQuery={key,finish,timer:setTimeout(()=>window.noteOncePlan(key,null),15000)}
 try{window.ReactNativeWebView.postMessage(JSON.stringify({v:2,event:'queryPlan',key,question}))}
 catch{window.noteOncePlan(key,null)}
}
let capabilitySerial=0
function checkDeviceCapability(){
 const target=$('#deviceStatus')
 const serial=++capabilitySerial
 if(!target||!window.ReactNativeWebView)return
 const messages={apple:'Apple 裝置模型已就緒',nano:'Gemini Nano 已就緒，繁中效果待核對',language:'裝置模型不支援目前語言',unsupported:'系統版本不支援裝置模型',missing:'此安裝版沒有裝置模型模組',notReady:'裝置模型尚未就緒'}
 target.textContent='正在檢查裝置支援…'
 function report(key,state){
  if(key!==serial||serial!==capabilitySerial||!target.isConnected||!sheetOpen)return
  target.textContent=messages[state]||messages.notReady
  $('#deviceAsk').hidden=!['apple','nano'].includes(state)
  clearTimeout(timer)
 }
 const timer=setTimeout(()=>report(serial,'notReady'),6000)
 window.noteOnceCapability=report
 try{window.ReactNativeWebView.postMessage(JSON.stringify({v:2,event:'queryStatus',serial}))}
 catch{report(serial,'notReady')}
}
