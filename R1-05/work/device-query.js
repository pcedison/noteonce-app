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
