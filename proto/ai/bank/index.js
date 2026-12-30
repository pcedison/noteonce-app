// 讀題庫、出題、計分。題目與記事全部虛構。Node、App 與 Mac 共用同一份計分。
(function(A){
'use strict';
const {diff}=A.dates,TODAY='2026-12-30';
const rows=t=>t.split('\n').filter(x=>x.trim()&&!x.startsWith('#')).map(x=>x.split('|'));
const notes=t=>rows(t).map(([id,day,done,text,from,star])=>({id,day,done:done==='x',text,...(from?{from}:{}),...(star?{star:true}:{}),...(day>TODAY?{made:'2026-12-20'}:{})}));
function load(files){
 const lib={},qs=[];
 for(const lang of ['hant','hans','en']){
  lib[lang]=notes(files['notes.'+lang]);const ids=new Set(lib[lang].map(n=>n.id));
  if(ids.size!==lib[lang].length)throw Error('重複代號 '+lang);
  rows(files['questions.'+lang]).forEach(([split,q,kind,gold],i)=>{
   const g=(gold||'').split(',').filter(Boolean),[k,v]=kind.split('=');
   if(!['D','S'].includes(split)||!['one','set','count','total','every','none','change'].includes(k)||g.some(x=>!ids.has(x))||(['none','change'].includes(k)?g.length:!g.length))throw Error('題目有誤 '+lang+' '+q);
   qs.push({id:lang+(i+1),lang,sealed:split==='S',q,kind:k,value:v==null?null:Number(v),gold:g})
  })
 }
 const reading=rows(files.reading).map(([id,due,who,again,loss])=>({id,due:due||null,who:who||'',again:again==='1',loss:loss==='1'}));
 return {today:TODAY,notes:lib,questions:qs,reading}
}
// found：畫面上有沒有帶到對的記事。right：答案整個對。
function grade(q,r){
 const got=r.ids||[],hit=got.filter(x=>q.gold.includes(x)).length;
 if(q.kind==='change')return {found:null,right:['change','none'].includes(r.outcome)&&!got.length};
 if(q.kind==='none')return {found:null,right:r.outcome==='none'};
 const recall=hit/q.gold.length,precision=got.length?hit/got.length:0,first=q.gold.includes(got[0]);
 const found=q.kind==='one'?got.slice(0,3).some(x=>q.gold.includes(x)):recall>=.75;
 if(r.outcome!=='answer'&&r.outcome!=='words')return {found:false,right:false};
 let right=false;
 if(q.kind==='one')right=first&&got.length<=Math.max(6,q.gold.length*2);
 if(q.kind==='set')right=recall>=.75&&precision>=.75;
 if(q.kind==='count')right=r.count===q.value;
 if(q.kind==='total')right=r.total!=null&&Math.abs(r.total-q.value)<.01;
 if(q.kind==='every')right=r.every!=null&&Math.abs(r.every-q.value)<=Math.max(1,q.value*.1);
 return {found,right}
}
function summary(list){
 const make=x=>({total:x.length,right:x.filter(y=>y.right).length,asked:x.filter(y=>y.found!=null).length,found:x.filter(y=>y.found).length});
 const by=(k,v)=>make(list.filter(x=>x[k]===v));
 const ms=list.map(x=>x.ms).filter(x=>x!=null).sort((a,b)=>a-b);
 return {all:make(list),dev:by('sealed',false),sealed:by('sealed',true),hant:by('lang','hant'),hans:by('lang','hans'),en:by('lang','en'),none:by('kind','none'),change:by('kind','change'),number:make(list.filter(x=>['count','total','every'].includes(x.kind))),errors:list.filter(x=>x.outcome==='error').length,half:ms.length?ms[ms.length>>1]:null,slow:ms.length?ms[Math.floor(ms.length*.95)]:null}
}
async function exam(bank,model,{pick=()=>true,clock=()=>Date.now(),onStep=()=>{},stop=()=>false}={}){
 const out=[],qs=bank.questions.filter(pick);
 for(const [i,q] of qs.entries()){
  if(stop())break;
  const at=clock(),r=await A.find(q.q,bank.notes[q.lang],{today:bank.today,model});
  out.push({id:q.id,lang:q.lang,sealed:q.sealed,kind:q.kind,q:q.q,gold:q.gold,outcome:r.outcome,ids:(r.ids||[]).slice(0,12),need:r.need,count:r.count,total:r.total,every:r.every,plan:r.plan,error:r.error,calls:r.calls,ms:clock()-at,...grade(q,r)});
  onStep(i+1,qs.length,out)
 }
 return {summary:summary(out),rows:out}
}
async function readingExam(bank,model,{onStep=()=>{},stop=()=>false}={}){
 const everything=Object.values(bank.notes).flat(),pick=bank.reading.map(x=>everything.find(n=>n.id===x.id)),{cache,failed}=await A.read(pick,model,{onStep,stop});
 const out=bank.reading.map((want,i)=>{const n=pick[i],f=cache[A.factKey(n)]||null;return {id:n.id,text:n.text,got:f,due:A.due(n)===want.due||!want.due&&n.done,who:!!f&&A.norm(f.who)===A.norm(want.who),again:!!f&&f.again===want.again,loss:!!f&&f.loss===want.loss}});
 const part=k=>out.filter(x=>x[k]).length;
 return {total:out.length,read:out.filter(x=>x.got).length,due:part('due'),who:part('who'),again:part('again'),loss:part('loss'),failed,rows:out}
}
Object.assign(A,{bank:load,grade,exam,readingExam,bankSummary:summary});
})(globalThis.NoteAI??={});
