// No title, note text, or account identifiers can enter the OS payload.
// Expo 的重要性與鎖屏編號和 Android 原生不同。5 是一般提醒，3 是最低、會被系統收在通知欄最底下。2 是鎖屏不顯示內容。
// 頻道建立後不能改重要性，所以換一個名稱。
const {t}=require('./language');
const ns='noteonce-r110-',channel=ns+'reminders',IMPORTANCE=5,PRIVATE=2;
// 記事提醒的時間是使用者自己設的，iPhone 在專注模式與排程摘要下也要準時顯示。使用者可以在系統設定關掉。
// 晚間整理不急，用一般通知，專注模式開著時由系統照使用者的設定處理。
const levelFor=x=>x.id==='evening'?'active':'timeSensitive';
function contentFor(x){
 return {title:'noteonce',body:x.id==='evening'?t('今晚，留一點時間整理。'):t('有一則記事提醒。'),sound:'default',data:{when:x.time,day:x.day}}
}
function matches(content,x){
 const expected=contentFor(x),d=content?.data;
 return content?.title===expected.title&&content.body===expected.body&&!content.subtitle&&
  d?.when===x.time&&d.day===x.day&&Object.keys(d).length===2
}
// 只收真的存在的日期。2026-02-31 這種不收。
function realDay(day){
 const m=/^(\d{4})-(\d\d)-(\d\d)$/.exec(day);
 if(!m)return false;
 const d=new Date(Date.UTC(+m[1],+m[2]-1,+m[3]));
 return d.getUTCFullYear()===+m[1]&&d.getUTCMonth()===m[2]-1&&d.getUTCDate()===+m[3]
}
function scheduler(api,android){
 let tail=Promise.resolve(),revision=0,lastOptOut=0,settled=null;
 return (msg)=>{
  const seq=++revision;
  // A passive refresh must not suppress a tap on Allow. An opt-out must.
  if(msg?.enabled===false)lastOptOut=seq;
  async function work(){
   const {enabled,ask,items}=msg;
   if(typeof enabled!=='boolean'||typeof ask!=='boolean'||!Array.isArray(items)||items.length>48)throw Error('invalid');
   const plan=new Map();
   for(const x of items){
    if(!/^(?:one-[1-9][0-9]{0,15}|evening)$/.test(x?.id)||!realDay(x.day)||!Number.isSafeInteger(x.time)||x.time<1||plan.has(ns+x.id))throw Error('invalid');
    if(enabled&&x.time>Date.now())plan.set(ns+x.id,x)
   }
   if(seq<lastOptOut)return 'stale';
   if(android&&enabled)await api.setNotificationChannelAsync(channel,{name:t('記事提醒'),importance:IMPORTANCE,lockscreenVisibility:PRIVATE});
   if(seq<lastOptOut)return 'stale';
   const granted=enabled&&(await (ask?api.requestPermissionsAsync():api.getPermissionsAsync())).granted;
   if(seq!==revision)return 'stale';
   // Android 沒有「鬧鐘和提醒」授權時會把提醒延後。授權變了，已排好的要用新的方式重排。
   // 強制停止或收回授權時，系統會清掉鬧鐘，套件的清單卻還在，所以每次開啟 App 後的第一次也全部重排。
   const exact=!android||granted&&(await api.getExactAlarmPermissionsAsync().catch(()=>null))?.granted===true;
   if(seq!==revision)return 'stale';
   const renew=android&&settled!==exact;
   const pending=await api.getAllScheduledNotificationsAsync();
   for(const r of pending){
    if(!r.identifier.startsWith(ns))continue;
    const x=plan.get(r.identifier);
    if(granted&&x&&matches(r.content,x)){if(!renew)plan.delete(r.identifier);continue}
    await api.cancelScheduledNotificationAsync(r.identifier)
   }
   if(!enabled)return 'off';
   if(!granted)return 'denied';
   for(const [identifier,x] of plan){
    if(seq!==revision)return 'stale';
    if(x.time<=Date.now())continue;
    await api.scheduleNotificationAsync({identifier,content:{...contentFor(x),...(android?{}:{interruptionLevel:levelFor(x)})},trigger:{type:'date',date:new Date(x.time),...(android?{channelId:channel}:{})}})
   }
   settled=exact;
   return exact?'ready':'late'
  }
  const job=tail.then(work);tail=job.catch(()=>{});return job
 }
}
function route(request){
 const day=request?.content?.data?.day;
 return request?.identifier?.startsWith(ns)&&typeof day==='string'&&realDay(day)?day:null
}
// 記事開著時到期的提醒，系統會交給 App 決定。沒有回答就整則丟掉，連通知中心都不留。
const whileOpen={handleNotification:async()=>({shouldShowBanner:true,shouldShowList:true,shouldPlaySound:true,shouldSetBadge:false})};
module.exports={scheduler,route,whileOpen};
