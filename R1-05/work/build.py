from pathlib import Path
import hashlib, sys
s=Path('base.html').read_text()
assert hashlib.sha256(s.encode()).hexdigest()=='b73dd5d4314ad06c337c6743066d3d7a4f426580489aa2a3af34e8fa37d762c6'
s=s.replace('R1-04','R1-05').replace('1.0.4 ·','1.0.5 ·').replace('noteonce.r104.sandbox','noteonce.r110.sandbox').replace("noteonce.r110.sandbox.20261219","noteonce.r110.sandbox.20261220")
def edit(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b)
s=s[:s.index('function addMerge(')]+Path('merge.js').read_text()+s[s.index('sheet.inert=true;\nlisten('):]
edit('function pickBackup()','function pickBackup(legacy=false)')
edit("previewBackup(asLibrary(parseBackup(text.replace(/^\\uFEFF/,''))));","const raw=text.replace(/^\\uFEFF/,'');const d=legacy===true?await legacyImport(raw):asLibrary(parseBackup(raw));if(currentRequest())previewBackup(d);")
edit('<div id="exportStatus"','<button id="legacy" class="act soft bkFull">轉換 I1／F1 舊檔（無週期）</button><div id="exportStatus"')
edit("$('#importBtn').onclick=pickBackup;","$('#importBtn').onclick=()=>pickBackup();$('#legacy').onclick=()=>pickBackup(true);")
edit("id:'r'+(uid++),text:f.note.text","id:'r'+crypto.randomUUID(),text:f.note.text")
edit("sheet.innerHTML = ","if(!sheetOpen)backFocus=document.activeElement;sheet.setAttribute('role','dialog');sheet.setAttribute('aria-modal','true');sheet.tabIndex=-1;sheet.innerHTML = ")
edit("function openSheet(html)","let backFocus;function openSheet(html)")
edit("sheetOpen = true;","sheetOpen = true;sheet.setAttribute('aria-label',sheet.querySelector('h3')?.textContent||'記事操作');sheet.focus({preventScroll:true});")
edit("sheetOpen = false;sheet.inert=true;","sheetOpen = false;sheet.inert=true;if(backFocus?.isConnected&&backFocus!==input)backFocus.focus({preventScroll:true});")
edit("text.onkeydown=e=>{if(e.key==='Enter')openEditSheet(n.id)}","text.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();openEditSheet(n.id)}}")
edit('</style>',Path('extra.css').read_text()+'</style>')
edit('</script>',Path('extra.js').read_text()+'\n</script>')
core=len(sys.argv)==3 and sys.argv[1]=="--core"
if sys.argv[1:] and not core:raise SystemExit('unknown profile')
exec(Path('features.py').read_text())
if core:exec(Path('release.py').read_text())
if core:
 with Path(sys.argv[2]).open('x') as output:output.write(s)
else:
 for f in ['../out/NoteOnce-R1-05.html','r105/candidate/index.html','../NoteOnce-Expo-R105/source/trial.html']:Path(f).write_text(s)
print(hashlib.sha256(s.encode()).hexdigest())
