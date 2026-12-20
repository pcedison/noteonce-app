const fs=require('node:fs'), assert=require('node:assert/strict'),test=require('node:test')
const facts=fs.readFileSync(__dirname+'/facts.js','utf8')
const {localAnswer,validatePlan}=new Function(`
const pad=v=>String(v).padStart(2,'0'),dkey=d=>[d.getFullYear(),pad(d.getMonth()+1),pad(d.getDate())].join('-'),diffDaysKey=(a,b)=>(Date.parse(a)-Date.parse(b))/86400000
${facts}
return {localAnswer,validatePlan:typeof validatePlan==='undefined'?null:validatePlan}`)()
const date='2026-01-12',now=new Date(date+'T09:00:00')
const buy=(id,at,amount,priv=false)=>[date,{id,text:'補一罐奶粉',detail:{priv,key:String(id),fact:{kind:'buy',at,amount}}}]
const rows=[buy(1,'2025-12-11',300),buy(2,'2026-01-03',540),buy(3,'2026-01-05',130,true),buy(2,'2026-01-03',540),[date,{id:5,text:'明天要買奶粉'}]]
function ask(q,limit=0,plan=null){return localAnswer(q,rows,now,limit,plan)}
test('上個月跨年、去重及私人排除',()=>assert.equal(ask('上個月奶粉總共花了多少錢？').amount,300))
test('今年不得加總去年消費',()=>assert.equal(ask('今年買過幾次奶粉？').amount,540))
test('自然改寫與未見品項',()=>assert.equal(localAnswer('上個月買燕麥奶一共花了多少？',[[date,{...rows[0][1],text:'燕麥奶'}]],now).amount,300))
test('否定問句不推論消費',()=>assert.equal(ask('沒有買奶粉嗎').valid.length,0))
test('交易日和顯示日期分離',()=>assert.equal(ask('奶粉花多少',30).amount,540))
test('不從待辦捏造購買',()=>assert.equal(ask('奶粉花多少').valid.length,2))
