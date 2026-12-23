// BEGIN OPTIONAL LAB
import {requireOptionalNativeModule} from 'expo-modules-core';
import {queryPort,readCapability} from './src/query';
import {Linking} from 'react-native';
// END OPTIONAL LAB
import * as Notifications from './src/local-notifications';
import {Platform,BackHandler} from 'react-native';
import {scheduler,route} from './src/alerts';
const schedule=scheduler(Notifications,Platform.OS==='android');
import React, {useRef,useState,useEffect} from 'react';
import {Alert,AppState,Pressable,StyleSheet,View,Text,Keyboard} from 'react-native';
import {SafeAreaProvider,SafeAreaView,initialWindowMetrics} from 'react-native-safe-area-context';
import {WebView} from 'react-native-webview';
import {StatusBar} from 'expo-status-bar';
import {File,Directory,Paths} from 'expo-file-system';
import * as Picker from 'expo-document-picker';
import * as Share from 'expo-sharing';
import {transport,navigation,origin,CHARS} from './src/transport';
import {makeIO} from './src/io';
import {copyStore} from './src/copies';
const source={html:require('./src/r105.json').html,baseUrl:origin};
const check=r=>typeof r.hash==='string'&&/^[a-f0-9]{64}$/.test(r.hash)&&
  [r.count,r.rules].every(x=>Number.isSafeInteger(x)&&x>=0);
function reminder(response){
 const n=response?.notification, req=n?.request, day=route(req);
 if(!day)return null;
 return {day,key:JSON.stringify([req.identifier,day,req.content.data.when,n.date,response.actionIdentifier])};
}
function Host({previous,restart}){
 const web=useRef(null),port=useRef(null),copies=useRef(null),timer=useRef(null),alive=useRef(true);
// BEGIN OPTIONAL LAB
 const parser=useRef(null);
 if(!parser.current)parser.current=queryPort(
   ()=>requireOptionalNativeModule('NoteQuery'),
   (key,value)=>{if(alive.current)web.current?.injectJavaScript('window.noteOncePlan?.('+JSON.stringify(key)+','+JSON.stringify(value)+');true;')}
 );
// END OPTIONAL LAB
 const [status,setStatus]=useState('正在開啟測試庫');
 const [busy,setBusy]=useState(false),[loaded,setLoaded]=useState(false),[error,setError]=useState(false);
 const [checking,setChecking]=useState(false);
 const [launch]=useState(()=>Math.random().toString(36).slice(2,8).toUpperCase());
 const transitions=useRef(0),request=useRef(0),purpose=useRef(null);
 useEffect(()=>{
   let hidden=false;
   const sub=AppState.addEventListener('change',state=>{
     if(state==='background')hidden=true;
     if(state==='active'&&hidden){hidden=false;transitions.current++}
   });
   return ()=>sub.remove();
 },[]);
 function fail(){setStatus('記事頁未回應');setError(true)}
 useEffect(()=>{
   alive.current=true;
   const io=makeIO({File,Directory,Paths,Picker,Share,Alert,idle:()=>new Promise(ok=>setTimeout(ok,360)),notify:s=>{if(alive.current)setStatus(s)}});
   port.current=transport({io,busy:setBusy,send:js=>web.current?.injectJavaScript(js)});
   copies.current=copyStore({File,Directory,Paths,send:js=>web.current?.injectJavaScript(js)});
   return ()=>{alive.current=false;port.current?.dispose();copies.current?.dispose();clearTimeout(timer.current)};
 },[]);
 useEffect(()=>{
   if(loaded||error)return;
   const id=setTimeout(fail,25000);
   return ()=>clearTimeout(id);
 },[loaded,error]);
 function help(){
   Keyboard.dismiss();
   Alert.alert('v1.1.0-dev.1 實機驗收','只用虛構資料。每支手機各自儲存。\n\n1　先新增兩筆虛構記事，再至設定 → 驗收工具，按模擬寫入失敗，用注音輸入「記得寄文件」，選字後按 ＋。切換 App、鎖屏再返回，確認草稿還在。重試只按一次，成功按鈕即消失。\n\n2　到資料與備份匯出 JSON，存到手機本機。加一筆「只在本機」後選回檔案、預覽並取代。請勿選雲端或傳給他人，檔案上限 16 MiB。\n\n3　按「核對」抄下資料碼。確認無草稿後，完整關閉此測試 App，再重新開啟並比對。');
 }
 // Drafts are kept by the page. This is the last exit when the page cannot reach its storage.
 function offerReload(reason){
   Alert.alert('先保留目前的畫面',reason+'\n\n若重試一直沒有作用，可以重新載入記事頁。已存好的記事和草稿會保留，未存成的修改會取消。',[
     {text:'先保留',style:'cancel'},{text:'重新載入',onPress:()=>restart(null)}
   ]);
 }
 function requestCheck(event){
   if(busy||checking||!loaded||error||timer.current)return;
   Keyboard.dismiss();
   setChecking(true);
   purpose.current=event;
   const token=++request.current;
   timer.current=setTimeout(()=>{timer.current=null;purpose.current=null;setChecking(false);setStatus('無法核對，先保留畫面');if(event==='reopen')offerReload('記事頁沒有回應。')},10000);
   web.current?.injectJavaScript((event==='reopen'?'window.r105Reopen?.(':'window.r105Review?.(')+token+');true;');
 }
 function reopen(){requestCheck('reopen')}
// BEGIN OPTIONAL LAB
 const opened=useRef(false);
// END OPTIONAL LAB
 const routes=useRef([]),routeSerial=useRef(0),inFlight=useRef(null);
 const [waitingDay,setWaitingDay]=useState(false);
 useEffect(()=>()=>clearTimeout(inFlight.current?.timer),[]);
 function attemptDay(){
   const next=routes.current[0];
   if(!next||inFlight.current)return;
   setWaitingDay(false);
   const token=++routeSerial.current;
   const timer=setTimeout(()=>{
     if(inFlight.current?.token===token){inFlight.current=null;setWaitingDay(true)}
   },5000);
   inFlight.current={token,timer};
   web.current?.injectJavaScript('window.r105Route?.('+JSON.stringify(next.day)+','+token+');true;');
 }
 function finishDay(){
   const next=routes.current.shift();
   if(!next)return;
   setWaitingDay(false);
   // Expo exposes a single last response. Never dismiss a newer event.
   if(reminder(Notifications.getLastNotificationResponse())?.key===next.key)
     Notifications.clearLastNotificationResponse();
   attemptDay();
 }
 function visit(response){
   const next=reminder(response);
   if(!next||routes.current.some(item=>item.key===next.key))return;
   routes.current.push(next);
   if(routes.current.length===1)attemptDay();
 }
// BEGIN OPTIONAL LAB
 function openDay(day){
   if(!day)return;
   if(!loaded)return;
   web.current?.injectJavaScript('window.openR105Day?.('+JSON.stringify(day)+');true;')
 }
// END OPTIONAL LAB
 useEffect(()=>{
   if(!loaded)return;

   const events=Notifications.addNotificationResponseReceivedListener(visit);
   visit(Notifications.getLastNotificationResponse());
   let links;
// BEGIN OPTIONAL LAB
   const link=({url})=>{if(url==='noteonce-r110://today')openDay('today')};
   links=Linking.addEventListener('url',link);
   if(!opened.current)Linking.getInitialURL().then(url=>{if(alive.current)link({url})}).catch(()=>{});
   opened.current=true;
// END OPTIONAL LAB
   const back=Platform.OS==='android'?BackHandler.addEventListener('hardwareBackPress',()=>{
     if(!busy)web.current?.injectJavaScript('window.r105Back?.();true;');
     return true
   }):null;
   return ()=>{events.remove();links?.remove();back?.remove()}
 },[loaded,busy]);
 function receive({nativeEvent:{data}}){
   if(!alive.current||typeof data!=='string'||data.length>CHARS+256)return;
   let r;
   try{r=JSON.parse(data)}catch{return}
   if(r?.v!==2)return;
// BEGIN OPTIONAL LAB
   if(r.event==='queryStatus'){
     if(!loaded||!Number.isSafeInteger(r.serial))return;
     readCapability(()=>requireOptionalNativeModule('NoteQuery')).then(state=>{
       if(alive.current)web.current?.injectJavaScript('window.noteOnceCapability?.('+r.serial+','+JSON.stringify(state)+');true;')
     })
     return
   }
   if(r.event==='queryPlan'){if(loaded&&!busy)void parser.current(r);return}
// END OPTIONAL LAB
   if(r.event==='exitHome'){if(!busy&&Platform.OS==='android')BackHandler.exitApp();return}
   if(r.event==='alerts'){
     const tell=value=>{if(alive.current&&value!=='stale')web.current?.injectJavaScript('window.r105AlertResult?.('+JSON.stringify(value)+');true;')};
     schedule(r).then(tell,()=>tell('error'));return
   }
   if(r.copy){void copies.current?.handle(r);return}
   if(r.op){port.current?.handle(r);return}
   switch(r.event){
    case 'dayRoute':{
     if(!inFlight.current||inFlight.current.token!==r.token)return;
     clearTimeout(inFlight.current.timer);inFlight.current=null;
     if(r.result==='opened')finishDay();
     else setWaitingDay(true);
     return;
    }
    case 'ready':{
     if(!check(r))return;
     setLoaded(true);setError(false);
     if(!previous){setStatus('虛構資料 · 獨立測試庫');return}
     const same=previous.hash===r.hash&&previous.count===r.count&&previous.rules===r.rules;
     setStatus(same?'重開核對一致':'重開資料不同');
     Alert.alert(same?'重開核對一致':'重開資料不同',
       '重開後共 '+r.count+' 筆，'+r.rules+' 條規則。'+(same?'內容與設定摘要一致。':'請保留畫面，暫停操作。'));
     return;
    }
    case 'unconfirmed':
     setLoaded(true);setError(false);setStatus('暫時無法核對，請看記事頁');return;
    case 'blocked':case 'review':case 'reopen':{
     if(!timer.current||r.token!==request.current||(r.event!=='blocked'&&r.event!==purpose.current))return;
     const wanted=purpose.current;
     clearTimeout(timer.current);timer.current=null;purpose.current=null;setChecking(false);
     if(!busy&&r.event==='review'&&check(r)){
       Alert.alert('v1.1.0-dev.1 本機核對','啟動碼 '+launch+'　回到前景 '+transitions.current+' 次\n已存 '+r.count+' 筆，'+r.rules+' 條規則\n資料碼 '+r.hash.slice(0,16)+'\n\n'+(r.draft?'還有草稿，請勿關閉。':'資料碼只涵蓋已存內容和設定。')+'\n完整關閉此測試 App 再開啟後，核對同一份資料的筆數、原文及資料碼。');
       return;
     }
     if(busy||r.event!=='reopen'||!check(r)){
       const reason='請先關閉面板、處理草稿及待確認的寫入，再重開記事。';
       if(busy||wanted!=='reopen')Alert.alert('先保留目前的畫面',reason);else offerReload(reason);
       return;
     }
     restart({hash:r.hash,count:r.count,rules:r.rules});return;
    }
    case 'io-error':
     setStatus('檔案未確認');
     Alert.alert('檔案未確認',r.limit?'本實機驗收版只處理 16 MiB 以內的檔案。請保留原檔，改用電腦版。':
       '請檢查檔案、空間與資料夾權限。請使用本機的 UTF-8 JSON。若無法寫入資料夾，可另選系統分享面板。');return;
   }
 }
 // Keep the WebView mounted so it can finish opening or show storage recovery.
 const covered=!loaded||error;
 return <SafeAreaView style={s.safe}>
   <StatusBar style="dark"/>
   <View style={s.top}>
    <View style={s.heading}>
     <Text style={s.small} numberOfLines={1}>1.1 dev　{launch}</Text>
     <Text style={s.title} numberOfLines={1}>{busy?'正在核對檔案':checking?'正在核對摘要':status}</Text>
    </View>
    <Pressable accessibilityRole="button" onPress={help} disabled={busy||checking} style={s.button}>
     <Text maxFontSizeMultiplier={1.25} style={s.action}>說明</Text>
    </Pressable>
    <Pressable accessibilityRole="button" onPress={()=>requestCheck('review')} disabled={busy||checking||error||!loaded} style={s.button}>
     <Text maxFontSizeMultiplier={1.25} style={s.action}>核對</Text>
    </Pressable>
    <Pressable accessibilityRole="button" disabled={busy||checking||(!error&&!loaded)}
       onPress={error?()=>Alert.alert('重新載入？','已存好的記事和草稿會保留，未存成的修改會取消。',[
         {text:'取消',style:'cancel'},{text:'重新載入',onPress:()=>restart(null)}
       ]):reopen} style={[s.button,s.reopen,(busy||checking||(!error&&!loaded))&&s.dim]}>
     <Text maxFontSizeMultiplier={1.25} style={s.action}>{error?'重新載入':'重開記事'}</Text>
    </Pressable>
   </View>
   {waitingDay&&<View style={s.top}>
    <Text style={s.heading}>提醒待開啟，請先完成目前操作。</Text>
    <Pressable accessibilityRole="button" disabled={busy||checking} onPress={attemptDay} style={s.button}>
     <Text style={s.action}>前往提醒</Text>
    </Pressable>
    <Pressable accessibilityRole="button" onPress={finishDay} style={s.button}>
     <Text style={s.action}>取消前往</Text>
    </Pressable>
   </View>}
   <View style={s.page}>
     <WebView pointerEvents={covered?'none':'auto'} accessibilityElementsHidden={covered}
      importantForAccessibility={covered?'no-hide-descendants':'auto'} ref={web} source={source} onMessage={receive} originWhitelist={['*']} onShouldStartLoadWithRequest={navigation}
      domStorageEnabled javaScriptEnabled incognito={false} allowsLinkPreview={false} allowsBackForwardNavigationGestures={false}
      javaScriptCanOpenWindowsAutomatically={false} thirdPartyCookiesEnabled={false} mixedContentMode="never"
      allowFileAccess={false} allowUniversalAccessFromFileURLs={false} allowFileAccessFromFileURLs={false}
      automaticallyAdjustContentInsets={false} contentInsetAdjustmentBehavior="never" automaticallyAdjustKeyboardInsets={false}
      bounces={false} onError={fail} onRenderProcessGone={fail} onContentProcessDidTerminate={fail} style={s.web}/>
     {covered&&<View testID="startup-state" style={s.cover} accessible
        accessibilityRole={error?'alert':'progressbar'} accessibilityLiveRegion="polite"
        accessibilityLabel={error?'記事頁未回應。請按上方重新載入。':'正在開啟本機記事'}>
       <Text style={s.brand}>noteonce.</Text>
       <Text style={s.message}>{error?'記事頁未回應，請按上方「重新載入」。':'正在開啟本機記事…'}</Text>
     </View>}
   </View>
 </SafeAreaView>
}
export default function App(){
 const [load,setLoad]=useState({serial:0,previous:null});
 return <SafeAreaProvider initialMetrics={initialWindowMetrics}>
  <Host key={load.serial} previous={load.previous} restart={previous=>setLoad(old=>({serial:old.serial+1,previous}))}/>
 </SafeAreaProvider>
}
const s=StyleSheet.create({
 page:{flex:1},
 cover:{position:'absolute',top:0,left:0,right:0,bottom:0,alignItems:'center',
   justifyContent:'center',backgroundColor:'#eef3e9',padding:24},
 brand:{fontSize:32,fontWeight:'700',color:'#164331'},
 message:{fontSize:16,marginTop:12,textAlign:'center',color:'#365a48'},
 safe:{flex:1,backgroundColor:'#eef3e9'},web:{flex:1,backgroundColor:'transparent'},
 top:{flexDirection:'row',alignItems:'center',paddingHorizontal:9,paddingVertical:5,borderBottomWidth:StyleSheet.hairlineWidth,borderColor:'#bbcdbd'},
 heading:{flex:1,paddingLeft:3},small:{color:'#54725d',fontSize:10,fontWeight:'700',letterSpacing:1},
 title:{color:'#164331',fontSize:14,fontWeight:'600',marginTop:3},
 button:{minHeight:44,justifyContent:'center',alignItems:'center',paddingHorizontal:8},
 action:{color:'#1b583c',fontSize:15,fontWeight:'600'},reopen:{backgroundColor:'#dae8d5',borderRadius:13},dim:{opacity:.5}
});
