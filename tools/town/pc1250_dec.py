"""Надписи PC1250SP-7: KOMATSU (вектор с вида сзади брошюры), полосы и «PC 1250» борта, монитор и клавиши. python3 pc1250_dec.py <zad-18.png> <папка>"""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = None
src, out = sys.argv[1], sys.argv[2]; P = '/usr/share/fonts/truetype/liberation/LiberationSans-'
F = lambda n, s: ImageFont.truetype(P + n + '.ttf', s)
a = np.asarray(Image.open(src).convert('RGB')).astype(int); m = (a[..., 2] - a[..., 0] > 60) & (a[..., 0] < 90) & (a[..., 2] > 80)
ys, xs = np.where(m); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; print('знак', x1 - x0, y1 - y0)
L = m[y0:y1, x0:x1].astype(float); dark = (a[y0:y1, x0:x1].sum(-1) < 150); W = L.shape[1]
c = dark.mean(0); ln = np.where(c > 0.6)[0]; print('столбцы линий', ln)
for g in np.split(ln, np.where(np.diff(ln) > 2)[0] + 1) if len(ln) else []:      # чертёжные линии поверх букв — закрыть по соседним столбцам
    p, q = max(g[0] - 3, 0), min(g[-1] + 3, W - 1)
    for i in range(p, q + 1): t = (i - p) / max(q - p, 1); L[:, i] = (L[:, max(p - 1, 0)] * (1 - t) + L[:, min(q + 1, W - 1)] * t > 0.5)
im = Image.fromarray((L * 255).astype('uint8')).resize((W * 4, L.shape[0] * 4), Image.BICUBIC); al = np.clip((np.asarray(im).astype(float) - 96) / 64, 0, 1)
g = np.zeros(al.shape + (4,)); g[..., :3] = (0.045, 0.075, 0.36); g[..., 3] = al; I = Image.fromarray((g * 255).round().astype('uint8'), 'RGBA'); I = I.resize((1024, round(1024 * I.size[1] / I.size[0])), Image.LANCZOS); I.save(out + '/komatsu.png'); print(I.size)
# борт: полосы y 3,42…2,87 и чёрное поле 2,79…2,15 на ширине 0,96 м (серия 7: полосы тёмно-синие, «PC» жёлтым, «1250» белым)
K = 800; H = int(1.30 * K); w = int(0.96 * K); b = Image.new('RGBA', (w, H), (30, 38, 60, 0)); d = ImageDraw.Draw(b); Y = lambda y: int((3.43 - y) * K)
for p, q in ((3.42, 3.33), (3.27, 3.12), (3.06, 2.87)): d.rectangle([0, Y(p), w, Y(q)], fill=(26, 34, 58, 255))
d.rectangle([0, Y(2.79), w, Y(2.15)], fill=(22, 24, 28, 255)); d.text((w * 0.44, Y(2.63)), 'PC', font=F('BoldItalic', 200), fill=(236, 170, 20, 255), anchor='mm'); d.text((w * 0.52, Y(2.32)), '1250', font=F('BoldItalic', 262), fill=(240, 240, 238, 255), anchor='mm')
b.save(out + '/side.png')
# монитор: экран с моточасами и тремя дугами, 16 голубых клавиш
n = Image.new('RGBA', (900, 1360), (24, 25, 30, 255)); d = ImageDraw.Draw(n); d.rounded_rectangle([90, 90, 810, 640], 30, fill=(12, 13, 16, 255)); d.rectangle([130, 125, 770, 600], fill=(150, 156, 160, 255)); ink = (26, 28, 34, 255)
d.rounded_rectangle([145, 140, 285, 215], 8, fill=(226, 130, 70, 255)); d.text((215, 178), 'E', font=F('Bold', 66), fill=ink, anchor='mm'); d.text((450, 178), '12 480 h', font=F('Regular', 62), fill=ink, anchor='mm'); d.rounded_rectangle([600, 140, 755, 215], 8, fill=(104, 160, 110, 255)); d.text((680, 178), 'Lo', font=F('Bold', 60), fill=ink, anchor='mm')
for i, (h, l, v) in enumerate((('H', 'C', 205), ('H', 'C', 190), ('F', 'E', 135))):
    cx, cy, r = 330 + i * 200, 350, 130; d.text((cx - 150, 252), h, font=F('Bold', 40), fill=ink, anchor='mm'); d.text((cx - 150, 480), l, font=F('Bold', 40), fill=ink, anchor='mm')
    for k in range(6): d.arc([cx - r, cy - r, cx + r, cy + r], 118 + k * 21, 118 + k * 21 + 16, fill=(200, 40, 40, 255) if k == (5 if i < 2 else 0) else ink, width=15)
    t = np.radians(v); d.line([cx, cy, cx + 108 * np.cos(t), cy - 108 * np.sin(t) * (1 if i == 2 else -0.6)], fill=ink, width=7); d.ellipse([cx - 13, cy - 13, cx + 13, cy + 13], fill=ink); d.rounded_rectangle([cx - 60, 455, cx + 8, 520], 8, fill=(104, 160, 110, 255) if i < 2 else (206, 70, 60, 255))
d.rounded_rectangle([90, 720, 810, 1290], 26, outline=(210, 212, 214, 255), width=5)
T = ['A', '', '☼', '↶', 'E', '≡', '?', '▲', 'L', '◎', '⌂', '▼', '+', '∞', '~', '✓']; fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 58)
for i, t in enumerate(T):
    x, y = 180 + (i % 4) * 180, 800 + (i // 4) * 138; d.rounded_rectangle([x - 70, y - 42, x + 70, y + 42], 34, fill=(30, 160, 222, 255) if t else (34, 36, 42, 255)); d.text((x, y), t, font=fb, fill=(240, 246, 250, 255), anchor='mm')
n.save(out + '/monitor.png')
