# 首發版專用。拿掉只給驗收用的工具與文字，離線核心由 build.py --core 套用。
import re as _re
def cut(pattern):
 global s
 s,n=_re.subn(pattern,'',s,flags=_re.S)
 assert n==1,(pattern,n)
# 讀屏會把頁面標題念出來。
edit('<title>noteonce 極簡記事｜v1.1.0-dev.1</title>','<title>noteonce</title>')
cut(r'<div id="trialLine" hidden>.*?</div>')
cut(r"\$\('#tryBackup'\)\.onclick=openDataSheet;\n")
cut(r"let injectSave=false;\nfunction armSaveFailure.*?\$\('#armTest'\)\.onclick=\(\)=>armFailure\(!injectFailure\);\n")
edit("          if(injectSave){armSaveFailure(false);throw new DOMException('lab','QuotaExceededError');}\n",'')
edit("    if(injectFailure){armFailure(false);throw Error('lab');}\n",'')
edit("+btn('lab104','驗收工具　›')",'')
edit(" listen('lab104',()=>{closeSheet();$('#trialLine').hidden=false});\n",'')
cut(r"\$\('#trialLine'\)\.insertAdjacentHTML[^\n]*\nlisten\('hide104'[^\n]*\n")
cut(r"    '<div class=\"bkLab\"><button id=\"exampleBtn\">.*?</div>'\+\n")
cut(r"  \$\('#exampleBtn'\)\.onclick=\(\)=>\{\n.*?\n  \};\n")
# 關於、聯絡方式與隱私權政策。待定的值只在 core/about.json 填，政策全文在 core/privacy.md。
# 一律是可以選取的純文字。App 不連網，也不開啟外部網址。
import html as _html,json as _json,sys as _sys
_sys.path.insert(0,str(Path('../core').resolve()))
import policy as _policy
_about=_policy.about();_title,_text=_policy.policy()
_js=lambda x:_json.dumps(x,ensure_ascii=False).replace('</','<\\/')
cut(r"\(\)=>panel\('關於 noteonce',[^\n]*?config104\)(?=\);\n)")
edit("listen('about104',);","listen('about104',about105);")
_notes=''.join('<p>'+x+'</p>' for x in (
 '記事只存在這支手機，不需要帳號，也不會上傳。刪除 App 會一併刪除記事，請先到「資料與備份」匯出。',
 '標為私人的記事不列入回顧和提醒，但沒有加密，匯出的檔案也包含全文。',
 '提醒需自行開啟，備份不包含系統的通知授權。'))
_number=_json.loads(Path('../core/version.json').read_text())['version']
_contact='<h4>支援信箱</h4><p><b>'+_html.escape(_about['support'])+'</b></p><p>長按可以選取並複製。請不要附上記事內容或備份檔。</p><h4>隱私權政策網址</h4><p><b>'+_html.escape(_about['policyUrl'])+'</b></p><h4>資料與提醒</h4>'
edit("function config104(){","const CONTACT105="+_js(_contact+_notes)+",POLICY105="+_js(_text)+",VERSION105="+_js(_number)+""";
function about105(){
 panel('關於 noteonce','<div class="read105"><p>一天一頁，保留每一筆。</p><p>版本　'+VERSION105+'</p></div>'+btn('policy105','隱私權政策　›')+'<div class="read105">'+CONTACT105+'</div>',config104);
 listen('policy105',()=>{panel('"""+_title+"""','<div class="read105">'+POLICY105+'</div>',about105);
  for(const x of sheet.querySelectorAll(/Android/.test(navigator.userAgent)?'[data-on=ios]':'[data-on=android]'))x.remove()
 });
}
function config104(){""")
edit("</style>",".read105 p:empty{display:none}.read105{user-select:text;-webkit-user-select:text;-webkit-touch-callout:default}.read105 p{font-size:15px;line-height:1.7;margin:8px 0;color:var(--text)}.read105 h4{margin:18px 0 4px}.big104 .read105 p{font-size:19px}.big104 .read105 h4{font-size:20px}</style>")
# 長按選取會先觸發 contextmenu，擋掉就選不到字。
edit("screenEl.addEventListener('contextmenu', e => e.preventDefault());","screenEl.addEventListener('contextmenu', e => { if (!e.target.closest?.('.read105')) e.preventDefault(); });")
# 歡迎頁只在首發版的 App 裡出現。圖示縮小後放進頁面，App 不連網也不讀外部檔。
import base64 as _base64
_icon='data:image/png;base64,'+_base64.b64encode(Path('../core/assets/welcome.png').read_bytes()).decode()
edit("window.noteOnceReady = loadAlertConfig()",Path('welcome.js').read_text().replace('WELCOME_ICON',_icon)+"\nwindow.noteOnceReady = loadAlertConfig()")
edit("  await renderDay(0);\n  if (storageState === 'ready') {\n","  await renderDay(0);\n  if (storageState === 'ready') {\n    if (raw === null) welcome();\n")
edit("</style>",Path('welcome.css').read_text()+"</style>")
# 首發只有單純的搜尋。用固定規則回答問題的「問一句」不出貨，之後由模型聽懂問題，不再靠按鈕或固定句型。
edit("+btn('ask104','問一句 · 本機搜尋')",'')
cut(r" listen\('ask104',[^\n]*\n")
edit("let range=0,asking=false;","let range=0;")
edit("if(q&&!asking)for(","if(q)for(")
edit("if((!asking||!n.detail?.priv)&&n.text","if(n.text")
cut(r"  if\(asking&&q\)\{\n.*?(?=  for\(const el of sheet\.querySelectorAll\('\[data-hit\]'\)\))")
edit("||asking&&f.note.detail?.priv)return;",")return;")
cut(r"    if\(!asking\)\{closeSheet\(\);gotoDate\(parseKey\(f\.k\),true\);return\}\n    const detail=.*?listen\('goSource',\(\)=>\{(?=closeSheet)")
edit("closeSheet();gotoDate(parseKey(f.k),true)})\n   };\n }\n for(const r of [0,30,90])","    closeSheet();gotoDate(parseKey(f.k),true)\n   };\n }\n for(const r of [0,30,90])")
# 「事件資料」（已購、金額、預約）只給上面的固定問答用，也是寫死的分類，編輯頁不出貨。
# 備份裡已經有的欄位照樣檢查、保留，編輯文字也不動它。
edit("factEditor(f);$('#private104')","$('#private104')")
cut(r"    if\(!saveFact\(f\.note\)\)\{[^\n]*return\}\n")
cut(r"function localTime\(v\)\{const d=.*?(?=function validateDetails\(x\)\{)")
cut(r"#facts\{font-size:14px;margin:7px 0\}.*?#facts \[hidden\]\{display:none!important\}")
edit(",#facts input,#facts select)",")")
s=_re.sub(r"\n#(?:sheet #)?facts[^\n]*",'',s)
for word in ('#facts','factEditor','saveFact','localAnswer'):
 assert word not in s,word
# 首發沒有舊版。轉換功能留著供測試，只拿掉入口。
edit('<button id="legacy" class="act soft bkFull">轉換舊版匯出檔</button>','')
edit("$('#legacy').onclick=()=>pickBackup(true);",'')
# 使用者用的是 App，沒有瀏覽器，也沒有其他頁面。
edit("讀不到記事，已暫停儲存。請確認瀏覽器權限後重試。","讀不到記事，已暫停儲存。請重試，仍讀不到時重新載入記事頁。")
edit("資料已在其他頁面變更。請重試以讀取最新內容。","已存好的記事和畫面上的不同。請重試以讀取最新內容。")
edit("其他頁面已變更資料。請重新載入再比較。","已存好的記事剛才有變動。請回記事後再比較一次。")
edit("已讀取其他頁面的最新資料，這次保留的變更沒有套用。","已讀取最新存好的記事，這次保留的變更沒有套用。")
edit("預覽後原庫已變更。請重新載入並再選擇檔案。","預覽後記事有變動。請回記事後再選一次檔案。")
edit("畫面與已存資料不同，請先重新載入。","畫面和已存好的記事不同。請完全關閉 noteonce 再打開。")
_shown=_re.sub(r'/\*.*?\*/|<!--.*?-->|^\s*//[^\n]*','',s,flags=_re.S|_re.M)
for word in ('瀏覽器','其他頁面','網頁','轉換舊版'):
 assert word not in _shown,word
for word in ('trialLine"','armSave','armTest','exampleBtn','injectSave','injectFailure','虛構','驗收','隔離試用','dev.1','lab104'):
 assert word not in s,word
# 開發時從主控台操作用的入口，以及只有它會用到的舊畫面。出貨版不留。
cut(r"window\.__proto = \{\n.*?\n\};\n")
cut(r"\nfunction openSearchSheet\(.*?\n\}(?=\n)")
cut(r"\nfunction demoSeed\(.*?\n\}(?=\n)")
cut(r"\nfunction fmtKeyLabel\(.*?\n\}(?=\n)")
