async rows=>{
 const pass=[],ok=(v,name)=>{if(!v)throw Error(name);pass.push(name)};
 for(const n of rows){
  const f=findNote(n.id).note;
  if(n.bought){f.detail.key=crypto.randomUUID();f.detail.fact={kind:'buy',at:n.bought,amount:n.cost}}
 }
 const data=structuredClone(snapshot()),now=new Date();
 let clock=now;
 const service=consentLab(()=>data,()=>clock),g=(days=90,money=false)=>service.grant('甲',days,money);
 for(const [days,no,yes] of [[30,10,13],[90,11,15],[365,11,16]]){
  const off=g(days).count,on=g(days,true).count;ok(off===no&&on===yes,'Q30 '+days+' '+off+'/'+on)
 }
 const a=g(90,true),r=await service.query('甲',a.revision,'奶粉');
 ok(r.filter(v=>v.transaction).length===4&&!JSON.stringify(r).includes('奶粉'),'Q30 evidence');
 for(const text of ['交通費 $300','餐費新台幣五百','標題\n金額 ＄４００','私人 三千元']){
  data.store[dkey(now)].push({id:data.uid++,text});const {revision}=g();ok(!(await service.query('甲',revision,text.slice(0,2))).length,'Q30 filter '+text)
 }
 for(const change of [()=>g(30),()=>service.revoke(),()=>{data.store['2026-12-12'][0].detail.priv=true},()=>{data.store['2026-12-12']=[]},()=>service.grant('乙'),()=>{clock=new Date(+clock+901000)}]){
  const {revision}=g(90,true),token=(await service.query('甲',revision,'奶粉'))[0].token;
  const pending=service.query('甲',revision,'奶粉');change();
  let rejected=0;try{await pending}catch{rejected++}try{service.reference('甲',revision,token)}catch{rejected++}
  ok(rejected===2,'Q31 stale/replay '+revision)
 }
 service.revoke();ok(!service.size()&&!JSON.stringify(service.audit()).includes('奶粉')&&!service.write&&!service.export,'Q31 no raw or mutation');
 const shop=storeLab();for(const code of ['failure','cancel','offline'])ok(!shop.apply(code,'1'),'Q32 '+code);
 ok(shop.apply('success','1')&&shop.apply('success','1')&&shop.transactions===1&&!shop.apply('reinstall')&&shop.apply('restore'),'Q32 restore mock');
 const conf={enabled:true,evening:true,time:'21:00'},a1={id:1,text:'私人測試',detail:{remind:new Date(+now+60000).toISOString()}},s={store:{[dkey(now)]:[a1]}};
 const plan=()=>alertPlan(s,now,conf);ok(plan().length===2&&!JSON.stringify(plan()).includes('私人'),'Q16+17 separate blind');
 a1.done=true;ok(!plan().length,'Q17 done');a1.done=false;a1.detail.priv=true;ok(!plan().length,'Q17 private');a1.detail.priv=false;conf.enabled=false;ok(!plan().length,'Q17 off');
 return pass
}
