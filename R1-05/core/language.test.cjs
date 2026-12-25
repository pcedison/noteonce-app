// 外殼文字三種語言都要齊，語言判斷要對。用法：node --test R1-05/core/language.test.cjs
const test=require('node:test'),a=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const file=x=>fs.readFileSync(path.join(__dirname,x),'utf8');
function load(os,list,locale){
 const module={exports:{}};
 new Function('require','module','Intl',file('language.js'))(key=>key==='react-native'?{Platform:{OS:os},Settings:{get:()=>list}}:{html:key},module,
  {DateTimeFormat:()=>({resolvedOptions:()=>({locale})})});
 return module.exports
}
test('every shell sentence has all three languages, and none is left over',()=>{
 const {WORDS}=load('android',null,'en-US'),app='../NoteOnce-Expo-R105/';
 const said=new Set(['App.js','src/io.js','src/alerts.js','src/opening.js'].map(x=>file(app+x)).concat(file('top.js')).flatMap(x=>[...x.matchAll(/\bt\('([^'\n]*)'\)/g)].map(m=>JSON.parse('"'+m[1]+'"'))));
 a.deepEqual([...said].sort(),Object.keys(WORDS).sort());
 for(const [key,both] of Object.entries(WORDS)){
  a.equal(both.length,2,key);a.ok(both.every(x=>x.trim()),key);a.doesNotMatch(both[1],/[\u3000-\u303f\u4e00-\u9fff\uff00-\uffef]/,key)
 }
});
test('no Chinese sentence in the shell skips the table',()=>{
 for(const f of ['App.js','src/io.js','src/alerts.js','src/transport.js','src/copies.js'].map(x=>'../NoteOnce-Expo-R105/'+x).concat('top.js')){
  const code=file(f).replace(/\/\/ BEGIN OPTIONAL LAB[^]*?\/\/ END OPTIONAL LAB/g,'').replace(/(^|[\s;{}])\/\/.*$/gm,'$1').replace(/\bt\('[^'\n]*'\)/g,'');
  a.doesNotMatch(code,/.*[\u3000-\u303f\u4e00-\u9fff\uff00-\uffef].*/,f)
 }
});
test('the Simplified shell has no Traditional characters',()=>{
 // GB 2312 收錄的漢字。繁體字幾乎都不在裡面。
 const gb=new TextDecoder('gbk').decode(Uint8Array.from({length:72*94*2},(_,i)=>i%2?0xa1+(i>>1)%94:0xb0+Math.floor((i>>1)/94)));
 for(const [key,[text]] of Object.entries(load('android',null,'en-US').WORDS))a.deepEqual([...text].filter(c=>/[\u4e00-\u9fff]/.test(c)&&!gb.includes(c)),[],key);
});
test('language follows the phone, in the order the user set',()=>{
 const {pick}=load('android',null,'en-US');
 for(const [tags,want] of [[['zh-Hant-TW'],'hant'],[['zh-TW'],'hant'],[['zh_HK'],'hant'],[['zh-MO'],'hant'],[['yue-Hant-HK'],'hant'],[['zh-Hans-TW'],'hans'],[['zh-CN'],'hans'],[['zh-Hans-SG'],'hans'],[['zh'],'hans'],
  [['en-TW'],'en'],[['ja-JP'],'en'],[['fr','zh-Hant'],'hant'],[['ja','en-GB','zh-Hant'],'en'],[[],'en'],[[undefined],'en']])a.equal(pick(tags),want,String(tags));
});
test('iOS reads the list the system keeps for this app, Android the current locale',()=>{
 a.equal(load('ios',['zh-Hans-CN'],'en-US').pageHtml(),'./page.hans.json');
 a.equal(load('ios',undefined,'zh-Hant-TW').pageHtml(),'./r105.json');
 a.equal(load('android',null,'fr-FR').pageHtml(),'./page.en.json');
 a.equal(load('android',null,'zh-TW').t('取消前往'),'取消前往');
 a.equal(load('android',null,'zh-CN').t('重新載入'),'重新加载');
 a.equal(load('ios',['de-DE'],'zh-TW').t('重新載入'),'Reload');
});
