"""診斷用：在拋棄式主機上改一份 App 再建置，不進主線。"""
import sys
from pathlib import Path
app = Path(__file__).resolve().parents[2] / 'R1-05/NoteOnce-Expo-R105/App.js'
if sys.argv[1] == 'nudge':
    # 頁面就緒後，把內容暫時移出再放回無障礙樹，迫使網頁重新送出全部項目。
    js = "(()=>{const a=[...document.body.children].filter(e=>!e.inert&&!/^(SCRIPT|STYLE)$/.test(e.tagName));a.forEach(e=>e.inert=true);setTimeout(()=>a.forEach(e=>e.inert=false),120)})();true"
    old = "     setLoaded(true);setError(false);\n     if(!previous){"
    text = app.read_text()
    assert text.count(old) == 1
    app.write_text(text.replace(old, "     setLoaded(true);setError(false);setTimeout(()=>web.current?.injectJavaScript(%r),1500);\n     if(!previous){" % js))
