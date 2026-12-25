"""由現有的 App 圖示產生 Android 需要的三張圖、歡迎頁的小圖與開場圖示。圖案不重畫，只拆層與縮放。
用法：python3 R1-05/core/icons.py（需要 Pillow，結果已提交，平常不必重跑）"""
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw

here = Path(__file__).resolve().parent
assets = here / 'assets'
icon = Image.open(here.parent / 'NoteOnce-Expo-R105/assets/icon.png').convert('RGB')
PAPER = (204, 140, 796, 856)  # 紙張的外框，量自原圖
box = PAPER[0], PAPER[1], 840, PAPER[3]

# 紙張以內全部保留。紙張以外只有葉片比底色亮，用綠色的亮度當透明度，深色描邊留給底色。
paper = Image.new('L', icon.size)
ImageDraw.Draw(paper).rounded_rectangle((*PAPER[:2], PAPER[2] - 1, PAPER[3] - 1), 112, fill=255)
green = icon.getchannel('G').point(lambda g: max(0, min(255, round((g - 90) * 255 / 60))))
outside = Image.new('L', icon.size)
outside.paste(green.crop((790, 430, 850, 760)), (790, 430))
mask = ImageChops.lighter(paper, outside)


def centred(image, alpha, canvas, height):
    """以圖案本身置中。Android 會裁成圓形或圓角，圖案要留在中央的安全範圍。"""
    part, cut = image.crop(box), alpha.crop(box)
    size = round(part.width * height / part.height), height
    layer = Image.new('RGBA', part.size, (0, 0, 0, 0))
    layer.paste(part, (0, 0), cut)
    layer = layer.resize(size, Image.LANCZOS)
    out = Image.new('RGBA', (canvas, canvas), (0, 0, 0, 0))
    out.alpha_composite(layer, ((canvas - size[0]) // 2, (canvas - size[1]) // 2))
    return out


centred(icon, mask, 1024, 480).save(assets / 'adaptive.png')
# 單色圖只看形狀：紙與葉不透明，線條與描邊鏤空。
solid = ImageChops.multiply(mask, green)
white = Image.new('RGB', icon.size, (255, 255, 255))
centred(white, solid, 1024, 480).save(assets / 'monochrome.png')
centred(white, solid, 96, 84).save(assets / 'notification.png')
# 歡迎頁上的小圖，三倍解析度。
icon.resize((156, 156), Image.LANCZOS).quantize(64).save(assets / 'welcome.png', optimize=True)
# 開場圖示。系統開場與外殼接手的那一層用同一個形狀，圓角比例和 iPhone 桌面圖示相近。四倍大再縮，邊緣才平滑。
big = Image.new('L', (4096, 4096))
ImageDraw.Draw(big).rounded_rectangle((0, 0, 4095, 4095), 916, fill=255)
opening = icon.convert('RGBA')
opening.putalpha(big.resize(icon.size, Image.LANCZOS))
opening.save(assets / 'splash.png', optimize=True)
# 底色取葉片描邊的顏色，兩層疊起來看不到接縫。
print('底色 #%02x%02x%02x' % icon.getpixel((660, 490)))
