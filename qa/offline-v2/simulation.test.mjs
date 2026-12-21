import test from 'node:test'
import assert from 'node:assert/strict'
import {session, replica, preview, review} from './simulation.mjs'

const question='查雨傘記事', result={intent:'text',topic:'雨傘'}
test('Q41 default off, offline, explicit provider and question only', async () => {
  const s=session(), calls=[]
  const fake={'claude-stub':(...args)=>{calls.push(args);return result}}
  s.switchAccount('A')
  s.restore({account:'A',plan:'AI+',until:20})
  assert.equal(await s.parse(question,fake),null)
  s.consent('claude-stub')
  assert.equal(await s.parse(question,fake,{online:false}),null)
  assert.deepEqual(await s.parse(question,fake),result)
  assert.deepEqual(calls,[[question]])
})
test('Q41 revoke, replace question or switch account while pending',async()=>{
  for(const invalidate of [s=>s.revoke(),s=>s.switchAccount('B'),s=>s.parse('其他',{})]){
    const s=session()
    s.switchAccount('A')
    s.consent('device')
    let complete
    const pending=s.parse(question,{device:()=>new Promise(r=>{complete=r})})
    invalidate(s)
    complete(result)
    assert.equal(await pending,null)
  }
})
test('Q41 timeout, injected write and errors never escalate',async()=>{
  const s=session()
  s.switchAccount('A')
  s.consent('device')
  let cloud=0
  for(const device of [()=>new Promise(()=>{}),()=>({...result,write:true}),()=>{throw Error()}]){
    assert.equal(await s.parse(question,{device,'chatgpt-stub':()=>cloud++},{timeout:5}),null)
  }
  assert.equal(cloud,0)
})
test('Q42 replay, collision, concurrent delete/edit and restore',()=>{
  const a=replica('A'), event={account:'A',id:'n',revision:'1',value:'雨傘'}
  assert.equal(a.receive(event),'denied')
  a.connect(true)
  assert.equal(a.receive({...event,account:'B'}),'denied')
  assert.equal(a.receive({...event,parent:'missing'}),'missing-base')
  assert.equal(a.receive(event),'stored')
  assert.equal(a.receive(event),'duplicate')
  assert.equal(a.receive({...event,value:'覆寫'}),'collision')
  const before=a.backup()
  a.receive({...event,parent:'1',revision:'2',value:null})
  a.receive({...event,parent:'1',revision:'3',value:'藍傘'})
  assert.deepEqual(a.heads('n').map(x=>x.value),[null,'藍傘'])
  a.receive({...event,parent:'2',revision:'4',value:before.get('n').get('1').value})
  a.connect(false)
  assert.equal(a.receive({...event,revision:'5'}),'denied')
  assert.deepEqual(a.heads('n').map(x=>x.value),['藍傘','雨傘'])
  assert.equal(before.get('n').size,1)
})
const today='2024-02-29'
const notes=[{private:false,done:true,text:'虛構姓名',amount:999,address:'虛構地址'},
  {private:true,done:true},{private:false,done:true,detail:{priv:true}},{done:true}].map(n=>({...n,date:today}))
test('Q43 individual switches and quiet empty periods',()=>{
  for(const period of ['day','week','month','year','anniversary']){
    assert.equal(review(notes,period,new Set(),today),null)
    assert.equal(review([],period,new Set([period]),today),null)
    assert.deepEqual(review(notes,period,new Set([period]),period==='anniversary'?'2028-02-29':today),{period,count:1})
  }
})
test('Q44 cancel is final, explicit confirmation copies only allowlisted statistics',()=>{
  const make=()=>preview(notes,'week',new Set(['week']),today)
  const a=make()
  assert.equal(a.finish(false),null)
  assert.equal(a.finish(true),null)
  assert.deepEqual(make().finish(true),{style:'green',completed:1,period:'week'})
  assert.equal(preview(notes,'backup',new Set(['backup']),today),null)
})
test('Q45 cancelled plan remains until expiry, local rights survive expiry and account change',()=>{
  const s=session(), r={account:'A',plan:'Pro',until:10}
  s.switchAccount('A')
  const free=s.rights(0)
  assert.deepEqual(free.local,['add','search','backup','export'])
  s.restore(r)
  s.cancel()
  assert.equal(s.restore(r),false)
  assert.equal(s.rights(9).renew,false)
  assert.equal(s.rights(9).plan,'Pro')
  assert.deepEqual(s.rights(10),free)
  s.switchAccount('B')
  assert.equal(s.restore(r),false)
  assert.deepEqual(s.rights(1),free)
  assert.equal(session().rights(1).plan,'Free')
})

test('Q41 local device needs consent but no subscription or sign-in',async()=>{
  const s=session()
  s.consent('device')
  assert.deepEqual(await s.parse(question,{device:()=>result},{online:false}),result)
})

test('Q43 civil dates cross year and leap days without including future entries',()=>{
  const dates=['2020-02-29','2023-12-31','2024-01-01','2024-02-28','2024-02-29','2024-03-01']
  const rows=dates.map(date=>({date,private:false,done:true}))
  const counts=(today,period)=>review(rows,period,new Set([period]),today)?.count??0
  assert.equal(counts('2024-02-29','anniversary'),1)
  assert.equal(counts('2024-02-28','anniversary'),0)
  assert.equal(counts('2024-01-01','week'),1)
  assert.equal(counts('2024-02-29','day'),1)
  assert.equal(counts('2024-02-29','month'),2)
  assert.equal(counts('2024-02-29','year'),3)
  assert.equal(counts('2023-02-29','day'),0)
  assert.equal(counts('2024-03-01','week'),3)
})

test('Q44 changes to privacy or consent invalidate an open preview',()=>{
  for (const change of ['private','disable','delete']) {
    const records=[{date:today,done:true,private:false}]
    const enabled=new Set(['day'])
    const pending=preview(records,'day',enabled,today)
    if (change==='private') records[0].private=true
    if (change==='disable') enabled.clear()
    if (change==='delete') records.pop()
    assert.equal(pending.finish(true),null)
  }
})
