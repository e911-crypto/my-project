"""Шкалы приборов, перфорированная кожа, номер Toyota Hilux. python3 hil_tex.py <папка>. Вид шкал — по снимку салона 2018 г. и обычным щиткам этой модели (ОЦЕНКА мелкого рисунка); номер вымышленный."""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as nd
O = sys.argv[1]; F = lambda s, b="Bold": ImageFont.truetype(f"/usr/share/fonts/truetype/liberation/LiberationSans-{b}.ttf", int(s)); Wt, Rd, Bl = (232, 235, 236), (222, 40, 28), (46, 130, 205); S = 2048; c = 1024
def pt(p, a, r): a = np.radians(a); return p[0] + r * np.cos(a), p[1] - r * np.sin(a)
def tk(d, p, a, r0, r1, w, col): d.line((*pt(p, a, r0), *pt(p, a, r1)), fill=col, width=int(w))
def face(name, n, lab, minor, unit, red, small, a0=225., sw=270.):
    y, x = np.mgrid[0:S, 0:S]; r = np.hypot(x - c, y - c); g = 11 + 10 * np.exp(-((r - 940) / 60) ** 2) + 6 * np.clip(1 - r / 700, 0, 1); im = Image.fromarray(np.stack([g * .92, g, g * 1.10], -1).clip(0, 255).astype("uint8")); d = ImageDraw.Draw(im)
    gl = Image.new("RGB", (S, S)); q = ImageDraw.Draw(gl); q.arc((c - 965, c - 965, c + 965, c + 965), 135, 405, fill=(20, 92, 160), width=26); im = Image.fromarray(np.maximum(np.asarray(im), np.asarray(gl.filter(ImageFilter.GaussianBlur(14))))); d = ImageDraw.Draw(im); d.arc((c - 965, c - 965, c + 965, c + 965), 135, 405, fill=Bl, width=7)      # синее кольцо подсветки
    m = n * minor
    if red < 1: d.arc((c - 930, c - 930, c + 930, c + 930), -(a0 - sw * red), -(a0 - sw), fill=Rd, width=46)
    for i in range(m + 1): a = a0 - sw * i / m; big = i % minor == 0; mid = i % (minor // 2 or 1) == 0; tk(d, (c, c), a, 790 if big else 850 if mid else 880, 935, 26 if big else 13 if mid else 9, Wt)
    for i in range(n + 1): d.text(pt((c, c), a0 - sw * i / n, 662), str(i * lab), font=F(168 if n < 8 else 128), fill=Rd if i / n >= red else Wt, anchor="mm")
    d.text((c, 690), unit, font=F(74, "Regular"), fill=Wt, anchor="mm")
    p = (c, c + 610); R = 320
    for i in range(9): a = 150 - 120 * i / 8; hot = (small == "fuel" and i == 0) or (small == "temp" and i > 6); tk(d, p, a, R - (60 if i % 4 == 0 else 32), R, 20 if i % 4 == 0 else 10, Rd if hot else Wt)
    for t, a in (("E", 156), ("F", 24)) if small == "fuel" else (("C", 156), ("H", 24)): d.text(pt(p, a, R - 118), t, font=F(84), fill=Wt, anchor="mm")
    if small == "fuel": d.rounded_rectangle((984, 1690, 1044, 1776), 6, outline=Wt, width=9); d.rectangle((974, 1776, 1054, 1788), fill=Wt); d.line((1044, 1712, 1074, 1728, 1074, 1764), fill=Wt, width=9)
    else: d.line((c, 1684, c, 1752), fill=Wt, width=14); d.ellipse((c - 18, 1742, c + 18, 1778), fill=Wt); [d.line((c + 16, v, c + 40, v), fill=Wt, width=8) for v in (1696, 1717, 1738)]; d.line((970, 1792, 1078, 1792), fill=Wt, width=8)
    im.resize((1024, 1024), Image.LANCZOS).save(f"{O}/{name}")
face("d_rpm.png", 6, 1, 10, "x1000 r/min", 4.6 / 6, "temp"); face("d_speed.png", 10, 20, 4, "km/h", 2., "fuel")
# перфорированная кожа вставок: отверстия Ø 1,1 мм в шахматном порядке, шаг 5 мм; зерно кожи — общая карта leat_n
n = 1024; T = .060; k = 12; rng = np.random.default_rng(5); y, x = np.mgrid[0:n, 0:n] * T / n; P = T / k; u, v = x / P, y / P; h1 = np.hypot((u % 1 - .5) * P, (v % 1 - .5) * P); h2 = np.hypot(((u + .5) % 1 - .5) * P, ((v + .5) % 1 - .5) * P); dd = np.minimum(h1, h2)
hole = np.clip((.00062 - dd) / .00012, 0, 1); rim = np.exp(-((dd - .00085) / .00035) ** 2); gr = nd.gaussian_filter(rng.standard_normal((n, n)), 3.2, mode="wrap"); gr /= gr.std(); cel = nd.gaussian_filter(np.abs(nd.gaussian_filter(rng.standard_normal((n, n)), 5, mode="wrap")), 1.5, mode="wrap"); cel /= cel.max()
col = 34 + 2.2 * gr - 27 * hole; Image.fromarray(np.stack([col, col, col * 1.02], -1).clip(0, 255).astype("uint8")).save(f"{O}/seat_a.png")
H = -.00045 * hole - .00006 * rim + .00006 * cel + .000006 * gr; e = T / n; gx, gy = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / (2 * e), (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / (2 * e); q = np.stack([-gx, gy, np.ones_like(H)], -1); q /= np.linalg.norm(q, axis=-1, keepdims=True); Image.fromarray(((q * .5 + .5) * 255).astype("uint8")).save(f"{O}/seat_n.png")
# номер
im = Image.new("RGB", (1040, 224), (222, 222, 216)); d = ImageDraw.Draw(im); K = (28, 28, 30); d.rounded_rectangle((6, 6, 1033, 217), 20, outline=K, width=6); d.line((827, 8, 827, 215), fill=K, width=6); d.rectangle((30, 44, 113, 97), fill=(0, 150, 180)); d.ellipse((57, 56, 86, 85), fill=(232, 200, 40)); d.text((71, 140), "KZ", font=F(62), fill=K, anchor="mm")
[d.text((X, 114), t, font=F(s), fill=K, anchor="mm") for X, t, s in ((283, "208", 172), (612, "HRT", 172), (928, "18", 150))]; im.save(O + "/gos.png")
