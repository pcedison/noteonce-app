function mergePlan(old,data){
 const merged=structuredClone(old),all=everyRow(merged),byKey=new Map(all.filter(n=>n.detail?.key).map(n=>[n.detail.key,n])),byId=new Map(all.map(n=>[n.id,n]));
 const existing=new Map(old.routines.map(r=>[r.id,r])),reserved=new Set(everyRow(data).map(n=>n.id));
 let add=0,same=0,conflict=0,rules=0;
 const alloc=n=>{
  if(n.detail?.key||byId.has(n.id)){
   while(byId.has(merged.uid)||reserved.has(merged.uid))merged.uid++;
   n.id=merged.uid++;
  }
  byId.set(n.id,n);merged.uid=Math.max(merged.uid,n.id+1)
 };
 const canon=v=>JSON.stringify(v,(k,x)=>x&&typeof x==='object'&&!Array.isArray(x)?Object.fromEntries(Object.entries(x).sort(([a],[b])=>a.localeCompare(b))):x);
 const bundles=x=>{
  const m=new Map(x.routines.map(r=>[r.id,{rule:r,days:{}}]));
  for(const [d,rows] of Object.entries(x.store))for(const n of rows)if(n.rid)(m.get(n.rid).days[d]??=[]).push(n);
  return m
 };
 const a=bundles(old),b=bundles(data),added=new Map();
 const notesIn=x=>[...Object.values(x.days).flat(),...(x.rule.skips||[]).map(s=>s.note)];
 // 比較同一條規則時不看編號，合併過一次的備份再合併才不會變成衝突。
 const unnumbered=x=>{const y=structuredClone(x);for(const n of notesIn(y))n.id=0;return y};
 for(const [d,rows] of Object.entries(data.store))if(!rows.length)merged.store[d]??=[];
 for(const r of data.routines){
  if(existing.has(r.id)){
   if(canon(unnumbered(a.get(r.id)))!==canon(unnumbered(b.get(r.id))))conflict++;else same++;
   continue
  }
  const fresh=structuredClone(b.get(r.id)),notes=notesIn(fresh);
  if(notes.some(n=>byKey.has(n.detail?.key))){conflict++;continue}
  // 兩支手機各自編號，號碼相同不代表是同一則。撞號就換一個新的，不當成衝突。沒撞的照舊。
  for(const n of notes){if(byId.has(n.id))alloc(n);else{byId.set(n.id,n);merged.uid=Math.max(merged.uid,n.id+1)}}
  merged.routines.push(fresh.rule);added.set(r.id,fresh.days);rules++
 }
 for(const [day,rows] of Object.entries(data.store))for(const n of rows){
  if(n.rid){const item=added.get(n.rid)?.[day]?.shift();if(item){(merged.store[day]??=[]).push(item);add++}continue}
  const k=n.detail?.key,prev=k?byKey.get(k):byId.get(n.id);
  if(prev){
   if(merged.store[day]?.includes(prev)&&canon({...prev,id:0})===canon({...n,id:0}))same++;else conflict++;
  }else{
   const item=structuredClone(n);alloc(item);(merged.store[day]??=[]).push(item);add++;
  }
 }
 return {merged,add,same,conflict,rules}
}
function addMerge(data,old,plan){
 const {merged,add,same,conflict,rules}=mergePlan(old,data);
 const b=document.createElement('button');b.className='xbtn';b.id='merge104';
 b.textContent='合併預覽 · 新增 '+add+' 筆、'+rules+' 規則／相同 '+same+'／衝突 '+conflict;
 b.onclick=()=>{
  if(baseline!==plan.before)return;
  if(conflict){b.textContent='識別有衝突，未合併。請保留兩份原檔。';return}
  if(!add&&!rules){b.textContent='沒有新記事，不需合併';return}
  try{readLibrary(JSON.stringify(merged));previewBackup(merged);$('#merge104')?.remove();$('#importGo').textContent='確認合併';Object.assign(sheet.querySelector('.bkBody>p:last-child'),{className:'bkFacts',textContent:'目前的記事都會保留，只加入備份檔裡多出來的。合併前的內容會留作復原點。'});sheet.querySelector('h3').textContent='保留原庫，新增 '+add+' 筆、'+rules+' 條規則'}catch{backupError(new Error())}
 };
 $('#importGo').parentNode.before(b);
}
async function legacyImport(text){
 checkJSONKeys(text,true);
 const doc=JSON.parse(text),ios=doc?.schema===1,store={},ids=new Set();
 function need(v){if(!v)issue('舊檔有缺欄、重複識別或尚未支援的規則。已保留原庫。')}
 function keys(x,list){need(x&&typeof x==='object'&&!Array.isArray(x)&&Object.keys(x).every(k=>list.includes(k)))}
 keys(doc,ios?['schema','exportedAt','notes','routines']:['notes','theme']);
 need(Array.isArray(doc.notes)&&(ios?Array.isArray(doc.routines)&&Number.isFinite(Date.parse(doc.exportedAt)):['green','minimal','paper','newspaper'].includes(doc.theme)));
 const uuid=v=>typeof v==='string'&&/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(v);
 const rules=[],ruleIds=new Set();
 for(const r of doc.routines||[]){
  keys(r,['uuid','text','daysMask']);need(uuid(r.uuid)&&Number.isSafeInteger(r.daysMask)&&r.daysMask>0&&r.daysMask<128);
  const id=r.uuid.toLowerCase();need(!ruleIds.has(id));ruleIds.add(id);
  const freq=[0,1,2,3,4,5,6].filter(i=>r.daysMask&(1<<i));
  rules.push({id,text:r.text,freq:freq.length===7?'daily':freq.length===1?freq[0]:freq});
 }
 const rows=[...doc.notes];if(ios)rows.sort((a,b)=>a.order-b.order);
 let uid=1;
 for(const n of rows){
  keys(n,ios?['uuid','dayKey','order','text','done','rolled','rolledCount','routineUUID','createdAt','originalDayKey','parked']:['id','dayKey','text','done','rolledFrom','parked']);
  const raw=ios&&uuid(n.uuid)?n.uuid.toLowerCase():ios?null:n.id;
  need(typeof raw==='string'&&raw.trim()&&!ids.has(raw)&&isValidKey(n.dayKey));ids.add(raw);
  if(ios)need(/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(raw)&&Number.isSafeInteger(n.order)&&Number.isSafeInteger(n.rolledCount)&&n.rolledCount>=0&&typeof n.rolled==='boolean'&&/(Z|[+-]\d\d:\d\d)$/.test(n.createdAt));
  const hex=(await digest((ios?'I1/':'F1/')+raw)).slice(0,32);
  const m={key:hex.replace(/(.{8})(.{4})(.{4})(.{4})(.{12})/,'$1-$2-$3-$4-$5')};
  if(n.parked!=null)m.park=n.parked;
  if(ios){m.legacyCount=n.rolledCount;m.legacyOrder=n.order;}
  if(ios)m.created=new Date(n.createdAt).toISOString();
  if(n.originalDayKey!=null)m.orig=n.originalDayKey;
  const v={id:uid++,text:n.text,done:n.done,detail:m};
  if(ios&&n.routineUUID!=null){need(uuid(n.routineUUID)&&ruleIds.has(n.routineUUID.toLowerCase()));v.rid=n.routineUUID.toLowerCase()}
  if(ios){v.rolled=n.rolled;if(n.rolled&&n.originalDayKey&&n.originalDayKey<n.dayKey)v.rolledFrom=n.originalDayKey}else if(n.rolledFrom!=null){v.rolled=true;v.rolledFrom=n.rolledFrom}
  (store[n.dayKey]??=[]).push(v)
 }
 const d={uid,store,routines:rules,themePref:null,noteTheme:doc.theme||'green',hintShown:true,lastRollAsk:null};
 return asLibrary(parseBackup(JSON.stringify(buildExport(d,new Date().toISOString()))))
}
