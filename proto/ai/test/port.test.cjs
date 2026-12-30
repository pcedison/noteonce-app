const {test}=require('node:test'),a=require('node:assert/strict'),{mindPort}=require('../app/mind.js');
const K=i=>'00000000-0000-4000-8000-00000000000'+i;
function setup(mind,timeout){const sent=[],shared=[];const port=mindPort(()=>mind,s=>{const m=/noteMindReply\?\.\((.*)\);true;$/s.exec(s);sent.push(JSON.parse('['+m[1]+']'))},async x=>shared.push(x),timeout);return {port,sent,shared}}
test('一次只跑一件，順序不亂',async()=>{
 let now=0,peak=0;const {port,sent}=setup({run:async x=>{peak=Math.max(peak,++now);await new Promise(r=>setTimeout(r,5));now--;return x}});
 await Promise.all([1,2,3].map(i=>port({event:'mind',op:'run',key:K(i),input:'"'+i+'"'})));
 a.equal(peak,1);a.deepEqual(sent.map(x=>x[2]),['"1"','"2"','"3"'])});
test('沒有回應會放手，下一件照常',async()=>{
 let n=0;const {port,sent}=setup({run:()=>n++?Promise.resolve('ok'):new Promise(()=>{})},20);
 port({event:'mind',op:'run',key:K(1),input:'x'});await port({event:'mind',op:'run',key:K(2),input:'x'});
 a.deepEqual(sent,[[K(1),false,'timeout'],[K(2),true,'ok']])});
test('不認得的要求與過長的內容不會送到模型',async()=>{
 let ran=0;const {port,sent}=setup({run:async()=>{ran++}});
 for(const x of [null,{},{event:'mind',key:'x',op:'run'}])port(x);
 await port({event:'mind',op:'write',key:K(1),input:'x'});await port({event:'mind',op:'run',key:K(2),input:'x'.repeat(24001)});
 a.equal(ran,0);a.deepEqual(sent.map(x=>x[1]),[false,false])});
test('沒有原生模組時照實回報',async()=>{const {port,sent}=setup(null);await port({event:'mind',op:'status',key:K(1)});a.deepEqual(sent,[[K(1),false,'missing']])});
