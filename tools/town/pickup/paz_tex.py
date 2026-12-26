"""Рельеф для салона ПАЗа: резина с «пятачками», рифлёный алюминий, кожзаменитель, ткань шторки; циферблаты щитка. python3 paz_tex.py <папка>"""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
O = sys.argv[1]; rng = np.random.default_rng(5)
def nm(h, k, name):      # высота (м) → карта нормалей; k — размер плитки, м
    n = h.shape[0]; d = k / n; gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * d); gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * d); q = np.stack([-gx, gy, np.ones_like(h)], -1); q /= np.linalg.norm(q, axis=-1, keepdims=True); Image.fromarray(((q * .5 + .5) * 255).round().astype("uint8")).save(f"{O}/{name}")
g = lambda a, s: nd.gaussian_filter(a, s, mode="wrap")
def noise(n, s): a = g(rng.standard_normal((n, n)), s); return a / a.std()
# пятачки: Ø 25 мм через 35 мм, кольцевой бортик, шахматный порядок
n = 1024; T = .28; y, x = np.mgrid[0:n, 0:n] * T / n; h = np.zeros((n, n)); P = .035
for i in range(9):
    for j in range(9):
        r = np.hypot(x - i * P, y - j * P); h = np.maximum(h, .0011 * np.clip((.0125 - r) / .0008, 0, 1) - .0005 * np.clip((.0095 - r) / .0010, 0, 1))
h = g(h, 1.2) + noise(n, 1.5) * .000006; nm(h, T, "stud_n.png")
w = np.clip(.55 + h / .0011 * .5 + .10 * noise(n, 14) + .05 * noise(n, 2), 0, 1.4); c = np.stack([w * 34 + 14, w * 35 + 15, w * 38 + 16], -1); Image.fromarray(np.clip(c, 0, 255).astype("uint8")).save(f"{O}/stud_a.png")
# рифлёный лист «квинтет»: пять полосок 21 × 4 мм, соседние группы повёрнуты на 90°
T = .16; y, x = np.mgrid[0:n, 0:n] * T / n; h = np.zeros((n, n)); C = .04
for i in range(-1, 5):
    for j in range(-1, 5):
        a = np.pi / 4 if (i + j) % 2 == 0 else -np.pi / 4; X, Y = x - (i + .5) * C, y - (j + .5) * C; u, v = X * np.cos(a) + Y * np.sin(a), -X * np.sin(a) + Y * np.cos(a)
        for k in range(-2, 3): e = 1 - (u / .0110) ** 2 - ((v - k * .0055) / .0019) ** 2; h = np.maximum(h, .0011 * np.sqrt(np.clip(e, 0, 1)))
nm(g(h, 1.3) + noise(n, 1.2) * .000004, T, "cheq_n.png"); w = np.clip(.80 + .22 * h / .0011 + .07 * noise(n, 9) + .05 * noise(n, 1.5), 0, 1.15); Image.fromarray(np.clip(np.stack([w * 168, w * 170, w * 170], -1), 0, 255).astype("uint8")).save(f"{O}/cheq_a.png")
# кожзаменитель: зерно 1,2…2,5 мм
T = .10; p = rng.random((2600, 2)) * n; q = np.concatenate([p + [a * n, b * n] for a in (-1, 0, 1) for b in (-1, 0, 1)]); q = q[(q > -60).all(1) & (q < n + 60).all(1)]
from scipy.spatial import cKDTree
yy, xx = np.mgrid[0:n, 0:n]; d, _ = cKDTree(q).query(np.stack([yy.ravel() + 6 * noise(n, 6).ravel(), xx.ravel() + 6 * noise(n, 6).ravel()], 1), k=2); e = ((d[:, 1] - d[:, 0]) / 9).clip(0, 1).reshape(n, n); h = .00016 * g(np.sqrt(e), 1.0) + noise(n, 2) * .000006; nm(h, T, "leat_n.png")
# ткань
T = .05; y, x = np.mgrid[0:n, 0:n]; k = 64; h = .00010 * np.maximum(np.abs(np.sin(x * np.pi * k / n)) * (np.floor(y * k / n) % 2), np.abs(np.sin(y * np.pi * k / n)) * (np.floor(x * k / n) % 2)); nm(g(h, 1.2), T, "cloth_n.png")
# циферблаты (белые знаки на чёрном), 1024
F = lambda s, b="": ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-" + (b or "Regular") + ".ttf", s); Wt = (222, 224, 218)
def face(name, draw):
    im = Image.new("RGB", (2048, 2048), (13, 13, 14)); d = ImageDraw.Draw(im); draw(d); im.resize((1024, 1024), Image.LANCZOS).save(f"{O}/{name}")
def tk(d, c, a, r0, r1, w, col=Wt): a = np.radians(a); d.line((c[0] + r0 * np.cos(a), c[1] - r0 * np.sin(a), c[0] + r1 * np.cos(a), c[1] - r1 * np.sin(a)), fill=col, width=w)
def tx(d, c, a, r, t, f, col=Wt): a = np.radians(a); d.text((c[0] + r * np.cos(a), c[1] - r * np.sin(a)), t, font=f, fill=col, anchor="mm")
def sp(d):
    c = (1024, 1024)
    for i in range(25): tk(d, c, 225 - i * 11.25, 830 if i % 2 == 0 else 880, 960, 26 if i % 2 == 0 else 14)
    for i in range(7): tx(d, c, 225 - i * 45, 690, str(i * 20), F(150))
    d.text((1024, 700), "km/h", font=F(92), fill=Wt, anchor="mm"); d.rectangle((690, 1230, 1358, 1370), fill=(4, 4, 4), outline=(90, 90, 90), width=8)
    for i, q in enumerate("625981"): d.rectangle((704 + i * 109, 1242, 800 + i * 109, 1358), fill=(20, 20, 21) if i < 5 else (170, 40, 24)); d.text((752 + i * 109, 1300), q, font=F(110), fill=Wt, anchor="mm")
    d.text((1024, 1560), "12V", font=F(70), fill=(120, 122, 118), anchor="mm")
face("d_speed.png", sp)
def ta(d):
    c = (1024, 1024); d.arc((150, 150, 1898, 1898), 270 + 20, 270 + 98, fill=(20, 120, 60), width=60)
    for i in range(31): tk(d, c, 225 - i * 9, 790 if i % 5 == 0 else 850, 930, 28 if i % 5 == 0 else 14)
    for i in range(7): tx(d, c, 225 - i * 45, 640, ["0", "5", "10", "15", "20", "25", "30"][i], F(170))
    d.text((1024, 1500), "x100", font=F(100), fill=Wt, anchor="mm"); d.text((1024, 1620), "min⁻¹", font=F(100), fill=Wt, anchor="mm")
face("d_rpm.png", ta)
def co(d):      # общий прибор: в середине давление воздуха, по краям четыре сектора со своими стрелками
    c = (1024, 1024); d.ellipse((664, 664, 1384, 1384), fill=(9, 9, 10), outline=(60, 61, 59), width=8)
    for i in range(21): tk(d, c, 225 - i * 13.5, 268 if i % 4 == 0 else 292, 336, 15 if i % 4 == 0 else 8)
    for i in range(6): tx(d, c, 225 - i * 54, 205, str(i * 2), F(74))
    d.text((1024, 1256), "кгс/см²", font=F(58), fill=Wt, anchor="mm")
    for a0, sw, o, t, l in ((132, 84, 90, ("40", "80", "120"), "°C"), (222, 84, 180, ("0", "½", "П"), ""), (-42, -84, 0, ("0", "3", "6"), ""), (228, -84, 270, ("8", "13", "18"), "V")):
        p = (1024 + 500 * np.cos(np.radians(o)), 1024 - 500 * np.sin(np.radians(o)))
        for i in range(9):
            w = (o == 90 and i > 6) or (o == 180 and i == 0) or (o == 0 and i < 2); tk(d, p, a0 - sw * i / 8, 330 if i % 4 == 0 else 355, 400, 18 if i % 4 == 0 else 10, (205, 48, 28) if w else Wt)
        for i in range(3): tx(d, p, a0 - sw * i / 2, 268, t[i], F(76))
        d.ellipse((p[0] - 34, p[1] - 34, p[0] + 34, p[1] + 34), fill=(26, 26, 27)); d.text((p[0] + (0 if o in (90, 270) else 0), p[1] + (110 if o == 90 else -110 if o == 270 else 100)), l, font=F(64), fill=Wt, anchor="mm")
face("d_comb.png", co)
print("рельеф и циферблаты готовы")
