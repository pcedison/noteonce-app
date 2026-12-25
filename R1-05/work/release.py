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
import datetime as _date,html as _html,json as _json
_about=_json.loads(Path('../core/about.json').read_text())
_blank={'developer':'開發者名稱','effective':'生效日期','mailKept':'信件保存期限'}
assert set(_about)=={*_blank,'support','policyUrl'} and all(isinstance(v,str) and v==v.strip() for v in _about.values()),_about
if _about['effective']:
 _day=_date.date.fromisoformat(_about['effective'])
 _about['effective']='%d 年 %d 月 %d 日'%(_day.year,_day.month,_day.day)
# 測試識別可以帶著〔待填〕產出，正式識別由 core_profile.py 拒絕。
for _key,_name in _blank.items():_about[_key]=_about[_key] or '〔待填：'+_name+'〕'
def _policy(text):
 out=[]
 for line in _html.escape(text.format(**_about)).splitlines():
  line=_re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',line.strip())
  if line.startswith('## '):out.append('<h4>'+line[3:]+'</h4>')
  elif line and not line.startswith('# '):out.append('<p>'+line+'</p>')
 return ''.join(out)
_text=Path('../core/privacy.md').read_text()
assert _text.startswith('# noteonce 隱私權政策\n')
_js=lambda x:_json.dumps(x,ensure_ascii=False).replace('</','<\\/')
cut(r"\(\)=>panel\('關於 noteonce',[^\n]*?config104\)(?=\);\n)")
edit("listen('about104',);","listen('about104',about105);")
_notes=''.join('<p>'+x+'</p>' for x in (
 '記事只存在這支手機，不需要帳號，也不會上傳。刪除 App 會一併刪除記事，請先到「資料與備份」匯出。',
 '標為私人的記事不列入回顧、「問一句」和提醒，但沒有加密，匯出的檔案也包含全文。',
 '提醒需自行開啟，備份不包含系統的通知授權。'))
_number=_json.loads(Path('../core/version.json').read_text())['version']
_contact='<h4>支援信箱</h4><p><b>'+_html.escape(_about['support'])+'</b></p><p>長按可以選取並複製。請不要附上記事內容或備份檔。</p><h4>隱私權政策網址</h4><p><b>'+_html.escape(_about['policyUrl'])+'</b></p><h4>資料與提醒</h4>'
edit("function config104(){","const CONTACT105="+_js(_contact+_notes)+",POLICY105="+_js(_policy(_text))+""";
function about105(){
 panel('關於 noteonce','<div class="read105"><p>一天一頁，保留每一筆。</p><p>版本　"""+_number+"""</p></div>'+btn('policy105','隱私權政策　›')+'<div class="read105">'+CONTACT105+'</div>',config104);
 listen('policy105',()=>panel('noteonce 隱私權政策','<div class="read105">'+POLICY105+'</div>',about105));
}
function config104(){""")
edit("</style>",".read105{user-select:text;-webkit-user-select:text;-webkit-touch-callout:default}.read105 p{font-size:15px;line-height:1.7;margin:8px 0;color:var(--text)}.read105 h4{margin:18px 0 4px}.big104 .read105 p{font-size:19px}.big104 .read105 h4{font-size:20px}</style>")
# 長按選取會先觸發 contextmenu，擋掉就選不到字。
edit("screenEl.addEventListener('contextmenu', e => e.preventDefault());","screenEl.addEventListener('contextmenu', e => { if (!e.target.closest?.('.read105')) e.preventDefault(); });")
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
