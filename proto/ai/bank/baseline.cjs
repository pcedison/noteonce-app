// 不用 AI 的模糊搜尋得分，當成比較的底線。node bank/baseline.cjs [--rows]
require('../engine/dates.js');require('../engine/find.js');require('../engine/remind.js');require('../engine/make.js');require('./index.js');
const A=globalThis.NoteAI,bank=A.bank(require('./files.cjs'));
A.exam(bank,null).then(({summary,rows})=>{
 if(process.argv.includes('--rows'))for(const r of rows)console.log(r.right?'對':r.found?'有找到':'沒找到',r.id,r.q,'→',r.ids.slice(0,4).join(','),'標準',r.gold.join(','));
 console.log(JSON.stringify(summary,null,1));
 return A.makeExam(bank,null)
}).then(({summary})=>console.log('一句話建立提醒，不用 AI：'+JSON.stringify(summary)));
