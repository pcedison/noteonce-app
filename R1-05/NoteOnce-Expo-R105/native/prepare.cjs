// Run in the generated, isolated native project only, after prebuild.
const fs=require('node:fs'),path=require('node:path'),a=require('node:assert/strict');
const app=require(path.resolve('app.json')).expo;
a.equal(app.android.package,'invalid.noteonce.lab.r110');a.equal(app.ios.bundleIdentifier,app.android.package);
const root='android/app/src/main/',ios='ios/ExpoWidgetsTarget/';
function put(file,dest){fs.mkdirSync(path.dirname(dest),{recursive:true});fs.copyFileSync(path.join(__dirname,file),dest)}
function patch(f,needle,replacement){
 const src=fs.readFileSync(f,'utf8');a.ok(src.includes(needle),f);fs.writeFileSync(f,src.replace(needle,()=>replacement))
}
if(process.argv[2]!=='android'){
put('OpenToday.swift',ios+'OpenToday.swift');
patch(ios+'index.swift','    WidgetLiveActivity()','');
}
if(process.argv[2]!=='ios'){
put('OpenTodayProvider.kt',root+'java/invalid/noteonce/lab/r110/OpenTodayProvider.kt');
put('OpenTodayShortcutActivity.java',root+'java/invalid/noteonce/lab/r110/OpenTodayShortcutActivity.java');
put('noteonce_today.xml',root+'res/layout/noteonce_today.xml');
put('shortcuts.xml',root+'res/xml/shortcuts.xml');
patch(root+'res/xml/open_today_info.xml','expo_widgets_initial_layout','noteonce_today');
patch(root+'AndroidManifest.xml','</activity>','<meta-data android:name="android.app.shortcuts" android:resource="@xml/shortcuts"/>\n    </activity>');
// Static shortcuts force NEW_TASK|CLEAR_TASK on their first intent. Give that
// launch an empty-affinity task, then forward only the fixed today route.
patch(root+'AndroidManifest.xml','</application>',
 '<activity android:name=".OpenTodayShortcutActivity" android:exported="true" android:taskAffinity="" android:theme="@android:style/Theme.NoDisplay" android:noHistory="true" android:excludeFromRecents="true"/>\n  </application>');
const gradle='android/app/build.gradle',s=fs.readFileSync(gradle,'utf8'),i=s.indexOf('release {');
a.ok(i>0&&s.slice(i).includes('signingConfig signingConfigs.debug'));
fs.writeFileSync(gradle,s.slice(0,i)+s.slice(i).replace('signingConfig signingConfigs.debug','// No release signing in lab'));
}
console.log('Native overlays installed. Unsigned lab only.');
if(process.argv[2]!=='android'){
const names=fs.readdirSync('ios').filter(x=>x.endsWith('.xcodeproj'))
a.equal(names.length,1)
const target=path.basename(names[0],'.xcodeproj')
const pl=require('@expo/plist').default||require('@expo/plist');
for(const rel of [target+'/'+target+'.entitlements',target+'/Info.plist','ExpoWidgetsTarget/ExpoWidgetsTarget.entitlements']){
 const file='ios/'+rel,data=pl.parse(fs.readFileSync(file,'utf8'));
 for(const key of ['aps-environment','NSSupportsLiveActivities','NSSupportsLiveActivitiesFrequentUpdates'])delete data[key];
 fs.writeFileSync(file,pl.build(data))
}
}
// Only the isolated Nano build targets API 26. No manifest override.
if(process.argv[2]!=='ios'){
 const file='android/app/build.gradle'
 const original=fs.readFileSync(file,'utf8')
 const updated=original.replace(/minSdk(?:Version)?\s*(?:=\s*)?rootProject\.ext\.minSdkVersion/, 'minSdkVersion 26')
 a.notEqual(updated,original,'Review Android template minSdk before building the Nano lab')
 fs.writeFileSync(file,updated)
}
