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
edit("<p>測試版　1.1.0-dev.1 · 隔離試用</p><p>只用虛構資料。記事保存在本機。私人標記不等於加密，備份會包含全文。手機通知需自行開啟，備份不包含系統授權。</p>",
 "<p>版本　1.1.0</p><p>記事只存在這支手機，不需要帳號，也不會上傳。刪除 App 會一併刪除記事，請先到「資料與備份」匯出。</p><p>標為私人的記事不列入回顧、查詢和提醒，但沒有加密，匯出的檔案也包含全文。</p><p>提醒需自行開啟，備份不包含系統的通知授權。</p>")
for word in ('trialLine"','armSave','armTest','exampleBtn','injectSave','injectFailure','虛構','驗收','隔離試用','dev.1','lab104'):
 assert word not in s,word
