from smoke import *
import smoke as S
with sync_playwright() as pl:
 S.pl=pl;p=start();e=p.evaluate;cdp=p.context.new_cdp_session(p)
 report=dict(sha=hashlib.sha256(src.read_bytes()).hexdigest(),engine=S.b.version,data=[])
 for size in [10000,50000]:
  e("""n=>{store={};uid=n+1;for(let i=0;i<n;i++){
  const date=addDaysKey('2026-12-17',-(i%1095)),n={id:i+1,text:'雜項',done:false};
  if(i%41===0){n.text='鞋帶已購';n.detail={key:crypto.randomUUID(),fact:{kind:'buy',at:date,amount:35}}}
  (store[date]??=[]).push(n)
  }search104()}""",size)
  cdp.send('HeapProfiler.collectGarbage')
  heap=cdp.send('Runtime.getHeapUsage')
  check=e("""()=>{const a=Object.entries(store).flatMap(([d,ns])=>ns.map(n=>[d,n])),times=[];let r;
  for(let i=0;i<9;i++){const start=performance.now();r=localAnswer('上次買鞋帶',a,new Date());times.push(performance.now()-start)}
  const q=document.querySelector('#query104');q.value='鞋帶';q.oninput();document.querySelector('#ask104').click();
  const shown=document.querySelectorAll('[data-hit]').length;
  closeSheet();store['2026-12-17'][0].text='改字';delete store['2026-12-17'][0].detail.fact;
  search104();const q2=document.querySelector('#query104');q2.value='鞋帶';q2.oninput();document.querySelector('#ask104').click();
  const msg=document.querySelector('.brief').textContent;closeSheet();
  return {times,shown,ids:r.valid.map(x=>x[1].id),amount:r.amount,after:msg}}""")
  expected=set(range(1,size+1,41));ids=set(check.pop('ids'))
  assert ids==expected and check['amount']==35*len(expected) and check['shown']==100 and str(len(expected)-1)+' 筆' in check['after'],check
  report['data'].append(dict(size=size,heap=heap,expected=len(expected),missed=len(expected-ids),falsePositives=len(ids-expected),**check))
 Path('proof/perf.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));S.b.close()
for sample in report['data']: print(sample['size'],sample['expected'],sample['missed'],sample['falsePositives'])
