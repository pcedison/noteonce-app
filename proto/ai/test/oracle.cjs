// 假設模型每次都答對，看程式這一段（找候選、算日期次數金額）會不會拖累。這不是模型成績。
module.exports=(A,bank)=>({async run({prompt,schema}){
 const q=/Question: (.*)/.exec(prompt)[1],item=bank.questions.find(x=>x.q===q);
 const gold=item.gold.map(id=>bank.notes[item.lang].find(n=>n.id===id).text.replace(/\s+/g,' ').slice(0,120));
 if(schema.name==='Search')return {words:[],state:'any',need:item.kind==='one'?'notes':item.kind==='set'||item.kind==='none'?'notes':item.kind};
 const picked=[];for(const l of prompt.split('\n')){const m=/^\[(\d+)\] .*?(?:done|not done): (.*)$/.exec(l);if(m&&gold.includes(m[2]))picked.push(+m[1])}
 return {notes:picked,answered:picked.length>0}
}});
