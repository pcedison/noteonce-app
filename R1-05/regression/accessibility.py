from smoke import *
import smoke as S
a={}
with sync_playwright() as pl:
 S.pl=pl;p=start(320,640);e=p.evaluate;seed(p);p.set_default_timeout(6500)
 p.evaluate(Path('../tools/node_modules/axe-core/axe.min.js').read_text()+';true;')
 for theme in ['green','newspaper','minimal','paper']:
  for color in ['light','dark']:
   e("()=>{if(sheetOpen)closeSheet();setNoteTheme('"+theme+"');setTheme('"+color+"');renderDay(0)}");p.wait_for_timeout(420)
   for view in ['home','prefs']:
    if view=='prefs':e("config104()");p.wait_for_timeout(410)
    f=e("""async()=>{let r=await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}});return r.violations.map(v=>[v.id,v.nodes.map(n=>[n.target,n.failureSummary])])}""")
    a[theme+' '+color+' '+view]=f
    if f:print(theme,color,view,[(k,len(n)) for k,n in f],flush=True)
 p.keyboard.press('Escape');p.wait_for_timeout(450);p.focus('#prefs104');p.keyboard.press('Enter');p.wait_for_timeout(420)
 for i in range(25):
  p.keyboard.press('Tab');assert e('sheet.contains(document.activeElement)')
 p.keyboard.press('Escape');assert e("document.activeElement.id==='prefs104'")
 Path('proof/themes.json').write_text(json.dumps(dict(sha=hashlib.sha256(src.read_bytes()).hexdigest(),tabFocus=True,cases=a),indent=1))
 S.b.close()
assert len(a)==16 and not any(a.values()),a
