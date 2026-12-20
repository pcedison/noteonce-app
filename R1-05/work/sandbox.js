// Isolated, in-memory demonstrations only. No API, purchase or external tokens.
function consentLab(read,clock){
 let revision=0,session=null,ids=new Map(),refs=new Map(),version='',log=[];
 const amount=n=>n.detail?.fact?.kind==='buy'||/(?:[$¥￥€£＄]|新台幣|臺幣|台幣|費用|金額|元|塊|圓|美金|日幣|人民幣|TWD|NTD|USD|NT\s*\d|花了|價格)/i.test(n.text.normalize('NFKC'));
 const wipe=()=>{revision++;session=null;ids.clear();refs.clear();version=''};
 const rows=()=>Object.entries(read().store).flatMap(([d,ns])=>ns.map(n=>[d,n]));
 function grant(user,days=90,money=false){
  wipe();if(!['甲','乙'].includes(user)||![30,90,365].includes(days)||typeof money!=='boolean')throw Error('scope');
  const day=dkey(clock());session={user,days,money,day,expires:+clock()+900000};
  version=JSON.stringify(read());
  for(const [d,n] of rows()){
   const age=diffDaysKey(day,d);
   if(age>=0&&age<days&&!n.detail?.priv&&(money||!amount(n)))ids.set(n.id,crypto.randomUUID());
  }
  return {revision,count:ids.size}
 }
 function check(user,rev){
  if(!session||session.user!==user||rev!==revision)throw Error('expired');
  if(+clock()>=session.expires||session.day!==dkey(clock())||version!==JSON.stringify(read())){wipe();throw Error('changed')}
 }
 async function query(user,rev,keyword,pause=Promise.resolve()){
  check(user,rev);
  if(typeof keyword!=='string'||keyword.trim().length<2||keyword.length>40)throw Error('query');
  const selected=rows().filter(([,n])=>ids.has(n.id)&&n.text.includes(keyword)).slice(0,5);
  await pause;check(user,rev);
  const result=selected.map(([d,n])=>{
   const token=ids.get(n.id);refs.set(token,n.id);
   return {token,date:d,...(session.money&&n.detail?.fact?.kind==='buy'?{transaction:n.detail.fact.at,amount:n.detail.fact.amount??null}:{})}
  });
  log.push({at:+clock(),revision,count:result.length});log=log.slice(-10);
  return result
 }
 return {grant,query,revoke:wipe,reference(user,rev,token){check(user,rev);if(!refs.has(token))throw Error('invalid');return true},audit:()=>structuredClone(log),size:()=>ids.size}
}
function storeLab(){
 const owned=new Set(),seen=new Set();
 let pro=false;
 return {apply(status,id){
  if(status==='reinstall'){pro=false;return pro}
  if(status==='restore')pro=owned.has('test');
  if(status==='success'&&id&&!seen.has(id)){seen.add(id);owned.add('test');pro=true}
  return pro
 },get active(){return pro},get transactions(){return seen.size}}
}
const fakeService=consentLab(snapshot,()=>new Date()),fakePurchase=storeLab();
function experiments(){
 panel('隔離驗收','<p>僅使用虛構資料。未連接外部帳戶、模型與商店。離開頁面後不保留權限。</p>'+btn('scopes','權限與撤銷 · 本機模擬')+btn('shop','購買與恢復 · 本機模擬')+btn('entry','模擬從小工具回今天'),config104);
 listen('scopes',accessDemo);listen('shop',purchaseDemo);listen('entry',()=>{closeSheet();window.openR105Day('today')})
}
function accessDemo(){
 panel('模擬唯讀查詢','<p>不傳出裝置。只回傳筆數，不顯示原文。排除私人、未來及未獲授權的金額。資料變更即失效。</p><label>可查天數 <select id="period"><option>30</option><option selected>90</option><option>365</option></select></label><label class="xline">允許金額 <input type="checkbox" id="money"></label>'+btn('grant','套用本機測試權限')+'<label>查詢 <input id="term" maxlength="40" placeholder="至少兩字"></label>'+btn('lookup','查詢筆數')+btn('revoke','撤銷並清除索引')+'<p id="result" class="brief" role="status">尚未授權</p>',experiments);
 const message=$('#result');let rev;
 function revoke(){fakeService.revoke();message.textContent='已撤銷，索引已清除。'}
 $('#period').onchange=$('#money').onchange=revoke;
 listen('grant',()=>{const g=fakeService.grant('甲',+$('#period').value,$('#money').checked);rev=g.revision;message.textContent='允許 '+g.count+' 筆，最長 15 分鐘。'});
 listen('lookup',async()=>{try{const rows=await fakeService.query('甲',rev,$('#term').value);message.textContent=rows.length?'本次回傳 '+rows.length+' 筆（上限五筆）':'授權範圍內無結果。'}catch{message.textContent='請核對關鍵字並重新授權。'}});
 listen('revoke',revoke)
}
function purchaseDemo(){
 panel('模擬交易','<p>純本機流程，不會扣款。模擬權益只用於此畫面，基本記事、搜尋與匯出不受限制。</p><div class="choices">'+['取消','失敗','離線','成功','模擬重裝','恢復'].map((v,i)=>btn('testBuy'+i,v)).join('')+'</div><p id="buyState" class="brief" role="status"></p>',experiments);
 function show(){$('#buyState').textContent=(fakePurchase.active?'模擬已解鎖':'模擬未解鎖')+' · '+fakePurchase.transactions+' 筆測試交易'}
 ;['cancel','failure','offline','success','reinstall','restore'].forEach((v,i)=>listen('testBuy'+i,()=>{fakePurchase.apply(v,'fictional');show()}));show()
}
