"""把首發版的繁體中文頁面翻成另外兩種語言。繁體頁面是唯一的原稿，翻譯只在打包時產生。

lang/en.json 與 lang/hans.json 各有兩部分：text 是文字對照，code 是語序不同、只能改程式的地方。
漏掉一段、多出一段、或程式找不到要改的地方，都會停下來。"""
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import policy

HERE = Path(__file__).resolve().parent
LANGUAGES = {'hans': 'zh-Hans', 'en': 'en'}
CJK = re.compile(r'[\u3000-\u303f\u4e00-\u9fff\uff00-\uffef]')
MARKUP = re.compile(r'(<[^<>]*>|\\n)')
ATTRIBUTE = re.compile(r'((?:aria-label|placeholder|title|value|content)=")([^"]*)(")')


def script(s, i, end):
    """切出字串、樣板字串、正規式與註解的範圍。只處理這份頁面用到的寫法，結果另外由 node 與瀏覽器核對。"""
    out, depth, before, start = [], [], '', i
    while i < end:
        c = s[i]
        if c in '\'"':
            j = i + 1
            while s[j] != c:
                j += 2 if s[j] == '\\' else 1
            out.append(('text', i + 1, j, c))
            i, before = j + 1, 'x'
            continue
        if c == '`' or c == '}' and depth and depth[-1] == '`':
            if c == '}':
                depth.pop()
            j = i + 1
            while s[j] != '`' and not s.startswith('${', j):
                j += 2 if s[j] == '\\' else 1
            out.append(('text', i + 1, j, '`'))
            if s[j] == '`':
                i, before = j + 1, 'x'
            else:
                depth.append('`')
                i, before = j + 2, '('
            continue
        if s.startswith('//', i) or s.startswith('/*', i):
            j = s.find('\n', i) if s[i + 1] == '/' else s.index('*/', i) + 2
            out.append(('comment', i, j, ''))
            i = j
            continue
        word = re.search(r'([A-Za-z_$][\w$]*)\s*$', s[max(start, i - 20):i]) if c == '/' else None
        if c == '/' and (before in '(,=:[!&|?{};+-*%<>~^' or word and word[1] in ('return', 'typeof', 'case', 'in', 'of', 'delete', 'void')):
            j, group = i + 1, False
            while s[j] != '/' or group:
                if s[j] == '\\':
                    j += 1
                elif s[j] in '[]':
                    group = s[j] == '['
                if s[j] == '\n':
                    raise ValueError('Review a regular expression near ' + s[i:i + 60])
                j += 1
            out.append(('pattern', i, j + 1, ''))
            i, before = j + 1, 'x'
            while s[i].isalpha():
                i += 1
            continue
        if c == '{':
            depth.append('{')
        elif c == '}' and depth:
            depth.pop()
        if not c.isspace():
            before = c
        i += 1
    return out


def pieces(html):
    out, at = [], 0
    for tag in re.finditer(r'<(script|style)\b[^>]*>', html):
        if tag.start() < at:
            continue
        end = html.index('</' + tag[1] + '>', tag.end())
        out.append(('text', at, tag.start(), '<'))
        out += script(html, tag.end(), end) if tag[1] == 'script' else [('style', tag.end(), end, '')]
        at = end
    return out + [('text', at, len(html), '<')]


def odd(text):
    """簡體句子裡不在 GB 2312 的漢字。繁體字幾乎都不在裡面，漏改一個字就會被找出來。"""
    return sorted({c for c in text if '\u4e00' <= c <= '\u9fff' and not c.encode('gb2312', 'ignore')})


def translate(html, name, table=None):
    table = table or json.loads((HERE / 'lang' / (name + '.json')).read_text())
    if name == 'hans':
        left = odd(''.join(v for k, v in table['text'].items() if not k.startswith('=')) + re.sub('〔[^〕]*〕', '', ''.join(policy.policy(name, table['about']))))
        if left:
            raise ValueError('hans: Traditional characters ' + ''.join(left))
    for old, *stop, new in table['code']:
        # 三個值時，從第一個記號起、到第二個記號之前整段換掉。
        if html.count(old) != 1 or stop and stop[0] not in html[html.index(old):]:
            raise ValueError('%s: expected one %r, found %d' % (name, old[:80], html.count(old)))
        start = html.index(old)
        end = html.index(stop[0], start) if stop else start + len(old)
        html = html[:start] + new + html[end:]
    # 政策全文各語言一個檔，不逐句對照。先換成記號，最後才放回去。
    kept = []
    for before, after in zip(reversed(policy.policy()), reversed(policy.policy(name, table['about']))):
        before, after = (json.dumps(x, ensure_ascii=False).replace('</', '<\\/')[1:-1] for x in (before, after))
        if html.count(before) != 1:
            raise ValueError(name + ': policy not found')
        html = html.replace(before, '@policy%d@' % len(kept))
        kept.append(after)
    text, used, missing = table['text'], set(), []

    def look(raw, quote):
        """先用原樣找，找不到再去掉前後空白。有前後空白的寫法可以另外指定。"""
        if not CJK.search(raw):
            return raw
        for key in (raw, raw.strip(' \n')):
            if key in text:
                used.add(key)
                value = text[key] if key == raw else raw.replace(key, text[key])
                if quote != '<' and quote in value or '\\' in value:
                    raise ValueError('%s: escape needed in %r' % (name, value))
                return value
        missing.append(raw)
        return raw

    def write(raw, quote):
        whole = '=' + raw
        if whole in text:
            used.add(whole)
            return text[whole]
        out = []
        for part in MARKUP.split(raw):
            if part.startswith('<!--'):
                part = ''
            elif part.startswith('<') and part.endswith('>'):
                if CJK.search(ATTRIBUTE.sub('', part)):
                    missing.append(part)
                part = ATTRIBUTE.sub(lambda m: m[1] + look(m[2], quote) + m[3], part)
            else:
                part = look(part, quote)
            out.append(part)
        return ''.join(out)

    out, at = [], 0
    for kind, start, end, quote in pieces(html):
        out.append(html[at:start])
        body = html[start:end]
        if kind == 'text' and CJK.search(body):
            body = write(body, quote)
        elif kind == 'comment':
            # 註解只給開發者看，翻譯版不帶。換行要留著，自動補分號的位置才不會變。
            body = '\n' * body.count('\n')
        elif kind == 'pattern' and CJK.search(body) and name == 'en':
            missing.append(body)
        out.append(body)
        at = end
    if missing or set(text) - used:
        raise ValueError('%s: untranslated %s, unused %s' % (name, sorted(set(missing))[:60], sorted(set(text) - used)[:60]))
    html = ''.join(out) + html[at:]
    for n, after in enumerate(kept):
        html = html.replace('@policy%d@' % n, after)
    return html

