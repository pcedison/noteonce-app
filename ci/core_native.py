"""Generate the offline core's native projects and audit their declarations. Nothing is compiled or signed."""
import json,os,plistlib,shutil,subprocess,sys,tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'R1-05'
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
    assert active==['android.permission.VIBRATE'],active
    for name in ('INTERNET','SYSTEM_ALERT_WINDOW','READ_EXTERNAL_STORAGE','WRITE_EXTERNAL_STORAGE','RECORD_AUDIO','CAMERA','ACCESS_FINE_LOCATION'):
        assert permissions['android.permission.'+name]=='remove',name
    for name in ('com.google.android.c2dm.permission.RECEIVE','android.permission.ACCESS_NETWORK_STATE','com.google.android.finsky.permission.BIND_GET_INSTALL_REFERRER_SERVICE'):
        assert permissions[name]=='remove',name
    application=manifest.find('application')
    assert application.get(A+'allowBackup')=='false' and application.get(A+'usesCleartextTraffic') in (None,'false')
    assert declared('provider')['com.google.firebase.provider.FirebaseInitProvider']=='remove'
    assert declared('service')['expo.modules.notifications.service.ExpoFirebaseMessagingService']=='remove'
    assert declared('receiver')=={'com.google.firebase.iid.FirebaseInstanceIdReceiver':'remove'}
    assert [k for k,v in declared('activity').items()]==['.MainActivity']
    gradle=(app/'android/app/build.gradle').read_text()
    release=gradle[gradle.index('release {',gradle.index('buildTypes {')):]
    assert 'signingConfig signingConfigs.debug' not in release
    targets=[p for p in (app/'ios').iterdir() if p.suffix=='.xcodeproj'];assert len(targets)==1
    name=targets[0].stem
    entitlements=plistlib.loads((app/'ios'/name/(name+'.entitlements')).read_bytes());assert entitlements=={},entitlements
    info=plistlib.loads((app/'ios'/name/'Info.plist').read_bytes())
    assert not info.get('UIBackgroundModes') and not [k for k in info if k.endswith('UsageDescription')],info
    assert info['NSAppTransportSecurity']['NSAllowsArbitraryLoads'] is False
    # 語言看安裝包，不看後台。範本若帶進其他語言的資料夾，商店也會一併列出。
    assert info['CFBundleLocalizations']==['zh-Hant'] and info['CFBundleDevelopmentRegion']=='zh-Hant',info
    assert not {x.stem for x in (app/'ios'/name).rglob('*.lproj')}-{'zh-Hant','Base'}
    assert not (app/'ios/ExpoWidgetsTarget').exists()
    print(json.dumps({'android':active,'ios_entitlements':entitlements,'ios_languages':info['CFBundleLocalizations'],'result':'PASS'}))
