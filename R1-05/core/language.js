// 首發版的語言。跟著手機走：繁體中文、簡體中文，其他一律英文。
// 頁面文字在打包時由 translate.py 產生，這裡只放外殼與通知的文字，依序是簡體、英文。
const {Platform,Settings}=require('react-native');
const WORDS={
 ' 條規則。':[' 条规则。','. '],
 ' 筆，':[' 条，',', repeat rules: '],
 '\n\n若重試一直沒有作用，可以重新載入記事頁。已存好的記事和草稿會保留，未存成的修改會取消。':['\n\n如果重试一直没有作用，可以重新加载记事页。已存好的记事和草稿会保留，未存成的修改会取消。','\n\nIf Retry keeps failing, you can reload the page. Saved notes and drafts are kept. Edits that were not saved are discarded.'],
 '一天一頁':['一天一页','One page a day'],
 '今晚，留一點時間整理。':['今晚，留一点时间整理。','Take a moment tonight to look over your notes.'],
 '儲存備份':['保存备份','Save backup'],
 '先保留':['先保留','Keep'],
 '先保留目前的畫面':['先保留当前的画面','Keep this screen for now'],
 '內容與設定摘要一致。':['内容与设置摘要一致。','Notes and settings match.'],
 '前往提醒':['前往提醒','Open reminder'],
 '取消':['取消','Cancel'],
 '取消前往':['取消前往','Dismiss'],
 '已存好的記事和草稿會保留，未存成的修改會取消。':['已存好的记事和草稿会保留，未存成的修改会取消。','Saved notes and drafts are kept. Edits that were not saved are discarded.'],
 '手機上只能處理 16 MiB 以內的檔案。請保留原檔。':['手机上只能处理 16 MiB 以内的文件。请保留原文件。','Files on the phone can be up to 16 MiB. Keep the original file.'],
 '提醒待開啟，請先完成目前操作。':['提醒待打开，请先完成当前操作。','A reminder is waiting. Finish what you are doing first.'],
 '暫時無法核對，請看記事頁':['暂时无法核对，请看记事页','Cannot check right now. See the page.'],
 '有一則記事提醒。':['有一条记事提醒。','You have a note reminder.'],
 '檔案已逐位元核對':['文件已逐字节核对','File checked byte by byte'],
 '檔案未確認':['文件未确认','File not confirmed'],
 '檔案沒有加密，打開就能讀到全部記事，包含標為私人的內容。請存放在只有你能存取的地方。':['文件没有加密，打开就能读到全部记事，包括标为私人的内容。请存放在只有你能访问的地方。','The file is not encrypted. Anyone who opens it can read all notes, including private ones. Keep it somewhere only you can reach.'],
 '正在開啟本機記事':['正在打开本机记事','Opening your notes'],
 '正在開啟本機記事…':['正在打开本机记事…','Opening your notes…'],
 '無法核對，先保留畫面':['无法核对，先保留画面','Cannot check. Keeping this screen.'],
 '無法開啟系統設定':['无法打开系统设置','Cannot open system settings'],
 '確認檔案已儲存':['确认文件已保存','Confirm the file was saved'],
 '系統分享面板':['系统分享面板','Share sheet'],
 '若已儲存，請選回剛才那份 JSON 比對內容。這一步只讀取，不會匯入。若沒有儲存，請點取消。':['如果已保存，请选回刚才那份 JSON 比对内容。这一步只读取，不会导入。如果没有保存，请点取消。','If you saved it, choose that JSON file again to compare it. This only reads the file and does not import it. If you did not save it, tap Cancel.'],
 '記事提醒':['记事提醒','Note reminders'],
 '記事頁未回應':['记事页未响应','The page is not responding'],
 '記事頁未回應。請按上方重新載入。':['记事页未响应。请按上方重新加载。','The page is not responding. Tap Reload above.'],
 '記事頁未回應，請按上方「重新載入」。':['记事页未响应，请按上方“重新加载”。','The page is not responding. Tap Reload above.'],
 '記事頁沒有回應':['记事页没有响应','The page is not responding'],
 '記事頁沒有回應。':['记事页没有响应。','The page is not responding.'],
 '請保留畫面，暫停操作。':['请保留画面，暂停操作。','Keep this screen open and stop for now.'],
 '請先關閉面板、處理草稿及待確認的寫入，再重開記事。':['请先关闭面板、处理草稿及待确认的写入，再重开记事。','Close the panel and finish any draft or pending save before you reopen your notes.'],
 '請檢查檔案、空間與資料夾權限。請選擇 noteonce 匯出的 JSON 檔。若無法寫入資料夾，可另選系統分享面板。':['请检查文件、空间与文件夹权限。请选择 noteonce 导出的 JSON 文件。如果无法写入文件夹，可改选系统分享面板。','Check the file, free space and folder permissions. Choose a JSON file exported from noteonce. If a folder cannot be written to, use the share sheet instead.'],
 '請自行到系統設定的「鬧鐘和提醒」，允許 noteonce。':['请自行到系统设置的“闹钟和提醒”，允许 noteonce。','In system settings, open Alarms & reminders and allow noteonce.'],
 '請自行到系統設定，允許 noteonce 的通知。':['请自行到系统设置，允许 noteonce 的通知。','In system settings, allow notifications for noteonce.'],
 '讀不到記事時，可以重新載入':['读不到记事时，可以重新加载','If your notes don’t load, you can reload'],
 '選回檔案':['选回文件','Choose the file'],
 '選擇資料夾':['选择文件夹','Choose a folder'],
 '重新載入':['重新加载','Reload'],
 '重新載入？':['重新加载？','Reload?'],
 '重開後共 ':['重开后共 ','Notes after reopening: '],
 '重開核對一致':['重开核对一致','Reopened and checked'],
 '重開資料不同':['重开后数据不同','Different after reopening'],
};
// 依使用者排的順序，取第一個看得懂的。都沒有就用英文。
function pick(tags){
 for(const tag of tags){
  const part=String(tag).toLowerCase().split(/[-_]/);
  if(part[0]==='en')return 'en';
  if(part[0]!=='zh'&&part[0]!=='yue')continue;
  if(part.includes('hans'))return 'hans';
  return part.includes('hant')||part[0]==='yue'||['tw','hk','mo'].some(x=>part.includes(x))?'hant':'hans'
 }
 return 'en'
}
function language(){
 const list=Platform.OS==='ios'?Settings.get('AppleLanguages'):null;
 return pick(Array.isArray(list)&&list.length?list:[Intl.DateTimeFormat().resolvedOptions().locale])
}
function t(text){
 const at={hans:0,en:1}[language()];
 return at===undefined?text:WORDS[text]?.[at]??text
}
function pageHtml(){
 const now=language();
 return (now==='en'?require('./page.en.json'):now==='hans'?require('./page.hans.json'):require('./r105.json')).html
}
module.exports={WORDS,pageHtml,pick,t};
