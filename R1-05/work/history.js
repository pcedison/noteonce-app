// 同一件事的上次、多久一次、下次。只讀資料，不改記事，也不連網。
// rows 是已經找好的 [日期, 記事]，rules 是同一件事的重複規則。畫面只負責把結果寫成字。
// 之後接上 AI 時用同一個結果：日期與次數一律由這裡算，AI 只負責聽懂問題。
// 這件事算在哪一天：確認過的購買與預約用自己的日期，其他用記事那一頁的日期。
function eventDay(page,n){
 const f=n.detail?.fact;
 return f?.kind==='buy'?f.at:f?.kind==='visit'?dkey(new Date(f.at)):page
}
function history(rows,rules,now){
 const day=dkey(now),done=[],open=[],plan=[];let hidden=0,changed=0;
 for(const [page,n] of rows){
  const f=n.detail?.fact;
  if(n.detail?.priv)hidden++;
  // 「取消預約牙醫」不是去看牙醫，也不是排好的事。不猜哪一則被取消，只請使用者看原文。
  else if(/取消|改期|作廢|cancel|reschedul/i.test(n.text))changed++;
  else if(f?.kind==='visit'&&Date.parse(f.at)>+now)plan.push(eventDay(page,n));
  else if(f?.kind==='buy')done.push(eventDay(page,n));
  else if(n.done){if(page<=day)done.push(page)}
  else (page<day?open:plan).push(page);
 }
 for(const r of rules)for(let i=1;i<=366;i++){
  const d=addDays(now,i);
  if(routineMatches(r,d)){plan.push(dkey(d));break}
 }
 // 一次都沒打勾的人，先照記下的日期算，畫面會說明。
 const basis=done.length||!open.length?'done':'written',all=basis==='done'?done:open;
 // 同一天做兩次算一次，否則間隔會變成 0 天。習慣會變，只看最近 10 次間隔，取中間那個，不受一次特別久影響。
 const days=[...new Set(all)].sort(),gaps=days.slice(1).map((d,i)=>diffDaysKey(d,days[i])),recent=gaps.slice(-10).sort((a,b)=>a-b),half=recent.length>>1;
 const every=recent.length?Math.round(recent.length%2?recent[half]:(recent[half-1]+recent[half])/2):null,last=days.at(-1)??null;
 // 已經排好的日期優先。沒有排的，至少三次才推估。
 const planned=plan.sort()[0],next=planned?{day:planned,basis:'planned'}:recent.length>1?{day:addDaysKey(last,every),basis:'estimated'}:null;
 return {today:day,basis,count:days.length,last,every,min:recent[0]??null,max:recent.at(-1)??null,next,sameDay:all.length>days.length,recentOnly:gaps.length>10,unticked:basis==='done'?open.length:0,hidden,changed};
}
// 鍵盤開著時畫面很矮，小卡只放三格，怎麼算的寫在清單最後，才不會把搜尋結果擠到鍵盤下面。
function historyCard(h){
 if(!h.last&&!h.next)return '';
 const date=k=>{const d=parseKey(k);return k===h.today?'今天':d.getFullYear()===parseKey(h.today).getFullYear()?fmtMD(d):fmtFull(d)};
 const cell=(name,value,note)=>'<div><p class="pk">'+name+'</p><p class="pv"><b>'+(value||'<span aria-hidden="true">—</span>')+'</b><small>'+note+'</small></p></div>';
 const ago=h.last?diffDaysKey(h.today,h.last):0,late=h.next?diffDaysKey(h.today,h.next.day):0;
 return '<div class="past">'+
  cell('上次',h.last&&date(h.last),!h.last?'還沒有':ago>1?ago+' 天前':ago?'昨天':'做過了')+
  cell('多久一次',h.every&&(h.every>1?'約 '+h.every+' 天':'每天'),!h.every?'兩次以上才算得出來':h.min===h.max?h.count>2?'每次都一樣':'只有兩次，僅供參考':h.min+'～'+h.max+' 天')+
  cell('下次',h.next&&date(h.next.day),!h.next?'三次以上才推估':h.next.basis==='planned'?late?'已經排好':'還沒做':late>1?'推估，已過 '+late+' 天':late===1?'推估，是昨天':'推估')+
  '</div>';
}
function historyNotes(h){
 if(!h.last&&!h.next)return '';
 const notes=[!h.count?'還沒有做完的紀錄。':'共 '+h.count+' 次，'+(h.basis==='done'?'照做完的記事算。':'都還沒打勾，先照記下的日期算。'),
  h.sameDay?'同一天算一次。':'',h.recentOnly?'間隔只看最近 10 次。':'',h.unticked?'另有 '+h.unticked+' 則沒打勾，沒算進去。':'',h.changed?'有取消或改期的紀錄，請核對原文。':'',h.hidden?'不含私人記事。':''];
 return '<p class="past-notes">'+notes.join('')+'</p>';
}
// 只打一個英文字母時幾乎每則都符合，沒有意義。
function searchHistory(match,q){
 if(!match.length||q.length<2&&/^[\x00-\x7f]$/.test(q))return null;
 return history(match,routines.filter(r=>r.text.toLowerCase().includes(q)),new Date());
}
