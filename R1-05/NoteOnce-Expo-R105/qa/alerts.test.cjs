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
