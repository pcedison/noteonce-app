edit('function validateDetails(x){', Path('facts.js').read_text()+'\n'+Path('topic-guard.js').read_text()+'\nfunction validateDetails(x){')
edit("if(k==='key'){","if(k==='legacyOrder'||k==='legacyCount'){if(!Number.isSafeInteger(v)||k==='legacyCount'&&v<0)bad()}else if(k==='fact'){if(!m.key||!validFact(v))bad()}else if(k==='key'){")
edit('profile:"noteonce.r104.1"','profile:everyRow(state).some(n=>n.detail?.fact||n.detail?.legacyCount!=null||n.detail?.legacyOrder!=null)?"noteonce.r105.1":"noteonce.r104.1"')
edit('obj.profile==="noteonce.r104.1"','["noteonce.r104.1","noteonce.r105.1"].includes(obj.profile)')
edit('validateDetails(obj);if','validateDetails(obj);if((obj.profile==="noteonce.r105.1")!==everyRow(obj).some(n=>n.detail?.fact||n.detail?.legacyCount!=null||n.detail?.legacyOrder!=null))issue("事件與備份版本不一致。");if')
edit("$('#private104').checked=!!m.priv;","factEditor(f);$('#private104').checked=!!m.priv;")
edit('    f.note.text=v;',"""    if(!saveFact(f.note)){$('#editWarn').textContent='請核對日期、預約時間或整數金額。';return}
    f.note.text=v;""")
edit('</style>', '#facts{font-size:14px;margin:7px 0}#facts summary{padding:10px 0;color:var(--accent)}#facts input,#facts select{max-width:100%;color:inherit;background:transparent;border:1px solid #89998d;border-radius:8px;padding:6px}#facts label{display:block;margin:6px 0}#facts [hidden]{display:none!important}</style>')
edit('function checkJSONKeys(text) {','function checkJSONKeys(text,legacy=false) {')
edit("if(!root?.has('app')||!root.has('format'))","if(!legacy&&(!root?.has('app')||!root.has('format')))")
edit("if(stack.length>8)", "if(stack.length>9)")
edit('if(stack.length>9)','if(stack.length>8)')
edit("listen('data104',openDataSheet);","listen('data104',openDataSheet);listen('alerts105',reminders);")
edit("+btn('about104','關於 noteonce　›')","+btn('alerts105','本機提醒　›')+btn('about104','關於 noteonce　›')")
edit("提醒只保留原紀錄，未啟用系統通知。","手機通知需自行開啟，備份不包含系統授權。")
edit("只記時間，不通知","手機需在設定啟用")
edit("（未排程）","（以系統排程為準）")
edit("baseline = proposed;","baseline = proposed;notifySync();")
edit("baseline = raw;","baseline = raw;notifySync();")
edit("window.noteOnceReady = boot();",Path('platform.js').read_text()+"\nwindow.noteOnceReady = boot();")
edit('aria-label="編輯日期"','title="開啟月曆"')
edit("b.ariaLabel=dkey(dt)","b.ariaLabel=b.dataset.d+' 日，'+dkey(dt)")
edit('aria-label="\'+dkey(d)+\'，','aria-label="\'+WD[d.getDay()]+\' \'+d.getDate()+\'，\'+dkey(d)+\'，')
edit("window.noteOnceReady = boot();",Path('sandbox.js').read_text()+"\nwindow.noteOnceReady = boot();")
edit("+btn('alerts105','本機提醒　›')","+btn('alerts105','本機提醒　›')+btn('demo105','隔離驗收　›')")
edit("listen('alerts105',reminders);","listen('alerts105',reminders);listen('demo105',experiments);")
edit("function dismissBackup() {","function dismissBackup() {\n  if(document.getElementById('grant'))fakeService.revoke();")
edit('轉換 I1／F1 舊檔（無週期）','轉換 I1／F1 舊檔')
edit("!/^(0|[1-9]\\d*)$/.test(token)", "!/^(0|[1-9]\\d*)$/.test(token)&&!(legacy&&/^-?[1-9]\\d*$/.test(token))")
edit("sheetOpen = false;sheet.inert=true;if(backFocus", "sheetOpen = false;sheet.inert=true;updateLayers();if(backFocus")
edit('function search104(){',Path('device-query.js').read_text()+'\nfunction search104(){')
edit("function dismissBackup() {","function dismissBackup() {\n  cancelDeviceQuery();activeQueryContext=null;")
edit('function refreshDay() {','function refreshDay() {\n  refreshQueryContext();')
edit("setTimeout(() => { imeGuard = false; }, 0);","""clearTimeout(imeGuardTimer);
  imeGuardTimer=setTimeout(() => { imeGuard = false; }, 120);""")
edit("function guardImeSubmit() {","let imeGuardTimer;\nfunction guardImeSubmit() {")
edit("$('#inputBar').addEventListener('submit'", """$('#addBtn').addEventListener('click',e=>{
 if(e.detail>0&&!composing)imeGuard=false;
});
$('#inputBar').addEventListener('submit'""")
edit('<title>noteonce 極簡記事｜R1-05</title>','<title>noteonce 極簡記事｜v1.1.0-dev.1</title>')
edit('R1-05<br>虛構資料','1.1 dev<br>虛構資料')
edit('R1-05　1.0.5 ·','測試版　1.1.0-dev.1 ·')
edit("} else if (e.key === 'Enter' && e.repeat) e.preventDefault();", """} else if (e.key === 'Enter' && e.repeat) e.preventDefault();
  else if (e.key === 'Enter' && !e.repeat && !composing) {
    clearTimeout(imeGuardTimer);
    imeGuard=false;
  }""")
# Only a literal pending-query can offer a review screen. The model has no tool for writes.
edit('function organize(roll){','function organize(roll,review=null){')
edit("const key=dkey(current),rows=roll?", "const key=dkey(current),rows=review||(roll?")
edit(":peek(current).map(n=>[key,n]);",":peek(current).map(n=>[key,n]));")
edit("panel(roll?'整理先前記事':'批次整理',","panel(review?'確認今天的待辦':roll?'整理先前記事':'批次整理',")
edit("(roll?btn('park104'", "(review?btn('mark','下一步 · 預覽完成'):roll?btn('park104'")
edit("for(const id of roll?['rollGo','park104']", "for(const id of review?['mark']:roll?['rollGo','park104']")
edit("if(act==='remove'){","""if(review){
   if(items.some(([k,n])=>k!==dkey(new Date())||n.done||n.detail?.priv||findNote(n.id)?.note!==n)){
    closeSheet();toast('記事或日期已變動，請重新查詢');return
   }
   if(act==='mark'){
    panel('確認完成 '+items.length+' 筆？','<div class="select104">'+items.map(([,n])=>'<p>'+esc(n.text)+'</p>').join('')+'</div>'+btn('cancelMark','取消')+btn('confirmMark','確認完成'))
    listen('cancelMark',closeSheet);listen('confirmMark',()=>run('commitMark'));return
   }
   if(act!=='commitMark')return
   act='mark'
  }
  if(act==='remove'){""")
edit("+btn('alerts105','本機提醒　›')","+btn('privacy110','AI 與隱私　›')+btn('alerts105','本機提醒　›')")
edit("listen('alerts105',reminders);","listen('privacy110',deviceSettings);listen('alerts105',reminders);")

# Search UI is maintained in one source file; leave the immutable base untouched.
search_start=s.index('function search104(){')
search_tail=" $('#query104').oninput=draw;draw();$('#query104').focus();\n}"
assert s.count(search_tail)==1
search_end=s.index(search_tail,search_start)+len(search_tail)
s=s[:search_start]+Path('query-search.js').read_text().rstrip()+s[search_end:]
