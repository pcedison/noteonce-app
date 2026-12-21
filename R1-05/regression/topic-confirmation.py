"""Exact embedded UI with a synthetic native peer; never raw-model or OS evidence."""
from pathlib import Path
import hashlib
import json
import sys
from playwright.sync_api import sync_playwright

base = Path(__file__).resolve().parents[1]
embed = json.loads((base / 'NoteOnce-Expo-R105/src/r105.json').read_text())
if hashlib.sha256(embed['html'].encode()).hexdigest() != embed['sha256']:
    raise RuntimeError('Embedded source mismatch')
out = base / 'regression/proof/topic-confirmation'
out.mkdir(parents=True, exist_ok=True)
origin = 'https://noteonce-r110-device.invalid/'
report = dict(scope='Chromium / exact embedded HTML / synthetic native parser and availability peer. No real model, OS, or phone acceptance.', html_sha256=embed['sha256'], checks=[], errors=[], network=[], metrics=dict(A='Not measured: synthetic parser replies cannot establish model accuracy; original raw gate and 8/12 history unchanged.'))
day = '2026-01-12'
rows = [
    dict(id=1, text='虛構奶粉公開購買', done=False, detail=dict(key='00000000-0000-4000-8000-000000000001', fact=dict(kind='buy', at='2025-12-11', amount=300))),
    dict(id=2, text='虛構奶粉私人購買 999', done=False, detail=dict(key='00000000-0000-4000-8000-000000000002', priv=True, fact=dict(kind='buy', at='2025-12-11', amount=999))),
    dict(id=3, text='待買奶粉', done=False),
    dict(id=4, text='無糖奶粉', done=False, detail=dict(key='00000000-0000-4000-8000-000000000004', fact=dict(kind='buy', at='2025-12-11', amount=450))),
    dict(id=5, text='ABC預約', done=False),
    dict(id=6, text='ABC掛號', done=False, detail=dict(key='00000000-0000-4000-8000-000000000006', fact=dict(kind='visit', at='2026-01-13T06:00:00.000Z'))),
    dict(id=7, text='雨傘', done=False),
    dict(id=8, text='雨傘的記事', done=False),
    dict(id=9, text='下一次手帳', done=False, detail=dict(key='00000000-0000-4000-8000-000000000009', fact=dict(kind='visit', at='2026-01-14T06:00:00.000Z'))),
    dict(id=10, text='手帳', done=False, detail=dict(key='00000000-0000-4000-8000-000000000010', fact=dict(kind='visit', at='2026-01-13T06:00:00.000Z'))),
    dict(id=11, text='預約洗牙', done=False, detail=dict(key='00000000-0000-4000-8000-000000000011', fact=dict(kind='visit', at='2026-01-15T06:00:00.000Z'))),
    dict(id=12, text='低脂優格', done=False, detail=dict(key='00000000-0000-4000-8000-000000000012', fact=dict(kind='buy', at='2026-01-12', amount=125))),
    dict(id=13, text='洋蔥', done=False, detail=dict(key='00000000-0000-4000-8000-000000000013', fact=dict(kind='buy', at='2026-01-11', amount=35))),
    dict(id=14, text='洋蔥', done=False, detail=dict(key='00000000-0000-4000-8000-000000000014', fact=dict(kind='buy', at='2026-01-12', amount=999))),
]
seed = dict(v=1, uid=100, store={day: rows}, routines=[], themePref=None, noteTheme='green', hintShown=True, lastRollAsk=None)
hook = """(() => {
 localStorage.setItem('noteonce.r110.expo.device.20261220', SEED);
 window.peer={wire:[],pending:[]};
 window.ReactNativeWebView={postMessage(raw){
  const m=JSON.parse(raw);peer.wire.push(m);
  if(m.event==='queryStatus')queueMicrotask(()=>window.noteOnceCapability?.(m.serial,'apple'));
  if(m.event==='queryPlan')peer.pending.push(m);
 }};
})();""".replace('SEED', json.dumps(json.dumps(seed, ensure_ascii=False), ensure_ascii=False))

def check(value, label):
    if not value:
        raise AssertionError(label)
    report['checks'].append(label)

with sync_playwright() as pl:
    browser = pl.chromium.launch(executable_path=sys.argv[1], args=['--disable-gpu', '--disable-background-networking'])
    report['browser'] = browser.version
    context = browser.new_context(viewport=dict(width=402, height=874), timezone_id='Asia/Taipei', locale='zh-TW', has_touch=True, is_mobile=True, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(5000)
    page.clock.set_fixed_time('2026-01-12T01:00:00Z')
    page.add_init_script(hook)
    def route(req):
        if req.request.url == origin:
            req.fulfill(content_type='text/html', body=embed['html'])
        else:
            report['network'].append(req.request.url)
            req.abort()
    context.route('**/*', route)
    page.on('pageerror', lambda e: report['errors'].append(str(e)))
    try:
        page.goto(origin)
        page.evaluate('window.noteOnceReady')
        def wait_js(code):
            for _ in range(100):
                if page.evaluate(code): return
                page.wait_for_timeout(50)
            raise AssertionError('Timed out: ' + code)
        wait_js("storageState==='ready'")
        original = page.evaluate('localStorage.getItem(LS_KEY)')
        def enter(q):
            page.evaluate('closeSheet();search104()')
            page.click('#ask104')
            page.fill('#query104', q)
        def body(): return page.inner_text('#hits104')
        def ids(): return page.locator('#hits104 [data-hit]').evaluate_all('(xs)=>xs.map(x=>+x.dataset.source)')
        def reply(raw):
            return page.evaluate('(raw)=>{const m=peer.pending.shift();if(!m)throw Error("missing request");window.noteOncePlan(m.key,raw);return m}', raw)
        def enable():
            page.evaluate('closeSheet();deviceSettings()')
            page.click('#consent110')
            check(page.evaluate('deviceEnabled()'), 'explicit consent enabled through the UI')
        enter('上個月買無糖奶粉花多少')
        check(page.locator('#topicReview').count() == 0 and 'NT$450' in body(), 'complete rules topic runs directly without an extra confirmation')
        check(4 in ids() and 1 not in ids() and 2 not in ids(), 'qualifier and private exclusion agree with displayed evidence')
        check(page.evaluate("peer.wire.filter(x=>['queryStatus','queryPlan'].includes(x.event)).length") == 0, 'AI off does not probe capability or parse questions')
        enter('奶粉')
        check('本機關鍵字' in body() and 'NT$' not in body() and sorted(ids()) == [1, 3, 4], 'bare keyword reads literal text including unconfirmed notes without financial inference')
        enter('我什麼時候買過無糖奶粉？')
        check('2025-12-11' in body() and ids() == [4] and page.locator('#topicReview').count() == 0, 'explicit purchase-history question retains confirmed event dates and the full qualifier')
        enter('我買了低脂優格，一共花多少錢？')
        check(page.locator('#topicReview').count() == 0 and 'NT$125' in body() and ids() == [12], 'natural clause punctuation is not counted as part of a complete topic')
        enter('我昨天買的洋蔥一共花多少？')
        check(page.locator('#topicReview').count() == 0 and 'NT$35' in body() and ids() == [13], 'first-person date framing retains yesterday and excludes today evidence')
        enter('幫我查雨傘的記事')
        check(page.locator('#topicReview').is_visible() and 'NT$' not in body() and not ids(), 'ambiguous unquoted name has no answer before confirmation')
        old = page.query_selector('[data-query-topic]')
        page.click('#cancelTopic')
        check('已取消' in body() and not ids() and page.locator('#topicReview').count() == 0, 'cancel leaves no hidden rules answer')
        old.evaluate('(b)=>b.click()')
        check('已取消' in body() and not ids(), 'detached confirmation cannot resurrect a cancelled query')
        enter('幫我查雨傘的記事')
        page.get_by_role('button', name='查「雨傘的記事」', exact=True).click()
        check(ids() == [8] and '本機關鍵字 · 1 筆' in body(), 'confirmed complete name is not truncated by legacy fallback')
        page.click('[data-source="8"]')
        check('雨傘的記事' in page.inner_text('#sheet') and '原文與時間線' in page.inner_text('#sheet'), 'confirmed result opens its actual source evidence')
        enter('幫我查ABC預約')
        check(ids() == [5] and page.locator('#topicReview').count() == 0, 'explicit text framing does not turn a proper name into appointment intent')
        enter('下一次手帳預約是幾點')
        check(page.locator('#topicReview').is_visible() and not ids(), 'ambiguous next-appointment boundary is intercepted')
        check('引號標出完整名稱' in body(), 'bounded candidate list offers an explicit way to supply a missing full name')
        enter('「下一次手帳」預約是幾點')
        check(ids() == [9] and 10 not in ids(), 'explicit full proper name is preserved rather than an earlier short-name appointment')
        enter('幫我查雨傘的記事')
        stale = page.query_selector('[data-query-topic]')
        page.click('#range30')
        stale.evaluate('(b)=>b.click()')
        check(page.locator('#topicReview').is_visible() and not ids(), 'range change invalidates the previous topic offer')
        check('近 30 天' in page.inner_text('#topicReview'), 'confirmation names the retained action and search scope')
        stale = page.query_selector('[data-query-topic]')
        page.clock.set_fixed_time('2026-01-13T01:00:00Z')
        page.evaluate('refreshDay()')
        stale.evaluate('(b)=>b.click()')
        check(page.locator('#topicReview').is_visible() and not ids(), 'day rollover expires and redraws a pending confirmation')
        page.clock.set_fixed_time('2026-01-12T01:00:00Z')
        page.evaluate('refreshDay()')
        stale = page.query_selector('[data-query-topic]')
        page.evaluate('closeSheet();search104()')
        stale.evaluate('(b)=>b.click()')
        check(page.locator('#topicReview').count() == 0 and not ids(), 'closing and reopening search cannot reuse an old topic offer')
        for q in ['這個月用現金買奶粉花多少', '奶粉和咖啡花多少', '今天沒有買奶粉花多少', '明年買奶粉花多少', '本月買茶葉含服務費總共花多少錢？', '今年買花束只統計婚禮用的花多少？', '買奶粉退款後花多少錢', '買奶粉扣點數花多少錢', '買奶粉但未拆封花多少錢', '買奶粉用過的花多少錢', '買奶粉仍未開罐花多少錢']:
            enter(q)
            check('NT$' not in body() and not ids() and page.locator('#topicReview').count() == 0, 'unsupported condition remains blocked: ' + q)
        enable()
        enter('買奶粉退款後花多少錢')
        page.locator('#deviceAsk').wait_for(state='visible')
        page.click('#deviceAsk')
        wait_js('peer.pending.length===1')
        reply('{"intent":"buy","topic":"奶粉"}')
        check('NT$' not in body() and not ids() and page.locator('#topicReview').count() == 0, 'synthetic raw topic cannot turn an unsupported refund predicate into a confirmable topic')
        enter('上個月買無糖奶粉花多少')
        page.locator('#deviceAsk').wait_for(state='visible')
        page.click('#deviceAsk')
        wait_js('peer.pending.length===1')
        packet = reply('{"intent":"buy","topic":"奶粉"}')
        check(packet['question'] == '上個月買無糖奶粉花多少' and set(packet) == {'v', 'event', 'key', 'question'}, 'model request contains only the original question and routing metadata')
        check(page.locator('#topicReview').is_visible() and 'NT$' not in body() and not ids(), 'model dropping a qualifier cannot auto-calculate')
        page.get_by_role('button', name='查「無糖奶粉」', exact=True).click()
        check('NT$450' in body() and ids() == [4], 'confirmed query uses the full qualifier and actual event amount')
        page.click('#deviceAsk')
        wait_js('peer.pending.length===1')
        reply('{"intent":"buy","topic":"奶粉"}')
        page.evaluate("store['2026-01-12'].find(n=>n.id===4).detail.fact.amount=475")
        page.get_by_role('button', name='查「無糖奶粉」', exact=True).click()
        check('NT$475' in body() and ids() == [4], 'confirmation computes from current evidence rather than a pre-confirmation amount')
        page.evaluate("store['2026-01-12'].find(n=>n.id===4).detail.fact.amount=450")
        enter('下一次手帳預約是幾點')
        page.click('#deviceAsk')
        wait_js('peer.pending.length===1')
        reply('{"intent":"visit","topic":"下一次手帳"}')
        page.get_by_role('button', name='查「下一次手帳」', exact=True).click()
        check(ids() == [9] and 10 not in ids(), 'confirmed model candidate retains the full next-prefixed name and exact source')
        enter('幫我查雨傘的記事')
        stale = page.query_selector('[data-query-topic]')
        page.fill('#query104', '幫我查ABC預約')
        stale.evaluate('(b)=>b.click()')
        check(page.input_value('#query104') == '幫我查ABC預約' and ids() == [5], 'changed question invalidates the previous confirmation')
        page.locator('#deviceAsk').wait_for(state='visible')
        page.click('#deviceAsk')
        wait_js('peer.pending.length===1')
        packet = page.evaluate('peer.pending[0]')
        check(packet['question'] == '幫我查ABC預約', 'original case is preserved in the model question')
        page.fill('#query104', '幫我查雨傘的記事')
        reply('{"intent":"text","topic":"ABC預約"}')
        check(page.locator('#topicReview').is_visible() and not ids(), 'late model reply cannot overwrite a new question')
        page.click('#deviceAsk')
        wait_js('peer.pending.length===1')
        page.evaluate('deviceSettings()')
        page.click('#consent110')
        check(not page.evaluate('deviceEnabled()'), 'consent is revoked through the UI')
        reply('{"intent":"text","topic":"雨傘"}')
        count = page.evaluate("peer.wire.filter(x=>x.event==='queryPlan').length")
        enter('幫我查雨傘的記事')
        check(page.locator('#deviceAsk').is_hidden() and page.evaluate("peer.wire.filter(x=>x.event==='queryPlan').length") == count and not ids(), 'revoke blocks new native calls and stale result adoption')
        check(page.evaluate('localStorage.getItem(LS_KEY)') == original, 'model, confirmation, cancellation and source review never write notes')
        check(not report['errors'] and not report['network'], 'no script errors or external requests')
        report['metrics'].update({
            'B': dict(scope='four selected accepted-query checks, including one changed-evidence check', accepted_checked=4, correct_answer_and_sources=4, explicit_cancel_checked=1),
            'C': dict(scope='AI-off UI fixture subset; refusals are not answers; bare keyword is text only', direct_answers_checked=7, correct_answer_and_sources=7, unsupported_refusals_checked=11, unsafe_answers_observed=0),
            'D': dict(scope='See topic-metrics.json for fixed golden and held-out matrices; UI lifecycle/refusal checks are separate, not population rates.', unsupported_synthetic_raw_refusals_checked=1),
            'E': dict(scope='selected direct and accepted-query fixture checks', answer_and_source_checks=11, consistent=11, private_exclusion_checked=True, live_evidence_recomputed=True),
        })
        page.screenshot(path=out/'conditional-review.png')
        report['status'] = 'PASS'
    except Exception as error:
        report['status'] = 'FAIL'
        report['failure'] = str(error)
        report['storage_state_at_failure'] = page.evaluate('storageState')
        page.screenshot(path=out/'failure.png')
        raise
    finally:
        (out/'ui-results.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        browser.close()
print(len(report['checks']), 'checks passed; synthetic parser only')
