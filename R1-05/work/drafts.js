// 網頁儲存區過幾秒才真的寫進手機。這幾秒內 App 被強制關閉，剛寫的草稿會少字，甚至整段不見。
// 所以另存一份到寫完才回報的資料庫。兩份都帶流水號，重開時用較新的那份。記事庫與備份格式不變。
const DRAFT_TURN = DRAFT_KEY + '.turn';
let draftTurn = 0, draftQueued = false, draftReady = Promise.resolve(), draftSaved = draftReady;
const draftBase = new Map(), draftEdited = new Set();
const draftRows = () => [...drafts].map(([day,x]) => [day,x.value,x.start,x.end,x.at]);
function draftCopy(value) {
  return new Promise((resolve,reject) => {
    const open = indexedDB.open(DRAFT_KEY,1);
    open.onupgradeneeded = () => open.result.createObjectStore('drafts');
    let late = false;
    open.onerror = open.onblocked = () => { late = true; reject(Error('storage')); };
    open.onsuccess = () => {
      const db = open.result;
      if (late) { db.close(); return; }
      try {
        const tx = db.transaction('drafts',value ? 'readwrite' : 'readonly',value ? {durability:'strict'} : undefined);
        const table = tx.objectStore('drafts'), request = value ? table.put(value,'local') : table.get('local');
        tx.oncomplete = () => resolve(request.result);
        tx.onabort = () => reject(Error('storage'));
      } catch (error) { reject(error); } finally { db.close(); }
    };
  });
}
function saveDrafts() {
  const rows = draftRows();
  draftTurn++;
  try {
    if (rows.length) localStorage.setItem(DRAFT_KEY,JSON.stringify(rows));
    else if (localStorage.getItem(DRAFT_KEY) !== null) localStorage.removeItem(DRAFT_KEY);
    localStorage.setItem(DRAFT_TURN,String(draftTurn));
  } catch { /* 空間不足時仍保留在畫面 */ }
  // 一次只寫一份。還沒輪到的合併成一次，輪到時寫當下最新的內容。
  if (draftQueued) return;
  draftQueued = true;
  draftSaved = draftSaved.then(() => { draftQueued = false; return draftCopy({turn:draftTurn,rows:draftRows()}); }).catch(() => {});
}
function readDrafts(rows) {
  const found = new Map();
  for (const [day,value,start,end,at] of rows || [])
    if (isValidKey(day) && typeof value === 'string' && value && !found.has(day))
      found.set(day,{value,start:+start||0,end:+end||0,direction:'none',failed:false,at});
  return found;
}
function loadDrafts() {
  try {
    for (const [day,x] of readDrafts(JSON.parse(localStorage.getItem(DRAFT_KEY)))) if (!drafts.has(day)) drafts.set(day,x);
    draftTurn = Math.max(0,Math.trunc(+localStorage.getItem(DRAFT_TURN)) || 0);
  } catch { /* 無法辨識的草稿不影響記事 */ }
  for (const [day,x] of drafts) draftBase.set(day,x.value);
  if (!input.value) restoreDraft();
  // 先讀完再開始寫，免得舊的蓋掉還沒讀到的。
  draftSaved = draftReady = recoverDrafts().catch(() => {});
}
// 只在剛開啟時執行一次。讀取的空檔裡已經打了字，就接在找回的草稿後面。
async function recoverDrafts() {
  const turn = draftTurn;
  let kept;
  try { kept = await draftCopy(); } catch { return; }
  if (!kept || !Number.isSafeInteger(kept.turn) || kept.turn <= turn || !Array.isArray(kept.rows)) return;
  // 選字或存檔途中不動輸入欄，做完再放回來。
  while (composing || submitting) await new Promise(done => setTimeout(done,50));
  let rows;
  try { rows = readDrafts(kept.rows); } catch { return; }
  const shown = input.value;
  for (const day of new Set([...drafts.keys(),...rows.keys(),...draftEdited])) {
    const base = draftBase.get(day) || '', now = drafts.get(day)?.value || '', old = rows.get(day);
    if (!draftEdited.has(day)) { if (old) drafts.set(day,old); else drafts.delete(day); }
    // 等待時已經送出，但找回的比送出前看到的還多：留著，不能跟著清掉。
    else if (old && !now) { if (old.value !== base) drafts.set(day,{...old,at:undefined}); }
    else if (old && now !== base && now.startsWith(base)) {
      const value = old.value + now.slice(base.length);
      drafts.set(day,{...old,value,start:value.length,end:value.length,at:undefined});
    }
  }
  draftTurn = Math.max(draftTurn,kept.turn);
  if ((drafts.get(dkey(current))?.value || '') !== shown) restoreDraft();
  saveDrafts();
  if (storageState === 'ready') dropSentDrafts();
  showStorage();
}
