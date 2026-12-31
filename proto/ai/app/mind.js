// 外殼這一側。一次只跑一件，頁面沒有回來就不會卡住下一件。
const LIMIT=24000,VOICE=['status','start','stop','tiny','apple','clear'];
function mindPort(resolve,send,share,timeout=60000){
 let tail=Promise.resolve();
 const reply=(key,ok,value)=>send('window.noteMindReply?.('+[key,ok,value].map(x=>JSON.stringify(x)).join(',')+');true;');
 return r=>{
  if(!r||r.event!=='mind'||typeof r.key!=='string'||!/^[a-f0-9-]{36}$/.test(r.key))return;
  const job=async()=>{
   let timer;
   try{
    if(r.op==='share'){
     if(typeof r.text!=='string'||r.text.length>4e6)throw Error('input');
     await share(r.text);return reply(r.key,true,'')
    }
    const mind=resolve();if(!mind)throw Error('missing');
    if(r.op==='status')return reply(r.key,true,await mind.status());
    if(r.op==='awake'){await mind.awake(r.on===true);return reply(r.key,true,'')}
    if(r.op==='voice'){
     // 語音試用：只有這幾個動作，參數只是一個語言代號。語言資料第一次要下載，等久一點。
     if(!VOICE.includes(r.action)||typeof r.arg!=='string'||!/^[A-Za-z-]{0,12}$/.test(r.arg))throw Error('input');
     return reply(r.key,true,await Promise.race([mind.voice(r.action,r.arg),new Promise((_,no)=>{timer=setTimeout(()=>no(Error('timeout')),timeout*3)})]))
    }
    if(r.op!=='run'||typeof r.input!=='string'||r.input.length>LIMIT)throw Error('input');
    reply(r.key,true,await Promise.race([mind.run(r.input),new Promise((_,no)=>{timer=setTimeout(()=>no(Error('timeout')),timeout)})]))
   }catch(e){reply(r.key,false,String(e?.message||e).slice(0,200))}finally{clearTimeout(timer)}
  };
  tail=tail.then(job);return tail
 }
}
module.exports={mindPort};
