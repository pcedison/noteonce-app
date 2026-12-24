// Applied by `expo prebuild` in the generated offline core only. Listed first so it runs last,
// after expo-notifications has added its remote-push defaults.
const {withEntitlementsPlist,withInfoPlist,withAndroidManifest,withAppBuildGradle}=require('expo/config-plugins');
// 後兩項由通知套件的相依元件帶入，分別用來查網路狀態與安裝來源，離線記事都用不到。
const permissions=['android.permission.INTERNET','com.google.android.c2dm.permission.RECEIVE',
  'android.permission.ACCESS_NETWORK_STATE','com.google.android.finsky.permission.BIND_GET_INSTALL_REFERRER_SERVICE'];
// Local scheduling keeps its own receiver. Only the server-message entry points go away.
const components={
  service:['expo.modules.notifications.service.ExpoFirebaseMessagingService','com.google.firebase.messaging.FirebaseMessagingService'],
  receiver:['com.google.firebase.iid.FirebaseInstanceIdReceiver'],
  provider:['com.google.firebase.provider.FirebaseInitProvider'],
};
const drop=name=>({$:{'android:name':name,'tools:node':'remove'}});
module.exports=config=>{
  config=withEntitlementsPlist(config,c=>{delete c.modResults['aps-environment'];return c});
  config=withInfoPlist(config,c=>{
    const modes=(c.modResults.UIBackgroundModes||[]).filter(x=>x!=='remote-notification');
    if(modes.length)c.modResults.UIBackgroundModes=modes;else delete c.modResults.UIBackgroundModes;
    return c;
  });
  config=withAndroidManifest(config,c=>{
    const manifest=c.modResults.manifest,app=manifest.application[0];
    manifest.$['xmlns:tools']='http://schemas.android.com/tools';
    const kept=(manifest['uses-permission']||[]).filter(x=>!permissions.includes(x.$['android:name']));
    manifest['uses-permission']=[...kept,...permissions.map(drop)];
    for(const [kind,names] of Object.entries(components)){
      const rest=(app[kind]||[]).filter(x=>!names.includes(x.$['android:name']));
      app[kind]=[...rest,...names.map(drop)];
    }
    return c;
  });
  return withAppBuildGradle(config,c=>{
    const text=c.modResults.contents,at=text.indexOf('release {',text.indexOf('buildTypes {'));
    const line='signingConfig signingConfigs.debug';
    if(at<0||!text.slice(at).includes(line))throw Error('Review the release signing template');
    c.modResults.contents=text.slice(0,at)+text.slice(at).replace(line,'// Unsigned on purpose. Never ship a debug-signed release.');
    return c;
  });
};
