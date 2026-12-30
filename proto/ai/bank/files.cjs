// 把題庫文字檔讀成一個物件，給 Node 與打包用。
const fs=require('node:fs'),path=require('node:path');
module.exports=Object.fromEntries(['notes.hant','notes.hans','notes.en','questions.hant','questions.hans','questions.en','reading','make.hant','make.hans','make.en'].map(n=>[n,fs.readFileSync(path.join(__dirname,n+'.txt'),'utf8')]));
