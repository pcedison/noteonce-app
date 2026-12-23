// 以真實檔案模擬宿主用到的檔案介面。介面與 expo-file-system 的 File／Directory／Paths 相同，不代表原生已執行。
// 直接執行時逐行接收頁面訊息、逐行回覆，供 ci/native_copy.py 使用正式的 src/copies.js。
const fs=require('node:fs'),path=require('node:path');
function disk(root,faults={}){
 const at=parts=>path.join(...parts.map(p=>typeof p==='string'?p:p.uri));
 class Item{
  constructor(...parts){this.uri=at(parts)}
  get name(){return path.basename(this.uri)}
  get exists(){return fs.existsSync(this.uri)}
 }
 class File extends Item{
  get size(){return this.exists?fs.statSync(this.uri).size:0}
  create({overwrite=false}={}){fs.writeFileSync(this.uri,'',{flag:overwrite?'w':'wx'})}
  async write(text,{encoding}={}){
   const bytes=Buffer.from(text,encoding);
   if(faults.torn){fs.writeFileSync(this.uri,bytes.subarray(0,faults.torn));throw Error('no space')}
   fs.writeFileSync(this.uri,bytes)
  }
  async base64(){return fs.readFileSync(this.uri).toString('base64')}
  delete(){fs.unlinkSync(this.uri)}
 }
 class Directory extends Item{
  create({intermediates=false,idempotent=false}={}){if(!(idempotent&&this.exists))fs.mkdirSync(this.uri,{recursive:intermediates})}
  list(){
   if(faults.list)throw Error('denied');
   return fs.readdirSync(this.uri,{withFileTypes:true}).map(x=>new(x.isDirectory()?Directory:File)(this.uri,x.name))
  }
 }
 return {File,Directory,Paths:{document:new Directory(root)}}
}
module.exports={disk};
if(require.main===module){
 const [module_,root]=process.argv.slice(2),faults={};
 let out=[];
 const port=require(path.resolve(module_)).copyStore({...disk(root,faults),send:js=>out.push(js)});
 let turn=Promise.resolve();
 require('node:readline').createInterface({input:process.stdin}).on('line',line=>{
  turn=turn.then(async()=>{
   const message=JSON.parse(line);
   if(message.faults){for(const k in faults)delete faults[k];Object.assign(faults,message.faults)}
   else await port.handle(message);
   process.stdout.write(JSON.stringify(out)+'\n');out=[]
  })
 })
}
