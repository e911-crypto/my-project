"""Картинки вахты КАМАЗ-43118: надпись КАМАЗ, шильдик 43118, «Запасной выход», госномер, комбинация приборов. python3 kamaz_dec.py <папка>"""
import sys, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
out = sys.argv[1]; P = '/usr/share/fonts/truetype/liberation/LiberationSans-'
F = lambda n, s: ImageFont.truetype(P + n + '.ttf', s)
rng = np.random.default_rng(11)
def flat(im, c):      # прозрачные края того же цвета, что и рисунок: без тёмной каймы на уровнях детализации
    A = im.split()[3]; bg = Image.new('RGB', im.size, c); return Image.merge('RGBA', (*bg.split(), A))
# надпись на панели: широкие рубленые буквы с наклоном
im = Image.new('RGBA', (1400, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 60
for ch in 'KAMAZ':
    g = Image.new('L', (420, 260), 0); q = ImageDraw.Draw(g); q.text((210, 130), ch, font=F('Bold', 230), fill=255, anchor='mm'); b = g.getbbox(); g = g.crop(b); g = g.resize((int(g.width * 1.32), 178), Image.LANCZOS); im.paste((38, 40, 44, 255), (x, 41), g); x += g.width + 34
im = im.crop((0, 0, x + 30, 260)); im = im.transform(im.size, Image.AFFINE, (1, 0.16, -20, 0, 1, 0), Image.BICUBIC); flat(im, (38, 40, 44)).save(out + '/kamaz.png')
# шильдик на двери
im = Image.new('RGBA', (900, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.text((450, 85), '43118', font=F('Bold', 168), fill=(196, 198, 202, 255), anchor='mm'); im = im.resize((900, 150), Image.LANCZOS); flat(im, (196, 198, 202)).save(out + '/43118.png')
# «запасной выход»: красная трафаретная надпись под окном
im = Image.new('RGBA', (1300, 130), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.text((650, 65), 'ЗАПАСНОЙ ВЫХОД', font=F('Bold', 112), fill=(186, 26, 20, 255), anchor='mm'); flat(im, (186, 26, 20)).save(out + '/vyhod.png')
# госномер
im = Image.new('RGB', (1040, 224), (222, 222, 216)); n = Image.fromarray((rng.random((7, 32)) * 255).astype('uint8')).resize((1040, 224), Image.BICUBIC)
im = Image.blend(im, Image.merge('RGB', [n.point(lambda v: 196 + v // 6)] * 3), 0.35); d = ImageDraw.Draw(im); K = (28, 28, 30)
d.rounded_rectangle((6, 6, 1033, 217), 20, outline=K, width=6); d.line((827, 8, 827, 215), fill=K, width=6); d.rectangle((30, 44, 113, 97), fill=(0, 150, 180)); d.ellipse((57, 56, 86, 85), fill=(232, 200, 40))
d.text((71, 140), 'KZ', font=F('Bold', 62), fill=K, anchor='mm'); d.text((283, 114), '742', font=F('Bold', 172), fill=K, anchor='mm'); d.text((612, 114), 'BKH', font=F('Bold', 172), fill=K, anchor='mm'); d.text((928, 114), '18', font=F('Bold', 150), fill=K, anchor='mm'); im.save(out + '/gos.png')
# комбинация приборов, рис. 4-4 руководства: спидометр 0…120, тахометр 0…30 ×100, четыре малых указателя, монитор, лампы
W, H = 1800, 620; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle((4, 4, W - 5, H - 5), 80, fill=(11, 11, 12, 255), outline=(38, 38, 40, 255), width=5); C = (228, 228, 222, 255); R = (214, 44, 30, 255)
def gauge(cx, cy, r, a0, a1, n, labels, val, fs, major=2, red=None):
    d.arc((cx - r, cy - r, cx + r, cy + r), -a0, -a1, fill=C, width=max(3, r // 60))
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n); big = i % major == 0; L = r * (0.16 if big else 0.09); col = R if red is not None and i / n >= red else C
        d.line((cx + math.cos(a) * r, cy - math.sin(a) * r, cx + math.cos(a) * (r - L), cy - math.sin(a) * (r - L)), fill=col, width=max(3, int(r * (0.030 if big else 0.018))))
    for i, t in enumerate(labels):
        a = math.radians(a0 + (a1 - a0) * i / (len(labels) - 1)); d.text((cx + math.cos(a) * r * 0.70, cy - math.sin(a) * r * 0.70), t, font=F('Bold', fs), fill=C, anchor='mm')
    a = math.radians(a0 + (a1 - a0) * val); d.line((cx - math.cos(a) * r * 0.16, cy + math.sin(a) * r * 0.16, cx + math.cos(a) * r * 0.84, cy - math.sin(a) * r * 0.84), fill=R, width=max(5, r // 26)); d.ellipse((cx - r * 0.12, cy - r * 0.12, cx + r * 0.12, cy + r * 0.12), fill=(24, 24, 26, 255), outline=(60, 60, 62, 255), width=3)
gauge(368, 316, 232, 222, -42, 24, ['0', '20', '40', '60', '80', '100', '120'], 0.0, 40); d.text((368, 222), 'km/h', font=F('Regular', 26), fill=C, anchor='mm')
gauge(1432, 316, 232, 222, -42, 30, ['0', '5', '10', '15', '20', '25', '30'], 0.215, 40, 5, 0.83); d.text((1432, 214), 'x100/min', font=F('Regular', 24), fill=C, anchor='mm')
for x, y, l, v in [(728, 304, ['0', '5', '10'], 0.72), (1072, 304, ['0', '5', '10'], 0.70), (728, 470, ['0', '1/2', '1'], 0.62), (1072, 470, ['40', '80', '120'], 0.52)]: gauge(x, y, 92, 160, 20, 10, l, v, 21, 5)
d.rounded_rectangle((722, 62, 1078, 176), 10, fill=(96, 122, 84, 255)); d.text((900, 98), '08:15   +21 °C', font=F('Bold', 38), fill=(16, 26, 14, 255), anchor='mm'); d.text((900, 146), '064 318 km', font=F('Bold', 34), fill=(16, 26, 14, 255), anchor='mm')
for i, (x, y) in enumerate([(98 + (k % 2) * 0, 96 + k * 62) for k in range(8)] + [(1702, 96 + k * 62) for k in range(8)] + [(190 + k * 62, 52) for k in range(6)] + [(1240 + k * 62, 52) for k in range(6)] + [(820 + k * 40, 250 + j * 70) for k in range(5) for j in range(4)]):
    c = [(120, 30, 22), (96, 70, 14), (20, 82, 34), (24, 52, 110)][(i * 7 + i // 3) % 4]; lit = i in (3, 13, 21); c = tuple(min(255, int(v * 2.1)) for v in c) if lit else tuple(int(v * 0.55) for v in c); s = 15 if x < 700 or x > 1100 else 11
    if (i * 5) % 3 == 0: d.ellipse((x - s, y - s, x + s, y + s), outline=(*c, 255), width=4)
    elif (i * 5) % 3 == 1: d.rectangle((x - s, y - s * 0.7, x + s, y + s * 0.7), outline=(*c, 255), width=4)
    else: d.polygon([(x - s, y + s * 0.8), (x + s, y + s * 0.8), (x, y - s)], outline=(*c, 255), width=4)
im.resize((1200, 413), Image.LANCZOS).save(out + '/prib.png')
