# The immutable template contains a sample date. Never paint it before boot.
edit('id="dBig">7月23日</span>', 'id="dBig">載入中…</span>')
edit('id="dWeek">星期四</span>', 'id="dWeek"></span>')
for label in ('yearChipText', 'zYearText', 'mYearText'):
 edit(f'id="{label}">2026年</span>', f'id="{label}">選擇年份</span>')
edit('id="zMonthText">7月</span>', 'id="zMonthText">選擇月份</span>')
edit('function validateDetails(x){', Path('facts.js').read_text()+'\nfunction validateDetails(x){')
edit("if(k==='key'){","if(k==='legacyOrder'||k==='legacyCount'){if(!Number.isSafeInteger(v)||k==='legacyCount'&&v<0)bad()}else if(k==='fact'){if(!m.key||!validFact(v))bad()}else if(k==='key'){")
edit('profile:"noteonce.r104.1"','profile:everyRow(state).some(n=>n.detail?.fact||n.detail?.legacyCount!=null||n.detail?.legacyOrder!=null)?"noteonce.r105.1":"noteonce.r104.1"')
edit('obj.profile==="noteonce.r104.1"','["noteonce.r104.1","noteonce.r105.1"].includes(obj.profile)')
edit('validateDetails(obj);if','validateDetails(obj);if((obj.profile==="noteonce.r105.1")!==everyRow(obj).some(n=>n.detail?.fact||n.detail?.legacyCount!=null||n.detail?.legacyOrder!=null))issue("事件與備份版本不一致。");if')
edit("$('#private104').checked=!!m.priv;","factEditor(f);$('#private104').checked=!!m.priv;")
edit('    f.note.text=v;',"""    if(!saveFact(f.note)){$('#editWarn').textContent='請核對日期、預約時間或整數金額。';return}
    f.note.text=v;""")
edit("目前沒有語意模型。只查原文並排除私人記事。","本機規則核對 · 無語意模型，排除私人 · 點此回搜尋")
edit('  for(const el of sheet.querySelectorAll(\'[data-hit]\'))',"""  if(asking&&q){
    const ans=localAnswer(q,Object.entries(store).flatMap(([d,ns])=>ns.map(n=>[d,n])),new Date(),range);
    const group=rows=>rows.slice(0,100).map(([d,n])=>'<button class="xbtn" data-hit="'+d+'" data-source="'+n.id+'">'+d+'　'+esc(n.text)+'</button>').join('');
    $('#hits104').innerHTML='<div role="status" class="brief">'+esc(ans.label)+'</div>'+group(ans.valid)+(ans.other.length?'<h4>未採用的原文</h4>'+group(ans.other):'')+(Math.max(ans.valid.length,ans.other.length)>100?'<p>各組只顯示前 100 筆，核算包含全部符合項目。</p>':'');
  }
  for(const el of sheet.querySelectorAll('[data-hit]'))""")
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
edit("baseline = proposed;","baseline = proposed;notifySync();copySync();")
edit("baseline = raw;","baseline = raw;notifySync();copySync();")
edit("window.noteOnceReady = boot();",Path('platform.js').read_text()+"\nwindow.noteOnceReady = boot();")
edit("window.noteOnceReady = boot();",Path('rescue.js').read_text()+"\nwindow.noteOnceReady = boot();")
edit("window.noteOnceReady = boot();",Path('native-copy.js').read_text()+"\nwindow.noteOnceReady = boot();")
edit("  if (raw === null) data = readLibrary(initialRaw(dkey(today)));","  if (raw === null) { const lost = await lostLibrary(); if (lost) return pauseStorage(lost); }\n  if (raw === null) data = readLibrary(initialRaw(dkey(today)));")
edit("missing:'原本的記事庫不見了。已停止寫入，請先還原原始資料。'","missing:'原本的記事庫不見了，已停止寫入。按重試尋找可還原的副本。',\n    copy:'這裡沒有記事，也還不能確認 App 內有沒有副本。已暫停寫入，請重試。'")
edit("  if($('#undoRestore'))$('#undoRestore').onclick=undoRestore;","  if($('#undoRestore'))$('#undoRestore').onclick=undoRestore;showDamaged();showCopyNote();")
edit('aria-label="編輯日期"','title="開啟月曆"')
edit("b.ariaLabel=dkey(dt)","b.ariaLabel=b.dataset.d+' 日，'+dkey(dt)")
edit('aria-label="\'+dkey(d)+\'，','aria-label="\'+WD[d.getDay()]+\' \'+d.getDate()+\'，\'+dkey(d)+\'，')
if not core:
 edit("window.noteOnceReady = boot();",Path('sandbox.js').read_text()+"\nwindow.noteOnceReady = boot();")
 edit("+btn('alerts105','本機提醒　›')","+btn('alerts105','本機提醒　›')+btn('demo105','隔離驗收　›')")
 edit("listen('alerts105',reminders);","listen('alerts105',reminders);listen('demo105',experiments);")
 edit("function dismissBackup() {","function dismissBackup() {\n  if(document.getElementById('grant'))fakeService.revoke();")
edit('轉換 I1／F1 舊檔（無週期）','轉換 I1／F1 舊檔')
edit("!/^(0|[1-9]\\d*)$/.test(token)", "!/^(0|[1-9]\\d*)$/.test(token)&&!(legacy&&/^-?[1-9]\\d*$/.test(token))")
edit('<div role="status" class="brief">','<p>僅核算編輯頁確認的事件，以原文查詢主題。可查本月、上月或全部。</p><div role="status" class="brief">')
edit("sheetOpen = false;sheet.inert=true;if(backFocus", "sheetOpen = false;sheet.inert=true;updateLayers();if(backFocus")
if not core:
 edit('function search104(){',Path('device-query.js').read_text()+'\nfunction search104(){')
 edit("function dismissBackup() {","function dismissBackup() {\n  cancelDeviceQuery();")
 edit("""+'<div id="hits104"></div>'""","""+'<div id="devicePanel" hidden>'+btn('deviceAsk','用裝置 AI 理解問題')+'<p id="aiState" role="status"></p></div><div id="hits104"></div>'""")
 edit("let range=0,asking=false;","""let range=0,asking=false,rawPlan=null
 const field=$('#query104'),badge=$('#aiState'),run=$('#deviceAsk')
 function resetPlan(){
  cancelDeviceQuery()
  rawPlan=null
  badge.textContent=window.ReactNativeWebView?'只在本機分析問題，不傳記事。無模型時保留規則查詢。':'目前使用本機規則。裝置 AI 需要支援的安裝版。'
  run.hidden=!window.ReactNativeWebView
  run.disabled=false
 }
 listen('deviceAsk',()=>{
  const q=field.value.trim().toLowerCase()
  if(!q||!asking||run.disabled)return
  resetPlan()
  draw(true)
  run.disabled=true
  badge.textContent='正在確認裝置模型並分析問題…'
  deviceQuery(q,raw=>{
   if(!asking||!field.isConnected||!sheetOpen||field.value.trim().toLowerCase()!==q)return
   run.disabled=false
   const p=validatePlan(q,raw)
   rawPlan=p?raw:null
   badge.textContent=p?'裝置建議 · '+({buy:'購買',visit:'預約',remind:'提醒',text:'記事'})[p.intent]+' · '+p.topic+'。請核對下方原文。':'裝置未就緒或無法判讀，保留本機規則結果。'
   draw(true)
  })
 })
""")
 edit("本機規則核對 · 無語意模型，排除私人 · 點此回搜尋","問一句 · 排除私人記事 · 回一般搜尋")
 edit("function draw(){\n  const q=$('#query104')","""function draw(keep=false){
  if(keep!==true)resetPlan()
  $('#devicePanel').hidden=!asking
  run.disabled=!field.value.trim()||!!activeQuery
  const q=$('#query104')""")
 edit("new Date(),range);","new Date(),range,rawPlan);")
edit("可查本月、上月或全部。","可查今天、本週、上月或今年。")
edit("if(q)for(const d of Object.keys(store).sort().reverse()){","if(q&&!asking)for(const d of Object.keys(store).sort().reverse()){")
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
edit("  }\n  for(const el of sheet.querySelectorAll('[data-hit]'))", """    if(ans.pending){
     const eligible=ans.valid.filter(([k,n])=>k===dkey(new Date())&&!n.rid&&!n.done&&!n.detail?.priv)
     if(eligible.length&&eligible.length<=100){
      $('#hits104').insertAdjacentHTML('afterbegin',btn('reviewToday','整理今天的非週期待辦 · '+eligible.length+' 筆'))
      listen('reviewToday',()=>organize(false,eligible))
     }
    }
  }
  for(const el of sheet.querySelectorAll('[data-hit]'))""")
if not core:
 edit('<div id="devicePanel" hidden>', '<div id="devicePanel" hidden><small id="deviceStatus" role="status"></small>')
 edit('run.hidden=!window.ReactNativeWebView','if(!window.ReactNativeWebView)run.hidden=true')
 edit("asking=!asking;$('#ask104')", "asking=!asking;if(asking){run.hidden=true;checkDeviceCapability()}$('#ask104')")
 edit("+btn('alerts105','本機提醒　›')","+btn('privacy110','AI 與隱私　›')+btn('alerts105','本機提醒　›')")
 edit("listen('alerts105',reminders);","listen('privacy110',deviceSettings);listen('alerts105',reminders);")

# G17–19. Keep the frozen base intact and derive both profiles identically.
edit('arr.slice(0, 6)', 'arr.slice(0, 4)')
edit('Math.max(0, 6 - arr.length)', 'Math.max(0, 4 - arr.length)')
edit("if (total > 6) inner += '<div class=\"dc-more\">還有 ' + (total - 6)", "if (total > 4) inner += '<div class=\"dc-more\">還有 ' + (total - 4)")
edit('<div class="wrow m-wrow"><span>日</span><span>一</span><span>二</span><span>三</span><span>四</span><span>五</span><span>六</span></div>',
     '<div class="wrow m-wrow">'+''.join('<span>'+day+'</span>' for day in '一二三四五六日')+'</div>')
edit('const lead = new Date(mY, mM, 1).getDay();','const lead = (new Date(mY, mM, 1).getDay()+6)%7;')
edit('<b id="mLabel">7月</b>', '<button id="mLabel" aria-haspopup="dialog">選擇月份</button>')
edit("    let dots = '';\n    for (let j = 0; j < Math.min(3, total); j++) dots += '<i class=\"' + (j < Math.min(3, undone) ? '' : 'dim') + '\"></i>';",
     """    const count = total ? (total>999?'999+':total) : '';""")
edit("""'<span class="m-dots">' + dots + '</span></button>'""",
     """'<span class="m-count'+(undone?'':' complete')+'">' + count + '</span></button>'""")
# The button's accessible name already includes date and exact count.
edit('<span class="m-count', '<span aria-hidden="true" class="m-count')
edit("b.ariaLabel=b.dataset.d+' 日，'+dkey(dt)+'，'+(peek(dt).length+ghostRoutines(dt).length)+' 筆';",
     """b.querySelector('.m-count').insertAdjacentHTML('beforebegin','<span class="sr-month"> 日，'+dkey(dt)+'，'+(peek(dt).length+ghostRoutines(dt).length)+' 筆</span>');""")
# Measured against G05, G10 and G38. The date sheet now starts on Monday like the week strip and the month.
edit("""'<div class="wrow">' + WD.map(w => '<span>' + w + '</span>').join('') + '</div>' +""","""'<div class="wrow">' + [...WD.slice(1),WD[0]].map(w => '<span>' + w + '</span>').join('') + '</div>' +""")
edit("const lead = new Date(calY, calM, 1).getDay();","const lead = (new Date(calY, calM, 1).getDay()+6)%7;")
# The pinned label already says how many days. A reminder shows its time, and is called a record until alerts are on.
edit("(age ? '<span class=\"tag roll\">","(age && !pinned ? '<span class=\"tag roll\">")
edit("m.remind?'提醒紀錄':''].filter(Boolean).join(' · ');","m.remind?(alertConfig.enabled?'提醒 ':'提醒紀錄 ')+when(m.remind):''].filter(Boolean).join(' · ');")
edit("window.noteOnceReady = boot();","window.noteOnceReady = loadAlertConfig().then(()=>boot()).then(ok=>{if(copyOffer)offerCopy();return ok});")
