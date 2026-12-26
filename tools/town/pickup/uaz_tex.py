"""Циферблаты, ткань сиденья, номера УАЗ Пикап. python3 uaz_tex.py <папка>. Рисунок ткани, шкалы — по снимку салона (UAZ_Pickup_(4)); номер — вымышленный."""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
O = sys.argv[1]; F = lambda s, b="Regular": ImageFont.truetype(f"/usr/share/fonts/truetype/liberation/LiberationSans-{b}.ttf", s); Wt, Rd = (226, 229, 226), (214, 44, 30)
def tk(d, c, a, r0, r1, w, col=Wt): a = np.radians(a); d.line((c[0] + r0 * np.cos(a), c[1] - r0 * np.sin(a), c[0] + r1 * np.cos(a), c[1] - r1 * np.sin(a)), fill=col, width=w)
def tx(d, c, a, r, t, f, col=Wt): a = np.radians(a); d.text((c[0] + r * np.cos(a), c[1] - r * np.sin(a)), t, font=f, fill=col, anchor="mm")
def face(name, n, lab, step, minor, unit, red, small):
    im = Image.new("RGB", (2048, 2048), (9, 9, 10)); d = ImageDraw.Draw(im); c = (1024, 1024); d.ellipse((60, 60, 1988, 1988), outline=(74, 78, 80), width=10); d.ellipse((430, 430, 1618, 1618), outline=(40, 42, 44), width=6)
    m = n * minor
    for i in range(m + 1):
        a = 225 - 270 * i / m; big = i % minor == 0; tk(d, c, a, 800 if big else 850 if i % (minor // 2 or 1) == 0 else 880, 940, 24 if big else 11, Rd if i / m >= red else Wt)
    for i in range(n + 1): tx(d, c, 225 - 270 * i / n, 680, str(i * lab), F(150 if n < 8 else 128, "Bold"), Rd if i / n >= red else Wt)
    d.text((1024, 640), unit, font=F(80), fill=Wt, anchor="mm")
    p = (1024, 1024 + 600)      # малый прибор внизу: дуга 150…30°
    q = 330
    for i in range(9): a = 150 - 120 * i / 8; hot = (small == "fuel" and i == 0) or (small == "temp" and i > 6); tk(d, p, a, q - (62 if i % 4 == 0 else 34), q, 20 if i % 4 == 0 else 11, Rd if hot else Wt)
    for i, t in enumerate(("0", "½", "1") if small == "fuel" else ("50", "90", "130")): tx(d, p, 150 - 60 * i, q + (62 if i != 1 else 56), t, F(72, "Bold"), Rd if (i == 0 and small == "fuel") or (i == 2 and small == "temp") else Wt)
    if small == "fuel": d.rectangle((980, 1700, 1040, 1780), outline=Wt, width=9); d.rectangle((970, 1780, 1050, 1792), fill=Wt); d.line((1040, 1720, 1072, 1735, 1072, 1770), fill=Wt, width=9)
    else: d.line((1024, 1690, 1024, 1762), fill=Wt, width=14); d.ellipse((1006, 1750, 1042, 1786), fill=Wt); [d.line((1040, y, 1064, y), fill=Wt, width=8) for y in (1702, 1724, 1746)]; d.line((970, 1796, 1078, 1796), fill=Wt, width=8)
    im.resize((1024, 1024), Image.LANCZOS).save(f"{O}/{name}")
face("d_rpm.png", 7, 1, 1, 10, "x1000/min", 5.0 / 7, "temp"); face("d_speed.png", 9, 20, 1, 4, "km/h", 2.0, "fuel")
# ткань вставки: серые «ромбики» рядами в разбежку по чёрной рогожке, шаг 9 × 9 мм
n = 1024; T = .072; y, x = np.mgrid[0:n, 0:n] * T / n; rng = np.random.default_rng(3); P = .009; u = (x + y) / P; v = (x - y) / P; du, dv = np.abs(u % 1 - .5), np.abs(v % 1 - .5); m = np.clip((.21 - np.maximum(du, dv)) / .05, 0, 1); k = 144
wv = .5 + .5 * np.sin(2 * np.pi * x * k / T) * np.sin(2 * np.pi * y * k / T); ns = nd.gaussian_filter(rng.standard_normal((n, n)), 1.2, mode="wrap"); ns /= ns.std(); c = 26 + 70 * nd.gaussian_filter(m, 1.5, mode="wrap") * (.75 + .25 * wv) + 9 * wv + 3 * ns; Image.fromarray(np.clip(np.stack([c * .97, c, c * 1.03], -1), 0, 255).astype("uint8")).save(f"{O}/seat_a.png")
h = .00012 * wv + .00025 * nd.gaussian_filter(m, 3, mode="wrap"); d = T / n; gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * d), (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * d); q = np.stack([-gx, gy, np.ones_like(h)], -1); q /= np.linalg.norm(q, axis=-1, keepdims=True); Image.fromarray(((q * .5 + .5) * 255).astype("uint8")).save(f"{O}/seat_n.png")
