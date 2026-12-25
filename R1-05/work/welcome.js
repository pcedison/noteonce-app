
// 第一次打開、還沒有任何記事時的歡迎頁。不另外記錄看過沒有：記事庫一建立，之後就不會再是第一次。
function welcome(){
 if(!hosted()||startBlank)return;
 const page=document.createElement('div'),row=(icon,title,text)=>'<li><svg viewBox="0 0 24 24" aria-hidden="true">'+icon+'</svg><div><b>'+title+'</b><p>'+text+'</p></div></li>';
 page.id='welcome';page.setAttribute('role','dialog');page.setAttribute('aria-modal','true');page.setAttribute('aria-labelledby','welcomeTitle');
 page.innerHTML='<div class="welcome-text"><header><img src="WELCOME_ICON" alt=""><span>noteonce<i>.</i></span></header><h1 id="welcomeTitle" tabindex="-1"><span>一天一頁，</span><span>打開就寫。</span></h1><ul>'
  +row('<path d="M5 12.5l4.5 4.5L19 7.5"/>','做完打勾','整頁都完成，會蓋上「完」。')
  +row('<path d="M4 12h15M13 6l6 6-6 6"/>','沒做完不會消失','由你決定帶到今天，或留在那一天。')
  +row('<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 018 0v3"/>','只存在這支手機','沒有帳號，沒有廣告。換手機或刪除 App 前，記得先匯出。')
  +'</ul></div><div class="welcome-go">'+btn('welcomeStart','開始寫')+btn('welcomeImport','從備份匯入')+'</div>';
 document.body.append(page);screenEl.inert=true;
 const close=()=>{page.remove();screenEl.inert=false};
 listen('welcomeStart',()=>{close();input.focus()});
 listen('welcomeImport',()=>{close();openDataSheet();$('#importBtn')?.click()});
 $('#welcomeTitle').focus({preventScroll:true})
}
