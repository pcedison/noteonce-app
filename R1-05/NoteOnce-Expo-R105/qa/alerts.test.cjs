const {scheduler,route}=require('../src/alerts'),a=require('node:assert/strict'),test=require('node:test');
for(const platform of ['ios','android'])test('local scheduling / '+platform,async()=>{
 let granted=false,saved=[],asked=0,count=0;
 const driver=scheduler({
  async setNotificationChannelAsync(){},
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

test('the Android channel uses Expo numbering, so a reminder is neither hidden nor readable on the lock screen',async()=>{
 const types=require('node:fs').readFileSync(require('node:path').join(__dirname,'../node_modules/expo-notifications/build/NotificationChannelManager.types.js'),'utf8');
 const number=(kind,name)=>Number(types.match(new RegExp(kind+'\\["'+name+'"\\] = (\\d+)'))[1]);
 const made=[],sent=[];
 const driver=scheduler({
  async setNotificationChannelAsync(id,options){made.push([id,options])},
  async getPermissionsAsync(){return {granted:true}},async getAllScheduledNotificationsAsync(){return []},
  async scheduleNotificationAsync(r){sent.push(r)}
 },true);
 await driver({enabled:true,ask:false,items:[{id:'one-1',day:'2028-02-29',time:Date.now()+3600000}]});
 a.equal(made[0][1].importance,number('AndroidImportance','DEFAULT'));
 a.equal(made[0][1].lockscreenVisibility,number('AndroidNotificationVisibility','PRIVATE'));
 a.equal(sent[0].trigger.channelId,made[0][0]);
});
