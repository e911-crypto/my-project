"""Картинки УАЗ «Фермер»: госномер, щиток приборов, клавиши, знак на руле, ткань сидений, ковролин. python3 uaz_dec.py <папка>"""
import sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
out = sys.argv[1]; P = '/usr/share/fonts/truetype/liberation/LiberationSans-'
F = lambda n, s: ImageFont.truetype(P + n + '.ttf', s)
rng = np.random.default_rng(7)
def plate(name, num, let, reg):
    im = Image.new('RGB', (1040, 224), (222, 222, 216)); n = Image.fromarray((rng.random((7, 32)) * 255).astype('uint8')).resize((1040, 224), Image.BICUBIC)
    im = Image.blend(im, Image.merge('RGB', [n.point(lambda v: 196 + v // 6)] * 3), 0.35); d = ImageDraw.Draw(im); K = (28, 28, 30)
    d.rounded_rectangle((6, 6, 1033, 217), 20, outline=K, width=6); d.line((827, 8, 827, 215), fill=K, width=6); d.rectangle((30, 44, 113, 97), fill=(0, 150, 180)); d.ellipse((57, 56, 86, 85), fill=(232, 200, 40))
    d.text((71, 140), 'KZ', font=F('Bold', 62), fill=K, anchor='mm'); d.text((283, 114), num, font=F('Bold', 172), fill=K, anchor='mm'); d.text((612, 114), let, font=F('Bold', 172), fill=K, anchor='mm'); d.text((928, 114), reg, font=F('Bold', 150), fill=K, anchor='mm'); im.save(out + '/' + name)
plate('gos1.png', '318', 'TNA', '18')
# щиток: шкала скорости 0…160, зелёный дисплей, лампы
im = Image.new('RGBA', (900, 720), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.polygon([(90, 30), (810, 30), (890, 660), (850, 700), (50, 700), (10, 660)], fill=(9, 9, 10, 255)); G = (70, 235, 90, 255); cx, cy, r = 450, 390, 285
for i in range(33):
    a = math.radians(180 - i * 180 / 32); L = 46 if i % 4 == 0 else 26; d.line((cx + math.cos(a) * r, cy - math.sin(a) * r, cx + math.cos(a) * (r - L), cy - math.sin(a) * (r - L)), fill=G, width=7 if i % 4 == 0 else 4)
    if i % 4 == 0: d.text((cx + math.cos(a) * (r - 84), cy - math.sin(a) * (r - 84)), str(i * 5), font=F('Bold', 44), fill=G, anchor='mm')
d.text((cx, 205), 'km/h', font=F('Regular', 34), fill=G, anchor='mm'); a = math.radians(178); d.line((cx - math.cos(a) * 40, cy + 14, cx + math.cos(a) * 230, cy + 24), fill=(235, 40, 30, 255), width=14)
d.rectangle((300, 440, 590, 640), fill=(60, 200, 70, 255)); d.text((445, 500), '08637', font=F('Bold', 66), fill=(8, 40, 12, 255), anchor='mm'); d.text((445, 590), '12.6 V', font=F('Bold', 48), fill=(8, 40, 12, 255), anchor='mm')
for x, y, c in [(330, 330, (235, 150, 20, 255)), (560, 330, (60, 12, 10, 255)), (640, 420, (60, 12, 10, 255)), (190, 520, (60, 40, 8, 255)), (700, 520, (60, 12, 10, 255)), (760, 250, (12, 60, 18, 255))]: d.rounded_rectangle((x - 24, y - 15, x + 24, y + 15), 6, outline=c, width=6)
im.resize((600, 480), Image.LANCZOS).save(out + '/dash.png')
im = Image.new('RGBA', (960, 190), (14, 14, 15, 255)); d = ImageDraw.Draw(im)
for i in range(6):
    x = 80 + i * 160; d.rounded_rectangle((x - 52, 26, x + 52, 164), 12, fill=(24, 24, 26, 255), outline=(48, 48, 50, 255), width=4)
    if i not in (1, 2): d.text((x, 95), ['☼', '', '', 'D', 'F', 'F'][i] if i else 'o', font=F('Bold', 52), fill=(90, 220, 170, 255) if i > 3 else (200, 230, 90, 255) if i == 3 else (190, 190, 190, 255), anchor='mm')
im.save(out + '/keys.png')
im = Image.new('RGBA', (512, 256), (150, 150, 155, 0)); d = ImageDraw.Draw(im); d.ellipse((20, 30, 492, 226), outline=(120, 121, 125, 255), width=12); d.text((256, 128), 'УАЗ', font=F('Bold', 130), fill=(120, 121, 125, 255), anchor='mm')
A = im.split()[3]; bg = Image.new('RGB', im.size, (120, 121, 125)); im = Image.merge('RGBA', (*bg.split(), A)); im.save(out + '/znak.png')
# ткань вставок: мелкий «гусиный» рисунок; ковролин: серый войлок
t = np.zeros((256, 256, 3)); 
for y in range(256):
    for x in range(256):
        u, v = (x + (y // 16 % 2) * 8) % 16, y % 16; k = 1.0 if (abs(u - 8) + abs(v - 8) * 0.8 < 5.5 and (u + v) % 5 > 0) else 0.52; t[y, x] = k
t = t * np.array([128, 126, 124]) * (0.9 + 0.2 * rng.random((256, 256, 1))); Image.fromarray(t.clip(0, 255).astype('uint8')).save(out + '/insert.png')
n = rng.random((512, 512)); g = np.zeros_like(n)
for s, w in [(1, 0.5), (3, 0.3), (9, 0.2)]:
    f = np.fft.fft2(n if s == 1 else rng.random((512, 512))); q = np.fft.fftfreq(512); f *= np.exp(-2 * (math.pi * s * 0.6) ** 2 * (q[:, None] ** 2 + q[None] ** 2)); h = np.fft.ifft2(f).real; g += w * (h - h.mean()) / h.std()
Image.fromarray((np.stack([52 + 17 * g] * 3, -1) * np.array([1.0, 1.0, 1.02])).clip(0, 255).astype('uint8')).save(out + '/carpet.png')
