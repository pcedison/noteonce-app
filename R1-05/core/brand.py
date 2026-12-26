"""由鎖定的主稿一次產生所有標誌檔，並逐張核對規格。
用法：
  python3 R1-05/core/brand.py make <主稿資料夾> <輸出資料夾>   產生全部檔案與預覽圖
  python3 R1-05/core/brand.py lock <主稿資料夾>                鎖定主稿：放進 core/brand，產生全部檔案並裝進 App
  python3 R1-05/core/brand.py check                            核對 App 內的檔案都來自鎖定的主稿，沒有被改過
make 與 lock 需要 rsvg-convert 與 Pillow。check 只需要 Python。

主稿資料夾要有：
  mark.svg    彩色主圖，透明底，只有圖案本身
  mono.svg    單色主圖，形狀不透明、細節鏤空，顏色一律白
  brand.json  顏色與大小
  mark-dark.svg（可省略）主圖在深色底上要換色時才需要
  render.png、render-cut.png（可省略）立體主圖：滿版與去背各一張，同一個鏡頭。
    有這兩張時，看得到顏色的檔案都由它們縮小，單色與網頁向量圖示仍用 svg"""
import hashlib, io, json, math, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MASTER, APP = HERE / 'brand', HERE.parent / 'NoteOnce-Expo-R105'
SOURCES = 'mark.svg', 'mono.svg', 'brand.json', 'mark-dark.svg', 'render.png', 'render-cut.png'
WORDS = {'en': 'One page a day. Done is done.', 'zh-Hant': '一天一頁，做完就收', 'zh-Hans': '一天一页，做完就收'}
CORNER = 0.2237  # iPhone 桌面圖示的圓角比例


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Brand:
    """讀進主稿，量出圖案真正的範圍，之後每一張都由向量重畫，不從大圖縮小。"""

    def __init__(self, folder):
        self.folder = Path(folder)
        self.info = json.loads((self.folder / 'brand.json').read_text())
        self.mark, self.mono = (self.inner(n) for n in ('mark.svg', 'mono.svg'))
        dark = self.folder / 'mark-dark.svg'
        self.dark = self.inner('mark-dark.svg') if dark.exists() else self.mark
        self.box = {id(x): self.measure(x) for x in (self.mark, self.mono, self.dark)}

    def inner(self, name):
        text = (self.folder / name).read_text()
        for bad in ('<image', '<text', '<filter', 'http://' if 'xlink' in text else '\0', 'data:'):
            if bad in text.replace('http://www.w3.org', ''):
                raise SystemExit('%s 不可以有 %s：主稿只能是向量形狀' % (name, bad))
        found = re.search(r'<svg\b[^>]*viewBox="0 0 1000 1000"[^>]*>(.*)</svg>', text, re.S)
        if not found:
            raise SystemExit(name + ' 的 viewBox 要是 0 0 1000 1000')
        return found.group(1)

    def measure(self, art):
        """圖案外框與外接圓半徑，單位是主稿的 1000 格。"""
        alpha = self.paint(1000, 1000, art).getchannel('A').point(lambda a: 255 if a > 8 else 0)
        box = alpha.getbbox()
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        dots, reach = alpha.load(), 0
        for y in range(box[1], box[3]):
            row = [x for x in range(box[0], box[2]) if dots[x, y]]
            if row:
                reach = max(reach, *(math.hypot(x + .5 - cx, y + .5 - cy) for x in (row[0], row[-1])))
        return cx, cy, max(box[2] - box[0], box[3] - box[1]), reach

    @staticmethod
    def paint(w, h, body, view=None):
        from PIL import Image
        svg = '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %s %s">%s</svg>' % (w, h, *(view or (w, h)), body)
        out = subprocess.run(['rsvg-convert', '-w', str(w), '-h', str(h)], input=svg.encode(), capture_output=True, check=True).stdout
        return Image.open(io.BytesIO(out)).convert('RGBA')

    def place(self, art, size, width=None, circle=None, at=None):
        """把圖案置中放進 size 的方框。width 是圖案長邊佔的比例，circle 是外接圓直徑佔的比例，取較小的。"""
        cx, cy, side, reach = self.box[id(art)]
        scale = min(*([width * size / side] if width else []), *([circle * size / (2 * reach)] if circle else []), 1e9)
        x, y = at or (size / 2, size / 2)
        return '<g transform="translate(%.4f %.4f) scale(%.6f) translate(%.4f %.4f)">%s</g>' % (x, y, scale, -cx, -cy, art)

    def ground(self, colours, w, h=None, name='ground'):
        a, b = colours if len(colours) > 1 else colours * 2
        return ('<defs><linearGradient id="%s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient></defs>'
                '<rect width="%s" height="%s" fill="url(#%s)"/>' % (name, a, b, w, h or w, name))

    # 以下每一種圖都畫在自己的座標，再直接輸出成需要的像素。
    def full(self, px):
        """滿版方形，不加圓角、不加陰影，系統會自己裁。"""
        return self.paint(px, px, self.ground(self.info['background'], 1024) + self.place(self.mark, 1024, self.info.get('width', .62)), (1024, 1024)).convert('RGB')

    def rounded(self, px):
        clip = '<clipPath id="round"><rect width="1024" height="1024" rx="%.1f"/></clipPath>' % (1024 * CORNER)
        return self.paint(px, px, clip + '<g clip-path="url(#round)">%s</g>' % (self.ground(self.info['background'], 1024) + self.place(self.mark, 1024, self.info.get('width', .62))), (1024, 1024))

    def ios_dark(self, px):
        return self.paint(px, px, self.place(self.dark, 1024, self.info.get('width', .62)), (1024, 1024))

    def ios_tinted(self, px):
        from PIL import Image
        base = self.paint(px, px, self.ground(['#2b2b2b', '#111111'], 1024), (1024, 1024))
        base.alpha_composite(self.ios_dark(px))
        return base.convert('L').convert('RGB')

    def front(self, px):
        """Android 前景：108 格裡只有中央直徑 66 格保證看得到，圖案的外接圓收在 54 格內，四周才有空氣。"""
        return self.paint(px, px, self.place(self.mark, 1024, .52, 54 / 108), (1024, 1024))

    def back(self, px):
        return self.paint(px, px, self.ground(self.info['background'], 1024), (1024, 1024)).convert('RGB')

    def single(self, px):
        return self.paint(px, px, self.place(self.mono, 1024, .52, 54 / 108), (1024, 1024))

    def bell(self, px):
        """狀態列通知圖示：24 格裡圖案佔 22 格，只看形狀。"""
        return self.paint(px, px, self.place(self.mono, 96, 22 / 24), (96, 96))

    def maskable(self, px):
        return self.paint(px, px, self.ground(self.info['background'], 1024) + self.place(self.mark, 1024, .52, .72), (1024, 1024)).convert('RGB')

    def cover(self, language, w=1024, h=500):
        """商店主題圖：左邊名稱與一句話，右邊標誌。文字離邊緣至少 80。"""
        word, font = WORDS[language], 'Noto Sans CJK SC' if language == 'zh-Hans' else 'Noto Sans CJK TC'
        ink, soft, dot = self.info['cover']
        body = self.ground(self.info['background'], 1024, 500)
        body += self.place(self.dark if self.info.get('cover-dark') else self.mark, 330, .98, at=(790, 250))
        body += '<g transform="translate(84 256)" fill="%s">%s</g>' % (ink, wordmark(dot))
        body += '<text x="88" y="330" font-family="%s" font-weight="500" font-size="%d" letter-spacing="%s" fill="%s">%s</text>' % (font, 30 if language == 'en' else 34, 0 if language == 'en' else 2, soft, word)
        return self.paint(w, h, body, (1024, 500)).convert('RGB')


class Rendered(Brand):
    """主圖是立體算圖。滿版直接縮小；去背那張照外接圓放進各種底。單色一律用向量。"""

    def __init__(self, folder):
        from PIL import Image
        super().__init__(folder)
        self.whole = Image.open(self.folder / 'render.png').convert('RGB')
        self.cut = Image.open(self.folder / 'render-cut.png').convert('RGBA')
        assert self.whole.width == self.whole.height >= 1024 and self.cut.width == self.cut.height >= 1024, '立體主圖要是 1024 以上的正方形'
        solid = self.cut.getchannel('A').point(lambda a: 255 if a > 8 else 0)
        box = solid.getbbox()
        assert box[0] and box[1] and box[2] < self.cut.width and box[3] < self.cut.height, '去背主圖碰到邊界'
        centre, dots = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), solid.load()
        self.reach = max(math.hypot(x + .5 - centre[0], y + .5 - centre[1]) for y in range(box[1], box[3]) for x in range(box[0], box[2]) if dots[x, y])
        self.box_cut, self.side = box, max(box[2] - box[0], box[3] - box[1])

    def shrink(self, image, w, h=None):
        """帶透明的圖先乘上透明度再縮，邊緣才不會出現黑邊。"""
        from PIL import Image
        size = (w, h or w)
        return image.convert('RGBa').resize(size, Image.LANCZOS).convert('RGBA') if image.mode == 'RGBA' else image.resize(size, Image.LANCZOS)

    def stamp(self, ground, side=None, circle=None, at=None):
        """把去背主圖置中貼到底圖上。side 是長邊像素，circle 是外接圓直徑像素。"""
        scale = min(*([side / self.side] if side else []), *([circle / (2 * self.reach)] if circle else []), 1e9)
        art = self.cut.crop(self.box_cut)
        art = self.shrink(art, round(art.width * scale), round(art.height * scale))
        x, y = at or (ground.width / 2, ground.height / 2)
        ground.alpha_composite(art, (round(x - art.width / 2), round(y - art.height / 2)))
        return ground

    def empty(self, px):
        from PIL import Image
        return Image.new('RGBA', (px, px))

    def full(self, px):
        return self.shrink(self.whole, px)

    def rounded(self, px):
        out = self.full(px).convert('RGBA')
        out.putalpha(self.paint(px, px, '<rect width="1024" height="1024" rx="%.1f" fill="#fff"/>' % (1024 * CORNER), (1024, 1024)).getchannel('A'))
        return out

    def ios_dark(self, px):
        return self.shrink(self.cut, px)

    def front(self, px):
        return self.stamp(self.empty(px), circle=px * self.info.get('front', 54) / 108)

    def single(self, px):
        return self.paint(px, px, self.place(self.mono, 1024, None, self.info.get('front', 54) / 108), (1024, 1024))

    def maskable(self, px):
        return self.stamp(self.back(px).convert('RGBA'), circle=px * .76).convert('RGB')

    def cover(self, language, w=1024, h=500):
        art, self.mark, self.dark = self.mark, '', ''
        self.box[id('')] = (0, 0, 1, 1)
        plain = super().cover(language, w, h).convert('RGBA')
        self.mark = self.dark = art
        return self.stamp(plain, side=300, at=(w * .775, h / 2)).convert('RGB')


def wordmark(dot, size=88):
    """「noteonce.」的外框線。字型是 Gelasio（OFL），和 App 頁首的 Georgia 同寬。輸出成形狀，不依賴手機或電腦有沒有字型。"""
    path = HERE / 'brand-word.json'
    word = json.loads(path.read_text())
    return '<g transform="scale(%.5f)"><path d="%s"/><path fill="%s" d="%s"/></g>' % (size / word['em'], word['letters'], dot, word['dot'])


# 檔名、像素、色彩模式、大小上限（KB）、怎麼畫、裝到 App 的哪裡、用在哪裡
def specs(b):
    core, app = 'core/assets/', 'NoteOnce-Expo-R105/assets/'
    rows = [
        ('app/ios-light.png', 1024, 'RGB', None, b.full, app + 'icon.png', 'iPhone 桌面、App Store'),
        ('app/ios-dark.png', 1024, 'RGBA', None, b.ios_dark, core + 'ios-dark.png', 'iPhone 深色桌面，底由系統提供'),
        ('app/ios-tinted.png', 1024, 'RGB', None, b.ios_tinted, core + 'ios-tinted.png', 'iPhone 著色桌面，灰階'),
        ('app/adaptive-foreground.png', 1024, 'RGBA', None, b.front, core + 'adaptive.png', 'Android 桌面前景'),
        ('app/adaptive-background.png', 1024, 'RGB', None, b.back, core + 'adaptive-back.png', 'Android 桌面背景'),
        ('app/adaptive-monochrome.png', 1024, 'RGBA', None, b.single, core + 'monochrome.png', 'Android 主題圖示'),
        ('app/notification.png', 96, 'RGBA', None, b.bell, core + 'notification.png', 'Android 狀態列通知'),
        ('app/splash.png', 1024, 'RGBA', None, b.rounded, core + 'splash.png', '開場圖示'),
        ('app/welcome.png', 156, 'RGB', 12, b.full, core + 'welcome.png', '歡迎頁'),
        ('store/google-play-icon-512.png', 512, 'RGBA', 1024, lambda n: b.full(n).convert('RGBA'), None, 'Google Play 商店圖示'),
        ('site/apple-touch-icon.png', 180, 'RGB', None, b.full, None, '網頁加到 iPhone 桌面'),
        ('site/icon-192.png', 192, 'RGB', None, b.full, None, '網頁圖示'),
        ('site/icon-512.png', 512, 'RGB', None, b.full, None, '網頁圖示'),
        ('site/icon-maskable-512.png', 512, 'RGB', None, b.maskable, None, '網頁加到 Android 桌面'),
        ('master/logo-4096.png', 4096, 'RGB', None, b.full, None, '印刷與新聞稿'),
        ('master/mark-4096.png', 4096, 'RGBA', None, b.ios_dark, None, '去背主圖'),
    ]
    return rows + [('store/google-play-feature-%s-1024x500.png' % k, (1024, 500), 'RGB', 15360, lambda n, k=k: b.cover(k), None, 'Google Play 主題圖') for k in WORDS]


def linear(rgb):
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in (c / 255 for c in rgb[:3])]


def light(rgb):
    part = linear(rgb)
    return .2126 * part[0] + .7152 * part[1] + .0722 * part[2]


def wide(rgb):
    """iPhone 模擬器的截圖有時把顏色當成 Display P3 讀，再換回一般色域。算出同一個顏色在那種截圖裡的樣子。"""
    part = [sum(a * b for a, b in zip(row, linear(rgb))) for row in ((1.22494, -.22494, 0), (-.04206, 1.04206, 0), (-.01964, -.07864, 1.09827))]
    return [round(255 * min(1, max(0, 12.92 * c if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055))) for c in part]


def edge(image):
    """開場圖示上緣正中與左緣正中的底色，取最外面 11% 的平均。ci/native/run.py 靠這兩個顏色在截圖裡找圖示，每個方向各記兩種截圖的樣子。"""
    middle, deep = image.width // 2, round(image.width * .11)
    lines = {'top': [image.getpixel((middle, n)) for n in range(deep)], 'left': [image.getpixel((n, middle)) for n in range(deep)]}
    found = {side: [round(sum(c) / deep) for c in zip(*dots)] for side, dots in lines.items()}
    far = max(abs(a - b) for side, dots in lines.items() for dot in dots for a, b in zip(dot, found[side]))
    assert far <= 12, '圖示邊緣的底色變化太大（差 %d），截圖測試會找不到圖示' % far
    return {side: ['#%02x%02x%02x' % tuple(c) for c in (colour, wide(colour))] for side, colour in found.items()}


def inspect(name, image, size, mode, data, limit):
    """規格不對就停下來，不留下一半對一半錯的檔案。"""
    want = size if isinstance(size, tuple) else (size, size)
    assert image.size == want, '%s 尺寸 %s，應為 %s' % (name, image.size, want)
    assert image.mode == mode, '%s 色彩模式 %s，應為 %s' % (name, image.mode, mode)
    assert not limit or len(data) <= limit * 1024, '%s 有 %d KB，上限 %d KB' % (name, len(data) // 1024, limit)
    if 'adaptive-foreground' in name or 'monochrome' in name:
        alpha, n = image.getchannel('A').load(), image.width
        far = max((math.hypot(x - n / 2, y - n / 2) for y in range(0, n, 2) for x in range(0, n, 2) if alpha[x, y] > 8), default=0)
        assert 0 < far <= n * 33 / 108, '%s 超出 Android 安全範圍：半徑 %.1f，上限 %.1f' % (name, far, n * 33 / 108)
    if 'monochrome' in name or 'notification' in name:
        assert all(p[:3] == (255, 255, 255) for p in (image.get_flattened_data if hasattr(image, "get_flattened_data") else image.getdata)() if p[3] > 8), name + ' 只能有白色'
    if mode == 'RGBA' and 'play-icon' in name:
        assert image.getchannel('A').getextrema() == (255, 255), name + ' 要滿版不透明'


def make(folder, out):
    b, out, table = (Rendered if (Path(folder) / 'render.png').exists() else Brand)(folder), Path(out), {}
    for name, size, mode, limit, draw, _, use in specs(b):
        image = draw(size if isinstance(size, int) else size[0])
        if name.endswith('welcome.png'):
            # 立體主圖有柔和的漸層，64 色會看到一圈一圈的色塊。
            image = image.quantize(256)
        data = io.BytesIO()
        image.save(data, 'PNG', optimize=image.width <= 1024)
        data = data.getvalue()
        inspect(name, image.convert('RGB') if image.mode == 'P' else image, size, mode, data, limit)
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        table[name] = sha(data)
    small = b.full(256)
    small.save(out / 'site/favicon.ico', sizes=[(16, 16), (32, 32), (48, 48)])
    (out / 'site/favicon.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">%s</svg>\n' % (
        '<clipPath id="round"><rect width="1024" height="1024" rx="229"/></clipPath><g clip-path="url(#round)">%s</g>' % (b.ground(b.info['background'], 1024) + b.place(b.mark, 1024, .72))))
    for n in ('favicon.ico', 'favicon.svg'):
        table['site/' + n] = sha((out / 'site' / n).read_bytes())
    # 主圖和底色要分得開，縮小後才認得。
    mark, back = b.ios_dark(128), light(b.back(8).getpixel((4, 4)))
    if isinstance(b, Rendered):
        # 立體主圖有漸層：取圖案本身由暗到亮第十分位，連暗的部分都要和底色分得開。
        dots = mark.load()
        shades = sorted(light(dots[x, y]) for x in range(128) for y in range(128) if dots[x, y][3] > 250)
        shade = shades[len(shades) // 10] if light(b.back(8).getpixel((4, 4))) < .4 else shades[len(shades) * 9 // 10]
    else:
        shade = light(max(b.full(128).getcolors(1 << 16), key=lambda c: c[0] * (abs(light(c[1]) - back) > .05))[1])
    hi, lo = sorted((shade, back), reverse=True)
    ratio = (hi + .05) / (lo + .05)
    assert ratio >= 3, '主圖和底色的對比只有 %.1f，至少要 3' % ratio
    return b, table, round(ratio, 1)


def lock(folder):
    MASTER.mkdir(exist_ok=True)
    for name in SOURCES:
        source = Path(folder) / name
        if not source.exists() or source.resolve() == (MASTER / name).resolve():
            continue
        if source.suffix == '.png':
            # 算圖軟體會把檔案路徑與時間寫進圖檔。只留像素，順便重新壓縮，畫面一點都不變。
            from PIL import Image
            Image.open(source).convert('RGB' if name == 'render.png' else 'RGBA').save(MASTER / name, optimize=True)
        else:
            shutil.copyfile(source, MASTER / name)
    with tempfile.TemporaryDirectory() as tmp:
        b, table, ratio = make(MASTER, tmp)
        installed = {}
        for name, *_, where, _ in specs(b):
            if where:
                shutil.copyfile(Path(tmp) / name, HERE.parent / where)
                installed[where] = table[name]
    record = {'masters': {n: sha((MASTER / n).read_bytes()) for n in SOURCES if (MASTER / n).exists()}, 'contrast': ratio, 'edge': edge(b.full(1024)), 'installed': installed, 'all': table}
    (MASTER / 'lock.json').write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n')
    print('已鎖定。接著執行 node ../core/opening.cjs 與 ci/refresh.sh')


def check():
    record = json.loads((MASTER / 'lock.json').read_text())
    for name, wanted in record['masters'].items():
        assert sha((MASTER / name).read_bytes()) == wanted, '主稿被改過：' + name
    for where, wanted in record['installed'].items():
        assert sha((HERE.parent / where).read_bytes()) == wanted, 'App 內的圖和主稿不一致：' + where
    print('標誌核對通過：%d 份主稿、%d 個 App 檔案' % (len(record['masters']), len(record['installed'])))


if __name__ == '__main__':
    if sys.argv[1:2] == ['make'] and len(sys.argv) == 4:
        _, table, ratio = make(*sys.argv[2:])
        print('完成 %d 個檔案，對比 %s' % (len(table), ratio))
    elif sys.argv[1:2] == ['lock'] and len(sys.argv) == 3:
        lock(sys.argv[2])
    elif sys.argv[1:] == ['check']:
        check()
    else:
        raise SystemExit(__doc__)
