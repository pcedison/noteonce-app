"""用桌面瀏覽器操作原型頁面。模型是替身，只驗畫面、流程與橋接，不代表 AI 準不準。
用法：python3 page.py <stage 產出的資料夾> <chromium 路徑> [截圖資料夾]"""
import json
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

app, chrome = Path(sys.argv[1]), sys.argv[2]
shots = Path(sys.argv[3]) if len(sys.argv) > 3 else None
if shots:
    shots.mkdir(parents=True, exist_ok=True)
STUB = r"""
window.sent=[];window.modelState='STATE';
window.ReactNativeWebView={postMessage(s){const r=JSON.parse(s);window.sent.push(r);if(r.copy)return queueMicrotask(()=>window.noteOnceCopyReply({id:r.id,state:r.last?'saved':'ok',items:[],damaged:0}));if(r.event!=='mind')return;
 const back=(ok,v)=>setTimeout(()=>window.noteMindReply(r.key,ok,v),5);
 if(r.op==='status')return back(true,JSON.stringify({state:window.modelState,os:'stub',machine:'stub'}));
 if(r.op==='voice'){window.heard=window.heard||{};const a=r.action;if(a==='status')return back(true,JSON.stringify(window.droid?{tiny:true,second:'',longest:30}:{tiny:true,longest:30}));if(a==='stop')return back(true,JSON.stringify({seconds:2.5}));if(a==='tiny'||a==='apple'){const v=window.heard[a];return v==null?back(false,'unsupported'):back(true,JSON.stringify({text:v,ms:a==='tiny'?321:654,engine:'stub'}))}return back(true,'')}
 if(r.op!=='run')return back(true,'');
 const x=JSON.parse(r.input),line=[...x.prompt.matchAll(/^\[(\d+)\] (.*)$/gm)],q=/Question: (.*)/.exec(x.prompt)?.[1]||'';
 if(window.broken)return back(false,'busy');
 let v={};
 if(x.schema.name==='Search')v={words:/尿布|diaper/.test(q)?['尿布','幫寶適','紙尿褲']:[],need:/刪|delete/i.test(q)?'change':/上次|last/.test(q)?'latest':'notes',state:'any'};
 if(x.schema.name==='Choice'){const re=/尿布/.test(q)?/尿|幫寶適/:/月球/.test(q)?/$^/:/plants/.test(q)?/plant|fern/i:/./;const n=line.filter(m=>re.test(m[2])).map(m=>+m[1]).slice(0,20);v={notes:n,answered:n.length>0}}
 if(x.schema.name==='Reading')v={items:line.map(([,n,t])=>({n:+n,thing:/牛奶|鮮奶/.test(t)?'牛奶':/plant|fern/i.test(t)?'plants':t.slice(0,4),who:/阿明/.test(t)?'阿明':'',again:/奶|尿|plant|fern/i.test(t),loss:/電費|退貨|截止|due/i.test(t)}))};
 if(x.schema.name==='Groups')v={groups:[]};
 if(x.schema.name==='Entry'){const n=/Note: (.*)/.exec(x.prompt)[1];v={kind:/昨天|嗎|什麼/.test(n)?'other':'plan',thing:n.replace(/^.*提醒我/,''),alert:/前一天晚上/.test(n)?'前一天晚上':''}}
 back(true,JSON.stringify(v))}};
"""
passed = []


def check(name, ok, detail=''):
    if not ok:
        raise AssertionError(name + ' ' + str(detail)[:600])
    passed.append(name)


def text(path):
    return json.loads((app / 'src' / path).read_text())['html']


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=chrome, args=['--no-sandbox', '--headless=new'] if 'headless' not in chrome else ['--no-sandbox'])

    def opened(name, state='ready'):
        context = browser.new_context(viewport={'width': 393, 'height': 760}, device_scale_factor=2, locale='zh-TW', timezone_id='Asia/Taipei', has_touch=True, bypass_csp=True)
        page = context.new_page()
        page.set_default_timeout(6000)
        page.errors = []
        page.on('pageerror', lambda e: page.errors.append(str(e)))
        page.on('console', lambda m: page.errors.append(m.text) if m.type == 'error' else None)
        page.route('**/*', lambda r: r.fulfill(body=text(name), content_type='text/html'))
        page.add_init_script(STUB.replace('STATE', state))
        page.goto('https://noteonce-ai.invalid/')
        try:
            page.wait_for_function('window.sent.some(x=>x.event==="ready")')
        except Exception:
            raise AssertionError('頁面沒有就緒 %s %s' % (page.errors, page.evaluate('JSON.stringify(window.sent).slice(0,900)')))
        page.wait_for_timeout(150)
        return page

    def snap(page, name):
        if shots:
            page.wait_for_timeout(450)
            page.screenshot(path=str(shots / (name + '.png')))

    def enter(page):
        page.click('#welcomeStart')
        page.wait_for_function("!document.querySelector('#welcome')")
        page.wait_for_timeout(300)

    def settings(page):
        page.click('#prefs104')
        page.click('#mind104')
        page.wait_for_selector('#mindOn')

    page = opened('r105.json')
    check('空的時候不顯示卡片', page.locator('#mindCard').count() == 0)
    enter(page)
    settings(page)
    snap(page, '1-設定')
    page.click('#mindSample')
    page.wait_for_selector('#mindCard', timeout=8000)
    page.wait_for_function('Object.keys(noteMind.mine.facts).length>80', timeout=15000)
    page.wait_for_timeout(500)
    rows = page.locator('#mindCard .row')
    check('最多三件', 1 <= rows.count() <= 3, rows.count())
    why = page.locator('#mindCard small').all_inner_texts()
    check('每件都有理由，先列到期的', '到期' in why[0], why)
    snap(page, '2-今天先看')
    before = page.evaluate("localStorage.getItem('noteonce.library')")
    check('記事庫沒有多出原型的欄位', 'noteonce.ai' not in before and '"star"' not in before)
    first = page.locator('#mindCard b').first.inner_text()
    page.locator('#mindCard .down').first.click()
    check('按不重要就換成下一件', page.locator('#mindCard b').first.inner_text() != first)
    page.evaluate("alertConfig={enabled:true,evening:false,time:'21:00'};window.sent.length=0;notifySync(true,true)")
    page.wait_for_function('window.sent.some(x=>x.event==="alerts")')
    items = page.evaluate('window.sent.find(x=>x.event==="alerts").items')
    morning = [x for x in items if x['id'].startswith('morning-')]
    check('排好接下來幾天的早上通知', 5 <= len(morning) <= 7 and len({x['day'] for x in morning}) == len(morning) and all(1 <= x['count'] <= 3 for x in morning), items)
    check('通知裡沒有記事內容', all(set(x) <= {'id', 'day', 'time', 'count'} for x in items), items)
    page.click('#find104')
    page.fill('#query104', '上次買尿布是什麼時候')
    page.wait_for_selector('#mindBox .say', timeout=6000)
    said = page.locator('#mindBox .say').inner_text()
    check('一句話就回答，附來源', '最近一次是' in said and page.locator('#mindBox [data-note]').count() == 4, said)
    snap(page, '3-用自己的話找')
    page.fill('#query104', '月球上次去是什麼時候')
    page.press('#query104', 'Enter')
    page.wait_for_function("document.querySelector('#mindBox .say')?.textContent.includes('找不到答案')")
    page.fill('#query104', '幫我刪掉整理陽台')
    page.press('#query104', 'Enter')
    page.wait_for_function("document.querySelector('#mindBox .say')?.textContent.includes('只能找記事')")
    page.fill('#query104', '電費')
    page.wait_for_timeout(200)
    check('關鍵字搜尋照舊', page.locator('#hits104 [data-hit]').count() >= 4 and page.locator('#mindBox .say').count() == 0)
    page.evaluate('window.broken=true')
    page.press('#query104', 'Enter')
    page.wait_for_function("document.querySelector('#mindBox .say')?.textContent.includes('沒有讀懂')")
    check('模型出錯時仍列出相近的記事', page.locator('#mindBox [data-note]').count() > 0)
    page.evaluate('window.broken=false')
    page.locator('#mindBox [data-note]').first.click()
    page.wait_for_timeout(400)
    check('點來源回到那一天', not page.evaluate('sheetOpen'))
    page.evaluate('gotoDate(today,false)')
    check('問答前後記事庫一字不變', page.evaluate("localStorage.getItem('noteonce.library')") == before)
    # 今天這一頁不一定有記事，換到最近有記事的那一天再點。
    page.evaluate("gotoDate(parseKey(Object.keys(store).filter(k=>k<=dkey(today)&&store[k].some(n=>!n.detail?.priv)).sort().pop()),false)")
    page.wait_for_selector('.note-card .note-text')
    page.locator('.note-card .note-text').first.click()
    page.wait_for_selector('#mindStar')
    page.click('#mindStar')
    check('標重要只存在原型的資料裡', page.evaluate("Object.keys(noteMind.mine.stars).length") == 2 and page.evaluate("localStorage.getItem('noteonce.library')") == before)
    page.evaluate('closeSheet()')
    settings(page)
    page.click('[data-type=due]')
    page.wait_for_timeout(200)
    check('一鍵關掉到期類', all('到期' not in x for x in page.locator('#mindCard small').all_inner_texts()))
    page.click('#mindOn')
    page.wait_for_timeout(200)
    check('整個關掉就沒有卡片', page.locator('#mindCard').count() == 0)
    page.evaluate("window.sent.length=0;notifySync(false,true)")
    page.wait_for_function('window.sent.some(x=>x.event==="alerts")')
    check('整個關掉也不排早上通知', not [x for x in page.evaluate('window.sent.find(x=>x.event==="alerts").items') if x['id'].startswith('morning')])
    page.click('#mindOn')
    page.wait_for_timeout(200)
    page.click('#mindExam')
    page.click('#exam10')
    page.wait_for_function("document.querySelector('#examShare')&&!document.querySelector('#examShare').hidden", timeout=20000)
    said = page.locator('#examSay').inner_text()
    check('手機上考完有成績', '答對' in said and '/10' in said, said)
    snap(page, '4-考題庫')
    page.click('#examShare')
    page.wait_for_function('window.sent.some(x=>x.op==="share")')
    result = json.loads(page.evaluate('window.sent.find(x=>x.op==="share").text'))
    check('分享的結果只有虛構題目', len(result['find']['rows']) == 10 and 'baseline' in result)
    check('沒有程式錯誤', not page.errors, page.errors)
    page.reload()
    page.wait_for_function('window.sent.some(x=>x.event==="ready")')
    page.wait_for_timeout(300)
    check('重開後設定還在', page.evaluate("noteMind.mine.off.includes('due')&&Object.keys(noteMind.mine.facts).length>80"))

    # 一句話記下來並提醒
    def write(page, words):
        page.evaluate("s=>{input.value=s;input.dispatchEvent(new Event('input',{bubbles:true}));document.querySelector('#inputBar').requestSubmit()}", words)
        page.wait_for_function("s=>!input.value&&store[dkey(current)]?.some(n=>n.text===s)", arg=words)

    note = "s=>Object.entries(store).flatMap(([k,a])=>a.filter(n=>n.text===s).map(n=>[k,n.detail?.remind?new Date(n.detail.remind).getHours():null]))"
    days = page.evaluate("[0,1,2].map(n=>dkey(addDays(today,n)))")
    page.evaluate('closeSheet();gotoDate(today,false)')
    page.wait_for_timeout(300)
    write(page, '明天下午三點提醒我繳電費')
    check('先照原樣存在今天', page.evaluate(note, '明天下午三點提醒我繳電費') == [[days[0], None]])
    page.wait_for_selector('#mindOffer')
    shown = page.locator('#mindOffer').inner_text()
    check('提議寫出事情、哪一天、幾點', '繳電費' in shown and '明天' not in shown.split('\n')[0] and '15:00' in shown and '記在' in shown, shown)
    snap(page, '6-一句話建立提醒')
    page.click('#offerYes')
    page.wait_for_function("s=>Object.values(store).flat().some(n=>n.text===s)", arg='繳電費')
    check('按好才移到那一天並設提醒', page.evaluate(note, '繳電費') == [[days[1], 15]] and not page.evaluate(note, '明天下午三點提醒我繳電費'), page.evaluate(note, '繳電費'))
    page.wait_for_function("document.querySelector('#toast').classList.contains('show')&&!document.querySelector('#toastBtn').classList.contains('hidden')")
    page.click('#toastBtn')
    page.wait_for_function("s=>Object.values(store).flat().some(n=>n.text===s)", arg='明天下午三點提醒我繳電費')
    check('復原後回到原來的字、原來那天、沒有提醒', page.evaluate(note, '明天下午三點提醒我繳電費') == [[days[0], None]] and not page.evaluate(note, '繳電費'))
    write(page, '後天帶媽媽回診，前一天晚上提醒我')
    page.wait_for_selector('#mindOffer')
    check('提前提醒標成推測', '20:00' in page.locator('#mindOffer').inner_text() and '推測' in page.locator('#mindOffer').inner_text(), page.locator('#mindOffer').inner_text())
    # App 會擋掉按完「復原」半秒內、同一個位置的下一下，所以先等一下。
    page.wait_for_timeout(700)
    box = page.locator('#offerNo').bounding_box()
    spot = (box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
    page.evaluate("window.reached=0;document.addEventListener('click',()=>window.reached++)")
    page.mouse.click(*spot)
    page.mouse.click(*spot)
    # 存檔中按下的按鈕會先記住、存完再補按，所以等它生效再看。
    page.wait_for_function("!document.querySelector('#mindOffer')")
    page.wait_for_timeout(400)
    check('連按兩下，第二下被擋掉，不會碰到底下的東西', page.evaluate('window.reached') == 1 and not page.evaluate('sheetOpen'), page.evaluate('window.reached'))
    check('按不用就照原樣留著', page.locator('#mindOffer').count() == 0 and page.evaluate(note, '後天帶媽媽回診，前一天晚上提醒我') == [[days[0], None]], [page.locator('#mindOffer').count(), page.evaluate(note, '後天帶媽媽回診，前一天晚上提醒我'), days])
    for words in ('有一點累，早點睡', '昨天下午三點開會', '每天早上八點吃藥'):
        write(page, words)
        page.wait_for_timeout(250)
        check('不該提議的不打擾：' + words, page.locator('#mindOffer').count() == 0 and page.evaluate(note, words) == [[days[0], None]])
    write(page, '明天下午四點接小孩')
    page.wait_for_selector('#mindOffer')
    page.wait_for_timeout(700)
    page.click('#offerEdit')
    page.wait_for_selector('#editTa')
    page.wait_for_function("!document.querySelector('#mindOffer')")
    check('自己改會打開原本的編輯畫面', page.evaluate("document.querySelector('#editTa').value") == '明天下午四點接小孩')
    page.evaluate('closeSheet()')
    # 語音試用：頁面只送動作和語言代號，拿回文字。
    settings(page)
    page.click('#mindVoice')
    page.wait_for_selector('#voiceGo')
    page.evaluate("window.heard={tiny:'明天下午3點提醒我繳電費。',apple:null}")
    page.click('#voiceGo')
    page.wait_for_function("document.querySelector('#voiceSay')?.textContent.includes('錄音')")
    page.click('#voiceGo')
    page.wait_for_function("document.querySelectorAll('.heard').length===2")
    said = page.locator('.heard').all_inner_texts()
    check('兩邊的結果分開顯示，不能辨識的那一邊說明原因', '明天下午3點提醒我繳電費' in said[0] and '0.3' in said[0] and '不能離線辨識' in said[1], said)
    sent = page.evaluate("window.sent.filter(r=>r.op==='voice').map(r=>[r.action,r.arg])")
    check('頁面只送動作和語言代號', sent == [['status', ''], ['start', ''], ['stop', ''], ['tiny', 'zh-Hant'], ['apple', 'zh-TW'], ['clear', '']], sent)
    snap(page, '7-語音試用')
    page.click('#use_tiny')
    page.wait_for_function("s=>Object.values(store).flat().some(n=>n.text===s)", arg='明天下午3點提醒我繳電費。')
    check('用這段記下來會照聽到的字存成記事', page.evaluate(note, '明天下午3點提醒我繳電費。') == [[days[0], None]])
    page.wait_for_selector('#mindOffer')
    page.wait_for_timeout(700)
    page.click('#offerNo')
    page.wait_for_function("!document.querySelector('#mindOffer')")
    settings(page)
    page.click('#mindVoice')
    page.click('#voiceTest')
    page.wait_for_selector('#voiceWant')
    check('照著唸會顯示要唸的句子', '1/10' in page.locator('#voiceWant').inner_text() and '明天下午三點提醒我繳電費' in page.locator('#voiceWant').inner_text())
    page.evaluate("window.heard={tiny:'明天下午3點，提醒我繳電費。',apple:'明天下午四點提醒我繳電費'}")
    page.click('#voiceGo')
    page.wait_for_function("document.querySelector('#voiceSay')?.textContent.includes('錄音')")
    page.click('#voiceGo')
    page.wait_for_selector('#voiceSum')
    total = page.locator('#voiceSum').inner_text()
    check('數字寫法不同但日期時間一樣算聽對，時間聽錯算錯', 'TinyASR　日期時間聽對 1/1' in total and '內建　日期時間聽對 0/1' in total and '2/10' in page.locator('#voiceWant').inner_text(), total)
    page.click('#voiceTest')
    # Android 這一版只有 TinyASR，沒有第二種可以比。
    page.evaluate("closeSheet();window.droid=true;window.heard={tiny:'今晚九點倒垃圾',apple:'不該被問到'};window.sent.length=0")
    settings(page)
    page.click('#mindVoice')
    page.wait_for_selector('#voiceGo')
    page.click('#voiceGo')
    page.wait_for_function("document.querySelector('#voiceSay')?.textContent.includes('錄音')")
    page.click('#voiceGo')
    page.wait_for_function("document.querySelectorAll('.heard').length===1&&!document.querySelector('#voiceGo').disabled")
    sent = page.evaluate("window.sent.filter(r=>r.op==='voice').map(r=>r.action)")
    check('只有一種辨識時不問第二種，也不顯示', sent == ['status', 'start', 'stop', 'tiny', 'clear'] and 'Apple' not in page.locator('#sheet').inner_text(), [sent, page.locator('#sheet').inner_text()[:200]])
    page.evaluate('window.droid=false')
    check('沒有程式錯誤（語音試用）', not page.errors, page.errors)
    page.evaluate('closeSheet()')
    settings(page)
    page.click('#mindMake')
    page.wait_for_function('noteMind.mine.make===false')
    page.evaluate('closeSheet()')
    write(page, '明天下午五點拿包裹')
    page.wait_for_timeout(250)
    check('關掉後不再提議', page.locator('#mindOffer').count() == 0)
    check('沒有程式錯誤（建立提醒）', not page.errors, page.errors)

    for name, word in (('page.en.json', 'plants'), ('page.hans.json', '')):
        page = opened(name)
        enter(page)
        settings(page)
        page.click('#mindSample')
        page.wait_for_selector('#mindCard', timeout=8000)
        if word:
            shown = page.locator('#mindCard').inner_text()
            check('英文介面沒有中文', not any('\u4e00' <= c <= '\u9fff' for c in shown), shown)
            page.click('#find104')
            page.fill('#query104', 'when did I last water the plants')
            page.wait_for_function("document.querySelector('#mindBox .say')?.textContent.startsWith('Last time was')", timeout=6000)
        snap(page, '5-' + name[5:-5])
        check(name + ' 沒有程式錯誤', not page.errors, page.errors)

    page = opened('r105.json', 'device')
    enter(page)
    settings(page)
    check('沒有內建 AI 的手機照實說', '沒有內建 AI' in page.locator('.xbody .brief').first.inner_text())
    page.click('#mindSample')
    page.wait_for_selector('#mindCard', timeout=8000)
    page.click('#find104')
    page.fill('#query104', '淨水器濾芯')
    page.press('#query104', 'Enter')
    page.wait_for_function("document.querySelector('#mindBox .say')?.textContent.includes('字面相近')")
    check('沒有 AI 也用模糊搜尋找得到', '濾心' in page.locator('#mindBox [data-note]').first.inner_text())
    page.evaluate('closeSheet();gotoDate(today,false)')
    page.wait_for_timeout(300)
    write(page, '明天下午三點提醒我繳電費')
    page.wait_for_selector('#mindOffer')
    check('沒有 AI 時明講了時間也會提議，字不改', '明天下午三點提醒我繳電費' in page.locator('#mindOffer b').inner_text() and '15:00' in page.locator('#mindOffer').inner_text())
    write(page, '下週三陪太太產檢')
    page.wait_for_timeout(250)
    check('沒有 AI 時沒講時間就不提議', page.locator('#mindOffer').count() == 0)
    check('沒有呼叫模型', not page.evaluate('window.sent.some(x=>x.op==="run")'))
    check('沒有程式錯誤（無 AI）', not page.errors, page.errors)
    browser.close()
print('%d 項通過' % len(passed))
for x in passed:
    print('-', x)
