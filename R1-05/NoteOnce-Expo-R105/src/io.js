const {LIMIT,sizeOfBase64}=require('./transport');
const {t}=require('./language');
// 匯出與匯入會在暫存空間留下沒有加密的檔案，要自己收。
// 選進來的副本讀完就刪。分享出去的檔案，別的 App 可能過一陣子才讀，所以選回比對相同才立刻刪，
// 其餘等超過一小時，下次開啟或回到 App 時再刪。
const SENT=/^noteonce-(\d{4})(\d\d)(\d\d)T(\d\d)(\d\d)(\d\d)(\d{3})Z-[a-z0-9]*\.json$/,HOUR=60*60*1000;
// 選檔或分享的畫面還開著時一律不清。記事頁重新載入也不會歸零。
let working=0;
const during=work=>async(...args)=>{working++;try{return await work(...args)}finally{working--}};
// Expo Go adapters are injected so their contracts can be checked without a device.
function makeIO({File,Directory,Paths,Picker,Share,Alert,notify,idle=async()=>{},now=()=>Date.now()}) {
  // 刪不掉不影響記事，下次開啟時會再試。
  function remove(file){try{file.delete()}catch{}}
  function listed(folder){try{return folder.exists?folder.list():[]}catch{return []}}
  function forgetPicked(){
    try{
      // 只清這兩個專放選檔副本的資料夾，不碰使用者的原檔。第二個是 iOS 選檔畫面自己多留的一份。
      for(const file of listed(new Directory(Paths.cache,'DocumentPicker')))remove(file);
      const home=/^(file:\/\/.*\/)Library\/Caches\/?$/.exec(Paths.cache.uri);
      if(home)for(const folder of listed(new Directory(home[1]+'tmp')))
        if(/-Inbox$/.test(folder.name))for(const file of listed(folder))remove(file);
    }catch{}
  }
  function tidy(){
    if(working)return;
    forgetPicked();
    try{
      for(const file of listed(Paths.cache)){
        const m=SENT.exec(file.name);
        // 時鐘往回調過的檔案也算過期。
        if(m&&Math.abs(now()-Date.UTC(m[1],m[2]-1,m[3],m[4],m[5],m[6],m[7]))>HOUR)remove(file);
      }
    }catch{}
  }
  function choose(title,message,actions){
    return new Promise(resolve=>Alert.alert(title,message,[
      {text:t('取消'),style:'cancel',onPress:()=>resolve('cancel')},
      ...actions.map(([text,key])=>({text,onPress:()=>resolve(key)}))
    ],{cancelable:true,onDismiss:()=>resolve('cancel')}));
  }
  async function read(){
    const selected=await Picker.getDocumentAsync({
      multiple:false, type:['application/json','text/plain','application/octet-stream'],copyToCacheDirectory:true
    });
    if(selected.canceled)return null;
    if(selected.assets?.length!==1)throw Error('picker');
    const asset=selected.assets[0];
    if(!/^file:\/\//.test(asset.uri))throw Error('local file');
    const file=new File(asset.uri);
    if(asset.size>LIMIT||file.size>LIMIT)throw Error('limit');
    const contents=await file.base64();
    const actual=sizeOfBase64(contents);
    if(Number.isSafeInteger(asset.size)&&asset.size!==actual)throw Error('partial file');
    if(file.size!==actual)throw Error('partial file');
    return contents;
  }
  // 讀完、取消或失敗都不留副本。
  const pick=during(()=>read().finally(forgetPicked));
  async function checkWrite(file,b64) {
    await file.write(b64,{encoding:'base64'});
    if(await file.base64()!==b64)throw Error('verify');
  }
  async function save(b64) {
    if(!sizeOfBase64(b64))throw Error('empty');
    const mode=await choose(t('儲存備份'),t('檔案沒有加密，打開就能讀到全部記事，包含標為私人的內容。請存放在只有你能存取的地方。'),[
      [t('選擇資料夾'),'folder'],[t('系統分享面板'),'share']
    ]);
    if(mode==='cancel')return false;
    await idle(); // Allow the native action dialog to dismiss before opening a picker.
    // Never use a path supplied by the page. Each backup gets a distinct new file.
    const name='noteonce-'+new Date().toISOString().replace(/[-:.]/g,'')+'-'+Math.random().toString(36).slice(2,7)+'.json';
    if(mode==='folder'){
      let folder;
      try{folder=await Directory.pickDirectoryAsync()}
      catch(err){if(/cancel/i.test(String(err?.code)+' '+String(err?.message)))return false;throw err}
      if(!folder)return false;
      const file=folder.createFile(name,'application/json');
      await checkWrite(file,b64);
    }else{
      if(!await Share.isAvailableAsync())throw Error('share');
      const file=new File(Paths.cache,name);
      try{
        file.create({overwrite:false});
        await checkWrite(file,b64);
      }catch(err){remove(file);throw err}
      await Share.shareAsync(file.uri,{mimeType:'application/json',UTI:'public.json',dialogTitle:t('儲存備份')});
      await idle();
      // The OS resolves both cancellation and completion. Never infer a successful save.
      const verify=await choose(t('確認檔案已儲存'),t('若已儲存，請選回剛才那份 JSON 比對內容。這一步只讀取，不會匯入。若沒有儲存，請點取消。'),[
        [t('選回檔案'),'verify']
      ]);
      if(verify!=='verify')return false;
      await idle();
      const actual=await pick();
      if(actual===null)return false;
      if(actual!==b64)throw Error('verify');
      remove(file);
    }
    notify(t('檔案已逐位元核對'));
    return true;
  }
  return {pick,save:during(save),tidy};
}
module.exports={makeIO};
