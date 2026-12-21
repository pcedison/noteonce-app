// The user explicitly requests one on-device parse. No notes leave the page.
let activeQuery=null
let activeQueryContext=null
function refreshQueryContext(){activeQueryContext?.()}
function cancelDeviceQuery(){
 if(!activeQuery)return
 clearTimeout(activeQuery.timer)
 activeQuery=null
}
window.noteOncePlan=(key,raw)=>{
 if(!activeQuery||activeQuery.key!==key)return
 if(!deviceEnabled())return cancelDeviceQuery()
 const {finish}=activeQuery
 cancelDeviceQuery()
 finish(raw)
}
function deviceQuery(question,finish){
 cancelDeviceQuery()
 if(!deviceEnabled()||question.length>200||!window.ReactNativeWebView?.postMessage)return finish(null)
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
 if(!deviceEnabled()){target.textContent='裝置 AI 已關閉，可到設定 → AI 與隱私開啟。';return}
 target.textContent='正在檢查裝置支援…'
 function report(key,state){
  if(!deviceEnabled()||key!==serial||serial!==capabilitySerial||!target.isConnected||!sheetOpen)return
  target.textContent=messages[state]||messages.notReady
  $('#deviceAsk').hidden=!['apple','nano'].includes(state)
  clearTimeout(timer)
 }
 const timer=setTimeout(()=>report(serial,'notReady'),6000)
 window.noteOnceCapability=report
 try{window.ReactNativeWebView.postMessage(JSON.stringify({v:2,event:'queryStatus',serial}))}
 catch{report(serial,'notReady')}
}
// Per-install preference. It must never travel with a notes backup.
const aiPreference='noteonce-r110-local-model-consent-v1'
function deviceEnabled(){
 try{return localStorage.getItem(aiPreference)==='yes'}catch{return false}
}
function deviceSettings(){
 const enabled=deviceEnabled()
 panel('AI 與隱私','<h4>裝置模型 · '+(enabled?'已允許':'已關閉')+'</h4><p>開啟後，到「搜尋 → 問一句」，再按「用裝置 AI 理解問題」。每次只交給裝置模型這次輸入的問題，不傳記事內容。請避免在問題中輸入私人資訊。</p><p>購買、金額、日期由本機核對。模型無法直接改記事。私人記事不列入問答。關閉後仍可使用本機規則。</p>'+
 (window.ReactNativeWebView?btn('consent110',enabled?'關閉裝置 AI':'允許使用裝置 AI'):'<p>此網頁僅支援本機規則。</p>')+
 '<p id="consentInfo" role="status">偏好只留在這台裝置，不隨記事備份移轉。</p><h4>外部服務</h4><p>目前未連接帳號或雲端模型，不會自動改用外部服務。</p>',config104)
 if(!$('#consent110'))return
 listen('consent110',()=>{
  cancelDeviceQuery()
  capabilitySerial++
  try{
   if(enabled)localStorage.removeItem(aiPreference)
   else localStorage.setItem(aiPreference,'yes')
   if(enabled===deviceEnabled())throw Error()
  }catch{
   $('#consentInfo').textContent='偏好寫入失敗，請重新開啟設定核對。'
   return
  }
  deviceSettings()
 })
}
