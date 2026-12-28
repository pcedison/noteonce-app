const test=require('node:test');
const a=require('node:assert/strict');
const React=require('react');
const {create,act}=require('react-test-renderer');
const babel=require('@babel/core');
const bundle=require('../src/r105.json');
const {origin}=require('../src/transport');
const hash=v=>require('node:crypto').createHash('sha256').update(v).digest('hex');
global.IS_REACT_ACT_ENVIRONMENT=true;
const compile=file=>babel.transformFileSync(file,{babelrc:false,configFile:false,
  plugins:['@babel/plugin-transform-react-jsx','@babel/plugin-transform-modules-commonjs']}).code;
const fs=require('node:fs'),path=require('node:path');
const js=compile('App.js');
// The release swaps only this file. Both profiles must offer the same exports.
const keyboard={on:{},dismiss(){},addListener(name,cb){this.on[name]=cb;return {remove:()=>{delete this.on[name]}}}};
const load=(file,fake,clock=setTimeout)=>{const out={};new Function('exports','require','setTimeout',compile(file))(out,key=>{a.ok(fake[key],key);return fake[key]},clock);return out};
// 動畫預設立刻播完。held 為真時停在播放中，由 finish 播完，才看得到淡出途中的狀態。
const motion={reduced:false,held:false,moves:[],hides:0,kept:0,finish(){for(const m of this.moves.splice(0)){m.value.v=m.to;m.done?.({finished:true})}}};
const screen={Image:'Image',AccessibilityInfo:{isReduceMotionEnabled:async()=>motion.reduced},
 Animated:{View:'Animated',Value:class{constructor(v){this.v=v}setValue(v){this.v=v}},
  timing:(value,{toValue:to,duration,useNativeDriver})=>({start(done){a.equal(useNativeDriver,true);motion.moves.push({value,to,duration,done});if(!motion.held)motion.finish()}})}};
const opening=fake=>{
 fake['expo-splash-screen']={preventAutoHideAsync:async()=>{motion.kept++},hide(){motion.hides++}};
 fake['./language']=fake['./src/language'];fake['../assets/opening.png']='opening.png';
 fake['./src/opening']=load('src/opening.js',fake);
};
const flat=node=>Object.assign({},...[node.props.style].flat(9).filter(Boolean));
test('launch storyboard has an icon, matching background and locked splash module',()=>{
 const plugins=require('../app.json').expo.plugins;
 const splash=plugins.find(p=>Array.isArray(p)&&p[0]==='expo-splash-screen');
 a.ok(splash,'missing native launch screen');
 a.equal(splash[1].backgroundColor,'#edf2fc');
 a.equal(splash[1].image,'./assets/icon.png');
 a.ok(require('node:fs').existsSync(splash[1].image));
 a.equal(require('../package-lock.json').packages['node_modules/expo-splash-screen'].version,
         require('../package.json').dependencies['expo-splash-screen']);
});
test('frozen W1 source, separate namespace, no PWA registration',()=>{
 a.equal(hash(bundle.html),bundle.sha256);
 a.equal(hash(require('node:fs').readFileSync('source/trial.html')),bundle.original);
 a.ok(bundle.html.includes('noteonce.r110.expo.device.20261220'));
 for(const text of ['noteonce.v1','noteonce.r101','noteonce.r102','serviceWorker.register','noteonce.r105.sandbox.20261219','noteonce.r105.expo.device.20261219','noteonce.r110.sandbox.20261220'])a.ok(!bundle.html.includes(text));
});
for(const os of ['ios','android'])test(os+' host with stubbed native UI, picker, reload protection and comparison',async()=>{
 let visit,last,cleared=0;
 let mounts=0,root,changeState;
 const alerts=[],sent=[],questions=[];let model=null,tidied=0;
 const fake={
  'expo-modules-core':{requireOptionalNativeModule:name=>{a.equal(name,"NoteQuery");return model}},'./src/query':require('../src/query'),
  './src/local-notifications':{setNotificationHandler(){},addNotificationResponseReceivedListener:cb=>{visit=cb;return {remove(){}}},getLastNotificationResponse:()=>last,clearLastNotificationResponse:()=>{cleared++;last=null}},'./src/alerts':require('../src/alerts'),
  react:React,'react-native':{BackHandler:{addEventListener:()=>({remove(){}})},Linking:{addEventListener:()=>({remove(){}}),getInitialURL:async()=>null,openSettings:async()=>{}},Platform:{OS:os},AppState:{addEventListener:(name,cb)=>{a.equal(name,'change');changeState=cb;return {remove(){changeState=null}}}},Alert:{alert:(...args)=>alerts.push(args)},
   Keyboard:keyboard,Pressable:'Pressable',View:'View',StyleSheet:{create:x=>x,hairlineWidth:1},Text:'Text',useColorScheme:()=>scheme,...screen},
  'react-native-webview':{WebView:'WebView'},'expo-status-bar':{StatusBar:'StatusBar'},
  'react-native-safe-area-context':{SafeAreaProvider:'Provider',SafeAreaView:'Safe',useSafeAreaInsets:()=>({top:59,bottom:34,left:0,right:0})},
  'expo-file-system':{},'expo-document-picker':{getDocumentAsync:async()=>({canceled:true})},'expo-sharing':{},
  './src/language':require('../src/language'),'./src/transport':require('../src/transport'),'./src/io':{makeIO:(...x)=>({...require('../src/io').makeIO(...x),tidy(){tidied++}})},'./src/copies':require('../src/copies')
 };
 fake['./src/top']=load('src/top.js',fake);
 opening(fake);
 let timeout;
 const clock=(fn,ms)=>{
  if(ms!==25000)return setTimeout(fn,ms);
  timeout=fn;
  return fn;
 };
 const cancel=id=>{if(id===timeout)timeout=null;else clearTimeout(id)};
 const mod={};
 new Function('exports','require','setTimeout','clearTimeout',js)(
   mod,key=>{a.ok(fake[key],key);return fake[key]},clock,cancel);
 const open=()=>act(async()=>{root=create(React.createElement(mod.default),{createNodeMock:e=>{
  if(e.type==='WebView'){mounts++;return {injectJavaScript(x){sent.push(x)}}}return {measureInWindow:cb=>cb(0,40,400,800)}
 }})});
 await open();
 const web=()=>root.root.findByType('WebView').props;
 const post=(r)=>act(async()=>{web().onMessage({nativeEvent:{data:JSON.stringify({v:2,...r})}})});
 const press=async label=>act(async()=>{const b=root.root.findAllByType('Pressable').find(v=>v.findByType('Text').children[0]===label);a.ok(b&&!b.props.disabled);b.props.onPress()});
 try{
  a.equal(web().source.baseUrl,origin);a.equal(web().source.html,bundle.html);
  const panel=()=>root.root.findAllByProps({testID:'startup-state'});
  a.equal(panel().length,1,'loading must be visible before the page replies');
  a.equal(panel()[0].findAllByType('Image').length,1);
  a.equal(web().pointerEvents,'none');
  await post({event:'ready',hash:'bad',count:0,rules:0});
  a.equal(panel().length,1);
  // 只聽自己的頁面。
  await act(async()=>{web().onMessage({nativeEvent:{url:'https://example.com/',data:JSON.stringify({v:2,event:'ready',count:3,rules:1,hash:'0'.repeat(64)})}})});a.equal(panel().length,1);
  await act(async()=>timeout());
  a.equal(panel().length,1);a.equal(panel()[0].props.accessibilityRole,'alert');
  a.match(panel()[0].findAllByType('Text')[1].children[0],/記事頁未回應/);
  a.equal(root.root.findAllByType('Image').length,0,'an error is explained without decoration');
  a.equal(web().pointerEvents,'none');
  const receipt={count:3,rules:1,hash:'0'.repeat(64)};
  await post({...receipt,event:'ready'});const initial=mounts;
  const rereads=()=>sent.filter(x=>x.includes('parts.forEach(e=>{e.inert=true})')).length;
  a.equal(rereads(),0,'a first launch needs no reread');
  a.equal(tidied,1,'temporary files are cleared once the page is up');
  a.equal(panel().length,0);
  a.equal(web().pointerEvents,'auto');
  const reminder=when=>({notification:{request:{identifier:'noteonce-r110-one-1',content:{data:{day:'2026-12-10',when}}}}});
  const first=last=reminder(1);
  await act(async()=>visit(first));
  a.equal(cleared,0,'do not consume before navigation acknowledgement');
  const injected=sent.length;
  await act(async()=>visit(first));
  a.equal(sent.length,injected);
  await post({event:'dayRoute',token:999,result:'opened'});
  await post({event:'dayRoute',token:1,result:'blocked'});
  a.equal(cleared,0);
  await press('前往提醒');
  const second=last=reminder(2);
  await act(async()=>visit(second));
  await post({event:'dayRoute',token:1,result:'opened'});
  a.equal(cleared,0,'late reply cannot clear a newer reminder');
  await post({event:'dayRoute',token:2,result:'opened'});
  a.equal(cleared,0,'new OS response must survive previous acknowledgement');
  await post({event:'dayRoute',token:3,result:'blocked'});
  await press('取消前往');
  a.equal(cleared,1);
  await act(async()=>visit(last=reminder(3)));
  await post({event:'dayRoute',token:4,result:'opened'});
  a.equal(cleared,2);
  await post({event:'queryStatus',serial:1})
  a.ok(sent.at(-1).includes('noteOnceCapability?.(1,"missing")'))
  const supported=os==='ios'?'apple':'nano'
  model={status:async(...args)=>{a.equal(args.length,0);return supported},parse:async input=>{questions.push(input);return JSON.stringify({intent:'buy',topic:'燕麥奶'})}}
  await post({event:'queryStatus',serial:2})
  a.ok(sent.at(-1).includes('noteOnceCapability?.(2,"'+supported+'")'))
  a.equal(questions.length,0)
  const key='2'.repeat(36)
  await post({event:'queryPlan',key,question:'買燕麥奶幾次',notes:['PRIVATE-MARKER']})
  a.equal(questions.length,1)
  a.ok(questions[0].includes('燕麥奶')&&!questions[0].includes('PRIVATE-MARKER'))
  a.ok(sent.at(-1).includes(key)&&sent.at(-1).includes('燕麥奶'))
  await post({event:'queryPlan',key:'bad-key',question:'請再查一次'})
  a.equal(questions.length,1)
  // The page gives way to the keyboard by the measured overlap, and only where the system does not.
  const room=()=>Object.assign({},...[web(),...root.root.findAllByType('View').map(v=>v.props)].flatMap(x=>Array.isArray(x.style)?x.style.filter(Boolean):[])).paddingBottom;
  if(os==='android'){
   await act(async()=>keyboard.on.keyboardDidShow({endCoordinates:{screenY:500}}));a.equal(room(),340);
   await act(async()=>keyboard.on.keyboardDidShow({endCoordinates:{screenY:840}}));a.equal(room(),undefined,'already resized by the system');
   await act(async()=>keyboard.on.keyboardDidShow({endCoordinates:{screenY:520}}));a.equal(room(),320);
   await act(async()=>keyboard.on.keyboardDidHide());a.equal(room(),undefined);
  }else a.deepEqual(keyboard.on,{});
  await press('說明');a.ok(alerts.at(-1)[0].includes('v1.1.0-dev.1'));a.match(alerts.at(-1)[1],/重試只按一次/);
  const before=tidied;
  changeState('inactive');changeState('background');changeState('active');changeState('active');
  a.equal(tidied,before+1,'and again on each return');
  await press('核對');a.match(sent.at(-1),/r105Review/);
  await post({...receipt,event:'reopen',token:1});a.equal(mounts,initial);
  await post({...receipt,event:'review',token:1,draft:true});
  a.match(alerts.at(-1)[1],/回到前景 1 次/);a.match(alerts.at(-1)[1],/還有草稿/);
  a.match(alerts.at(-1)[1],/資料碼 0000000000000000/);a.equal(mounts,initial);
  await post({op:'pick',id:3,index:0});a.ok(sent.at(-1).includes('"canceled"'));
  // An unreadable folder must be reported to the page. Silence or a crash would look like a first launch.
  await post({copy:'list',id:9});a.ok(sent.at(-1).includes('noteOnceCopyReply')&&sent.at(-1).includes('"id":9,"state":"error"'));
  await post({...receipt,event:'reopen'});a.equal(mounts,initial);
  await press('重開記事');a.match(sent.at(-1),/r105Reopen/);
  await post({...receipt,event:'reopen',token:1});a.equal(mounts,initial);
  await post({event:'blocked',token:2});a.equal(mounts,initial);a.ok(alerts.at(-1)[0].includes('保留'));
  // A page that lost its storage process cannot recover by itself. Offer, never force, a reload.
  const exits=alerts.at(-1)[2];
  a.deepEqual(exits.map(b=>b.text),['先保留','重新載入']);a.equal(exits[0].onPress,undefined);
  await act(async()=>exits[1].onPress());
  a.ok(mounts>initial);a.equal(panel().length,1);
  await post({event:'unconfirmed'});
  await press('核對');await post({event:'blocked',token:1});
  a.equal(alerts.at(-1)[2],undefined,'a review never offers to discard anything');
  const reloaded=mounts;
  await press('重開記事');await post({...receipt,event:'reopen',token:2});a.ok(mounts>reloaded);
  await post({...receipt,event:'ready'});a.equal(alerts.at(-1)[0],'重開核對一致');
  await press('重開記事');await post({...receipt,event:'reopen',token:1});await post({...receipt,hash:'1'.repeat(64),event:'ready'});
  a.equal(alerts.at(-1)[0],'重開資料不同');
  // The system often reclaims the page process. Reload once by itself, then stop and ask.
  const lost=mounts,asked=alerts.length,reread=rereads();
  await act(async()=>web()[os==='ios'?'onContentProcessDidTerminate':'onRenderProcessGone']());
  a.ok(mounts>lost);a.equal(alerts.length,asked);
  a.equal(panel()[0].props.accessibilityRole,'progressbar');
  await post({...receipt,event:'ready'});a.equal(panel().length,0);a.equal(alerts.length,asked);
  a.equal(rereads()-reread,os==='android'?1:0,'Android sends the whole page to screen readers again after a recovery');
  const again=mounts;
  await act(async()=>web().onContentProcessDidTerminate());
  a.equal(mounts,again,'no reload loop');
  a.equal(panel()[0].props.accessibilityRole,'alert');
  a.equal(web().pointerEvents,'none');
  await press('重新載入');
  const retry=alerts.at(-1)[2];
  a.equal(retry[0].style,'cancel');
  await act(async()=>retry[1].onPress());
  a.equal(panel().length,1);
  await post({event:'unconfirmed'});
  a.equal(panel().length,0,'allow access to storage recovery controls');
  a.equal(web().pointerEvents,'auto');
  // Android 按返回離開再打開：程式還在，畫面和網頁都重新建立，讀屏同樣會漏。
  await act(async()=>root.unmount());const left=rereads();await open();
  await post({...receipt,event:'ready'});
  a.equal(rereads()-left,os==='android'?1:0,'Android sends the page again after it is left and reopened');
 }finally{await act(async()=>root.unmount());a.equal(changeState,null)}
});
let scheme='light';
test('release host stays out of the way until the page needs a reload',async()=>{
 scheme='light';
 const alerts=[];let opened=0,mounts=0,root;
 const fake={
  'expo-modules-core':{requireOptionalNativeModule:()=>null},'./src/query':require('../src/query'),
  './src/local-notifications':{setNotificationHandler(){},addNotificationResponseReceivedListener:()=>({remove(){}}),getLastNotificationResponse:()=>null,clearLastNotificationResponse(){}},'./src/alerts':require('../src/alerts'),
  react:React,'react-native':{BackHandler:{addEventListener:()=>({remove(){}})},Linking:{addEventListener:()=>({remove(){}}),getInitialURL:async()=>null,openSettings:async()=>{opened++}},
   Platform:{OS:'ios'},AppState:{addEventListener:()=>({remove(){}})},Alert:{alert:(...x)=>alerts.push(x)},
   Keyboard:keyboard,Pressable:'Pressable',View:'View',StyleSheet:{create:x=>x,hairlineWidth:1},Text:'Text',useColorScheme:()=>scheme,...screen},
  'react-native-webview':{WebView:'WebView'},'expo-status-bar':{StatusBar:'StatusBar'},
  'react-native-safe-area-context':{SafeAreaProvider:'Provider',SafeAreaView:'Safe',useSafeAreaInsets:()=>({top:59,bottom:34,left:0,right:0})},
  'expo-file-system':{},'expo-document-picker':{},'expo-sharing':{},
  './src/language':require('../src/language'),'./src/transport':require('../src/transport'),'./src/io':require('../src/io'),'./src/copies':require('../src/copies')
 };
 opening(fake);
 const lab=load('src/top.js',fake),release=load('../core/top.js',fake);
 a.deepEqual(Object.keys(release).sort(),Object.keys(lab).sort());
 fake['./src/top']=release;
 const mod={};new Function('exports','require',js)(mod,key=>{a.ok(fake[key],key);return fake[key]});
 await act(async()=>{root=create(React.createElement(mod.default),{createNodeMock:e=>{if(e.type==='WebView')mounts++;return {injectJavaScript(){}}}})});
 const post=r=>act(async()=>{root.root.findByType('WebView').props.onMessage({nativeEvent:{data:JSON.stringify({v:2,...r})}})});
 const buttons=()=>root.root.findAllByType('Pressable').map(b=>b.findByType('Text').children[0]);
 const paint=()=>Object.assign({},...root.root.findByType('Safe').props.style.filter(Boolean)).backgroundColor;
 try{
  a.deepEqual(buttons(),[]);
  await post({event:'look',bg:'#0c1127',foot:'#181f3b',dark:true});
  a.equal(paint(),'#edf2fc','the opening cover keeps its own colour');
  // 深色手機的開啟畫面也是深色，頁面回報底色之後才跟著頁面。
  scheme='dark';await post({event:'look',bg:'#edf2fc',foot:'#ffffff',dark:false});
  a.equal(paint(),'#0c1127');a.equal(root.root.findByType('StatusBar').props.style,'light');
  const cover=()=>root.root.findAllByProps({testID:'startup-state'}),web=()=>root.root.findByType('WebView').props;
  a.equal(flat(cover()[0]).backgroundColor,'#0c1127');
  // 直接放在最外層，不在記事頁的容器裡，鍵盤留白與安全距離才不會把圖示推離正中央。
  a.equal(cover()[0].parent.parent.type,'Safe');a.equal(web().pointerEvents,'none');
  // 頁面一好就交出畫面。淡出途中底色不變，不擋點擊，讀屏也讀不到。
  motion.held=true;
  await post({event:'ready',count:0,rules:0,hash:'0'.repeat(64)});
  a.equal(paint(),'#edf2fc');a.equal(web().pointerEvents,'auto');a.equal(web().importantForAccessibility,'auto');
  const {pointerEvents,accessible,accessibilityElementsHidden,importantForAccessibility}=cover()[0].props;
  a.deepEqual([pointerEvents,accessible,accessibilityElementsHidden,importantForAccessibility],['none',false,true,'no-hide-descendants']);
  a.equal(flat(cover()[0]).backgroundColor,'#0c1127','the fading cover keeps its colour');
  await act(async()=>motion.finish());motion.held=false;
  a.equal(cover().length,0);
  scheme='light';await post({event:'look',bg:'#0c1127',foot:'#181f3b',dark:true});
  a.deepEqual(buttons(),[],'no bar in normal use');a.equal(alerts.length,0);
  a.equal(paint(),'#0c1127');a.equal(root.root.findByType('StatusBar').props.style,'light');
  await post({event:'look',bg:'url(x)',foot:'#ffffff',dark:true});a.equal(paint(),'#0c1127','ignore anything but a colour');
  const strip=root.root.findAllByType('View').filter(v=>v.props.style?.height===34);
  a.deepEqual(strip.map(v=>v.props.style.backgroundColor),['#181f3b'],'the home indicator area continues the panel');
  await post({event:'settings'});a.equal(opened,1);
  await post({event:'stuck',stuck:true});a.deepEqual(buttons(),['重新載入']);
  await post({event:'stuck',stuck:false});a.deepEqual(buttons(),[]);
  await post({event:'stuck',stuck:true});
  await act(async()=>root.root.findByType('Pressable').props.onPress());
  const exits=alerts.at(-1)[2],before=mounts;
  a.equal(exits[0].style,'cancel');a.equal(mounts,before);
  await act(async()=>exits[1].onPress());
  a.ok(mounts>before);a.deepEqual(buttons(),[]);
 }finally{await act(async()=>root.unmount())}
});
test('the opening icon is the launch image, pixel for pixel',async()=>{
 // 用系統開場同一套工具重做一次。換了圖示卻沒有重做這幾張，會在這裡停下來。
 process.env.EXPO_IMAGE_UTILS_NO_SHARP='1';
 const {generateImageAsync}=require('@expo/image-utils'),fs=require('node:fs');
 const {imageWidth}=require('../app.json').expo.plugins.find(p=>p[0]==='expo-splash-screen')[1],image='../core/assets/splash.png';
 for(const n of [1,2,3,4]){
  const {source}=await generateImageAsync({projectRoot:'.'},{src:image,width:imageWidth*n,height:imageWidth*n});
  a.ok(source.equals(fs.readFileSync('assets/opening'+(n>1?'@'+n+'x':'')+'.png')),n+'x');
 }
});
for(const os of ['ios','android'])test(os+' opening: same icon, late words, reduced motion',async()=>{
 const fake={react:React,'react-native':{...screen,Text:'Text',StyleSheet:{create:x=>x},Platform:{OS:os}},'./src/language':require('../src/language')};
 let late,ms;
 opening(fake);
 const {Opening}=load('src/opening.js',fake,(fn,wait)=>{late=fn;ms=wait});
 const draw=async props=>{let root;motion.moves.length=motion.hides=0;await act(async()=>{root=create(React.createElement(Opening,props))});return root};
 const show=(root,props)=>act(async()=>root.update(React.createElement(Opening,props)));
 const said=root=>root.root.findAllByType('Text').map(x=>x.children.filter(c=>typeof c==='string').join(''));
 const words=root=>flat(root.root.findAllByType('Animated')[1]).opacity.v;
 try{
  motion.held=true;motion.reduced=false;
  let root=await draw({ready:false,dark:false});
  a.ok(motion.kept>0,'the native launch screen waits for the icon');
  const icon=root.root.findByType('Image'),cover=root.root.findByProps({testID:'startup-state'});
  a.deepEqual([icon.props.source,flat(icon).width,flat(icon).height,flat(icon).borderRadius],['opening.png',92,92,undefined]);
  // 只有圖示佔位置，而且這一層沒有任何內距，正中央才會和系統開場相同。
  a.deepEqual(cover.children.filter(x=>flat(x).position!=='absolute').map(x=>x.type),['Image']);
  const {position,top,left,right,bottom,padding,alignItems,justifyContent}=flat(cover);
  a.deepEqual([position,top,left,right,bottom,padding,alignItems,justifyContent],['absolute',0,0,0,0,undefined,'center','center']);
  a.equal(motion.hides,0);await act(async()=>icon.props.onLoadEnd());a.equal(motion.hides,1);
  a.deepEqual(said(root),['noteonce','.','一天一頁']);
  a.equal(flat(root.root.findAllByType('Text')[0]).fontFamily,os==='ios'?'Georgia':'serif');
  a.equal(words(root),0);a.deepEqual(motion.moves.map(m=>[m.to,m.duration]),[[1,250]]);motion.finish();a.equal(words(root),1);
  a.equal(ms,4000);await act(async()=>late());a.equal(said(root)[2],'正在開啟本機記事…');
  a.equal(cover.props.accessibilityLabel,'正在開啟本機記事');
  await show(root,{ready:true,dark:false});a.deepEqual(motion.moves.map(m=>[m.to,m.duration]),[[0,200]]);a.ok(root.toJSON());
  await act(async()=>motion.finish());a.equal(root.toJSON(),null);
  await act(async()=>root.unmount());
  // 減少動態效果：字直接出現，頁面好了直接換，沒有任何動畫。
  motion.reduced=true;root=await draw({ready:false,dark:true});
  a.equal(words(root),1);a.equal(flat(root.root.findByProps({testID:'startup-state'})).backgroundColor,'#0c1127');
  a.equal(flat(root.root.findAllByType('Text')[2]).color,'#dde5ff');
  await show(root,{ready:true,dark:true});a.equal(root.toJSON(),null);a.equal(motion.moves.length,0);
  await act(async()=>root.unmount());
  // 圖示一直沒畫出來時，出錯或頁面先好了，系統開場都要收起來。
  root=await draw({ready:false,dark:false});a.equal(motion.hides,0);await act(async()=>root.unmount());a.ok(motion.hides>0);
  root=await draw({ready:true,dark:false});a.equal(root.toJSON(),null,'nothing to show once the page is up');a.ok(motion.hides>0);
  await act(async()=>root.unmount());
 }finally{motion.held=motion.reduced=false;motion.moves.length=0}
});
test('the Android channel uses Expo numbering, so a reminder is neither hidden nor readable on the lock screen',async()=>{
 const types=require('node:fs').readFileSync(require('node:path').join(__dirname,'../node_modules/expo-notifications/build/NotificationChannelManager.types.js'),'utf8');
 const number=(kind,name)=>Number(types.match(new RegExp(kind+'\\["'+name+'"\\] = (\\d+)'))[1]);
 const made=[],sent=[];
 const driver=require('../src/alerts').scheduler({
  async setNotificationChannelAsync(id,options){made.push([id,options])},
  async getExactAlarmPermissionsAsync(){return {granted:true}},
  async getPermissionsAsync(){return {granted:true}},async getAllScheduledNotificationsAsync(){return []},
  async scheduleNotificationAsync(r){sent.push(r)}
 },true);
 await driver({enabled:true,ask:false,items:[{id:'one-1',day:'2028-02-29',time:Date.now()+3600000}]});
 a.equal(made[0][1].importance,number('AndroidImportance','DEFAULT'));
 a.equal(made[0][1].lockscreenVisibility,number('AndroidNotificationVisibility','PRIVATE'));
 a.equal(sent[0].trigger.channelId,made[0][0]);
});
test('the Android reread waits until nobody is using the page',()=>{
 // 放回畫面的那 0.12 秒按下去沒有反應，所以打字、開著面板、存檔或剛按過時都要等。
 const code=eval(/const REREAD=(`[\s\S]*?`);/.exec(fs.readFileSync(path.resolve(__dirname,'../App.js'),'utf8'))[1]);
 let now=10000,jobs=[],state={},listen={};
 const part={tagName:'DIV',inert:false},body={children:[part,{tagName:'SCRIPT'}]};
 const doc={body,get activeElement(){return state.held??body},querySelector:q=>state[q]??null,addEventListener:(k,f)=>{listen[k]=f},removeEventListener:k=>{delete listen[k]}};
 const step=()=>{const [f,ms]=jobs.shift();now+=ms;f()};
 new Function('document','setTimeout','Date',code)(doc,(f,ms)=>jobs.push([f,ms]),{now:()=>now});
 for(const busy of [{held:{type:'textarea',value:'還在打'}},{'.sheet.open':{}},{'#dayView.locked':{}}]){state=busy;step();a.equal(part.inert,false);a.equal(jobs.length,1)}
 state={};listen.pointerdown();step();a.equal(part.inert,false,'a fresh tap waits');
 state={held:{type:'checkbox',value:'on',focus(){}}};now+=2000;step();a.equal(part.inert,true,'a checkbox is not typing');step();a.equal(part.inert,false);a.equal(jobs.length,0);a.equal(listen.pointerdown,undefined);
});
