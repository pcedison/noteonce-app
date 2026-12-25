// Applied by `expo prebuild` in the generated offline core only. Listed first so it runs last,
// after expo-notifications has added its remote-push defaults.
const fs=require('node:fs'),path=require('node:path');
const {withEntitlementsPlist,withInfoPlist,withAndroidManifest,withAppBuildGradle,withDangerousMod}=require('expo/config-plugins');
// Android 13 起，使用者可以在系統設定替單一 App 選語言。要宣告有哪些語言才會列出來。iOS 讀 CFBundleLocalizations。
const languages=['en','zh-Hans','zh-Hant'];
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
    app.$['android:localeConfig']='@xml/locales_config';
    const kept=(manifest['uses-permission']||[]).filter(x=>!permissions.includes(x.$['android:name']));
    manifest['uses-permission']=[...kept,...permissions.map(drop)];
    for(const [kind,names] of Object.entries(components)){
      const rest=(app[kind]||[]).filter(x=>!names.includes(x.$['android:name']));
      app[kind]=[...rest,...names.map(drop)];
    }
    return c;
  });
  config=withDangerousMod(config,['android',c=>{
    const folder=path.join(c.modRequest.platformProjectRoot,'app/src/main/res/xml');
    fs.mkdirSync(folder,{recursive:true});
    fs.writeFileSync(path.join(folder,'locales_config.xml'),'<?xml version="1.0" encoding="utf-8"?>\n<locale-config xmlns:android="http://schemas.android.com/apk/res/android">\n'
      +languages.map(x=>'  <locale android:name="'+x+'"/>\n').join('')+'</locale-config>\n');
    return c;
  }]);
  return withAppBuildGradle(config,c=>{
    const text=c.modResults.contents,at=text.indexOf('release {',text.indexOf('buildTypes {'));
    const line='signingConfig signingConfigs.debug';
    if(at<0||!text.slice(at).includes(line))throw Error('Review the release signing template');
    c.modResults.contents=text.slice(0,at)+text.slice(at).replace(line,'// Unsigned on purpose. Never ship a debug-signed release.');
    return c;
  });
};
