from smoke import *
import smoke as S
from datetime import date, timedelta

def put(p, raw):
    before = p.evaluate('baseline')
    with p.expect_file_chooser() as chooser:
        p.evaluate('openDataSheet()')
        p.tap('#importBtn')
    chooser.value.set_files({'name': 'fixture.json', 'mimeType': 'application/json', 'buffer': raw})
    p.wait_for_selector('#importGo,#restoreError')
    assert not p.locator('#restoreError').count(), p.inner_text('#restoreError')
    assert p.evaluate('baseline') == before
    p.tap('#importGo')
    p.wait_for_selector('#restoreSuccess')
    p.reload()
    assert p.evaluate('window.noteOnceReady')

def validate(p, data):
    expected = dict(v=1, **{k: v for k, v in data.items() if k not in ('format', 'profile', 'exportedAt', 'app')})
    assert p.evaluate('JSON.stringify(snapshot())===baseline && baseline===localStorage.getItem(LS_KEY) && snapshot()') == expected
with sync_playwright() as pl:
    S.pl = pl
    for n in (20000, 20001):
        p = S.start()
        p.set_default_timeout(15000)
        payload = p.evaluate('buildExport(snapshot(),new Date().toISOString())')
        payload.update(uid=n + 1, routines=[dict(id='r', text='規則', freq=[1, 3, 5])])
        for i in range(n):
            day = str(date(2025, 1, 1) + timedelta(days=i // 100))
            text = '字' * (4998 + i) + '🌿' if i < 2 else '多行\n"茶"👨\u200d👧' if i == 2 else '樣品'
            payload['store'].setdefault(day, []).append(dict(id=i + 1, text=text, done=bool(i % 2)))
        payload = p.evaluate('d=>buildExport(asLibrary(d),new Date().toISOString())', payload)
        print(payload['format'], flush=True)
        put(p, json.dumps(payload, ensure_ascii=False).encode())
        validate(p, payload)
        p.evaluate('openDataSheet()')
        with p.expect_download() as dl:
            p.tap('#exportBtn')
        raw = dl.value.path().read_bytes()
        out = json.loads(raw)
        assert out == dict(payload, exportedAt=out['exportedAt'])
        S.b.close()
        q = S.start()
        q.set_default_timeout(15000)
        put(q, raw)
        validate(q, payload)
        print(n, len(raw), hashlib.sha256(raw).hexdigest(), 'PASS', flush=True)
        S.b.close()
