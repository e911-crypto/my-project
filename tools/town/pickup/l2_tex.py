"""Шкалы приборов Mitsubishi L200 2019 г.: python3 l2_tex.py <папка>. Вид шкал — по снимку щитка (белые риски по серому поясу, красное кольцо у края, красная зона 4–6);
предел спидометра 200 км/ч — европейское исполнение, ОЦЕНКА. Кожа, ткань и номер берутся у Hilux (свои рисунки проекта), номер — свой."""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
O = sys.argv[1]; S = 2048; c = 1024; Wt, Rd, Gr = (236, 238, 238), (226, 34, 22), (84, 87, 90)
F = lambda s, b="BoldItalic": ImageFont.truetype(f"/usr/share/fonts/truetype/liberation/LiberationSans-{b}.ttf", int(s))
pt = lambda a, r: (c + r * np.cos(np.radians(a)), c - r * np.sin(np.radians(a)))
def face(name, n, lab, minor, unit, red, fs):
    y, x = np.mgrid[0:S, 0:S]; r = np.hypot(x - c, y - c); g = 9 + 1.6 * np.sin(r / 5.2) * np.clip((r - 170) / 200, 0, 1) * (r < 760)      # концентрическая насечка поля
    im = Image.fromarray(np.stack([g, g, g * 1.04], -1).clip(0, 255).astype("uint8")); d = ImageDraw.Draw(im); a0, sw = 225., 270.
    d.arc((c - 905, c - 905, c + 905, c + 905), -a0, -(a0 - sw), fill=Gr, width=120); d.arc((c - 945, c - 945, c + 945, c + 945), -a0, -(a0 - sw), fill=Rd, width=15)
    if red < 1: d.arc((c - 945, c - 945, c + 945, c + 945), -(a0 - sw * red), -(a0 - sw), fill=Rd, width=160)
    m = n * minor
    for i in range(m + 1):
        a = a0 - sw * i / m; big = i % minor == 0; mid = i % (minor // 2) == 0; hot = i / m >= red; r0, w = (770, 30) if big else (815, 18) if mid else (858, 8)
        d.line((*pt(a, r0), *pt(a, 932)), fill=((14, 14, 15) if hot and not big else Wt if not hot else Rd if i / m == red or i == m else (14, 14, 15)), width=w)
    for i in range(n + 1):
        t = str(i * lab); q = Image.new("L", (700, 300)); ImageDraw.Draw(q).text((350, 150), t, font=F(fs), fill=255, anchor="mm"); q = q.resize((int(700 * 1.14), 300), Image.LANCZOS); p = pt(a0 - sw * i / n, 610 if n < 8 else 625); im.paste(Wt, (int(p[0] - q.width / 2), int(p[1] - 150)), q)
    d.text((c, 700), unit, font=F(80), fill=Wt, anchor="mm")
    d.ellipse((c - 150, c - 150, c + 150, c + 150), outline=(48, 56, 62), width=12); im.resize((1024, 1024), Image.LANCZOS).save(f"{O}/{name}")
face("d_rpm.png", 6, 1, 10, "x1000 r/min", 4 / 6, 176); face("d_speed.png", 10, 20, 4, "km/h", 2., 126)
Fb = lambda s, b="Bold": F(s, b)
# номер
im = Image.new("RGB", (1040, 224), (222, 222, 216)); d = ImageDraw.Draw(im); K = (28, 28, 30); d.rounded_rectangle((6, 6, 1033, 217), 20, outline=K, width=6); d.line((827, 8, 827, 215), fill=K, width=6); d.rectangle((30, 44, 113, 97), fill=(0, 150, 180)); d.ellipse((57, 56, 86, 85), fill=(232, 200, 40)); d.text((71, 140), "KZ", font=Fb(62), fill=K, anchor="mm")
[d.text((X, 114), t, font=Fb(s), fill=K, anchor="mm") for X, t, s in ((283, "317", 172), (612, "KLA", 172), (928, "18", 150))]; im.save(O + "/gos.png")
