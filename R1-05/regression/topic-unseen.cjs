// Independent frozen labels; synthetic replies only. Historical failures stay failures.
const fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process'),crypto=require('node:crypto');
const base=path.join(__dirname,'proof/topic-review'),repo=path.resolve(__dirname,'../..');
const args=process.argv.slice(2),value=(name,fallback)=>args.includes(name)?args[args.indexOf(name)+1]:fallback;
const labelFile=value('--labels','unseen-cases.json'),output=value('--output',null),working=args.includes('--workingtree');
const labelled=fs.readFileSync(path.join(base,labelFile),'utf8'),input=JSON.parse(labelled),head=input.review_head||input.sourceSHA||'f6ce661af1f215761355667cff340b3950231a96';
const cases=input.cases.map(c=>c.mode?{id:c.id,question:c.question,expectedRoute:c.mode,expectedTopic:c.mode==='blocked'?null:c.topic,reason:c.why,raw:{intent:'buy',topic:c.topic||'燕麥奶'}}:c);
const read=f=>working?fs.readFileSync(path.join(repo,f),'utf8'):cp.execFileSync('git',['show',head+':'+f],{cwd:repo,encoding:'utf8'});
const guard=read('R1-05/work/topic-guard.js'),facts=read('R1-05/work/facts.js');
const api=new Function(`const pad=v=>String(v).padStart(2,'0'),dkey=d=>[d.getFullYear(),pad(d.getMonth()+1),pad(d.getDate())].join('-'),diffDaysKey=(a,b)=>(Date.parse(a)-Date.parse(b))/86400000;
const isValidKey=s=>typeof s==='string'&&/^\\d{4}-\\d{2}-\\d{2}$/.test(s)&&Number.isFinite(Date.parse(s));
${guard}\n${facts}\nreturn {assess:assessQuery,confirm:confirmQuery,answer:answerQuerySpec};`)();
const now=new Date('2026-12-21T10:00:00+08:00'),date='2026-12-08';
function rowsFor(subjects){return [...new Set(subjects.filter(Boolean))].flatMap((text,i)=>[
 [date,{id:i*4+1,text,done:false,detail:{key:String(i*4+1),created:'2026-12-06T03:00:00.000Z',remind:'2026-12-09T03:00:00.000Z',fact:{kind:'buy',at:date,amount:100+i*10}}}],
 [date,{id:i*4+2,text,done:false,detail:{key:String(i*4+2),fact:{kind:'visit',at:'2026-12-23T04:00:00.000Z'}}}],
 [date,{id:i*4+3,text,done:false,detail:{priv:true,key:String(i*4+3),fact:{kind:'buy',at:date,amount:777}}}],
])}
function brief(r,rows){return {mode:r.mode,source:r.source,reason:r.reason,rawAssessment:r.rawAssessment,spec:r.spec||null,candidates:r.candidates||[],answer:r.spec?api.answer(r.spec,rows,now):null}}
const results=cases.map(c=>{
 const raw=JSON.stringify(c.raw),rows=rowsFor([c.expectedTopic,c.raw.topic]),r=api.assess(c.question,raw),rules=api.assess(c.question,null);
 return {id:c.id,question:c.question,expectedRoute:c.expectedRoute,expectedTopic:c.expectedTopic,reason:c.reason,
  actual:brief(r,rows),rulesWithoutModel:brief(rules,rows),routeMatch:r.mode===c.expectedRoute,
  topicMatch:c.expectedTopic===null||r.mode==='direct'&&r.spec?.topic===c.expectedTopic||r.mode==='confirm'&&r.candidates?.some(x=>x.topic===c.expectedTopic),
  expectedSource:c.expectedSource||null,sourceMatch:!c.expectedSource||r.source===c.expectedSource,
  confirmations:r.mode==='confirm'?r.candidates.map(candidate=>({candidate:candidate.topic,...brief(api.confirm(c.question,raw,candidate.topic),rows),literalCandidateFixtureAnswer:api.answer(api.confirm(c.question,raw,candidate.topic).spec,rowsFor([candidate.topic]),now)})):[]};
});
const report={head:working?cp.execFileSync('git',['rev-parse','HEAD'],{cwd:repo,encoding:'utf8'}).trim():head,workingTree:working,labelFile,label_file_sha256:crypto.createHash('sha256').update(labelled).digest('hex'),source_sha256:{guard:crypto.createHash('sha256').update(guard).digest('hex'),facts:crypto.createHash('sha256').update(facts).digest('hex'),querySearch:crypto.createHash('sha256').update(read('R1-05/work/query-search.js')).digest('hex')},
 scope:'Synthetic question/raw plans and fictional records only. No host/native model inference. No A/raw-model score or change to historic 8/12.',
 summary:{total:results.length,routeMatches:results.filter(r=>r.routeMatch).length,completeTopicMatches:results.filter(r=>r.topicMatch).length,
 falseConfirmationTriggers:results.filter(r=>r.expectedRoute==='direct'&&r.actual.mode==='confirm').map(r=>r.id),
 overblockedDirect:results.filter(r=>r.expectedRoute==='direct'&&r.actual.mode==='blocked').map(r=>r.id),
 missedConfirmationsWithAutoAnswer:results.filter(r=>r.expectedRoute==='confirm'&&r.actual.mode==='direct').map(r=>r.id),
 unsafeEligibleWithSyntheticRaw:results.filter(r=>r.expectedRoute==='blocked'&&r.actual.mode!=='blocked').map(r=>r.id),
 unsafeAutoAnswerWithoutModel:results.filter(r=>r.expectedRoute==='blocked'&&r.rulesWithoutModel.mode==='direct').map(r=>r.id)},results};
if(output){if(path.basename(output)!==output)throw Error('Output must be a new JSON basename');fs.writeFileSync(path.join(base,output),JSON.stringify(report,null,2)+'\n',{flag:'wx'});}
console.log(JSON.stringify(report.summary,null,2));
for(const r of results.filter(r=>!r.routeMatch||!r.topicMatch||!r.sourceMatch))console.log(r.id,r.question,'expected',r.expectedRoute,r.expectedTopic,'actual',r.actual.mode,r.actual.spec?.topic||r.actual.candidates.map(x=>x.topic).join('|'),'rules',r.rulesWithoutModel.mode);

if(results.some(r=>!r.routeMatch||!r.topicMatch||!r.sourceMatch))process.exitCode=1;
