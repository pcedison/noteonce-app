"""Generate the offline core's native projects and audit their declarations. Nothing is compiled or signed."""
import json,os,plistlib,re,shutil,subprocess,sys,tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'R1-05'
identity=json.loads((root/'core/identity.json').read_text())
A='{http://schemas.android.com/apk/res/android}';T='{http://schemas.android.com/tools}'
env={**os.environ,'EXPO_NO_TELEMETRY':'1','EXPO_OFFLINE':'1','CI':'1'}
with tempfile.TemporaryDirectory() as folder:
    app=Path(folder)/'app'
    subprocess.run([sys.executable,root/'core_profile.py',app],check=True,stdout=subprocess.DEVNULL)
    subprocess.run(['npm','ci','--ignore-scripts','--no-audit','--no-fund'],cwd=app,check=True,stdout=subprocess.DEVNULL)
    for platform in ('android','ios'):
        subprocess.run(['./node_modules/.bin/expo','prebuild','--platform',platform,'--no-install'],cwd=app,env=env,check=True,stdout=subprocess.DEVNULL)
    manifest=ET.parse(app/'android/app/src/main/AndroidManifest.xml').getroot()
    def declared(tag,node=None):
        return {x.get(A+'name'):x.get(T+'node') for x in (node if node is not None else manifest).iter(tag)}
    permissions=declared('uses-permission')
    active=sorted(k for k,v in permissions.items() if v!='remove')
    assert active==['android.permission.SCHEDULE_EXACT_ALARM','android.permission.VIBRATE'],active
    for name in ('INTERNET','SYSTEM_ALERT_WINDOW','READ_EXTERNAL_STORAGE','WRITE_EXTERNAL_STORAGE','RECORD_AUDIO','CAMERA','ACCESS_FINE_LOCATION'):
        assert permissions['android.permission.'+name]=='remove',name
    for name in ('com.google.android.c2dm.permission.RECEIVE','android.permission.ACCESS_NETWORK_STATE','com.google.android.finsky.permission.BIND_GET_INSTALL_REFERRER_SERVICE'):
        assert permissions[name]=='remove',name
    application=manifest.find('application')
    assert application.get(A+'allowBackup')=='false' and application.get(A+'usesCleartextTraffic') in (None,'false')
    assert application.get(A+'localeConfig')=='@xml/locales_config'
    assert [x.get(A+'name') for x in ET.parse(app/'android/app/src/main/res/xml/locales_config.xml').getroot()]==['en','zh-Hans','zh-Hant']
    assert declared('provider')['com.google.firebase.provider.FirebaseInitProvider']=='remove'
    assert declared('service')['expo.modules.notifications.service.ExpoFirebaseMessagingService']=='remove'
    assert declared('receiver')=={'com.google.firebase.iid.FirebaseInstanceIdReceiver':'remove'}
    assert [k for k,v in declared('activity').items()]==['.MainActivity']
    gradle=(app/'android/app/build.gradle').read_text()
    release=gradle[gradle.index('release {',gradle.index('buildTypes {')):]
    assert 'signingConfig signingConfigs.debug' not in release
    assert re.findall(r"(?:applicationId|namespace) '([^']+)'",gradle)==[identity['package']]*2
    targets=[p for p in (app/'ios').iterdir() if p.suffix=='.xcodeproj'];assert len(targets)==1
    name=targets[0].stem
    # 兩端的版本與組建編號都來自同一個檔，商店才不會收到對不上的安裝包。
    number=json.loads((root/'core/version.json').read_text())
    assert re.findall(r'versionCode (\d+)',gradle)==[str(number['build'])] and re.findall(r'versionName "([^"]+)"',gradle)==[number['version']]
    entitlements=plistlib.loads((app/'ios'/name/(name+'.entitlements')).read_bytes());assert entitlements=={'com.apple.developer.usernotifications.time-sensitive':True},entitlements
    info=plistlib.loads((app/'ios'/name/'Info.plist').read_bytes())
    assert (info['CFBundleShortVersionString'],info['CFBundleVersion'])==(number['version'],str(number['build'])),info
    assert not info.get('UIBackgroundModes') and not [k for k in info if k.endswith('UsageDescription')],info
    assert info['NSAppTransportSecurity']['NSAllowsArbitraryLoads'] is False
    # 語言看安裝包，不看後台。範本若帶進其他語言的資料夾，商店也會一併列出。
    assert info['CFBundleLocalizations']==['en','zh-Hans','zh-Hant'] and info['CFBundleDevelopmentRegion']=='en',info
    assert not {x.stem for x in (app/'ios'/name).rglob('*.lproj')}-{'en','zh-Hans','zh-Hant','Base'}
    assert not (app/'ios/ExpoWidgetsTarget').exists()
    # 桌面圖示的三層都是圖，沒有退回單一底色。iPhone 的一般、深色、著色三張都在。
    layers=[(x.tag,x.get(A+'drawable')) for x in ET.parse(app/'android/app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml').getroot()]
    assert layers==[(x,'@mipmap/ic_launcher_'+x) for x in ('background','foreground','monochrome')],layers
    icons=json.loads((app/'ios'/name/'Images.xcassets/AppIcon.appiconset/Contents.json').read_text())['images']
    assert [x.get('appearances',[{}])[0].get('value') for x in icons]==[None,'dark','tinted'],icons
    ids=set(re.findall(r'PRODUCT_BUNDLE_IDENTIFIER = "?([^";]+)',(targets[0]/'project.pbxproj').read_text()))
    assert ids=={identity['bundleIdentifier']},ids
    if not identity['package'].startswith('invalid.'):
        # 換成正式識別後，生成的原生專案也不得留有測試識別。
        left=[str(f.relative_to(app)) for p in ('android','ios') for f in (app/p).rglob('*') if f.is_file() and
              any(x in str(f.relative_to(app)).encode()+f.read_bytes() for x in (b'noteonce.lab',b'noteonce/lab',b'noteonce-r110',b'noteonce.r110'))]
        assert not left,left
    # 主清單要涵蓋每個套件說明的系統介面，不多也不少。套件升級後有變動就在這裡停下來。
    def reasons(file):
        manifest=plistlib.loads(file.read_bytes())
        assert manifest['NSPrivacyTracking'] is False and not manifest['NSPrivacyCollectedDataTypes'] and not manifest.get('NSPrivacyTrackingDomains'),file
        return {(x['NSPrivacyAccessedAPIType'],r) for x in manifest['NSPrivacyAccessedAPITypes'] for r in x['NSPrivacyAccessedAPITypeReasons']}
    packages=sorted((app/'node_modules').rglob('PrivacyInfo.xcprivacy'));assert packages
    stated=set().union(*map(reasons,packages));main=reasons(app/'ios'/name/'PrivacyInfo.xcprivacy')
    assert main==stated,{'缺少':sorted(stated-main),'多出':sorted(main-stated)}
    assert 'PrivacyInfo.xcprivacy in Resources' in (targets[0]/'project.pbxproj').read_text()
    print(json.dumps({'android':active,'ios_entitlements':entitlements,'ios_languages':info['CFBundleLocalizations'],'ios_privacy_reasons':sorted(r for _,r in main),'privacy_manifests':len(packages),'android_id':identity['package'],'ios_id':identity['bundleIdentifier'],'result':'PASS'}))
