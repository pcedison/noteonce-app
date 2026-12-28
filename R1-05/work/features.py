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
edit('</style>', '#facts{font-size:14px;margin:7px 0}#facts summary{padding:10px 0;color:var(--accent)}#facts input,#facts select{max-width:100%;color:inherit;background:transparent;border:1px solid #8a96b5;border-radius:8px;padding:6px}#facts label{display:block;margin:6px 0}#facts [hidden]{display:none!important}</style>')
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
edit("m.remind?'提醒紀錄':''].filter(Boolean).join(' · ');","m.remind?(alertConfig.enabled&&alertStatus!=='denied'&&!m.priv?'提醒 ':'提醒紀錄 ')+when(m.remind):''].filter(Boolean).join(' · ');")
edit("window.noteOnceReady = boot();","window.noteOnceReady = loadAlertConfig().then(()=>boot()).then(ok=>{if(copyOffer)offerCopy();return ok});")

# 使用者看得到的文字不出現內部版本代號，並在匯出前說清楚檔案含私人記事。
edit("請選擇 W1 第 1 版、R1-03 或 R1-05 備份。其他版本、示範檔及不明來源檔案無法套用。","這份檔案不是 noteonce 匯出的備份，或來自較新的版本。請選擇從 noteonce 匯出的 JSON 檔。")
edit("檔案結構超出 W1 支援範圍。請選原始備份。","檔案結構超出支援範圍。請選擇原本匯出的備份。")
edit("數值欄位須使用 W1 的整數格式。請重新匯出。","檔案內的數字格式不正確。請重新匯出。")
edit("請選擇含來源及版本資訊的 W1 原始備份。","檔案缺少來源或版本資訊。請選擇原本匯出的備份。")
edit("舊庫含 W1 無法完整表示的資料，請保留原庫，未產生不完整備份。","有些資料無法完整寫進備份，因此沒有產生檔案。原有記事沒有變動。")
edit("(payload.format===2?'noteonce-R103-repeat-':'noteonce-export-')","'noteonce-export-'")
edit("R1-05 專用 · 含 '+skipped+' 筆可復原的略過記事。","含 '+skipped+' 筆可復原的略過記事。")
edit("則　·　最長記事 '+longest.toLocaleString('zh-TW')+' 個 UTF-16 單元","則　·　最長的一則約 '+longest.toLocaleString('zh-TW')+' 字")
edit("備份為明文 JSON。匯入會先預覽，確認後取代全部記事與設定。未送出的草稿不在檔案內。","匯出的檔案沒有加密，打開就能讀到全部內容，包含標為私人的記事。請存放在只有你能存取的地方。</p><p class=\"bkFacts\">匯入會先預覽，確認後才取代全部記事與設定。未送出的草稿不在檔案內。")
edit("轉換 I1／F1 舊檔","轉換舊版匯出檔")
edit("含時間、設定或重複記事資料，請用 R1-05 還原。略過的內容也會留在備份供復原。","備份含提醒時間、設定或重複記事，請用這一版或更新的版本還原。略過的內容也會留在備份供復原。")
edit("A 紙質手帳</button>","暖紙</button>");edit("C 日系極簡白</button>","極簡</button>")
edit("H 報紙編輯</button>","報紙</button>");edit("綠 原始綠</button>","原始綠</button>")

# 告訴 App 外殼目前的底色，以及記事頁是否連不上自己的儲存空間。外殼據此配色，並決定要不要露出「重新載入」。
edit("function setTheme(t) {\n  document.body.dataset.theme = t;\n}","""let toldLook='',toldStuck=false,sheetShown=false;
function tellLook(shown=sheetShown){
  sheetShown=shown;
  if(!window.ReactNativeWebView)return;
  const css=getComputedStyle(document.body),read=name=>css.getPropertyValue(name).trim();
  const dark=document.body.dataset.theme==='dark';
  let bg=read('--bg'),foot=bg;
  // 平板的內容置中，兩側不會變暗，這時維持原本的底色。
  if(shown&&$('#screen').offsetWidth>=innerWidth){
    // 面板打開時，狀態列跟著背景一起變暗，底部橫條的區域接續面板的顏色。
    const veil=read('--backdrop').match(/[0-9.]+/g).map(Number);
    foot=read('--surface');
    bg='#'+[1,3,5].map((at,i)=>Math.round(parseInt(bg.slice(at,at+2),16)*(1-veil[3])+veil[i]*veil[3]).toString(16).padStart(2,'0')).join('');
  }
  if(toldLook===bg+foot+dark)return;
  toldLook=bg+foot+dark;
  window.ReactNativeWebView.postMessage(JSON.stringify({v:2,event:'look',bg,foot,dark}));
}
function tellStuck(){
  const stuck=['journal','read','restore','unknown'].includes(storageState);
  if(!window.ReactNativeWebView||stuck===toldStuck)return;
  toldStuck=stuck;
  window.ReactNativeWebView.postMessage(JSON.stringify({v:2,event:'stuck',stuck}));
}
function setTheme(t) {
  document.body.dataset.theme = t;
  tellLook();
}""")
edit("  document.body.dataset.noteTheme = noteTheme;\n}","  document.body.dataset.noteTheme = noteTheme;\n  tellLook();\n}")
edit("  $('#sheet').inert = !sheetOpen || submitting || restoreBusy;\n}","  $('#sheet').inert = !sheetOpen || submitting || restoreBusy;\n  tellStuck();\n}")

edit("  sheet.inert=false;requestAnimationFrame(","  tellLook(true);sheet.inert=false;requestAnimationFrame(")
edit("sheetOpen = false;sheet.inert=true;updateLayers();","sheetOpen = false;sheet.inert=true;tellLook(false);updateLayers();")

# 資料碼原本只在測試外殼的「核對」視窗。放到「資料與備份」，匯出前後和還原後都能自己比對。
edit("""條規則</div>'+
    '<p class="bkFacts">匯出的檔案""","""條規則</div>'+
    '<p class="bkFacts" id="dataCode" role="status">資料碼 計算中</p>'+
    '<p class="bkFacts">匯出的檔案""")
edit("  $('#exportBtn').onclick=exportData;","  void showCode();\n  $('#exportBtn').onclick=exportData;")
edit("function openDataSheet() {","""async function showCode(){
  // 只算已存好的內容。畫面和主庫對不上時不顯示，避免拿錯的碼去比對。
  const raw=baseline,code=raw===localStorage.getItem(LS_KEY)?(await digest(raw)).slice(0,16):'';
  if($('#dataCode'))$('#dataCode').textContent=code&&raw===baseline?'資料碼 '+code+'　內容或設定有變動，這組碼就會不同。':'資料碼 暫時無法計算';
}
function openDataSheet() {""")
# 新增記事的進場動畫會縮小、淡出上層卡片，讓底下的紅色「刪除」閃出來。改為整張卡片一起動，靜止時圓角也不再透出紅邊。
edit("  if (last) last.animate([","  if (last) last.closest('.note-card').animate([")
edit(".del-btn{position:absolute;top:0;bottom:0;right:0;",".del-btn{position:absolute;top:1px;bottom:1px;right:1px;")
# 還原成功後面板已關閉，卻被設回可操作，讀屏仍走得到看不見的「取代並匯入」。改為只有面板開著才可操作。
edit("finally{restoreBusy=false;sheet.inert=false;$('#dayView').inert=false;}","finally{restoreBusy=false;sheet.inert=!sheetOpen;updateLayers();}")
# 「復原」只有幾秒可按，原本的可按範圍是 27×24。提示框大小不變，按鈕範圍加到 44。
edit(".toast button{background:none;border:none;",".toast button{min-width:44px;min-height:44px;margin:-10px -8px;background:none;border:none;")
# 未完成的記事不會自己移動。隔天按「整理」才會移到當天，重複的記事和「留原日」的不在其中。文字照實寫。
edit("(undone ? '還有 ' + undone + ' 則未完成——沒關係，它們會自己跟著你到明天。' : '今天這一頁，全部完成了。')",
     "(undone ? '還有 ' + undone + ' 則未完成，會留在今天這一頁。' + (arr.some(n => !n.done && !n.rid && !n.detail?.park) ? '明天打開時，按「整理」可以移過去。' : '') : '今天這一頁，全部完成了。')")
edit('一天一頁，未完成自己跟著你走。資料只存在你的裝置上。','一天一頁，沒做完的可以移到今天。資料只存在你的裝置上。')

# 外觀改成夜藍，和標誌同一組顏色。這個風格在記事資料與備份裡的代號仍是 green，格式不變。
# 暖紙、極簡、報紙保留各自的底色，只把原本的綠色重點色換成藍。extra.css 裡還有加深過的文字色與深色模式。
for a, b in (
    ('content="#F5F3EE"', 'content="#EDF2FC"'), ('content="#0F1114"', 'content="#0C1127"'),
    ('--accent:#177E71; --accent-ink:#FFFFFF; --accent-soft:rgba(23,126,113,.11);', '--accent:#2D4AA8; --accent-ink:#FFFFFF; --accent-soft:rgba(45,74,168,.11);'),
    ('--accent:#3ECFB2; --accent-ink:#07251F; --accent-soft:rgba(62,207,178,.14);', '--accent:#93CBFF; --accent-ink:#0A1230; --accent-soft:rgba(147,203,255,.14);'),
    ('--bg:#EEF5E9; --surface:#FBFEF7; --surface-2:#DDEBD2; --surface-3:#BCD3A8;', '--bg:#EDF2FC; --surface:#FBFCFF; --surface-2:#DBE4F6; --surface-3:#B7C5E6;'),
    ('--text:#22301F; --text-2:#71806A; --accent:#2F7D4F; --accent-soft:rgba(47,125,79,.12);', '--text:#1A2138; --text-2:#475275; --accent:#2D4AA8; --accent-soft:rgba(45,74,168,.11);'),
    ('--roll1:#F4F6D8; --roll2:#ECEFB4; --roll3:#E4E7A8; --roll-ink:#5C6414; --roll-edge:#9AA83C;', '--roll1:#E9F4FF; --roll2:#D2E8FF; --roll3:#B9DAFF; --roll-ink:#1D4C86; --roll-edge:#5AA6E8;'),
    ('color:#7FE3CF', 'color:#9CD0FF'), ('#home104 span{color:#87ac56}', '#home104 span{color:#3fa9f5}'), ('.sub104{color:#516451', '.sub104{color:#475275'),
    ('原始綠</button>', '夜藍</button>'), ("['green','原始綠']", "['green','夜藍']")):
    edit(a, b)

# 原本的綠色留給喜歡的人選。夜藍沿用 green 這個代號，綠色另外叫 forest，舊的記事與備份不用轉換。
edit("[['green','夜藍'],['paper'","[['green','夜藍'],['forest','森綠'],['paper'")
edit("for(const name of ['green','paper'","for(const name of ['green','forest','paper'")
edit("v === 'newspaper' || v === 'green')","v === 'newspaper' || v === 'green' || v === 'forest')")
edit("!['green','paper','minimal','newspaper'].includes(obj.noteTheme)","!['green','forest','paper','minimal','newspaper'].includes(obj.noteTheme)")
edit("!['paper','minimal','newspaper','green'].includes(d.noteTheme)","!['paper','minimal','newspaper','green','forest'].includes(d.noteTheme)")

# 「資料與備份」裡也能換配色，選項與順序要和設定相同。
edit('<button data-note-theme="paper">暖紙</button><button data-note-theme="minimal">極簡</button>','<button data-note-theme="green">夜藍</button><button data-note-theme="forest">森綠</button><button data-note-theme="paper">暖紙</button><button data-note-theme="minimal">極簡</button>')
edit('<button data-note-theme="newspaper">報紙</button><button data-note-theme="green">夜藍</button>','<button data-note-theme="newspaper">報紙</button>')
# 還沒有記事庫、或記事庫不見時，畫面也用預設的夜藍。
edit("let noteTheme = 'paper';","let noteTheme = 'green';")
edit('<body data-theme="light" data-note-theme="paper">','<body data-theme="light" data-note-theme="green">')

# 切換到月曆或翻閱畫面後，擋掉切換之前就按下的那一下。畫面還在放大的 0.35 秒內，日期格會移動，點日期也先不算，
# 免得跳到別天。其他按鈕（月份、返回、今天）立刻有反應；以前是全部擋掉。
edit("let swallowClickUntil = 0;","let swallowClickUntil = 0, pressedAt = 0;\ndocument.addEventListener('pointerdown', () => { pressedAt = performance.now(); }, true);\nconst strayClick = e => e.detail && performance.now() < swallowClickUntil && (pressedAt < swallowClickUntil - 350 || !!e.target.closest('.m-cell,.dcard'));")
edit("  if (performance.now() < swallowClickUntil) { e.stopPropagation(); e.preventDefault(); }","  if (strayClick(e)) { e.stopPropagation(); e.preventDefault(); }")
# 存檔時不再把整頁停用，按下的按鈕交給 taps.js 記住。儲存出問題時照舊停用。
edit("  const blocked = storageState !== 'ready' || submitting || !!pendingMutation;","  const halted = storageState !== 'ready' || !!pendingMutation, blocked = halted || submitting;")
edit("$('#'+id).inert = blocked;","$('#'+id).inert = halted;")
edit("  $('#zoomView').inert = blocked ||","  $('#zoomView').inert = halted ||")
edit("  $('#monthView').inert = blocked ||","  $('#monthView').inert = halted ||")
edit("  $('#searchBtn').disabled = blocked;","  $('#searchBtn').disabled = halted;")
edit("  $('#addBtn').disabled = blocked ||","  $('#addBtn').disabled = halted ||")
edit("  $('#sheet').inert = !sheetOpen || submitting || restoreBusy;\n  tellStuck();\n}","  $('#sheet').inert = !sheetOpen || restoreBusy;\n  // 存檔中只停用面板裡的欄位，免得這時打的字沒有存到。\n  for (const field of $('#sheet').querySelectorAll('input,textarea,select')) field.inert = submitting;\n  tellStuck();\n  replayTaps();\n}\n"+Path('taps.js').read_text().rstrip())

# 刪除後的「復原」還在畫面上時，存檔提示不出來擠它，免得按鈕突然往上跳、按空。
edit("messages[storageState] || (submitting ? '正在儲存…' : '')","messages[storageState] || (submitting && !toastAction ? '正在儲存…' : '')")
# 面板滑到定位才把讀屏帶進去。太早帶，iPhone 的讀屏會一直記得畫面外的舊位置，看得到卻點不到。
edit("  sheetOpen = true;sheet.setAttribute('aria-label',","  const rising=!sheet.classList.contains('open');sheetOpen = true;sheet.setAttribute('aria-label',")
edit("||'記事操作');sheet.focus({preventScroll:true});\n}","""||'記事操作');landSheet(rising);
}
function landSheet(rising){
  const land=()=>{if(sheetOpen&&!sheet.contains(document.activeElement))sheet.focus({preventScroll:true})};
  if(!rising)return land();
  // 先離開原本的輸入欄，螢幕鍵盤才會收起來。
  if(!sheet.contains(document.activeElement))document.activeElement?.blur();
  const done=e=>{if(e&&(e.target!==sheet||e.propertyName!=='transform'))return;sheet.removeEventListener('transitionend',done);clearTimeout(late);land()};
  const late=setTimeout(done,900);
  sheet.addEventListener('transitionend',done);
}""")
# 摺疊手機打開或合上時，翻閱日期的卡片要重新算大小。
edit("const CARD_W = Math.max(200, Math.min(250, Math.round(window.innerWidth * 0.6)));\nconst CARD_H = Math.max(360, Math.min(450, Math.round(window.innerHeight * 0.55)));\ndocument.documentElement.style.setProperty('--cardw', CARD_W + 'px');\ndocument.documentElement.style.setProperty('--cardh', CARD_H + 'px');\nconst GAP = 18, STEP = CARD_W + GAP, RANGE = 3;",
     """const GAP = 18, RANGE = 3;
let CARD_W, CARD_H, STEP;
function sizeCards() {
  CARD_W = Math.max(200, Math.min(250, Math.round(window.innerWidth * 0.6)));
  CARD_H = Math.max(360, Math.min(450, Math.round(window.innerHeight * 0.55)));
  STEP = CARD_W + GAP;
  document.documentElement.style.setProperty('--cardw', CARD_W + 'px');
  document.documentElement.style.setProperty('--cardh', CARD_H + 'px');
}
sizeCards();""")
edit("window.addEventListener('resize', () => { if (inZoom) updateTrack(); });","window.addEventListener('resize', () => { sizeCards(); if (inZoom) updateTrack(); });")
# 摺疊手機打開後寬約 670，內容要用滿整個畫面。更寬的平板才置中。
edit("@media(min-width:650px){#screen{max-width:580px","@media(min-width:700px){#screen{max-width:580px")
# 會捲動的容器要有固定的角色，不能拿掉。沒有角色時，Android 收起鍵盤後讀屏偶爾少掉整塊內容，畫面卻是正常的。
# 模擬器對照：沒有角色 180 次少 17 次，有角色 135 次都完整。清單是同樣的結構，一起加上。
edit('<div class="xbody">\'+body','<div class="xbody" role="group">\'+body')
edit('<div class="list" id="list"></div>','<div class="list" id="list" role="group"></div>')
# 內容比面板長時，外接鍵盤也要能捲動，例如隱私權政策。
edit(" $('#xclose').onclick=exit;\n"," $('#xclose').onclick=exit;\n const long=$('.xbody');if(long.scrollHeight>long.clientHeight+1){long.tabIndex=0;long.setAttribute('role','region');long.setAttribute('aria-label',$('.xhead h3').textContent)}\n")

# 搜尋與設定前面的符號，iPhone 會把齒輪畫成彩色表情。改用跟著文字顏色的線條圖示，讀屏念到的名稱不變。
edit('<button id="find104">⌕ 搜尋</button><button id="prefs104">⚙ 設定</button>',
     '<button id="find104" aria-label="⌕ 搜尋"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L20.5 20.5"/></svg>搜尋</button>'
     '<button id="prefs104" aria-label="⚙ 設定"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="3.2"/><path d="M10.3 5.1L10.6 2.5L13.4 2.5L13.7 5.1L15.7 5.9L17.7 4.3L19.7 6.3L18.1 8.3L18.9 10.3L21.5 10.6L21.5 13.4L18.9 13.7L18.1 15.7L19.7 17.7L17.7 19.7L15.7 18.1L13.7 18.9L13.4 21.5L10.6 21.5L10.3 18.9L8.3 18.1L6.3 19.7L4.3 17.7L5.9 15.7L5.1 13.7L2.5 13.4L2.5 10.6L5.1 10.3L5.9 8.3L4.3 6.3L6.3 4.3L8.3 5.9z"/></svg>設定</button>')
# 翻閱日期時，兩旁的卡片和預定的重複記事原本太淡，字看不清楚。
edit("String(1 - Math.min(.55, a * .26))","String(1 - Math.min(.4, a * .16))")
edit('<div class="dc-item" style="opacity:.55">','<div class="dc-item" style="opacity:.8">')

# 存檔時同一份內容原本會檢查六次、算四次摘要。字串不會變，檢查過的就不用再做一次。只記最近三份。
edit("async function digest(raw) {\n","""const DIGESTS=[],CHECKED=[];
function keepRecent(list,item){list.unshift(item);if(list.length>3)list.pop()}
// 只確認內容合格，不需要結果時用這個。要拿去用的一定重新讀，才不會改到別人手上的同一份。
function checkLibrary(raw){if(!CHECKED.includes(raw)){readLibrary(raw);keepRecent(CHECKED,raw)}}
async function digest(raw) {
  const known=DIGESTS.find(x=>x[0]===raw);
  if(known)return known[1];
""")
edit("""  return Array.from(new Uint8Array(bytes),x=>x.toString(16).padStart(2,'0')).join('');
}""","""  const hash=Array.from(new Uint8Array(bytes),x=>x.toString(16).padStart(2,'0')).join('');
  if(raw.length>4096&&!DIGESTS.some(x=>x[0]===raw))keepRecent(DIGESTS,[raw,hash]);
  return hash;
}""")
edit("  readLibrary(slot.before); readLibrary(slot.proposed);\n","  checkLibrary(slot.before); checkLibrary(slot.proposed);\n")
edit("      readLibrary(before);readLibrary(proposed);\n","      checkLibrary(before);const accepted=readLibrary(proposed);\n")
edit("""      adopt(readLibrary(proposed),proposed);
      baseline = proposed;notifySync();copySync();
""","""      adopt(accepted,proposed);
      keepRecent(CHECKED,proposed);
""")
# 日誌已經整份讀過，不再逐項重讀。送出時會核對日誌沒有變，所以是同一份。
edit("async function restoreHistory(source) {\n  const [saved,undo,adds,checkpoint]=await Promise.all([getRestoreSlot(COMMIT_KEY),getRestoreSlot(REVERT_KEY),readAdds(),getRestoreSlot(MUTATION_KEY)]);","""async function restoreHistory(source,records) {
  const [saved,undo,adds,checkpoint]=records?[records.find(x=>x.kind!=='mutation'&&x.phase==='committed'),records.find(x=>x.phase==='reverted'),records.filter(x=>!x.phase),records.find(x=>x.kind==='mutation'&&x.phase==='committed')]:
    await Promise.all([getRestoreSlot(COMMIT_KEY),getRestoreSlot(REVERT_KEY),readAdds(),getRestoreSlot(MUTATION_KEY)]);""")
edit("expectedJournal:JSON.stringify(records)};\n      await restoreHistory(slot);","expectedJournal:JSON.stringify(records)};\n      await restoreHistory(slot,records);")

# 新增紀錄接不起來時，原本會安靜地少掉後面幾則，或永遠停在暫停寫入。改成停下來說明，按重試後把找得到的放回。
edit("typeof r.text !== 'string' || !r.text.trim()) throw Error('journal');","typeof r.text !== 'string' || !r.text.trim()) throw Error(raw===null?'missing':'journal');")
edit("    if (hash !== r.after) throw Error('journal');","    if (hash !== r.after) throw Error(raw===null?'missing':'journal');")
edit("  try { head = journalHead(records); } catch { return; }\n  const after = await digest(raw);","""  try { head = journalHead(records); } catch { throw Error('journal'); }
  const after = await digest(raw);""")
edit("  if (head === null || head === after) return;\n","""  if (head === null) return;
  if (head === after) { if (strayAdds(records,after).length) throw Error('journal'); return; }
""")
edit("    if (copy !== null) divergence = {raw,copy,records:JSON.stringify(records)};\n  };","    if (copy === null) throw Error('journal');\n    divergence = {raw,copy,records:JSON.stringify(records)};\n  };")
edit("async function reconcileAdd(raw) {","""// 已經確認存好的新增，卻不在通往目前內容的那條路上。正常關閉、強制終止或還原都不會留下這種紀錄。
function strayAdds(records,hash) {
  const adds = records.filter(x=>!x.phase), from = new Map(adds.map(x=>[x.after,x])), linked = new Set();
  for (let r = from.get(hash); r && !linked.has(r); r = from.get(r.before)) linked.add(r);
  return adds.filter(x=>!linked.has(x));
}
async function reconcileAdd(raw) {""")
edit("""  try {
    if (live !== null) await damagedCopy(live);
    if (localStorage.getItem(LS_KEY) !== live) return boot();
    localStorage.setItem(LS_KEY,copy);
  } catch { return false; }
  return boot();""","""  try {
    readLibrary(copy);
    await exclusiveRestore(async () => {
      if (live !== null) await damagedCopy(live);
      if (localStorage.getItem(LS_KEY) !== live) return;
      localStorage.setItem(LS_KEY,copy);
      if (localStorage.getItem(LS_KEY) !== copy) throw Error('write');
    });
  } catch {
    // 只收回自己剛寫的。已經變成別的內容時不動它。
    try { if (localStorage.getItem(LS_KEY) === copy) { if (live === null) localStorage.removeItem(LS_KEY); else localStorage.setItem(LS_KEY,live); } } catch {}
    return false;
  }
  return boot();""")

# 草稿有沒有送出，改用編號判斷，不看時鐘。編號只會往上加：由這份草稿送出的，編號一定不小於打字當時的下一號。
# 手機時間往回調時，原本會清掉重新打的同一句，或留下已經送出的。
edit("// 只有同一天、文字相同、而且記事的建立時間不早於草稿最後編輯時間，才認定已經送出。","// 只有同一天、文字相同、而且記事的編號不小於打字當時的下一號，才認定已經送出。")
edit("n.text === text && Date.parse(n.detail?.created) >= x.at)) continue;","n.text === text && n.id >= x.at)) continue;")
# 記事還沒讀完就先打的字不知道編號，留給使用者自己決定。
edit("      at:old?.value === input.value ? old.at : Date.now() });","      at:old?.value === input.value && Number.isFinite(old.at) ? old.at : storageState === 'ready' ? uid : undefined });")

# 容量。2026-12-28 在模擬器實測：Android 能放 5,242,880 個字。iPhone 算的是位元組，內容只要有一個中文字，每個字都算兩個，所以只有一半。
# 存滿才說就太晚，用到八成先提醒。
edit("async function persist() {","""const ROOM=5*1024*1024;
let storageFull=false;
const isFull=err=>err?.name==='QuotaExceededError'||err?.name==='NS_ERROR_DOM_QUOTA_REACHED';
function roomUsed(raw=baseline||''){
  const byBytes=!/Chrome|Android/.test(navigator.userAgent)&&/[^\\x00-\\xff]/.test(raw);
  return raw.length*(byBytes?2:1)/ROOM;
}
async function persist() {""")
edit("submitting=true;showStorage();\n  let before=original,slot,prepared=false;","submitting=true;storageFull=false;showStorage();\n  let before=original,slot,prepared=false;")
edit("  }catch(err){\n    if(original!==null)pendingMutation={before:original,proposed};","  }catch(err){\n    storageFull=isFull(err);\n    if(original!==null)pendingMutation={before:original,proposed};")
edit("    write:'變更未儲存，已保留這次變更。按重試會先核對原庫再儲存。'","    write:storageFull?'空間滿了，這次變更沒有存下來。請按「放棄」，到「資料與備份」匯出後，刪掉不需要的舊記事。':'變更未儲存，已保留這次變更。按重試會先核對原庫再儲存。'")
edit("message = '還沒存好，文字已保留。確認空間和權限後按一次重試。';","message = storageFull ? '空間滿了，文字已保留。請到「資料與備份」匯出後，刪掉不需要的舊記事，再按重試。' : '還沒存好，文字已保留。確認空間和權限後按一次重試。';")
edit("        } catch { /* 必須回讀 */ }","        } catch(err) { storageFull=isFull(err); /* 必須回讀 */ }")
edit("  rememberDraft();\n  submitting = true;","  rememberDraft();\n  submitting = true;storageFull = false;")
edit("""'<p class="bkFacts" id="dataCode" role="status">資料碼 計算中</p>'+""","""'<p class="bkFacts" id="dataCode" role="status">資料碼 計算中</p><p class="bkFacts" id="room105">儲存空間約用了 '+Math.min(100,Math.ceil(roomUsed()*100))+'%。'+(roomUsed()>=.7?'快滿了，請先匯出備份，再刪掉不需要的舊記事。':'')+'</p>'+""")
edit("""+ '還有草稿',{label:'前往',fn:()=>gotoDate(day,true)});
    }""","""+ '還有草稿',{label:'前往',fn:()=>gotoDate(day,true)});
    } else if (roomUsed() >= .8) toast('儲存空間快滿了，請先匯出備份。',{label:'前往',fn:openDataSheet});""")
edit("{if(copyOffer)offerCopy();return ok}","{if(copyOffer||storageState==='journal')offerCopy();return ok}")
# 草稿另存一份會確定寫入的，強制關閉後不少字。
_a=s.index('function saveDrafts() {');_b=s.index('const draftDays = ')
s=s[:_a]+Path('drafts.js').read_text()+s[_b:]
edit("function clearDraft(day) { drafts.delete(day); saveDrafts(); }","function clearDraft(day) { drafts.delete(day); draftEdited.add(day); saveDrafts(); }")
edit("  const old = drafts.get(day);\n  if (input.value) {","  const old = drafts.get(day);\n  if (input.value !== (old?.value || '')) draftEdited.add(day);\n  if (input.value) {")
edit("async function boot() {\n  storageState = 'loading';\n  renderDate();\n  showStorage();\n","async function boot() {\n  storageState = 'loading';\n  renderDate();\n  showStorage();\n  await Promise.race([draftReady,new Promise(done => setTimeout(done,2000))]);\n")
# 只供實驗：記下輸入欄發生的每一件事。不合併。
edit("const DRAFT_KEY = LS_KEY + '.drafts';",r"""const DRAFT_KEY = LS_KEY + '.drafts';
window.__log=[];{const put=(kind,more='')=>{const i=document.getElementById('noteInput');__log.push([Math.round(performance.now()),kind,more,i?.value.length,i?.selectionStart,i?.selectionEnd,document.activeElement?.id||document.activeElement?.tagName,i?.readOnly?1:0,composing?1:0]);if(__log.length>400)__log.splice(0,100)};
 for(const k of ['touchstart','touchend','touchcancel','pointercancel','mousedown','click','dblclick','contextmenu','keydown','keypress','keyup','beforeinput','input','compositionstart','compositionupdate','compositionend','select','focusin','focusout'])window.addEventListener(k,e=>put(k,[e.target?.id||e.target?.className||'',e.key||e.data||'',e.inputType||'',e.defaultPrevented?'P':''].join('|')),true);
 for(const k of ['focus','blur','resize','pageshow'])window.addEventListener(k,e=>{if(e.target===window)put('window.'+k)});
 document.addEventListener('visibilitychange',()=>put('visible',String(!document.hidden)));document.addEventListener('selectionchange',()=>put('selection'));
 const field=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value'),ro=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'readOnly'),pick=HTMLInputElement.prototype.setSelectionRange;
 const node=document.getElementById('noteInput');Object.defineProperty(node,'value',{get(){return field.get.call(this)},set(v){put('SET',String(v).length+' '+(Error().stack||'').split('\n').slice(2,5).map(x=>x.trim().slice(0,40)).join('<'));field.set.call(this,v)}});
 node.setSelectionRange=function(...v){put('RANGE',v.join());return pick.apply(this,v)};
 new MutationObserver(m=>put('attr',m.map(x=>x.target.id+'.'+x.attributeName).join())).observe(document.body,{attributes:true,subtree:true,attributeFilter:['inert','readonly','disabled','hidden','aria-hidden']});}""")
