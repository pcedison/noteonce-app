"""Exercise an upgrade to the isolated offline profile. No native claims."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1] / 'R1-05'
lab = root / 'NoteOnce-Expo-R105'
identity = json.loads((root / 'core/identity.json').read_text())
with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
    core = Path(folder) / 'app'
    subprocess.run(['python3', root / 'core_profile.py', core], check=True)
    config = json.loads((core / 'app.json').read_text())['expo']
    assert config['plugins'] == ['./local-only.cjs', ['expo-notifications', {'icon': './assets/notification.png', 'color': '#2d4aa8'}], ['expo-splash-screen', {
        'image': './assets/splash.png', 'imageWidth': 92,
        'backgroundColor': '#edf2fc', 'resizeMode': 'contain', 'dark': {'image': './assets/splash.png', 'backgroundColor': '#0c1127'},
    }]], 'widget target still enabled'
    assert 'scheme' not in config and not (core / 'modules').exists()
    assert not (core / 'native').exists()
    assert (core / 'local-only.cjs').read_text() == (root / 'core/local-only.cjs').read_text()
    assert 'expo-widgets' not in json.loads((core / 'package.json').read_text())['dependencies']
    host = (core / 'App.js').read_text()
    assert config['name'] == 'noteonce' and config['ios']['config'] == {'usesNonExemptEncryption': False}
    assert (core / 'src/top.js').read_text() == (root / 'core/top.js').read_text()
    assert all(x not in host for x in ['NoteQuery', 'getInitialURL', 'queryPlan', 'queryStatus'])
    assert 'addNotificationResponseReceivedListener' in host and 'dayRoute' in host
    assert 'BackHandler.addEventListener' in host
    browser = pw.chromium.launch()
    for upgrade in (False, True):
        page = browser.new_page(timezone_id='Asia/Taipei', viewport={'width': 402, 'height': 874})
        page.set_default_timeout(5000)
        page.clock.set_fixed_time('2026-12-17T01:41:00Z')
        errors, external = [], []
        page.on('pageerror', lambda e: errors.append(str(e)))
        origin = identity['origin']
        def intercept(route):
            if route.request.url == origin:
                route.fulfill(body=html, content_type='text/html')
            else:
                external.append(route.request.url)
                route.abort()
        page.route('**/*', intercept)
        page.add_init_script("""window.events=[];window.ReactNativeWebView={postMessage:x=>{x=JSON.parse(x);x.copy?queueMicrotask(()=>window.noteOnceCopyReply({id:x.id,state:x.last?'saved':'ok',items:[],damaged:0})):events.push(x)}}""")
        for source in ([lab, core] if upgrade else [core]):
            # 首發版換了儲存鍵之後，舊內容也用同一個鍵，才是同一個 App 的升級。
            html = json.loads((source / 'src/r105.json').read_text())['html'].replace('noteonce.r110.expo.device.20261220', identity['storageKey'])
            page.goto(origin)
            assert page.evaluate('window.noteOnceReady')
            # 歡迎頁只在首發版、第一次打開時出現。從舊版升級時已經有記事，不能擋在前面。
            assert page.locator('#welcome').count() == (source == core and not upgrade)
            if page.locator('#welcome').count():
                page.click('#welcomeStart')
            expect(page.locator('#dBig')).to_have_text('12月17日')
            expect(page.locator('#dWeek')).to_have_text('星期四')
            expect(page.locator('#yearChipText')).to_have_text('2026年')
            if source == lab or not upgrade:
                page.fill('#noteInput', '虛構茶樣')
                page.click('#addBtn')
                expect(page.locator("#noteInput")).to_have_value("")
                raw = page.evaluate('baseline')
                if upgrade:
                    page.evaluate("localStorage.setItem(aiPreference,'yes')")
        def wait_event(condition):
            for _ in range(100):
                if page.evaluate(condition):
                    return
                page.wait_for_timeout(25)
            raise AssertionError(condition)
        assert page.evaluate('baseline') == raw
        assert not page.evaluate('typeof window.noteOncePlan==="function"')
        page.evaluate("r105Route('2026-12-10',8)")
        assert page.evaluate("events.at(-1).result==='opened'&&dkey(current)==='2026-12-10'")
        page.click('#prefs104')
        assert page.locator('#demo105,#privacy110,#consent110').count() == 0
        assert page.locator('#alerts105').is_visible()
        # 首發版沒有驗收工具。資料碼就是主庫摘要，匯出前看得到檔案含私人記事。
        assert page.locator('#lab104,#trialLine,#armSave').count() == 0
        page.click('#data104')
        expect(page.locator('#dataCode')).to_contain_text(hashlib.sha256(raw.encode()).hexdigest()[:16])
        assert '標為私人的記事' in page.inner_text('#sheet') and page.locator('#exampleBtn,#legacy').count() == 0
        page.click('#dataBack')
        # 隱私權政策全文與支援信箱在 App 裡就看得到，是可以選取的純文字，不是連結。
        about = json.loads((root / 'core/about.json').read_text())
        page.click('#prefs104')
        page.click('#about104')
        shown = page.inner_text('#sheet')
        assert all(x in shown for x in ('版本　' + json.loads((root / 'core/version.json').read_text())['version'], '不需要帳號', about['support'], about['policyUrl'])), shown
        selectable = "()=>getComputedStyle(document.querySelector('.read105 b')).userSelect"
        held = "q=>document.querySelector(q).dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true}))"
        assert page.evaluate(selectable) == 'text' and page.evaluate(held, '.read105 b')
        assert not page.evaluate(held, '#dayPage')
        page.click('#policy105')
        policy = (root / 'core/privacy.md').read_text().splitlines()
        shown = page.inner_text('#sheet')
        assert policy[0] == '# ' + page.inner_text('#sheet h3')
        for line in policy[1:]:
            # 這裡不是 Android，只會看到 iPhone 的段落。
            line = re.sub('<android>.*?</android>|</?ios>', '', line.removeprefix('## ').replace('**', ''))
            assert line in shown or '{' in line, line
        assert '{' not in shown and page.locator('#sheet a').count() == 0
        page.click('#xclose')
        page.click('#xclose')
        assert page.locator('#about104').is_visible()
        page.click('#xclose')
        # 外殼跟著記事頁配色。沒有允許通知時才出現系統設定按鈕，記事頁連不上儲存空間時才告訴外殼。
        look = "events.filter(x=>x.event==='look').at(-1)"
        before = page.evaluate(look)
        assert before['foot'] == before['bg']
        page.click('#prefs104')
        wait_event(look + '.foot!==' + look + '.bg')
        # 面板打開時底部接續面板的顏色，關上後恢復。
        surface = page.evaluate("getComputedStyle(document.body).getPropertyValue('--surface').trim()")
        assert page.evaluate(look)['foot'] == surface
        page.click('#xclose')
        assert page.evaluate(look) == before
        page.click('#prefs104')
        page.click('#dark')
        wait_event(look + '.dark')
        after = page.evaluate(look)
        assert before['dark'] is False and after['bg'] != before['bg'] and len(after['bg']) == 7
        page.click('#light')
        wait_event('!' + look + '.dark')
        page.click('#system')
        wait_event("!submitting&&themePref===null")
        page.click('#alerts105')
        assert page.locator('#openSettings').is_hidden()
        page.evaluate("r105AlertResult('denied')")
        page.click('#openSettings')
        assert page.evaluate("events.at(-1).event==='settings'")
        page.evaluate("r105AlertResult('ready')")
        assert page.locator('#openSettings').is_hidden()
        page.click('#xclose')
        page.click('#xclose')
        assert not page.evaluate("events.some(x=>x.event==='stuck')")
        page.evaluate("pauseStorage('read')")
        assert page.evaluate("events.at(-1).stuck") is True
        page.click('#retrySave')
        wait_event("storageState==='ready'")
        assert page.evaluate("events.filter(x=>x.event==='stuck').at(-1).stuck") is False
        raw = page.evaluate('baseline')
        page.click('#find104')
        page.fill('#query104', '虛構茶樣')
        # 首發只有單純的搜尋：沒有要先按的發問按鈕，也不替使用者下結論。
        assert page.locator('#ask104, #deviceAsk, .past').count() == 0
        assert page.evaluate("[typeof localAnswer, typeof validatePlan].every(x=>x==='undefined')")
        page.click('[data-hit]')
        assert page.locator('.note-text').filter(has_text='虛構茶樣').count() == 1 and not page.evaluate('sheetOpen')
        assert page.evaluate("baseline===localStorage.getItem(LS_KEY)&&!events.some(e=>e.event==='queryPlan'||e.event==='queryStatus'||e.ask)")
        # Fill only this disposable Chromium origin's bounded localStorage quota.
        # No monkeypatches or OS disk pressure. The saved library must stay intact.
        page.reload()
        assert page.evaluate('window.noteOnceReady')
        assert page.evaluate("""()=>{
          for(let n=1048576;n>=1;n>>=1){
            for(let i=0;i<10;i++){
              try{localStorage.setItem('qa-quota-'+n+'-'+i,'x'.repeat(n))}
              catch(err){if(err.name!=='QuotaExceededError')throw err;break}
              if(n===1048576&&i===9)return false
            }
          }
          return true
        }""")
        page.fill('#noteInput','重試只存一次')
        page.click('#addBtn')
        expect(page.locator('#retrySave')).to_be_visible()
        assert page.input_value('#noteInput')=='重試只存一次'
        assert page.evaluate('localStorage.getItem(LS_KEY)')==raw
        page.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('qa-quota-')).forEach(k=>localStorage.removeItem(k))")
        page.evaluate("()=>{const b=document.querySelector('#retrySave');b.click();b.click()}")
        expect(page.locator('#noteInput')).to_have_value('')
        page.reload()
        assert page.evaluate('window.noteOnceReady')
        assert page.evaluate("Object.values(store).flat().map(n=>n.text).sort()")==sorted(['虛構茶樣','重試只存一次'])
        # A retained change is still unsaved. Reopening the host would drop it silently.
        page.evaluate("""()=>{const real=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){
          if(k===LS_KEY){Storage.prototype.setItem=real;throw new DOMException('synthetic','QuotaExceededError')}return real.call(this,k,v)}}""")
        page.locator('.check').first.click()
        wait_event("!!pendingMutation&&!submitting")
        page.evaluate("r105Review(21)")
        wait_event("events.some(x=>x.token===21)")
        assert page.evaluate("(x=>x.event==='blocked'||x.draft===true)(events.find(x=>x.token===21))")
        page.click('#retrySave')
        wait_event("!pendingMutation&&!submitting&&storageState==='ready'")
        page.evaluate("pendingMutation={before:baseline,proposed:baseline+' '};showStorage()")
        page.evaluate("r105Reopen(22)")
        wait_event("events.some(x=>x.token===22)")
        assert page.evaluate("events.find(x=>x.token===22).event")=='blocked'
        page.evaluate("r105Review(23)")
        wait_event("events.some(x=>x.token===23)")
        assert page.evaluate("events.find(x=>x.token===23).draft") is True
        page.evaluate("pendingMutation=null;showStorage()")
        # Model a WebView crash that lost the latest localStorage update.
        page.click('#prefs104')
        page.click('#alerts105')
        page.click('#enable105')
        wait_event("events.some(x=>x.event==='alerts'&&x.ask&&x.enabled)")
        page.evaluate("window.r105AlertResult('denied')")
        page.click('#disable105')
        wait_event("events.some(x=>x.event==='alerts'&&!x.enabled)")
        page.evaluate("""() => {
          window.r105AlertResult('off');
          localStorage.setItem(alertKey, JSON.stringify({enabled:true,evening:false,time:'21:00'}));
        }""")
        page.reload()
        assert page.evaluate('window.noteOnceReady')
        assert page.evaluate('alertConfig.enabled') is False
        wait_event("events.some(x=>x.event==='alerts'&&!x.enabled)")
        assert not page.evaluate("events.some(x=>x.event==='alerts'&&(x.ask||x.enabled))")
        # Pages that are not on screen stay out of reach of VoiceOver and TalkBack, also after a save.
        layers = "()=>['dayView','zoomView','monthView'].map(id=>document.getElementById(id).inert)"
        page.locator('.check').first.click()
        wait_event("!submitting&&storageState==='ready'")
        assert page.evaluate(layers) == [False, True, True], page.evaluate(layers)
        page.click('#calendar104')
        page.wait_for_timeout(700)
        assert page.evaluate(layers) == [True, True, False], page.evaluate(layers)
        page.evaluate('showStorage()')
        assert page.evaluate(layers) == [True, True, False], page.evaluate(layers)
        page.evaluate('exitMonth()')
        page.wait_for_timeout(700)
        assert page.evaluate(layers) == [False, True, True], page.evaluate(layers)
        # Every calendar starts on Monday. 2026-12-01 is a Tuesday, so exactly one blank cell leads.
        page.wait_for_timeout(400)
        page.evaluate("openDateSheet('goto',current)")
        assert page.locator('#sheet .wrow span').all_inner_texts() == list('一二三四五六日')
        assert page.locator('#dgrid .blank').count() == 1
        page.evaluate('closeSheet()')
        page.wait_for_timeout(400)
        # A postponed note states its age once, and a reminder states its time.
        page.evaluate("""async()=>{store={'2026-12-17':[
          {id:1,text:'順延的事',done:false,rolled:true,rolledFrom:'2026-12-15'},
          {id:2,text:'有提醒的事',done:false,detail:{remind:'2026-12-17T10:30:00.000Z'}}],
          '2026-12-16':[{id:3,text:'昨天沒做完',done:false}]};uid=4;extras.lastRollAsk=null;lastRollAsk=null;
          if(!(await commitChange()))throw Error('seed');gotoDate(parseKey('2026-12-17'),false)}""")
        card = page.locator('.note-card').first
        assert card.inner_text().count('2 天') == 1 and card.inner_text().count('順延') == 2, card.inner_text()
        assert '18:30' in page.locator('.note-card').nth(1).inner_text()
        # The primary actions on the day page keep a 44 point target.
        expect(page.locator('#rbGo')).to_be_visible()
        # Labels are narrower with some fonts. The target must not depend on the text.
        page.add_style_tag(content='#dayView button{letter-spacing:-5px!important}')
        for query in ('.check', '#rbGo', '#rbKeep', '#addBtn', '#find104', '#prefs104', '#calendar104', '#more104'):
            box = page.locator(query).first.bounding_box()
            assert box['width'] >= 44 and box['height'] >= 44, (query, box)
        # 今日回顧只說真的會發生的事。未完成的留在原日，隔天按「整理」才移動。重複的記事和「留原日」的不在其中。
        said = lambda *rows: page.evaluate("rows=>{const box=document.createElement('div');box.innerHTML=reviewHTML(rows);return box.innerText}", [{'done': True}, *rows])
        assert '還有 1 則未完成，會留在今天這一頁。明天打開時，按「整理」可以移過去。' in said({'done': False})
        assert all('整理' not in said({'done': False, **x}) for x in ({'rid': 'r1'}, {'detail': {'park': True}})) and '全部完成了' in said()
        page.clock.set_fixed_time('2026-12-18T01:41:00Z')
        page.evaluate('refreshDay()')
        expect(page.locator('#dBig')).to_have_text('12月18日')
        assert page.evaluate("store['2026-12-17'].filter(n=>!n.done).length===2&&!store['2026-12-18']?.length")
        expect(page.locator('#rbText')).to_contain_text(re.compile('還有 3 [則筆]未完成'))
        assert page.inner_text('#rbGo') == '整理'
        assert not errors and not external, (errors, external)
        page.close()
        print('PASS', 'upgrade' if upgrade else 'fresh')
    # Android 的中文時間欄位不寫上午、下午，頁面要自己補。iPhone 的欄位本來就有，不重複。
    html = json.loads((core / 'src/r105.json').read_text())['html']
    for agent, shown in (('Mozilla/5.0 (Linux; Android 16)', True), ('Mozilla/5.0 (iPhone; CPU iPhone OS 26_5 like Mac OS X)', False)):
        page = browser.new_page(timezone_id='Asia/Taipei', viewport={'width': 360, 'height': 780}, user_agent=agent)
        page.set_default_timeout(5000)
        page.route('**/*', lambda route: route.fulfill(body=html, content_type='text/html'))
        page.add_init_script("window.ReactNativeWebView={postMessage:x=>{x=JSON.parse(x);x.copy&&queueMicrotask(()=>window.noteOnceCopyReply({id:x.id,state:x.last?'saved':'ok',items:[],damaged:0}))}}")
        page.goto(identity['origin'])
        page.click('#welcomeStart')
        page.fill('#noteInput', '看牙')
        page.click('#addBtn')
        page.locator('.note-text').first.click()
        assert page.locator('#facts, #kind').count() == 0
        def spelled(box):
            line = page.locator(box + '+.clock')
            return line.inner_text() if line.count() and line.is_visible() else ''
        for box in ('#rem104',):
            assert spelled(box) == ''
            for value, words in (('00:30', '凌晨 12:30'), ('09:00', '上午 9:00'), ('12:05', '中午 12:05'), ('13:00', '下午 1:00'), ('21:00', '晚上 9:00')):
                page.fill(box, '2030-12-26T' + value)
                assert spelled(box) == (words if shown else ''), (box, value, spelled(box))
            page.locator(box).scroll_into_view_if_needed()
            place = page.locator(box).bounding_box()
            assert place['x'] >= 0 and place['x'] + place['width'] <= 360, place
        page.click('#editSave')
        page.locator('.note-text').first.click()
        assert spelled('#rem104') == ('晚上 9:00' if shown else ''), spelled('#rem104')
        page.click('#editMove')
        page.click('#prefs104')
        page.click('#alerts105')
        assert spelled('#nightTime') == ('晚上 9:00' if shown else ''), spelled('#nightTime')
        # 編輯頁沒有「事件資料」了，但備份裡已經有的欄位要原樣留著，改字也不能弄丟。
        page.reload()
        page.evaluate('window.noteOnceReady')
        fact = {'kind': 'buy', 'at': '2026-12-01', 'amount': 120}
        page.evaluate("async f=>{const n=store[dkey(today)][0];(n.detail??={}).key??=crypto.randomUUID();n.detail.fact=f;await commitChange()}", fact)
        page.locator('.note-text').first.click()
        page.fill('#editTa', '看牙醫')
        page.click('#editSave')
        page.locator('.note-text').filter(has_text='看牙醫').wait_for()
        page.reload()
        page.evaluate('window.noteOnceReady')
        kept = page.evaluate("store[dkey(today)][0]")
        assert kept['text'].startswith('看牙醫') and kept['detail']['fact'] == fact, kept
        page.close()
    browser.close()
