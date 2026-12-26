"""Надписи на опорах: pole_marks.py <выход.png>. Лист 2048×2048: слева трафарет «СВ 105-5», «СВ 110-5», знак «молния»; ниже 48 номерных табличек (8 × 6) с потёртостями."""
import sys, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; rng = np.random.default_rng(3); I = Image.new("RGBA", (2048, 2048), (0, 0, 0, 0)); d = ImageDraw.Draw(I)
def sten(t, x, y, w, h):      # трафарет: перемычки в буквах, потёки, непрокрас
    q = Image.new("L", (w, h), 0); e = ImageDraw.Draw(q); f = ImageFont.truetype(B, int(h * .74)); b = e.textbbox((0, 0), t, font=f); s = min(1., (w - 20) / (b[2] - b[0])); f = ImageFont.truetype(B, int(h * .74 * s)); b = e.textbbox((0, 0), t, font=f); e.text(((w - b[2] + b[0]) / 2 - b[0], (h - b[3] + b[1]) / 2 - b[1]), t, 255, font=f); a = np.array(q).astype("f4"); xs = (w - (b[2] - b[0])) / 2; n = len(t)
    cy = h // 2; a[cy - 4:cy + 4] *= .0 if False else 1.; k = cv2.resize(rng.random((h // 5, w // 5)).astype("f4"), (w, h), interpolation=cv2.INTER_CUBIC); k2 = cv2.resize(rng.random((h // 40, w // 40)).astype("f4"), (w, h), interpolation=cv2.INTER_CUBIC); fine = cv2.GaussianBlur(rng.random((h, w)).astype("f4"), (0, 0), 1.3)
    m = np.clip((k * .5 + k2 * .6 + (fine - .5) * 2.2 - .28) * 5, 0, 1); a = cv2.GaussianBlur(a, (0, 0), 1.6) * (.35 + .65 * m); o = np.zeros((h, w, 4), "u1"); o[..., :3] = 22; o[..., 3] = np.clip(a, 0, 235); I.paste(Image.fromarray(o), (x, y))
sten("СВ 105-5", 0, 0, 1000, 260); sten("СВ 110-5", 0, 270, 1000, 260)
# знак «Осторожно! Электрическое напряжение»: жёлтый треугольник с чёрной каймой и молнией
T = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0)); e = ImageDraw.Draw(T); c = np.array((512, 600.)); tri = lambda r: [tuple(c + r * np.array((np.sin(a), -np.cos(a)))) for a in np.radians((0, 120, 240))]
def rtri(r, rad, col): p = [np.array(q) for q in tri(r)]; e.polygon([tuple(q) for q in p], col); [e.line([tuple(p[i]), tuple(p[(i + 1) % 3])], col, int(rad * 2), joint="curve") for i in range(3)]; [e.ellipse([*(q - rad), *(q + rad)], col) for q in p]
rtri(500, 40, (247, 196, 12, 255)); rtri(462, 30, (18, 18, 18, 255)); rtri(370, 14, (247, 196, 12, 255))
bolt = np.array([(560, 330), (420, 640), (512, 612), (470, 760), (430, 742), (478, 868), (578, 756), (532, 768), (612, 545), (512, 578), (622, 330)], float); e.polygon([tuple(q) for q in bolt], (18, 18, 18, 255)); T = T.resize((500, 500), Image.LANCZOS); I.paste(T, (1040, 0))
def plate(x, y, w, h, l1, num, l3):
    q = Image.new("RGBA", (w * 2, h * 2), (222, 222, 214, 255)); e = ImageDraw.Draw(q); e.rounded_rectangle([5, 5, w * 2 - 6, h * 2 - 6], 14, outline=(20, 20, 22, 255), width=5)
    def tx(t, cy, size): f = ImageFont.truetype(B, size); b = e.textbbox((0, 0), t, font=f); s = min(1., (w * 2 - 40) / (b[2] - b[0])); f = ImageFont.truetype(B, int(size * s)); b = e.textbbox((0, 0), t, font=f); e.text((w - (b[2] + b[0]) / 2, cy - (b[3] + b[1]) / 2), t, (20, 20, 22, 255), font=f)
    tx(l1, h * .34, 58); tx(num, h * 1.02, 170); tx(l3, h * 1.72, 44); a = np.array(q.resize((w, h), Image.LANCZOS)).astype("f4"); n = cv2.resize(rng.random((6, 8)).astype("f4"), (w, h), interpolation=cv2.INTER_CUBIC); yy = np.linspace(0, 1, h)[:, None]; st = cv2.GaussianBlur(np.repeat(rng.random((1, w)).astype("f4"), h, 0), (0, 0), 3); dirt = np.clip(.10 * n + .55 * np.clip(st - .56, 0, 1) * (1 - yy) + .10 * yy, 0, .5)[..., None]; a[..., :3] = a[..., :3] * (1 - dirt) + np.array((112, 96, 78)) * dirt
    for bx, by in ((14, 14), (w - 14, 14), (14, h - 14), (w - 14, h - 14)): yy_, xx_ = np.mgrid[0:h, 0:w]; r = np.hypot(xx_ - bx, yy_ - by); a[r < 5] = (120, 118, 112, 255); s = (np.abs(xx_ - bx) < 1.6) & (yy_ > by) & (yy_ < by + rng.integers(20, 60)); a[s, :3] = a[s, :3] * .72 + np.array((120, 70, 40)) * .28
    I.paste(Image.fromarray(a.clip(0, 255).astype("u1")), (x, y))
W, H = 252, 186
for i in range(48):
    r, c_ = divmod(i, 8); t10 = i >= 24; n = i - 24 + 1 if t10 else i + 1; plate(c_ * 256 + 2, 560 + r * 190 + 2, W, H, "ВЛ-10 кВ  яч. 7" if t10 else "ВЛИ-0,4 кВ  Ф-%d" % (1 if i < 12 else 2), "№ %d" % n, "2019 г.  ОЗ 10 м" if t10 else "2019 г.  ОЗ 2 м")
I.save(sys.argv[1])
