"""Надписи погрузчика ZL50GN: знак XCMG (вектор из каталога), полоса «ZL50GN» капота, надпись стрелы. python3 zl50_dec.py <логотип.png> <папка>"""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]
a = np.asarray(Image.open(src).convert('RGB')).astype(float) / 255
al = np.clip((1.0 - a[..., 0]) / (1.0 - 0.02), 0, 1); ys, xs = np.where(al > 0.5); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
al = al[y0:y1, x0:x1]; g = np.zeros(al.shape + (4,)); g[..., :3] = (0.0, 0.29, 0.62); g[..., 3] = al
im = Image.fromarray((g * 255).round().astype('uint8'), 'RGBA'); im = im.resize((1024, round(1024 * im.size[1] / im.size[0])), Image.LANCZOS); im.save(out + '/xcmg.png'); print('знак', im.size)
f = '/usr/share/fonts/truetype/liberation/LiberationSans-BoldItalic.ttf'
W, H = 1720, 128; b = Image.new('RGBA', (W, H), (70, 70, 72, 0)); d = ImageDraw.Draw(b)
d.polygon([(0, 0), (1410, 0), (1370, H), (0, H)], fill=(70, 70, 72, 255)); d.text((80, H // 2 - 4), 'ZL50GN', font=ImageFont.truetype(f, 122), fill=(245, 245, 245, 255), anchor='lm')
for i, c in enumerate([(70, 70, 72, 255), (0, 74, 158, 255), (0, 74, 158, 255), (70, 70, 72, 255)]): x = 1440 + i * 68; d.polygon([(x, 0), (x + 42, 0), (x + 2, H), (x - 40, H)], fill=c)
b.save(out + '/strip.png'); F = ImageFont.truetype(f, 300); w = Image.new('RGBA', (1180, 260), (240, 240, 238, 0)); ImageDraw.Draw(w).text((590, 130), 'ZL50GN', font=F, fill=(240, 240, 238, 255), anchor='mm'); w.save(out + '/zl50gn.png')
