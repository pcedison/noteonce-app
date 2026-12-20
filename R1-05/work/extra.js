sheet.addEventListener('keydown',e=>{
 if(e.key!=='Tab'||!sheetOpen)return;
 const els=[...sheet.querySelectorAll('input,button,textarea,select,[tabindex="0"]')].filter(n=>!n.disabled&&n.getClientRects().length);
 if(els.length&&(e.shiftKey&&(e.target===els[0]||e.target===sheet)||!e.shiftKey&&e.target===els.at(-1))){e.preventDefault();(e.shiftKey?els.at(-1):els[0]).focus()}
});
for(const [id,label] of Object.entries({prevWeek:'上一週',nextWeek:'下一週',more104:'更多操作',prefs104:'設定',find104:'搜尋',addBtn:'送出記事',noteInput:'輸入記事'}))document.getElementById(id)?.setAttribute('aria-label',label);
