from smoke import *
import smoke as S
a={}
AXE="""async()=>{let r=await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}});return r.violations.map(v=>[v.id,v.nodes.map(n=>[n.target,n.failureSummary])])}"""
with sync_playwright() as pl:
 S.pl=pl;p=start(320,640);e=p.evaluate;seed(p);p.set_default_timeout(6500)
 p.evaluate(Path('../tools/node_modules/axe-core/axe.min.js').read_text()+';true;')
 for theme in ['green','forest','newspaper','minimal','paper']:
  for color in ['light','dark']:
   e("()=>{if(sheetOpen)closeSheet();setNoteTheme('"+theme+"');setTheme('"+color+"');renderDay(0)}");p.wait_for_timeout(420)
   for view in ['home','prefs']:
    if view=='prefs':e("config104()");p.wait_for_timeout(410)
    f=e(AXE)
    a[theme+' '+color+' '+view]=f
    if f:print(theme,color,view,[(k,len(n)) for k,n in f],flush=True)
 # 預設風格的順延記事：放越久底色越深，1、3、7 天各一則。
 for color in ['light','dark']:
  e("""color=>{if(sheetOpen)closeSheet();setNoteTheme('green');setTheme(color);const k=dkey(today);
   store[k]=[1,3,7].map(days=>({id:uid++,text:'還沒做',done:false,rolled:true,rolledFrom:addDaysKey(k,-days),detail:{created:'2026-12-01T01:00:00.000Z',orig:addDaysKey(k,-days)}}));renderDay(0)}""",color);p.wait_for_timeout(420)
  assert e("[1,2,3].every(n=>document.querySelector('.note-card.roll-'+n+' .sub104'))")
  a['green '+color+' rolled']=f=e(AXE)
  if f:print('green',color,'rolled',[(k,len(n)) for k,n in f],flush=True)
 e('config104()');p.wait_for_timeout(410)
 p.keyboard.press('Escape');p.wait_for_timeout(450);p.focus('#prefs104');p.keyboard.press('Enter');p.wait_for_timeout(420)
 for i in range(25):
  p.keyboard.press('Tab');assert e('sheet.contains(document.activeElement)')
 p.keyboard.press('Escape');assert e("document.activeElement.id==='prefs104'")
 Path('proof/themes.json').write_text(json.dumps(dict(sha=hashlib.sha256(src.read_bytes()).hexdigest(),tabFocus=True,cases=a),indent=1))
 S.b.close()
assert len(a)==22 and not any(a.values()),a
