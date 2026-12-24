"""匯入與寫入失敗的測試材料。首發版沒有內建範例和模擬按鈕，兩種版本都走相同的真實入口。"""
import json
LABEL='長文驗收　「茶樣」第 5 盒\n'
BACKUP=json.dumps({'app':'noteonce','format':1,'exportedAt':'2026-12-17T01:41:00.000Z','uid':14,'store':{'2026-12-17':[
 {'id':10,'text':'核對包裝「晴天」\n明早寄出 5 盒 🌿','done':True},
 {'id':11,'text':'澆水與換水','done':False,'rid':'r13'},
 {'id':12,'text':LABEL+'葉'*(4999-len(LABEL))+'🌿','done':False}]},
 'routines':[{'id':'r13','text':'澆水與換水','freq':'daily'}],'themePref':None,'noteTheme':'green','hintShown':True,'lastRollAsk':None},ensure_ascii=False).encode()
def choose(page):
 # 從「匯入 JSON」選檔，與使用者相同。
 with page.expect_file_chooser() as wanted:page.click('#importBtn')
 wanted.value.set_files({'name':'example.json','mimeType':'application/json','buffer':BACKUP})
 page.locator('#importGo').wait_for()
def fail_next_save(page):
 page.evaluate("""()=>{const real=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){
  if(k===LS_KEY){Storage.prototype.setItem=real;throw new DOMException('synthetic','QuotaExceededError')}return real.call(this,k,v)}}""")
