const {test}=require('node:test'),a=require('node:assert/strict');
const {mindPort}=require('../app/mind.js');
const key='12345678-1234-1234-1234-123456789abc';
function port(voice){const out=[];const p=mindPort(()=>({voice}),js=>out.push(js),async()=>{},50);return {p,out}}
test('語音只接受固定的幾個動作和語言代號',async()=>{
 const seen=[],{p,out}=port(async(x,y)=>{seen.push([x,y]);return 'ok'});
 for(const [action,arg] of [['start',''],['stop',''],['tiny','zh-Hant'],['apple','zh-TW'],['clear',''],['status','']])await p({event:'mind',key,op:'voice',action,arg});
 a.equal(seen.length,6);a.ok(out.every(s=>s.includes(',true,')));
 for(const [action,arg] of [['delete',''],['tiny','../../etc'],['tiny','zh Hant'],['tiny',null],['apple','x'.repeat(13)],[undefined,'']])await p({event:'mind',key,op:'voice',action,arg});
 a.equal(seen.length,6,'其餘都不會送到手機那一側');a.equal(out.filter(s=>s.includes(',false,"input"')).length,6)});
test('手機那一側沒回來時不會卡住下一件',async()=>{
 const {p,out}=port(()=>new Promise(()=>{}));
 await p({event:'mind',key,op:'voice',action:'apple',arg:'zh-TW'});a.match(out[0],/false,"timeout"/)});
