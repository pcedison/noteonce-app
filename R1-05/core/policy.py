"""把隱私權政策變成 App 內的純文字段落。三種語言共用，待定的值只在 about.json 與 lang/*.json 填。
<ios>、<android> 包住的部分只在那個平台顯示，因為 App Store 不希望 App 裡提到其他手機平台。網頁版兩段都要寫。"""
import datetime
import html
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
BLANK = {'developer': '開發者名稱', 'effective': '生效日期', 'mailKept': '信件保存期限'}


def about():
    values = json.loads((HERE / 'about.json').read_text())
    assert set(values) == {*BLANK, 'support', 'policyUrl'} and all(isinstance(v, str) and v == v.strip() for v in values.values()), values
    return values


def date(value, name):
    day = datetime.date.fromisoformat(value)
    return day.strftime('%B ') + '%d, %d' % (day.day, day.year) if name == 'en' else '%d 年 %d 月 %d 日' % (day.year, day.month, day.day)


def policy(name=None, words=None):
    """回傳標題與內文。name 是 None 時為繁體中文。"""
    values = {**about(), **(words or {})}
    if values['effective']:
        values['effective'] = date(values['effective'], name)
    # 測試識別可以帶著〔待填〕產出，正式識別由 core_profile.py 拒絕。
    for key, label in BLANK.items():
        values[key] = values[key] or '〔待填：' + label + '〕'
    text = ((HERE / 'lang' / ('privacy.%s.md' % name)) if name else HERE / 'privacy.md').read_text()
    title, _, body = text.partition('\n')
    assert title.startswith('# noteonce '), title
    out = []
    for line in html.escape(body.format(**values), quote=False).splitlines():
        line = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', line.strip())
        line = re.sub(r'&lt;(ios|android)&gt;(.+?)&lt;/\1&gt;', r'<span data-on="\1">\2</span>', line)
        if line.startswith('## '):
            out.append('<h4>' + line[3:] + '</h4>')
        elif line:
            out.append('<p>' + line + '</p>')
    return title[2:], ''.join(out)
