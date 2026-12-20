from smoke import *
import smoke as S
out={}
with sync_playwright() as pl:
 S.pl=pl
 for w,h in [(320,640),(390,844)]:
  p=start(w,h);e=p.evaluate;seed(p)
  p.evaluate(Path('../tools/node_modules/axe-core/axe.min.js').read_text()+';true;')
  for k,b in [('home',''),('editor','.note-text'),('month','#calendar104'),('settings','#prefs104'),('search','#find104')]:
   if b:p.tap(b)
   p.wait_for_timeout(450)
   failures=e("""async()=>{const r=await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}});return r.violations.map(v=>[v.id,v.nodes.map(n=>[n.target,n.failureSummary])])}""")
   out[str(w)+k]=failures;print(k,[(i,len(n)) for i,n in failures],flush=True)
   if b:p.keyboard.press('Escape');p.wait_for_timeout(480)
  S.b.close()
Path('proof/axe.json').write_text(json.dumps(out,indent=1,ensure_ascii=False))
assert len(out)==10 and not any(out.values()),out
