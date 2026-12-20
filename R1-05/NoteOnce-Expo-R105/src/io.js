const {LIMIT,sizeOfBase64}=require('./transport');
// Expo Go adapters are injected so their contracts can be checked without a device.
function makeIO({File,Directory,Paths,Picker,Share,Alert,notify,idle=async()=>{}}) {
  function choose(title,message,actions){
    return new Promise(resolve=>Alert.alert(title,message,[
      {text:'取消',style:'cancel',onPress:()=>resolve('cancel')},
      ...actions.map(([text,key])=>({text,onPress:()=>resolve(key)}))
    ],{cancelable:true,onDismiss:()=>resolve('cancel')}));
  }
  async function pick(){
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
  async function checkWrite(file,b64) {
    await file.write(b64,{encoding:'base64'});
    if(await file.base64()!==b64)throw Error('verify');
  }
  async function save(b64) {
    if(!sizeOfBase64(b64))throw Error('empty');
    const mode=await choose('儲存虛構備份','請選手機內的測試資料夾。檔案為明文，請勿選用雲端或對外傳送。',[
      ['選擇資料夾','folder'],['系統分享面板','share']
    ]);
    if(mode==='cancel')return false;
    await idle(); // Allow the native action dialog to dismiss before opening a picker.
    // Never use a path supplied by the page. Each backup gets a distinct new file.
    const name='noteonce-R105-'+new Date().toISOString().replace(/[-:.]/g,'')+'-'+Math.random().toString(36).slice(2,7)+'.json';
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
      file.create({overwrite:false});
      await checkWrite(file,b64);
      await Share.shareAsync(file.uri,{mimeType:'application/json',UTI:'public.json',dialogTitle:'儲存到手機本機檔案'});
      await idle();
      // The OS resolves both cancellation and completion. Never infer a successful save.
      const verify=await choose('確認檔案已儲存','若已儲存，請選回剛才那份 JSON 比對內容。這一步只讀取，不會匯入。若沒有儲存，請點取消。',[
        ['選回檔案','verify']
      ]);
      if(verify!=='verify')return false;
      await idle();
      const actual=await pick();
      if(actual===null)return false;
      if(actual!==b64)throw Error('verify');
    }
    notify('檔案已逐位元核對');
    return true;
  }
  return {pick,save};
}
module.exports={makeIO};
