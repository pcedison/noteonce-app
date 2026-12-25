// Runs inline in the bundled WebView only. Never interpolate selected text into code.
(function initNoteOnceFiles(){
  const LIMIT=16*1024*1024, BLOCK=49152;
  let next=0,waiting=null,transfer=false,busyCheck=false;
  function send(o){window.ReactNativeWebView.postMessage(JSON.stringify({v:2,...o}))}
  function request(args) {
    return new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>{waiting=null;reject(Error('transport timeout'))},300000);
      waiting={id:args.id,index:args.index,accept:r=>{
        clearTimeout(timer);waiting=null;
        if(r.op==='error'||r.op==='limit')reject(Error(r.op));else resolve(r);
      }};
      try{send(args)}catch(e){clearTimeout(timer);waiting=null;reject(e)}
    });
  }
  window.r105Reply=r=>{
    if(waiting && r?.id===waiting.id && r.index===waiting.index)waiting.accept(r)
  };
  function encode(bytes){
    let binary='';
    for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192));
    return btoa(binary);
  }
  async function run(f) {
    if(transfer || busyCheck)throw Error('busy');
    transfer=true;
    try{return await f(++next)}
    catch(e){send({event:'io-error',limit:e?.message==='limit'});throw Error('無法核對檔案')}
    finally{transfer=false}
  }
  window.noteOnceFiles={
    save:(_name,text)=>run(async id=>{
      if(typeof text!=='string'||!text)throw Error('empty');
      const bytes=new TextEncoder().encode(text);
      if(bytes.length>LIMIT)throw Error('limit');
      for(let i=0;i<bytes.length;i+=BLOCK){
        const last=i+BLOCK>=bytes.length;
        const r=await request({op:'put',id,index:i/BLOCK,data:encode(bytes.subarray(i,i+BLOCK)),last});
        if(r.op==='canceled')return false;
        if(r.op!==(last?'saved':'next'))throw Error('sequence');
      }
      return true;
    }),
    pick:()=>run(async id=>{
      let output;
      for(let index=0;index<=Math.ceil(LIMIT/BLOCK);index++){
        const r=await request({op:index?'next':'pick',id,index});
        if(r.op==='canceled')return null;
        if(r.op!=='chunk'||!Number.isInteger(r.size)||r.size<0||r.size>LIMIT)throw Error('chunk');
        if(index===0)output=new Uint8Array(r.size);
        const raw=atob(r.data),start=index*BLOCK;
        if(output.length!==r.size||raw.length>BLOCK||(!r.last&&raw.length!==BLOCK))throw Error('size');
        for(let j=0;j<raw.length;j++)output[start+j]=raw.charCodeAt(j);
        if(r.last){
          if(start+raw.length!==r.size)throw Error('partial read');
          const text=new TextDecoder('utf-8',{fatal:true}).decode(output);
          // Confirm the exact input bytes even on devices ignoring the fatal flag.
          const encoded=new TextEncoder().encode(text);
          const offset=output[0]===239&&output[1]===187&&output[2]===191?3:0;
          if(output.length-offset!==encoded.length)throw Error('utf8');
          for(let j=0;j<encoded.length;j++)if(encoded[j]!==output[j+offset])throw Error('utf8');
          return text;
        }
      }
      throw Error('limit');
    })
  };
  function locked(){return transfer||sheetOpen||pendingImport||restoreBusy||pendingAdd||pendingMutation||drafts.size||
    input.value||submitting||composing||storageState!=='ready'}
  async function report(event,token=0) {
    if(busyCheck)return;
    busyCheck=true;
    try{
      if(storageState!=='ready'||(event==='review'&&(restoreBusy||submitting||pendingAdd||transfer))||(event==='reopen'&&locked()))throw Error('locked');
      const raw=localStorage.getItem(LS_KEY);
      if(!raw || raw!==baseline)throw Error('changed');
      const hash=await digest(raw);
      if(raw!==localStorage.getItem(LS_KEY)||raw!==baseline||(event==='reopen'&&locked()))throw Error('changed');
      const db=JSON.parse(raw);
      send({event,token,hash,count:Object.values(db.store).reduce((n,a)=>n+a.length,0),rules:db.routines.length,draft:!!(drafts.size||input.value||composing||pendingMutation)});
    }catch{send({event:event==='ready'?'unconfirmed':'blocked',token})}
    finally{busyCheck=false}
  }
  window.r105Route=(day,token)=>{
    // A return from injectJavaScript does not mean the destination was reached.
    let result='blocked';
    if(!transfer&&!busyCheck&&canChange()&&!pendingImport&&!sheetOpen&&!inZoom&&!inMonth&&!composing&&!imeGuard&&isValidKey(day)){
      window.openR105Day(day);
      if(dkey(current)===day)result='opened';
    }
    send({event:'dayRoute',token,result});
  };
  window.r105Reopen=token=>report('reopen',token);
  window.r105Review=token=>report('review',token);
  // 記事畫到螢幕上才通知，外殼淡出時才不會露出「載入中」。頁面不在前景時等不到下一格，所以另設期限。
  const painted=()=>new Promise(done=>{requestAnimationFrame(()=>requestAnimationFrame(done));setTimeout(done,300)});
  window.noteOnceReady.then(painted).then(()=>report('ready')).catch(()=>send({event:'unconfirmed'}));
})();
