"""三種語言的首發版頁面：同一批操作在英文與簡體都走一遍，核對文字、版面與存下的內容。不是原生證據。
用法：python3 ci/languages.py。設 SHOTS=資料夾 時另存畫面。"""
import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1] / 'R1-05'
sys.path.insert(0, str(Path(__file__).resolve().parent / 'native'))
import run

IDENTITY = json.loads((ROOT / 'core/identity.json').read_text())
KEY = IDENTITY['storageKey']
HOST = """window.events=[];window.ReactNativeWebView={postMessage:x=>{x=JSON.parse(x);
 x.copy?queueMicrotask(()=>window.noteOnceCopyReply({id:x.id,state:x.last?'saved':'ok',items:[],damaged:0})):events.push(x)}};"""
# 看得到或讀屏讀得到的文字。輸入框的內容與記事本身是使用者寫的，不算介面。
SEEN = """()=>{const out=[];for(const e of document.body.querySelectorAll('*')){
 if(['SCRIPT','STYLE'].includes(e.tagName)||e.closest('[inert]')||!e.checkVisibility({visibilityProperty:true}))continue;
 for(const n of e.childNodes)if(n.nodeType===3&&n.data.trim())out.push(n.data.trim());
 for(const a of ['aria-label','placeholder','title'])if(e.getAttribute(a))out.push(e.getAttribute(a))}return out}"""
WIDE = """()=>[...document.querySelectorAll('body *')].filter(e=>e.checkVisibility({opacityProperty:true,visibilityProperty:true})&&!e.closest('[inert]')
 &&!e.closest('#track')&&!['WD','‹','›'].includes(e.innerText?.trim())&&(e.getBoundingClientRect().right>innerWidth+1&&e.getBoundingClientRect().left<innerWidth
 ||e.matches('button,h3,h4,label,.brief,.sub')&&e.clientWidth&&e.scrollWidth>e.clientWidth+1)).map(e=>(e.id||e.className||e.tagName)+'｜'+(e.innerText||'').slice(0,40))"""
# 報紙風格的報頭文字和右上角的月曆按鈕重疊。
CROWDED = """()=>{const b=document.querySelector('.masthead b'),r=document.createRange();if(!b.checkVisibility())return false;r.selectNodeContents(b);
 const p=r.getBoundingClientRect(),q=document.getElementById('calendar104').getBoundingClientRect();return p.right>q.left&&p.bottom>q.top}"""
# 英文由幾段文字接起來時，漏空格或單複數不對。
GLUED = re.compile(r'[a-hj-z0-9][A-Z][a-z]|\b1 (repeat )?\w+s\b')
CHINESE = re.compile(r'[\u3000-\u303f\u4e00-\u9fff\uff00-\uffef]')
WORDS = {
    'en': dict(start='Start writing', add='Buy oat milk', edited='Buy two oat milks', find='two oat', done='Everything here is done', undo='Undo', daily='Daily', month='Dec · ', today='Today · Done 0 / 1', date='Dec 25', kept='Settings', version='Version 1.1.0', evening='Reminders',
               clock='', states={'ready': 'On', 'off': 'Off', 'denied': 'Notifications are not allowed', 'late': 'On', 'error': 'did not confirm', 'waiting': 'Checking'}),
    'hans': dict(start='开始写', add='买燕麦奶', edited='买两瓶燕麦奶', find='两瓶', done='这一页，都完成了', undo='撤销', daily='每天', month='12月 · ', today='今天　已完成 0 / 1', date='12月25日', kept='设置', version='版本　1.1.0', evening='本机提醒',
                 clock='晚上 9:00', states={'ready': '已开启', 'off': '已关闭', 'denied': '手机没有允许通知', 'late': '已开启', 'error': '系统未确认', 'waiting': '正在核对'}),
}

# 今天固定是 2026-12-25。每一組是 [日期, 做完沒有, 其他欄位]，和英文、簡體該出現的三格。
PAST = {
    'usual': ([('2026-12-20', True, {}), ('2026-12-12', True, {}), ('2026-12-05', True, {}), ('2026-11-20', True, {})],
              (['Dec 20｜5 days ago', 'Every 8 days｜7–15 days', 'Dec 28｜Estimate'], ['12月20日｜5 天前', '约 8 天｜7～15 天', '12月28日｜推估'])),
    'late': ([('2026-12-24', False, {}), ('2026-12-10', True, {}), ('2026-12-03', True, {}), ('2026-11-26', True, {})],
             (['Dec 10｜15 days ago', 'Every 7 days｜The same each time', 'Dec 17｜Estimate, now past by 8 days'], ['12月10日｜15 天前', '约 7 天｜每次都一样', '12月17日｜推估，已过 8 天'])),
    'once': ([('2026-12-25', True, {})],
             (['Today｜Done', '—｜Needs at least two times', '—｜Needs at least three times'], ['今天｜做过了', '—｜两次以上才算得出来', '—｜三次以上才推估'])),
    'written': ([('2026-12-24', False, {}), ('2026-12-23', False, {}), ('2025-12-22', True, {'priv': True})],
                (['Dec 24｜Yesterday', 'Daily｜Only two times so far', '—｜Needs at least three times'], ['12月24日｜昨天', '每天｜只有两次，仅供参考', '—｜三次以上才推估'])),
    'planned': ([('2027-01-03', False, {}), ('2025-12-25', True, {}), ('2025-06-25', True, {})],
                (['Dec 25, 2025｜365 days ago', 'Every 183 days｜Only two times so far', 'Jan 3, 2027｜Planned'], ['2025年12月25日｜365 天前', '约 183 天｜只有两次，仅供参考', '2027年1月3日｜已经排好'])),
}


def traditional():
    """繁體頁面用過、簡體頁面不該再出現的字。從兩份頁面的對照表算出來。"""
    table = json.loads((ROOT / 'core/lang/hans.json').read_text())['text']
    old = set(''.join(k for k in table if not k.startswith('=')))
    new = set(''.join(v for k, v in table.items() if not k.startswith('=')))
    # 這幾個字繁簡同形，只是簡體改寫後沒再用到。
    return {c for c in old - new if '\u4e00' <= c <= '\u9fff'} - set('代依品增套援料曳案略程著隔照')


def main():
    shots = os.environ.get('SHOTS')
    wrong = traditional()
    assert len(wrong) > 150 and '記' in wrong and '設' in wrong, len(wrong)
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        core = Path(folder) / 'app'
        subprocess.run([sys.executable, ROOT / 'core_profile.py', core], check=True, stdout=subprocess.DEVNULL)
        pages = {name: json.loads((core / 'src' / file).read_text())['html'] for name, file in (('hant', 'r105.json'), ('en', 'page.en.json'), ('hans', 'page.hans.json'))}
        browser = pw.chromium.launch()
        for name in ('en', 'hans'):
            words = WORDS[name]
            for width, height, large in ((402, 874, False), (360, 640, False), (320, 568, True)):
                context = browser.new_context(timezone_id='Asia/Taipei', viewport={'width': width, 'height': height}, user_agent='Mozilla/5.0 (Linux; Android 16)', locale='en-US' if name == 'en' else 'zh-CN')
                page = context.new_page()
                page.set_default_timeout(6000)
                page.clock.set_fixed_time('2026-12-25T01:41:00Z')
                errors, outside, using = [], [], [name]
                page.on('pageerror', lambda e: errors.append(str(e)))

                def answer(route):
                    if route.request.url == IDENTITY['origin']:
                        route.fulfill(body=pages[using[0]], content_type='text/html')
                    elif route.request.url == IDENTITY['origin'] + 'empty':
                        route.fulfill(body='<title>empty</title>', content_type='text/html')
                    else:
                        outside.append(route.request.url)
                        route.abort()
                page.route('**/*', answer)
                page.add_init_script(HOST)
                stage = [0]

                def start(raw=None):
                    # 空字串是把資料全部清掉，回到第一次打開的樣子。
                    if raw is not None:
                        # 連保護副本一起換掉，否則 App 會正確地停下來問要用哪一份。
                        page.goto(IDENTITY['origin'] + 'empty')
                        page.evaluate('''async([k,v])=>{localStorage.clear();if(v)localStorage.setItem(k,v);
                          for(const d of await indexedDB.databases())await new Promise(r=>indexedDB.deleteDatabase(d.name).onsuccess=r)}''', [KEY, raw])
                    page.goto(IDENTITY['origin'])
                    assert page.evaluate('window.noteOnceReady') is not None

                def look(what, notes=()):
                    page.wait_for_timeout(450)
                    stage[0] += 1
                    if shots:
                        page.screenshot(path='%s/%s-%d-%02d-%s.png' % (shots, name, width, stage[0], what))
                    for text in page.evaluate(SEEN):
                        for note in notes:
                            text = text.replace(note, '')
                        bad = CHINESE.search(text) if name == 'en' else [c for c in text if c in wrong]
                        assert not bad, (name, what, text, bad)
                        assert name != 'en' or not GLUED.search(text), (name, what, text)
                    wide = [x for x in page.evaluate(WIDE) if not x.startswith(('nextWeek', 'prevWeek'))]
                    assert not wide, (name, width, what, wide)
                    assert not page.evaluate(CROWDED), (name, width, what, '報頭壓到月曆按鈕')

                def close():
                    for _ in range(4):
                        if page.evaluate('sheetOpen'):
                            page.evaluate('closeSheet()')
                            page.wait_for_timeout(350)

                def until(js):
                    # 正式頁面禁止字串程式碼，不能用 wait_for_function。
                    for _ in range(150):
                        if page.evaluate(js):
                            return
                        page.wait_for_timeout(40)
                    raise AssertionError((name, js))

                def stored():
                    return json.loads(page.evaluate('k=>localStorage.getItem(k)', KEY))

                start()
                # 第一次打開的歡迎頁。只出現一次，後面的頁面這時不能被讀屏或鍵盤走到。
                look('welcome')
                assert page.evaluate("document.activeElement.id==='welcomeTitle'&&$('#screen').inert")
                start()
                assert not page.locator('#welcome').count(), '有記事庫之後仍出現歡迎頁'
                start('')
                page.click('#welcomeImport')
                expect(page.locator('#importBtn')).to_be_visible()
                assert page.evaluate("events.some(x=>x.event==='pick'||x.action==='pick'||JSON.stringify(x).includes('pick'))"), '沒有直接打開選檔'
                assert not page.evaluate("$('#screen').inert")
                start('')
                page.get_by_text(words['start'], exact=True).click()
                assert page.evaluate("document.activeElement.id") == 'noteInput'
                if large:
                    page.click('#prefs104')
                    page.click('#large')
                    page.wait_for_timeout(300)
                    close()
                look('empty')
                expect(page.locator('#dBig')).to_have_text(words['date'])
                assert page.evaluate('document.documentElement.lang') == {'en': 'en', 'hans': 'zh-Hans'}[name]
                page.fill('#noteInput', words['add'])
                page.click('#addBtn')
                expect(page.locator('#dayMeta')).to_have_text(words['today'])
                note = [words['add'], words['edited']]
                look('today', note)
                # 編輯：提醒時間、重複、事件資料。
                page.locator('.note-text').first.click()
                page.wait_for_timeout(450)
                page.fill('#rem104', '2026-12-26T21:00')
                look('edit', note)
                assert (page.locator('#facts').count() == 0) == (name == 'en')
                line = page.locator('#rem104+.clock')
                assert (line.inner_text() if line.count() else '') == words['clock']
                page.fill('#editTa', words['edited'])
                page.click('#freqOpen')
                look('repeat', note)
                page.get_by_text(words['daily'], exact=True).click()
                page.click('#freqApply')
                page.click('#editSave')
                expect(page.locator('.note-text').first).to_contain_text(words['edited'])
                page.locator('.check').first.click()
                expect(page.get_by_text(words['done'])).to_be_visible()
                look('stamp', note)
                assert stored()['routines'][0]['freq'] == 'daily'
                # 搜尋。英文版沒有「問一句」。
                page.click('#find104')
                page.fill('#query104', words['find'])
                expect(page.locator('#hits104 mark')).to_have_text(words['find'])
                look('search', note)
                assert (page.locator('#ask104').count() == 0) == (name == 'en')
                close()
                # 設定、提醒的每一種狀態、關於、政策、資料與備份。
                page.click('#prefs104')
                look('settings')
                page.click('#alerts105')
                for state, shown in words['states'].items():
                    page.evaluate('s=>r105AlertResult(s)', state)
                    expect(page.locator('#alertStatus')).to_contain_text(shown)
                    look('alert-' + state)
                close()
                page.click('#prefs104')
                page.click('#about104')
                expect(page.locator('#sheet')).to_contain_text(words['version'])
                look('about')
                page.click('#policy105')
                look('policy')
                assert '{' not in page.inner_text('#sheet')
                close()
                page.click('#prefs104')
                page.click('#data104')
                look('data')
                close()
                # 有昨天沒做完的事、很多筆與各種欄位的一天。
                full = run.library({'2026-12-25': [(words['add'], False, {'remind': '2026-12-26T02:00:00.000Z', 'priv': True}), (words['edited'], True)], '2026-12-24': [(words['add'], False)],
                                    '2026-12-20': [(words['add'], False)], '2026-12-18': [(words['edited'], True)], '2025-12-25': [(words['add'], True)]})
                # 前半段是預設風格，後半段換一種。大字跟著資料走，放回資料後也要留著。
                full = json.loads(full) | {'prefs': {'large': large}, 'noteTheme': {402: 'minimal', 360: 'paper', 320: 'newspaper'}[width]}
                full = json.dumps(full, ensure_ascii=False, separators=(',', ':'))
                start(full)
                look('roll', note)
                for button in ('#batch', '#roll104', '#history'):
                    page.click('#more104')
                    look('more', note)
                    page.click(button)
                    look(button[1:], note)
                    close()
                page.click('#more104')
                page.click('#batch')
                page.locator('.select104 input').first.check()
                look('chosen', note)
                page.click('#remove')
                look('remove', note)
                page.click('#yes104')
                page.wait_for_timeout(300)
                look('removed', note)
                page.get_by_text(words['undo'], exact=True).click()
                page.wait_for_timeout(500)
                assert stored()['store'] == json.loads(full)['store'], '刪除後復原，內容不同'
                # 搜尋到的事，上面說明上次、多久一次、下次。每一種說法都要念得通，字放大也不能超出。
                for shape, (rows, shown) in PAST.items():
                    start(json.dumps(json.loads(run.library({day: [(words['add'], done, more)] for day, done, more in rows})) | {'prefs': {'large': large}}, ensure_ascii=False, separators=(',', ':')))
                    page.click('#find104')
                    page.fill('#query104', words['add'])
                    look('past-' + shape, note)
                    cells = page.locator('.past dd').all_inner_texts()
                    assert [x.replace('\n', '｜') for x in cells] == shown[name == 'hans'], (name, shape, cells)
                    assert page.evaluate("$('.past').getBoundingClientRect().bottom<=$('#hits104 .xbtn').getBoundingClientRect().top")
                    if name == 'hans' and shape == 'usual':
                        page.click('#ask104')
                        page.fill('#query104', '多久买一次燕麦奶？')
                        look('past-ask', note)
                        assert page.locator('#hits104 p').first.inner_text() == '“买燕麦奶”' and page.locator('.past dd').count() == 3 and page.locator('#hits104 .xbtn').count() == 4
                    close()
                # 保護紀錄對不上時的說明，以及空間滿了的說明。
                start(full)
                early = page.evaluate('k=>localStorage.getItem(k)', KEY)
                page.fill('#noteInput', words['add'])
                page.click('#addBtn')
                until("!submitting&&input.value===''")
                page.evaluate('''async raw=>{const rows=(await slotOperation(false,t=>t.getAll())).result.filter(r=>!r.phase);
                  await slotOperation(true,t=>{for(const r of rows)t.put({...r,after:'f'.repeat(64)},r.before)});localStorage.setItem(LS_KEY,raw)}''', early)
                page.goto(IDENTITY['origin'])
                until("storageState==='journal'")
                page.wait_for_selector('#relink')
                look('relink', note)
                page.click('#relink')
                until("storageState==='ready'&&!submitting&&!sheetOpen")
                look('relinked', note)
                page.evaluate("()=>{storageFull=true;drafts.set(dkey(current),{value:'x',failed:true});showStorage()}")
                look('full', note)
                page.evaluate("()=>{storageState='write';showStorage()}")
                look('full-change', note)
                start(full)
                page.click('#calendar104')
                expect(page.locator('#mLabel')).to_contain_text(words['month'])
                look('month', note)
                page.click('#mLabel')
                look('months', note)
                close()
                page.evaluate('exitMonth?.()') if page.evaluate("typeof exitMonth==='function'") else page.keyboard.press('Escape')
                page.wait_for_timeout(600)
                page.click('#more104')
                page.click('#browse')
                look('browse', note)
                page.keyboard.press('Escape')
                page.wait_for_timeout(600)
                # 出錯時的每一句話。
                for state in ('loading', 'restore', 'journal', 'read', 'invalid', 'changed', 'missing', 'copy', 'unknown', 'write'):
                    page.evaluate('s=>{storageState=s;showStorage()}', state)
                    look('state-' + state, note)
                page.evaluate("storageState='ready';showStorage();offerBlank()")
                look('blank', note)
                close()
                page.evaluate('raw=>{divergence={raw:baseline,copy:raw};chooseCopy()}', run.library({'2026-12-25': [(words['add'], False)]}))
                look('two-copies', note)
                page.evaluate('divergence=null')
                close()
                page.evaluate('openDateSheet()')
                look('date', note)
                close()
                page.evaluate('organize(true)')
                page.click('#all104')
                page.click('#rollGo')
                look('rolled', note)
                # 匯入的預覽，以及由兩段文字組成的錯誤訊息。
                for what, change in (('preview', "x.store['2026-12-19']=[{id:x.uid++,text:x.store['2026-12-18'][0].text,done:false}]"), ('refused', 'x.extra=1')):
                    page.evaluate('''change=>{const x=structuredClone(buildExport(snapshot(),new Date().toISOString()));new Function('x',change)(x);
                      noteOnceFiles.pick=async()=>JSON.stringify(x);openDataSheet()}''', change)
                    page.click('#importBtn')
                    page.wait_for_selector('#importGo' if what == 'preview' else '#restoreError')
                    look('import-' + what, note)
                    close()
                page.fill('#noteInput', words['add'])
                page.evaluate('rememberDraft();r105Back()')
                look('back', note)
                close()
                # 草稿留在別天，重開時提示。
                page.fill('#noteInput', '')
                page.evaluate('gotoDate(addDays(today,1),false)')
                page.fill('#noteInput', words['add'])
                page.evaluate('rememberDraft()')
                start()
                expect(page.locator('#toast.show')).to_be_visible()
                look('draft', note)
                # 換語言不換資料：同一個儲存鍵，換成繁體頁面後內容原樣讀得到。
                before = page.evaluate('k=>localStorage.getItem(k)', KEY)
                using[0] = 'hant'
                start()
                assert page.evaluate('storageState') == 'ready' and page.evaluate('k=>localStorage.getItem(k)', KEY) == before
                expect(page.locator('#dBig')).to_have_text('12月25日')
                assert not errors and not outside, (errors, outside)
                context.close()
            print('PASS', name, 'interface')
        # App Store 不希望 App 裡提到其他手機平台，所以政策只寫目前這個平台。
        for agent, other in (('Mozilla/5.0 (iPhone; CPU iPhone OS 26_5 like Mac OS X)', ('Android', 'Google')), ('Mozilla/5.0 (Linux; Android 16)', ('iPhone', 'iCloud', 'App Store'))):
            for name, html in pages.items():
                context = browser.new_context(user_agent=agent, viewport={'width': 402, 'height': 874})
                page = context.new_page()
                page.route('**/*', lambda route: route.fulfill(body=html, content_type='text/html') if route.request.url == IDENTITY['origin'] else route.abort())
                page.goto(IDENTITY['origin'])
                assert page.evaluate('window.noteOnceReady')
                for button in ('#prefs104', '#about104', '#policy105'):
                    page.click(button)
                text = page.inner_text('#sheet')
                assert 'Vibebrick LLC' in text and not [w for w in other if w in text] and '<' not in text, (agent, name, text)
                context.close()
        print('PASS policy per platform')
        # 記事下方寫的提醒狀態要跟著開關與手機的授權立刻換。私人記事不會響，不能寫成會。
        for name, on, off in (('hant', '提醒 12/26', '提醒紀錄 12/26'), ('hans', '提醒 12/26', '提醒记录 12/26'), ('en', 'Reminder Dec 26', 'Reminder off · Dec 26')):
            context = browser.new_context(timezone_id='Asia/Taipei', viewport={'width': 402, 'height': 874})
            page = context.new_page()
            page.clock.set_fixed_time('2026-12-25T01:41:00Z')
            page.add_init_script(HOST)
            page.route('**/*', lambda route: route.fulfill(body=pages[name] if route.request.url == IDENTITY['origin'] else '', content_type='text/html'))
            page.goto(IDENTITY['origin'] + 'empty')
            due = {'remind': '2026-12-26T02:00:00.000Z'}
            page.evaluate('([k,v])=>localStorage.setItem(k,v)', [KEY, run.library({'2026-12-25': [('A', False, due), ('B', False, {**due, 'priv': True})]})])
            page.goto(IDENTITY['origin'])
            assert page.evaluate('window.noteOnceReady')
            cards = page.locator('.note-text')

            def shown(first):
                expect(cards.nth(0)).to_contain_text(first)
                expect(cards.nth(1)).to_contain_text(off)
            shown(off)
            page.click('#prefs104')
            page.click('#alerts105')
            page.click('#enable105')
            shown(on)
            page.evaluate("r105AlertResult('denied')")
            shown(off)
            page.evaluate("r105AlertResult('ready')")
            shown(on)
            page.click('#disable105')
            shown(off)
            context.close()
        print('PASS reminder state on the card')
        browser.close()


if __name__ == '__main__':
    main()
