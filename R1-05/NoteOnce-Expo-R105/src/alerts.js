// No title, note text, or account identifiers can enter the OS payload.
const ns='noteonce-r110-',channel=ns+'quiet';
function scheduler(api,android){
 let tail=Promise.resolve(),revision=0;
 return (msg)=>{
  const seq=++revision;
  async function work(){
   const {enabled,ask,items}=msg;
   if(typeof enabled!=='boolean'||typeof ask!=='boolean'||!Array.isArray(items)||items.length>48)throw Error('invalid');
   const plan=new Map();
   for(const x of items){
    if(!/^(?:one-[1-9][0-9]*|evening)$/.test(x.id)||!/^\d{4}-\d\d-\d\d$/.test(x.day)||!Number.isSafeInteger(x.time)||plan.has(ns+x.id))throw Error('invalid');
    if(enabled&&x.time>Date.now())plan.set(ns+x.id,x)
   }
   if(android&&enabled)await api.setNotificationChannelAsync(channel,{name:'記事提醒',importance:3,lockscreenVisibility:0});
   const granted=enabled&&(await (ask?api.requestPermissionsAsync():api.getPermissionsAsync())).granted;
   if(seq!==revision)return 'stale';
   const pending=await api.getAllScheduledNotificationsAsync();
   for(const r of pending){
    if(!r.identifier.startsWith(ns))continue;
    const x=plan.get(r.identifier),d=r.content.data;
    if(granted&&x&&d?.when===x.time&&d?.day===x.day){plan.delete(r.identifier);continue}
    await api.cancelScheduledNotificationAsync(r.identifier)
   }
   if(!enabled)return 'off';
   if(!granted)return 'denied';
   for(const [identifier,x] of plan){
    if(seq!==revision)return 'stale';
    if(x.time<=Date.now())continue;
    await api.scheduleNotificationAsync({identifier,content:{title:'noteonce',body:x.id==='evening'?'今晚，留一點時間整理。':'有一則記事提醒。',data:{when:x.time,day:x.day}},trigger:{type:'date',date:new Date(x.time),...(android?{channelId:channel}:{})}})
   }
   return 'ready'
  }
  const job=tail.then(work);tail=job.catch(()=>{});return job
 }
}
function route(request){
 const day=request?.content?.data?.day;
 return request?.identifier?.startsWith(ns)&&typeof day==='string'&&/^\d{4}-\d\d-\d\d$/.test(day)?day:null
}
module.exports={scheduler,route};
