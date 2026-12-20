const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const hash=s=>crypto.createHash('sha256').update(s).digest('hex');
const read=f=>fs.readFileSync(path.join(__dirname,f),'utf8');
let html=read('trial.html');
const original=hash(html);
function change(find,replacement){
 if(html.split(find).length!==2)throw Error('ambiguous replacement '+find);
 html=html.replace(find,()=>replacement);
}
change("const LS_KEY = 'noteonce.r110.sandbox.20261220';","const LS_KEY = 'noteonce.r110.expo.device.20261220';");
if(html.includes('viewport-fit=cover'))change('viewport-fit=cover','viewport-fit=auto');
if(html.includes('<input id="noteInput"'))change('<input id="noteInput"','<input lang="zh-Hant-TW" id="noteInput"');
change('</script>',read('page-bridge.js')+'\n</script>');
if(html.includes('noteonce.v1')||html.includes('serviceWorker.register')||!html.includes('noteOnceFiles.pick')||!html.includes('noteOnceFiles.save'))throw Error('Check device isolation/adapter API');
const out=JSON.stringify({original,sha256:hash(html),html})+'\n';
if(process.argv.includes('--check')){
 if(read('../src/r105.json')!==out)throw Error('embedded source mismatch');
}else fs.writeFileSync(path.join(__dirname,'../src/r105.json'),out);
console.log('W1 offline HTML',original,'\nDevice HTML',hash(html));
