// BEGIN OPTIONAL LAB
import {requireOptionalNativeModule} from 'expo-modules-core';
import {queryPort,readCapability} from './src/query';
// END OPTIONAL LAB
import * as Notifications from './src/local-notifications';
import {Platform,BackHandler} from 'react-native';
import {scheduler,route,whileOpen} from './src/alerts';
const schedule=scheduler(Notifications,Platform.OS==='android');
Notifications.setNotificationHandler(whileOpen);
import React, {useRef,useState,useEffect} from 'react';
import {Alert,AppState,Linking,Pressable,StyleSheet,View,Text,Keyboard,useColorScheme} from 'react-native';
import {SafeAreaProvider,SafeAreaView,initialWindowMetrics,useSafeAreaInsets} from 'react-native-safe-area-context';
import {WebView} from 'react-native-webview';
import {StatusBar} from 'expo-status-bar';
import {File,Directory,Paths} from 'expo-file-system';
import * as Picker from 'expo-document-picker';
import * as Share from 'expo-sharing';
import {transport,navigation,origin,CHARS} from './src/transport';
import {makeIO} from './src/io';
import {pageHtml,t} from './src/language';
import {copyStore} from './src/copies';
import {Top,words,follow} from './src/top';
import {Opening} from './src/opening';
// Android 的讀屏程式在網頁重新建立時持續讀取，WebView 常會漏送一部分內容，畫面正常但讀屏讀不到。
// 就緒後把畫面暫時移出再放回，網頁就會重新送出全部項目。這 0.12 秒按下去沒有反應，所以只在使用者沒有在操作時做：
// 正在打字、開著面板、正在存檔，或剛按過畫面，都先等。原本停在輸入欄的，放回後仍停在那裡。
const REREAD=`(()=>{let left=60,touched=0;
const touch=()=>{touched=Date.now()};document.addEventListener('pointerdown',touch,true);
const go=()=>{const held=document.activeElement;
const typing=held&&held.value&&/^(text|textarea|search|number)$/.test(held.type);
if(typing||document.querySelector('.sheet.open')||document.querySelector('#dayView.locked')||Date.now()-touched<1200){if(--left)setTimeout(go,typing?2000:700);return}
document.removeEventListener('pointerdown',touch,true);
const parts=[...document.body.children].filter(e=>!e.inert&&!/^(SCRIPT|STYLE)$/.test(e.tagName));
parts.forEach(e=>{e.inert=true});
setTimeout(()=>{parts.forEach(e=>{e.inert=false});if(held&&held!==document.body)held.focus({preventScroll:true})},120)};
setTimeout(go,1500)})();true;`;
let loads=0;
const check=r=>typeof r.hash==='string'&&/^[a-f0-9]{64}$/.test(r.hash)&&
  [r.count,r.rules].every(x=>Number.isSafeInteger(x)&&x>=0);
function reminder(response){
 const n=response?.notification, req=n?.request, day=route(req);
 if(!day)return null;
 return {day,key:JSON.stringify([req.identifier,day,req.content.data.when,n.date,response.actionIdentifier])};
}
function Host({previous,again,restart,recover}){
 const web=useRef(null),port=useRef(null),copies=useRef(null),files=useRef(null),timer=useRef(null),alive=useRef(true);
// BEGIN OPTIONAL LAB
 const parser=useRef(null);
 if(!parser.current)parser.current=queryPort(
   ()=>requireOptionalNativeModule('NoteQuery'),
   (key,value)=>{if(alive.current)web.current?.injectJavaScript('window.noteOncePlan?.('+JSON.stringify(key)+','+JSON.stringify(value)+');true;')}
 );
// END OPTIONAL LAB
 const [source]=useState(()=>({html:pageHtml(),baseUrl:origin}));
 const [status,setStatus]=useState(words.opening);
 const [busy,setBusy]=useState(false),[loaded,setLoaded]=useState(false),[error,setError]=useState(false);
 const [checking,setChecking]=useState(false);
 const [stuck,setStuck]=useState(false),[look,setLook]=useState(null);
 const [launch]=useState(()=>Math.random().toString(36).slice(2,8).toUpperCase());
 const transitions=useRef(0),request=useRef(0),purpose=useRef(null);
 useEffect(()=>{
   let hidden=false;
   const sub=AppState.addEventListener('change',state=>{
     if(state==='background')hidden=true;
     if(state==='active'&&hidden){hidden=false;transitions.current++;files.current?.tidy()}
   });
   return ()=>sub.remove();
 },[]);
 function fail(){setStatus(t('記事頁未回應'));setError(true)}
 // 系統常在背景收回網頁的程序。已存好的記事和草稿都在，直接重新載入。短時間內再次發生才停下來，由使用者決定。
 function gone(){if(!recover())fail()}
 useEffect(()=>{
   alive.current=true;
   const io=makeIO({File,Directory,Paths,Picker,Share,Alert,idle:()=>new Promise(ok=>setTimeout(ok,360)),notify:s=>{if(alive.current)setStatus(s)}});
   files.current=io;
   port.current=transport({io,busy:setBusy,send:js=>web.current?.injectJavaScript(js)});
   copies.current=copyStore({File,Directory,Paths,send:js=>web.current?.injectJavaScript(js)});
   return ()=>{alive.current=false;port.current?.dispose();copies.current?.dispose();clearTimeout(timer.current)};
 },[]);
 useEffect(()=>{
   if(loaded||error)return;
   const id=setTimeout(fail,25000);
   return ()=>clearTimeout(id);
 },[loaded,error]);
 useEffect(()=>{
   // 等記事頁打開後才清暫存檔，不拖慢啟動。
   if(loaded)files.current?.tidy();
   // 按返回離開再打開，網頁也是重新建立的，和被系統收回時一樣要再送一次。
   if(loaded&&(loads++||again)&&Platform.OS==='android')web.current?.injectJavaScript(REREAD);
 },[loaded]);
 function help(){
   Keyboard.dismiss();
   Alert.alert(...words.help);
 }
 // Drafts are kept by the page. This is the last exit when the page cannot reach its storage.
 function offerReload(reason){
   Alert.alert(t('先保留目前的畫面'),reason+t('\n\n若重試一直沒有作用，可以重新載入記事頁。已存好的記事和草稿會保留，未存成的修改會取消。'),[
     {text:t('先保留'),style:'cancel'},{text:t('重新載入'),onPress:()=>restart(null)}
   ]);
 }
 // Android 15 起內容一路延伸到螢幕底部，系統不再替鍵盤縮小畫面，輸入列會被鍵盤蓋住。
 // 量出實際重疊的高度再讓開。系統已經縮小畫面的機型，重疊是 0，不會重複讓。
 const page=useRef(null),[lift,setLift]=useState(0);
 useEffect(()=>{
   if(Platform.OS!=='android')return;
   const shown=Keyboard.addListener('keyboardDidShow',event=>page.current?.measureInWindow((x,y,width,height)=>{
     if(alive.current)setLift(Math.max(0,y+height-event.endCoordinates.screenY));
   }));
   const hidden=Keyboard.addListener('keyboardDidHide',()=>setLift(0));
   return ()=>{shown.remove();hidden.remove()};
 },[]);
 function askReload(){
   Alert.alert(t('重新載入？'),t('已存好的記事和草稿會保留，未存成的修改會取消。'),[
     {text:t('取消'),style:'cancel'},{text:t('重新載入'),onPress:()=>restart(null)}
   ]);
 }
 function requestCheck(event){
   if(busy||checking||!loaded||error||timer.current)return;
   Keyboard.dismiss();
   setChecking(true);
   purpose.current=event;
   const token=++request.current;
   timer.current=setTimeout(()=>{timer.current=null;purpose.current=null;setChecking(false);setStatus(t('無法核對，先保留畫面'));if(event==='reopen')offerReload(t('記事頁沒有回應。'))},10000);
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
 function receive({nativeEvent:{data,url}}){
   // 只聽自己的頁面。頁面本來就不能連到別處，這裡再擋一層。
   if(!alive.current||typeof data!=='string'||data.length>CHARS+256||url&&!navigation({url}))return;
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
    case 'look':
     if([r.bg,r.foot].every(x=>/^#[0-9a-f]{6}$/i.test(x))&&typeof r.dark==='boolean')setLook({bg:r.bg,foot:r.foot,dark:r.dark});
     return;
    case 'stuck':
     setStuck(r.stuck===true);return;
    case 'settings':
     void Linking.openSettings().catch(()=>Alert.alert(t('無法開啟系統設定'),t('請自行到系統設定，允許 noteonce 的通知。')));return;
    case 'exact':
     // 只有 Android 有「鬧鐘和提醒」頁。回來後由頁面重新套用。
     if(Platform.OS==='android')void Notifications.requestExactAlarmPermissionsAsync().catch(()=>Alert.alert(t('無法開啟系統設定'),t('請自行到系統設定的「鬧鐘和提醒」，允許 noteonce。')));return;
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
     if(!previous){setStatus(words.ready);return}
     const same=previous.hash===r.hash&&previous.count===r.count&&previous.rules===r.rules;
     setStatus(same?t('重開核對一致'):t('重開資料不同'));
     Alert.alert(same?t('重開核對一致'):t('重開資料不同'),
       t('重開後共 ')+r.count+t(' 筆，')+r.rules+t(' 條規則。')+(same?t('內容與設定摘要一致。'):t('請保留畫面，暫停操作。')));
     return;
    }
    case 'unconfirmed':
     setLoaded(true);setError(false);setStatus(t('暫時無法核對，請看記事頁'));return;
    case 'blocked':case 'review':case 'reopen':{
     if(!timer.current||r.token!==request.current||(r.event!=='blocked'&&r.event!==purpose.current))return;
     const wanted=purpose.current;
     clearTimeout(timer.current);timer.current=null;purpose.current=null;setChecking(false);
     if(!busy&&r.event==='review'&&check(r)){
       Alert.alert(...words.review({...r,launch,resumed:transitions.current}));
       return;
     }
     if(busy||r.event!=='reopen'||!check(r)){
       const reason=t('請先關閉面板、處理草稿及待確認的寫入，再重開記事。');
       if(busy||wanted!=='reopen')Alert.alert(t('先保留目前的畫面'),reason);else offerReload(reason);
       return;
     }
     restart({hash:r.hash,count:r.count,rules:r.rules});return;
    }
    case 'io-error':
     setStatus(t('檔案未確認'));
     Alert.alert(t('檔案未確認'),r.limit?t('手機上只能處理 16 MiB 以內的檔案。請保留原檔。'):
       t('請檢查檔案、空間與資料夾權限。請選擇 noteonce 匯出的 JSON 檔。若無法寫入資料夾，可另選系統分享面板。'));return;
   }
 }
 // Keep the WebView mounted so it can finish opening or show storage recovery.
 const covered=!loaded||error;
 const paint=follow&&!covered?look:null,insets=useSafeAreaInsets();
 // iPad 把手機 App 放在視窗裡，左上角有視窗按鈕，比系統回報的安全範圍再低一點。手機的上緣不是 20 就是 44 以上，不會算進來。
 const windowed=Platform.OS==='ios'&&insets.top>20&&insets.top<44;
 // 頁面還沒回報底色之前，先照手機的深淺色，深色模式才不會閃一片亮的。
 const dark=useColorScheme()==='dark'&&follow,night=dark&&!paint,shade=night||!!paint?.dark;
 return <SafeAreaView edges={['top','left','right']} style={[s.safe,windowed&&s.windowed,night&&s.night,paint&&{backgroundColor:paint.bg}]}>
   <StatusBar style={night||paint?.dark?'light':'dark'}/>
   <Top {...{busy,checking,error,loaded,stuck,status,launch,help,reopen}} dark={shade} review={()=>requestCheck('review')} reload={askReload}/>
   {waitingDay&&<View style={[s.top,shade&&s.topNight]}>
    <Text style={[s.heading,shade&&s.pale]}>{t('提醒待開啟，請先完成目前操作。')}</Text>
    <Pressable accessibilityRole="button" disabled={busy||checking} onPress={attemptDay} style={s.button}>
     <Text style={[s.action,shade&&s.actionNight]}>{t('前往提醒')}</Text>
    </Pressable>
    <Pressable accessibilityRole="button" onPress={finishDay} style={s.button}>
     <Text style={[s.action,shade&&s.actionNight]}>{t('取消前往')}</Text>
    </Pressable>
   </View>}
   <View ref={page} collapsable={false} style={[s.page,lift>0&&{paddingBottom:lift}]}>
     <WebView webviewDebuggingEnabled pointerEvents={covered?'none':'auto'} accessibilityElementsHidden={covered}
      importantForAccessibility={covered?'no-hide-descendants':'auto'} ref={web} source={source} onMessage={receive} originWhitelist={['*']} onShouldStartLoadWithRequest={navigation}
      domStorageEnabled javaScriptEnabled incognito={false} allowsLinkPreview={false} allowsBackForwardNavigationGestures={false}
      javaScriptCanOpenWindowsAutomatically={false} thirdPartyCookiesEnabled={false} mixedContentMode="never"
      allowFileAccess={false} allowUniversalAccessFromFileURLs={false} allowFileAccessFromFileURLs={false}
      automaticallyAdjustContentInsets={false} contentInsetAdjustmentBehavior="never" automaticallyAdjustKeyboardInsets={false}
      bounces={false} onError={fail} onRenderProcessGone={gone} onContentProcessDidTerminate={gone} style={s.web}/>
     {error&&<View testID="startup-state" style={[s.cover,night&&s.night]} accessible accessibilityRole="alert"
        accessibilityLiveRegion="polite" accessibilityLabel={t('記事頁未回應。請按上方重新載入。')}>
       <Text style={[s.brand,night&&s.pale]}>noteonce.</Text>
       <Text style={[s.message,night&&s.pale]}>{t('記事頁未回應，請按上方「重新載入」。')}</Text>
     </View>}
   </View>
   <View style={{height:insets.bottom,backgroundColor:paint?.foot}}/>
   {!error&&<Opening ready={loaded} dark={dark}/>}
 </SafeAreaView>
}
export default function App(){
 const [load,setLoad]=useState({serial:0,previous:null}),recovered=useRef(-Infinity);
 const restart=previous=>setLoad(old=>({serial:old.serial+1,previous}));
 function recover(){
  if(Date.now()-recovered.current<60000)return false;
  recovered.current=Date.now();restart(null);return true;
 }
 return <SafeAreaProvider initialMetrics={initialWindowMetrics}>
  <Host key={load.serial} again={load.serial>0} previous={load.previous} restart={restart} recover={recover}/>
 </SafeAreaProvider>
}
const s=StyleSheet.create({
 page:{flex:1},
 cover:{position:'absolute',top:0,left:0,right:0,bottom:0,alignItems:'center',
   justifyContent:'center',backgroundColor:'#edf2fc',padding:24},
 brand:{fontSize:32,fontWeight:'700',color:'#1a2a63'},
 message:{fontSize:16,marginTop:12,textAlign:'center',color:'#475275'},
 night:{backgroundColor:'#0c1127'},pale:{color:'#dde5ff'},
 topNight:{backgroundColor:'#181f3b',borderColor:'#2c365c'},actionNight:{color:'#93cbff'},
 safe:{flex:1,backgroundColor:'#edf2fc'},windowed:{paddingTop:16},web:{flex:1,backgroundColor:'transparent'},
 top:{flexDirection:'row',alignItems:'center',paddingHorizontal:9,paddingVertical:5,backgroundColor:'#edf2fc',borderBottomWidth:StyleSheet.hairlineWidth,borderColor:'#b7c5e6'},
 heading:{flex:1,paddingLeft:3,color:'#1a2a63'},
 button:{minHeight:44,justifyContent:'center',alignItems:'center',paddingHorizontal:8},
 action:{color:'#2d4aa8',fontSize:15,fontWeight:'600'}
});
