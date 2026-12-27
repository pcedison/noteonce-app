"""產生測試識別的 App 資料夾。只供試跑安裝程式。"""
import json,pathlib,subprocess,sys
root=pathlib.Path(__file__).resolve().parents[2]; out=pathlib.Path(sys.argv[1]); out.mkdir(parents=True)
p=root/'R1-05/core/identity.json'; d=json.loads(p.read_text()); d['bundleIdentifier']='com.pcedison.noteonce.test'; p.write_text(json.dumps(d))
subprocess.run([sys.executable,root/'R1-05/core_profile.py',out/'app'],check=True)
p=out/'app/app.json'; d=json.loads(p.read_text()); e=d['expo']; e['name']='noteonce test'; e['ios'].pop('entitlements'); e['ios']['infoPlist']['CFBundleDisplayName']='noteonce 測試'; p.write_text(json.dumps(d,ensure_ascii=False))
