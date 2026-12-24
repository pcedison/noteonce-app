"""診斷用：在拋棄式主機上改一份 App 再建置，不進主線。"""
import sys
from pathlib import Path
app = Path(__file__).resolve().parents[2] / 'R1-05/NoteOnce-Expo-R105/App.js'
text = app.read_text()


def sub(old, new):
    global text
    assert text.count(old) == 1, old
    text = text.replace(old, new)


READY = "     setLoaded(true);setError(false);\n     if(!previous){"
STATE = " const [checking,setChecking]=useState(false);\n"
HIDE = "importantForAccessibility={covered?'no-hide-descendants':'auto'}"


def inject(js, wait=1500):
    sub(READY, READY.replace("setError(false);", "setError(false);setTimeout(()=>web.current?.injectJavaScript(%r),%d);" % (js, wait)))


name = sys.argv[1]
if name == 'inert':
    inject("(()=>{const a=[...document.body.children].filter(e=>!e.inert&&!/^(SCRIPT|STYLE)$/.test(e.tagName));a.forEach(e=>e.inert=true);setTimeout(()=>a.forEach(e=>e.inert=false),120)})();true")
elif name == 'body':
    inject("(()=>{const b=document.body;if(b.inert||document.activeElement!==b)return;b.inert=true;setTimeout(()=>{b.inert=false},120)})();true")
elif name == 'display':
    inject("(()=>{const e=document.body;e.style.display='none';void e.offsetHeight;requestAnimationFrame(()=>requestAnimationFrame(()=>{e.style.display=''}))})();true")
elif name == 'veil':
    sub(STATE, STATE + " const [veil,setVeil]=useState(false);\n")
    sub(READY, READY.replace("setError(false);", "setError(false);setTimeout(()=>{setVeil(true);setTimeout(()=>setVeil(false),500)},1000);"))
    sub(HIDE, HIDE.replace('covered?', '(covered||veil)?'))
elif name == 'resize':
    sub(STATE, STATE + " const [veil,setVeil]=useState(false);\n")
    sub(READY, READY.replace("setError(false);", "setError(false);setTimeout(()=>{setVeil(true);setTimeout(()=>setVeil(false),400)},1000);"))
    sub("style={[s.page,lift>0&&{paddingBottom:lift}]}", "style={[s.page,lift>0&&{paddingBottom:lift},veil&&{paddingBottom:lift+2}]}")
elif name == 'reload':
    sub("function Host({", "let mounts=0;\nfunction Host({")
    sub(STATE, STATE + " const again=useRef(null);if(again.current===null)again.current=++mounts>1;\n")
    sub(READY, "     if(again.current){again.current=false;web.current?.reload();return}\n" + READY)
app.write_text(text)
