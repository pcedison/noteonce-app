function search104(){
 panel('搜尋','<input id="query104" type="search" aria-label="搜尋原文" placeholder="輸入關鍵字"><div class="choices">'+btn('range0','全部')+btn('range30','近 30 天')+btn('range90','近 90 天')+'</div>'+btn('ask104','問一句 · 本機搜尋')+'<div id="devicePanel" hidden><small id="deviceStatus" role="status"></small>'+btn('deviceAsk','用裝置 AI 理解問題')+'<p id="aiState" role="status"></p></div><div id="hits104"></div>');
 let range=0,asking=false,rawPlan=null,accepted=null,review=null,cancelled=null,revision=0,modelTried=false;
 const field=$('#query104'),badge=$('#aiState'),run=$('#deviceAsk');
 run.hidden=true;
 const question=()=>field.value.trim();
 const binding=()=>JSON.stringify([question(),range,deviceEnabled(),dkey(new Date())]);
 let context=binding();
 activeQueryContext=()=>{
  if(!field.isConnected||!sheetOpen){activeQueryContext=null;return;}
  if(binding()!==context)draw(true);
 };
 function resetPlan(){
  cancelDeviceQuery();rawPlan=null;accepted=null;review=null;cancelled=null;modelTried=false;revision++;
  context=binding();run.disabled=false;
  if(!window.ReactNativeWebView||!deviceEnabled())run.hidden=true;
 }
 function blockedText(reason){
  if(reason==='user-cancelled')return '已取消主題確認。可修改問題，或回一般搜尋。';
  if(reason==='invalid-question')return '請輸入一個要查的問題。';
  if(reason==='invalid-range')return '請重新選擇查詢範圍。';
  if(/date|visit-order/.test(reason))return '這個時間條件目前無法可靠核對，這次不核算。請改用今天、本週、上月或今年等單一範圍。';
  if(/compound|negative|exclusion/.test(reason))return '一次只查一個主題；否定、排除或複合條件請改寫，或回一般搜尋。';
  if(reason==='unsupported-condition')return '這個附加條件目前無法可靠核對，這次不核算。請改寫問題，或回一般搜尋。';
  if(reason==='intent-conflict')return '目前無法確認要查哪一種紀錄，這次不核算。請把購買、預約或記事寫清楚。';
  return '目前無法可靠判斷完整主題，這次不核算。可用引號標出完整名稱，或回一般搜尋。';
 }
 function decision(){
  if(cancelled===context)return {mode:'blocked',reason:'user-cancelled'};
  if(accepted&&accepted.context===context&&accepted.revision===revision)return {mode:'direct',source:accepted.spec.source,spec:accepted.spec};
  return assessQuery(question(),rawPlan,range);
 }
 function updateBadge(result){
  if(activeQuery){badge.textContent='正在確認裝置模型並分析問題…';return;}
  if(result.spec?.source==='confirmed'){badge.textContent='已依你選的完整主題查詢，請核對下方原文。';return;}
  if(modelTried){
   badge.textContent=result.mode==='direct'&&result.source==='model'?'依裝置理解核對提問；答案與金額由本機記事計算。':result.mode==='confirm'?'裝置理解仍需核對完整主題，確認前不會核算。':'裝置未能完整判讀，僅保留可核對的本機規則結果。';
  }else badge.textContent=window.ReactNativeWebView?'只在本機分析問題，不傳記事。裝置 AI 需先在設定允許。':'目前使用本機規則；不會自動使用外部模型。';
 }
 function reviewHTML(result){
  review={context,revision,question:question(),raw:rawPlan,range,candidates:result.candidates};
  const example=result.candidates[0]&&confirmQuery(review.question,review.raw,result.candidates[0].topic,range).spec;
  const action={buy:'已確認的購買紀錄',visit:'未來最近一筆預約',remind:'排定的提醒紀錄',text:'記事原文'}[example?.intent]||'本機記事';
  const scope=[example?.period||'不限提問日期',example?.limit?'近 '+example.limit+' 天':'全部搜尋範圍'].join(' · ');
  return '<section id="topicReview" aria-labelledby="topicReviewHeading"><h4 id="topicReviewHeading">確認完整主題</h4><p>主題可能有不同解讀。選一個完整詞再查詢，也可以取消。若名稱沒列出，請用引號標出完整名稱。</p><small>'+esc(action+' · '+scope)+'</small><div class="choices">'+result.candidates.map((c,i)=>'<button type="button" class="xbtn" data-query-topic="'+i+'">查「'+esc(c.topic)+'」</button>').join('')+'</div>'+btn('cancelTopic','取消')+'</section>';
 }
 function bindReview(){
  const offer=review;
  if(!offer)return;
  function current(button){
   return button.isConnected&&field.isConnected&&sheetOpen&&asking&&review===offer&&revision===offer.revision&&binding()===offer.context;
  }
  for(const button of sheet.querySelectorAll('[data-query-topic]'))button.onclick=()=>{
   if(!current(button))return;
   const chosen=offer.candidates[Number(button.dataset.queryTopic)];
   if(!chosen)return;
   const checked=confirmQuery(offer.question,offer.raw,chosen.topic,offer.range);
   if(checked.mode!=='direct'||!checked.spec){review=null;badge.textContent=blockedText(checked.reason);draw();return;}
   cancelDeviceQuery();accepted={spec:checked.spec,context:offer.context,revision};review=null;cancelled=null;draw(true);
  };
  const cancel=$('#cancelTopic');
  if(cancel)cancel.onclick=()=>{
   if(!current(cancel))return;
   cancelDeviceQuery();accepted=null;review=null;cancelled=context;draw(true);
  };
 }
 listen('deviceAsk',()=>{
  const q=question();
  if(!q||!asking||run.disabled||!deviceEnabled()||!window.ReactNativeWebView)return;
  resetPlan();draw(true);modelTried=true;run.disabled=true;badge.textContent='正在確認裝置模型並分析問題…';
  const requested=revision,requestedContext=context;
  deviceQuery(q,raw=>{
   if(!asking||!field.isConnected||!sheetOpen||revision!==requested||binding()!==requestedContext)return;
   rawPlan=raw;accepted=null;review=null;cancelled=null;run.disabled=false;draw(true);
  });
 });
 listen('ask104',()=>{
  asking=!asking;
  if(asking){run.hidden=true;checkDeviceCapability();}
  $('#ask104').textContent=asking?'問一句 · 排除私人記事 · 回一般搜尋':'問一句 · 本機搜尋';
  draw();
 });
 function draw(keep=false){
  if(keep!==true||binding()!==context)resetPlan();
  $('#devicePanel').hidden=!asking;run.disabled=!question()||!!activeQuery;review=null;
  const q=question().toLowerCase(),match=[];
  if(q&&!asking)for(const d of Object.keys(store).sort().reverse()){
   const age=diffDaysKey(dkey(today),d);if(range&&(age>=range||age<0))continue;
   for(const n of store[d])if(n.text.toLowerCase().includes(q))match.push([d,n]);
  }
  for(const r of [0,30,90])$('#range'+r).setAttribute('aria-pressed',String(range===r));
  $('#hits104').innerHTML=q?'<p>'+match.length+' 筆'+(match.length>100?'，顯示最近 100 筆':'')+'</p>'+match.slice(0,100).map(([d,n])=>'<button class="xbtn" data-hit="'+d+'" data-source="'+n.id+'">'+d+'　'+hlMatch(n.text,q)+'</button>').join(''):'<p>搜尋本機記事，選擇結果回到原日。</p>';
  if(asking&&q){
   const result=decision();
   const ans=result.mode==='direct'?answerQuerySpec(result.spec,Object.entries(store).flatMap(([d,ns])=>ns.map(n=>[d,n])),new Date()):{label:result.mode==='confirm'?'先確認完整主題，這次尚未核算。':blockedText(result.reason),valid:[],other:[],pending:false,answerComputed:false};
   const group=rows=>rows.slice(0,100).map(([d,n])=>'<button class="xbtn" data-hit="'+d+'" data-source="'+n.id+'">'+d+'　'+esc(n.text)+'</button>').join('');
   $('#hits104').innerHTML='<p>僅核算編輯頁確認的事件。模型不能改記事；請核對原文。</p><div role="status" class="brief" id="queryResult">'+esc(ans.label)+'</div>'+group(ans.valid)+(ans.other.length?'<h4>未採用的原文</h4>'+group(ans.other):'')+(Math.max(ans.valid.length,ans.other.length)>100?'<p>各組只顯示前 100 筆，核算包含全部符合項目。</p>':'');
   if(result.mode==='confirm')$('#hits104').insertAdjacentHTML('beforeend',reviewHTML(result));
   if(ans.pending){
    const eligible=ans.valid.filter(([k,n])=>k===dkey(new Date())&&!n.rid&&!n.done&&!n.detail?.priv);
    if(eligible.length&&eligible.length<=100){$('#hits104').insertAdjacentHTML('afterbegin',btn('reviewToday','整理今天的非週期待辦 · '+eligible.length+' 筆'));listen('reviewToday',()=>organize(false,eligible));}
   }
   updateBadge(result);bindReview();
  }
  for(const el of sheet.querySelectorAll('[data-hit]'))el.onclick=()=>{
   const f=findNote(+el.dataset.source);if(!f||f.k!==el.dataset.hit||asking&&f.note.detail?.priv)return;
   if(!asking){closeSheet();gotoDate(parseKey(f.k),true);return;}
   const detail=f.note.detail||{};
   panel('原文與時間線','<p>'+esc(f.note.text)+'</p><p>記事日期 '+f.k+'</p><p>寫下 '+(when(detail.created)||'未知')+'</p><p>提醒紀錄 '+(when(detail.remind)||'無')+' · 送達未知</p><p>完成 '+(when(detail.doneAt)||(f.note.done?'已勾，時間未知':'未勾選'))+'</p>'+btn('goSource','回原日'),search104);
   listen('goSource',()=>{closeSheet();gotoDate(parseKey(f.k),true);});
  };
 }
 for(const r of [0,30,90])listen('range'+r,()=>{range=r;draw();});
 field.oninput=draw;draw();field.focus();
}
