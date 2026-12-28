const {scheduler,route}=require('../src/alerts'),a=require('node:assert/strict'),test=require('node:test');
for(const platform of ['ios','android'])test('local scheduling / '+platform,async()=>{
 let granted=false,saved=[],asked=0,count=0;
 const driver=scheduler({
  async setNotificationChannelAsync(){},
  async getExactAlarmPermissionsAsync(){return {granted:true}},
  async requestPermissionsAsync(){asked++;return {granted}},
  async getPermissionsAsync(){return {granted}},
  async getAllScheduledNotificationsAsync(){return [...saved]},
  async cancelScheduledNotificationAsync(id){saved=saved.filter(r=>r.identifier!==id)},
  async scheduleNotificationAsync(r){saved.push(r);count++;return r.identifier}
 },platform==='android');
 const day='2026-12-19',time=Date.now()+7200000,msg={enabled:true,ask:true,items:[{id:'one-1',day,time,body:'虛構私密'},{id:'one-2',day,time:1}]};
 a.equal(await driver(msg),'denied');a.equal(saved.length,0);granted=true;
 await driver(msg);msg.ask=false;await driver(msg);a.equal(count,1);a.equal(asked,2);a.equal(route(saved[0]),day);a.ok(!JSON.stringify(saved).includes('私密'));
 await driver({...msg,items:[{id:'evening',day,time}]});a.equal(saved.length,1);a.ok(saved[0].identifier.endsWith('evening'));
 await Promise.all([driver(msg),driver({...msg,enabled:false})]);a.equal(saved.length,0);a.equal(route({identifier:'other',content:{data:{day}}}),null);
 await a.rejects(driver({...msg,items:[{id:'x',day,time}]}))
})

for(const android of [false,true]){
 const platform=android?'Android':'iOS';
 test(platform+' replaces stale private payloads once without touching unrelated reminders',async()=>{
  const day='2028-02-29',time=Date.now()+3600000,identifier='noteonce-r110-one-1';
  const msg={enabled:true,ask:false,items:[{id:'one-1',day,time}]};
  let saved,posted=0;
  const driver=scheduler({
   async setNotificationChannelAsync(){},
   async getExactAlarmPermissionsAsync(){return {granted:true}},
  async getExactAlarmPermissionsAsync(){return {granted:true}},
   async getPermissionsAsync(){return {granted:true}},
   async getAllScheduledNotificationsAsync(){return [{identifier:'unrelated'},saved].filter(Boolean)},
   async cancelScheduledNotificationAsync(id){a.equal(id,identifier);saved=null},
   async scheduleNotificationAsync(r){a.equal(saved,null);saved=r;posted++}
  },android);
  for(const field of ['title','body','subtitle','data']){
   saved={identifier,content:{title:'noteonce',body:'有一則記事提醒。',data:{when:time,day}}};
   if(field==='data')saved.content.data.note='PRIVATE-TEST';
   else saved.content[field]='PRIVATE-TEST';
   const before=posted;
   a.equal(await driver(msg),'ready');
   a.ok(!JSON.stringify(saved).includes('PRIVATE-TEST'));
   a.equal(await driver(msg),'ready');a.equal(posted,before+1)
  }
 });
 test(platform+' opt-out supersedes queued permission request',async()=>{
  let prompts=0;
  const driver=scheduler({
   async setNotificationChannelAsync(){},
   async getExactAlarmPermissionsAsync(){return {granted:true}},
  async getExactAlarmPermissionsAsync(){return {granted:true}},
   async requestPermissionsAsync(){prompts++;return {granted:true}},
   async getAllScheduledNotificationsAsync(){return []}
  },android);
  const first=driver({enabled:true,ask:true,items:[]});
  const last=driver({enabled:false,ask:false,items:[]});
  a.deepEqual(await Promise.all([first,last]),['stale','off']);
  a.equal(prompts,0)
 })
}

test('Android opt-out during channel setup prevents prompt',async()=>{
 let prompts=0,close;
 const driver=scheduler({
  async setNotificationChannelAsync(){close=driver({enabled:false,ask:false,items:[]})},
  async requestPermissionsAsync(){prompts++;return {granted:true}},
  async getAllScheduledNotificationsAsync(){return []}
 },true);
 a.equal(await driver({enabled:true,ask:true,items:[]}),'stale');
 a.equal(await close,'off');a.equal(prompts,0)
});
test('a passive refresh preserves an explicit opt-in',async()=>{
 let prompts=0;
 const driver=scheduler({
  async requestPermissionsAsync(){prompts++;return {granted:true}},
  async getPermissionsAsync(){return {granted:true}},
  async getAllScheduledNotificationsAsync(){return []}
 },false);
 const msg={enabled:true,ask:true,items:[]};
 a.deepEqual(await Promise.all([driver(msg),driver({...msg,ask:false})]),['stale','ready']);
 a.equal(prompts,1)
})
test('Android 改變「鬧鐘和提醒」授權後重排，每次開啟後的第一次也重排',async()=>{
 const day='2028-02-29',time=Date.now()+3600000,msg={enabled:true,ask:false,items:[{id:'one-1',day,time}]};
 let exact=false,broken=false,saved=new Map(),posted=0,cancelled=0;
 const api={
  async setNotificationChannelAsync(){},
  async getExactAlarmPermissionsAsync(){if(broken)throw Error('x');return {granted:exact}},
  async getPermissionsAsync(){return {granted:true}},
  async getAllScheduledNotificationsAsync(){return [...saved.values()]},
  async cancelScheduledNotificationAsync(id){saved.delete(id);cancelled++},
  async scheduleNotificationAsync(r){saved.set(r.identifier,r);posted++}
 };
 let driver=scheduler(api,true);
 a.equal(await driver(msg),'late');a.equal(await driver(msg),'late');a.equal(posted,1,'同一種授權不重排');
 exact=true;a.equal(await driver(msg),'ready');a.equal(posted,2);a.equal(await driver(msg),'ready');a.equal(posted,2);
 exact=false;a.equal(await driver(msg),'late');a.equal(posted,3);
 exact=true;broken=true;a.equal(await driver(msg),'late','查不到授權時不宣稱準時');broken=false;
 // 套件的清單還在，但系統的鬧鐘可能已被清掉。新的程序不能只看清單。
 posted=0;driver=scheduler(api,true);a.equal(await driver(msg),'ready');a.equal(posted,1);a.equal(await driver(msg),'ready');a.equal(posted,1);
 a.equal(saved.size,1);a.equal(cancelled,0,'重排時不先取消，中途終止也不會少一則');
 const ios=scheduler({...api,getExactAlarmPermissionsAsync(){throw Error('iOS 沒有這項')}},false);
 a.equal(await ios(msg),'ready');a.equal(posted,1)
})
test('只有 iPhone 的單筆提醒標成時效性通知，晚間整理用一般通知，內容都不含原文',async()=>{
 for(const android of [false,true]){
  const sent=[],driver=scheduler({async setNotificationChannelAsync(){},async getExactAlarmPermissionsAsync(){return {granted:true}},
   async getPermissionsAsync(){return {granted:true}},async getAllScheduledNotificationsAsync(){return sent},async scheduleNotificationAsync(r){sent.push(r)}},android);
  const msg={enabled:true,ask:false,items:[{id:'one-1',day:'2028-02-29',time:Date.now()+3600000},{id:'evening',day:'2028-02-29',time:Date.now()+7200000}]};
  a.equal(await driver(msg),'ready');a.equal(await driver(msg),'ready');
  a.deepEqual(sent.map(r=>r.content.interruptionLevel),android?[undefined,undefined]:['timeSensitive','active']);
  a.deepEqual(Object.keys(sent[0].content.data),['when','day'])
 }
})

test('only real dates, positive times and bounded numbers are scheduled or opened',async()=>{
 const saved=[],driver=scheduler({async getPermissionsAsync(){return {granted:true}},async getAllScheduledNotificationsAsync(){return []},async cancelScheduledNotificationAsync(){},async scheduleNotificationAsync(r){saved.push(r)}},false);
 const time=Date.now()+3600000,send=x=>driver({enabled:true,ask:false,items:[{id:'one-1',day:'2028-02-29',time,...x}]});
 a.equal(await send({}),'ready');a.equal(saved.length,1);
 for(const bad of [{day:'2026-02-29'},{day:'2026-99-99'},{day:'0000-00-00'},{day:20260101},{time:0},{time:-1},{id:'one-'+'9'.repeat(17)},{id:undefined}])await a.rejects(send(bad),/invalid/,JSON.stringify(bad));
 a.equal(saved.length,1);const open=day=>route({identifier:'noteonce-r110-one-1',content:{data:{day}}});
 a.equal(open('2028-02-29'),'2028-02-29');a.equal(open('2026-02-31'),null);
});
