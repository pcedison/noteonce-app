// 比對唸出來的句子和 TinyASR 聽到的字：照同一套程式算出的日子和提醒時間要一樣。用法：node spoken.cjs <句子檔> <結果資料夾>
const fs=require('fs'),path=require('path');
for(const f of ['dates','find','remind','make'])require('../engine/'+f+'.js');
const A=globalThis.NoteAI,[,,list,dir]=process.argv,at={now:'2026-12-30T10:00',page:'2026-12-30',model:null};
const bare=s=>A.norm(s).replace(/[\p{P}\p{S}\s]/gu,'');
(async()=>{
 const wants=fs.readFileSync(list,'utf8').split('\n').filter(Boolean);let same=0,heardAny=0;
 for(const [i,want] of wants.entries()){
  const file=path.join(dir,(i+1)+'.json');
  const heard=fs.existsSync(file)?fs.readFileSync(file,'utf8').split('\n').filter(Boolean).flatMap(l=>JSON.parse(l)).map(x=>x.text).join(''):'';
  const a=await A.draft(want,at),b=await A.draft(heard,at),ok=a.outcome===b.outcome&&a.day===b.day&&a.remind===b.remind;
  if(heard)heardAny++;if(ok)same++;
  console.log((ok?'✓ ':'✗ ')+want+'\n   聽到：'+(heard||'（沒有字）')+(bare(want)===bare(heard)?'':'\n   算出：'+[b.outcome,b.day||'',b.remind||''].join(' ')+'　應該：'+[a.outcome,a.day||'',a.remind||''].join(' ')))
 }
 console.log('SPOKEN: 日期時間聽對 '+same+'/'+wants.length+'（電腦合成的語音，不是真人）');
 // 一個字都沒聽到表示流程壞了。聽錯幾句照實列出，不讓它變成整個檢查失敗。
 process.exit(heardAny?0:1)
})();
