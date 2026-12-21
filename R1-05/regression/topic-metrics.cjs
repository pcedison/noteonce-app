// Report the fixed route fixtures, not model accuracy or population usage rates.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const work=path.resolve(__dirname,'../work');
const testSource=fs.readFileSync(path.join(work,'topic-guard.test.cjs'),'utf8');
const isolatedRequire=name=>name==='node:test'?()=>{}:require(name);
const {api,golden,heldout}=new Function('require','__dirname',testSource+'\nreturn {api,golden,heldout};')(isolatedRequire,work);
function score(input){
 const rows=input.map(([id,q,raw,expected])=>{
  const r=api.assess(q,raw);
  return {id,question:q,expected,actual:r.mode,reason:r.reason};
 });
 const total=rows.length,counts={direct:0,confirm:0,blocked:0};
 for(const r of rows)counts[r.actual]++;
 return {total,counts,confirmation_trigger_rate:counts.confirm/total,
  false_confirmation_triggers:rows.filter(r=>r.expected==='direct'&&r.actual==='confirm').length,
  missed_confirmations_with_auto_answer:rows.filter(r=>r.expected==='confirm'&&r.actual==='direct').length,
  overblocked_direct_queries:rows.filter(r=>r.expected==='direct'&&r.actual==='blocked').length,
  unsafe_confirmable_or_direct:rows.filter(r=>r.expected==='blocked'&&r.actual!=='blocked').length,
  mismatches:rows.filter(r=>r.expected!==r.actual).length,rows};
}
const report={scope:'Finite predeclared route fixtures with synthetic parser replies. No real model inference, native runtime, phone acceptance, or population rate.',
 assessor_sha256:crypto.createHash('sha256').update(fs.readFileSync(path.join(work,'topic-guard.js'))).digest('hex'),
 A:'Not measured. The original raw-model gate and historical 8/12 remain unchanged and not passed.',
 B:'See ui-results.json: selected accepted-query checks, including explicit cancellation and changed evidence.',
 C:'See ui-results.json: selected AI-off direct answers and unsupported refusals are separate.',
 D:{golden:score(golden),heldout:score(heldout.map(([mode,q,raw],i)=>['heldout-'+(i+1),q,raw,mode]))},
 E:'See ui-results.json and kernel tests: answer/source, qualifier, event date, privacy, duplicate keys, missing amount and current-data checks.'};
const out=path.join(__dirname,'proof/topic-confirmation/topic-metrics.json');
fs.mkdirSync(path.dirname(out),{recursive:true});
fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify(Object.fromEntries(Object.entries(report.D).map(([name,r])=>[name,{total:r.total,counts:r.counts,mismatches:r.mismatches}]))));
if(Object.values(report.D).some(r=>r.mismatches))process.exitCode=1;
