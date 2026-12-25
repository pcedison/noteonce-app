const test=require('node:test'),a=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const babel=require('@babel/core');
const app=path.resolve(__dirname,'..','App.js');
const notifications=path.dirname(require.resolve('expo-notifications/package.json'));

// Execute the pinned package's real JS graph. Only Expo/native UI boundaries are
// substituted: this never reads Keychain, gets a push token, or sends a request.
function graph(os){
 const cache=new Map(),loaded=[],calls=[],handlers=[];
 const method=(module,name,result)=>(...args)=>{
  calls.push({module,name,args});return typeof result==='function'?result(...args):result;
 };
 const emitter=module=>({
  addListener:method(module,'addListener',()=>({remove(){}})),
  removeListeners(){},emit(){}
 });
 const native={
  NotificationsServerRegistrationModule:{
   getRegistrationInfoAsync:method('server','getRegistrationInfoAsync',()=>Promise.resolve(null)),
   setRegistrationInfoAsync:method('server','setRegistrationInfoAsync',()=>Promise.resolve())
  },
  ExpoPushTokenManager:{...emitter('push'),getDevicePushTokenAsync:()=>{throw Error('Push token request forbidden')}},
  ExpoNotificationsEmitter:{...emitter('responses'),
   getLastNotificationResponse:method('responses','getLastNotificationResponse',null),
   clearLastNotificationResponse:method('responses','clearLastNotificationResponse',undefined)},
  ExpoNotificationScheduler:{
   getAllScheduledNotificationsAsync:method('scheduler','getAllScheduledNotificationsAsync',()=>Promise.resolve([])),
   scheduleNotificationAsync:method('scheduler','scheduleNotificationAsync',id=>Promise.resolve(id)),
   cancelScheduledNotificationAsync:method('scheduler','cancelScheduledNotificationAsync',()=>Promise.resolve())},
  ExpoNotificationPermissionsModule:{
   getPermissionsAsync:method('permissions','getPermissionsAsync',()=>Promise.resolve({granted:true})),
   requestPermissionsAsync:method('permissions','requestPermissionsAsync',()=>Promise.resolve({granted:true}))},
  ExpoNotificationsHandlerModule:{
   addListener:(name,listener)=>{const entry={name,listener};handlers.push(entry);return {remove(){handlers.splice(handlers.indexOf(entry),1)}}},
   handleNotificationAsync:method('handler','handleNotificationAsync',()=>Promise.resolve())},
  ExpoNotificationChannelManager:{
   setNotificationChannelAsync:method('channels','setNotificationChannelAsync',(id,channel)=>Promise.resolve({id,...channel}))}
 };
 class NativeError extends Error{}
 const platform={OS:os,select:values=>values[os]??values.native??values.default};
 const expo={Platform:platform,PermissionStatus:{GRANTED:'granted'},
  isRunningInExpoGo:()=>false,UnavailabilityError:NativeError,CodedError:NativeError,
  uuid:{v4:()=> '00000000-0000-4000-8000-000000000000'},
  requireNativeModule:name=>native[name]??emitter(name),
  requireOptionalNativeModule:name=>native[name]??emitter(name)};
 const externals={
  expo,react:require('react'),'react-native':{Platform:platform,StyleSheet:{create:x=>x,hairlineWidth:1}},
  'expo-application':{applicationId:'invalid.noteonce.lab.r110'},
  'expo-constants':{expoConfig:{}},'expo-task-manager':{},
  'expo-modules-core':{requireOptionalNativeModule:()=>null},
  'react-native-webview':{},'expo-status-bar':{},'react-native-safe-area-context':{},
  'expo-file-system':{},'expo-document-picker':{},'expo-sharing':{},'expo-splash-screen':{preventAutoHideAsync:async()=>{}}
 };
 function resolve(file){
  for(const suffix of [`.${os}.js`,'.native.js','.js','.json','/index.js','']){
   const candidate=file+suffix;
   if(fs.existsSync(candidate)&&fs.statSync(candidate).isFile())return candidate;
  }
  throw Error('Cannot resolve '+file);
 }
 function load(file){
  file=resolve(file);
  if(cache.has(file))return cache.get(file).exports;
  const mod={exports:{}};cache.set(file,mod);loaded.push(file);
  if(file.endsWith('.json'))return mod.exports=JSON.parse(fs.readFileSync(file,'utf8'));
  const code=babel.transformFileSync(file,{babelrc:false,configFile:false,
   plugins:['@babel/plugin-transform-react-jsx','@babel/plugin-transform-modules-commonjs']}).code;
  function request(key){
   if(key==='expo-notifications')return load(path.join(notifications,'build/index'));
   if(key.startsWith('expo-notifications/'))return load(path.join(notifications,key.slice('expo-notifications/'.length)));
   if(key.startsWith('.'))return load(path.resolve(path.dirname(file),key));
   if(key==='abort-controller/polyfill')return {};
   a.ok(Object.hasOwn(externals,key),'Explicit native boundary required: '+key);
   return externals[key];
  }
  new Function('module','exports','require','fetch',code)(mod,mod.exports,request,()=>{throw Error('Network forbidden')});
  return mod.exports;
 }
 return {load,loaded,calls,handlers};
}

for(const os of ['ios','android']){
 test(os+' pinned barrel import reads native server registration before any API call',async()=>{
  const g=graph(os);g.load(path.join(notifications,'build/index'));
  await Promise.resolve();
  a.ok(g.loaded.some(file=>file.endsWith('/DevicePushTokenAutoRegistration.fx.js')));
  a.ok(g.loaded.some(file=>file.endsWith('/ServerRegistrationModule.native.js')));
  a.equal(g.calls.filter(x=>x.module==='server'&&x.name==='getRegistrationInfoAsync').length,1);
  a.equal(g.calls.filter(x=>x.module==='push'&&x.name==='addListener').length,1);
 });
 test(os+' App import has no server registration, push-token or remote graph',async()=>{
  const g=graph(os);g.load(app);await Promise.resolve();
  a.deepEqual(g.calls.filter(x=>x.module==='server'||x.module==='push'),[]);
  const unwanted=g.loaded.filter(file=>/ServerRegistration|PushToken|TokenEmitter|AutoRegistration|topicSubscription|registerTaskAsync|unregisterTaskAsync/.test(path.basename(file)));
  a.deepEqual(unwanted,[]);
 });
 test(os+' a reminder due while the app is open is shown, listed and sounded',async()=>{
  const g=graph(os);g.load(app);
  const waiting=g.handlers.filter(x=>x.name==='onHandleNotification');
  a.equal(waiting.length,1,'Without a listener the system drops the reminder');
  await waiting[0].listener({id:'one',notification:{date:1,request:{identifier:'noteonce-r110-one-1',content:{title:'noteonce',data:{}},trigger:null}}});
  a.deepEqual(g.calls.filter(x=>x.module==='handler').map(x=>x.args),
   [['one',{shouldShowBanner:true,shouldShowList:true,shouldPlaySound:true,shouldSetBadge:false}]]);
 });
 test(os+' real local exports schedule, cancel, request permission and handle responses',async()=>{
  const adapter=path.resolve(__dirname,'../src/local-notifications.js');
  a.ok(fs.existsSync(adapter),'A local notification adapter is required');
  const g=graph(os),api=g.load(adapter);
  for(const key of ['getAllScheduledNotificationsAsync','scheduleNotificationAsync','cancelScheduledNotificationAsync',
   'getPermissionsAsync','requestPermissionsAsync','setNotificationChannelAsync',
   'addNotificationResponseReceivedListener','getLastNotificationResponse','clearLastNotificationResponse'])a.equal(typeof api[key],'function',key);
  a.deepEqual(await api.getAllScheduledNotificationsAsync(),[]);
  a.equal(await api.scheduleNotificationAsync({identifier:'noteonce-r110-one-1',content:{title:'noteonce'},trigger:{type:'date',date:new Date(Date.now()+60000)}}),'noteonce-r110-one-1');
  await api.cancelScheduledNotificationAsync('noteonce-r110-one-1');
  a.equal((await api.getPermissionsAsync()).granted,true);
  a.equal((await api.requestPermissionsAsync()).granted,true);
  await api.setNotificationChannelAsync('noteonce-r110-reminders',{name:'記事提醒',importance:5});
  a.equal(typeof api.addNotificationResponseReceivedListener(()=>{}).remove,'function');
  a.equal(api.getLastNotificationResponse(),null);api.clearLastNotificationResponse();
  a.equal(g.calls.filter(x=>x.module==='scheduler').length,3);
  a.equal(g.calls.filter(x=>x.module==='permissions').length,2);
  a.equal(g.calls.filter(x=>x.module==='responses').length,3);
  a.deepEqual(g.calls.filter(x=>x.module==='server'||x.module==='push'),[]);
 });
}
