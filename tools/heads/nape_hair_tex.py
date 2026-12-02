"""Текстура коротких волос на затылке и висках (под каской): бесшовная плитка 1024² = 4 × 4 см кожи головы.
Отдельные волоски длиной 3–9 мм растут вниз (к шее) с разбросом направления ±20° и лёгким изгибом; у корня темнее,
к кончику светлее (блик пигмента), толщина 2–3 px. RGB — тон волоса (без освещения), A — покрытие волосом (0 — кожа).
Шейдер hair_scalp.gdshader берёт её по развёртке «угол вокруг головы × высота» и по A растушёвывает линию роста.
Запуск: python3 nape_hair_tex.py  →  game/assets/hair/nape_short.png"""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

N = 1024
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "game/assets/hair/nape_short.png")
PX_MM = N / 40.0
rng = random.Random(7)
col = Image.new("RGB", (N * 3, N * 3), (0, 0, 0))
cov = Image.new("L", (N * 3, N * 3), 0)
dc = ImageDraw.Draw(col); da = ImageDraw.Draw(cov)
for _ in range(9000):
    x0 = rng.uniform(0, N); y0 = rng.uniform(0, N)
    L = rng.uniform(3.0, 9.0) * PX_MM
    a = math.radians(90 + rng.gauss(0, 12))              # вниз (ось y изображения — вниз)
    bend = rng.gauss(0, 0.25)
    tone = rng.uniform(0.55, 1.0)
    wid = rng.choice((2, 2, 3))
    pts = []
    n = 10
    for k in range(n + 1):
        t = k / n
        ang = a + bend * t
        pts.append((x0 + math.cos(ang) * L * t, y0 + math.sin(ang) * L * t))
    for ox in (0, N, 2 * N):
        for oy in (0, N, 2 * N):
            for k in range(n):
                t = k / n
                g = int(255 * tone * (0.55 + 0.45 * t))          # корень темнее, кончик светлее
                p0 = (pts[k][0] + ox, pts[k][1] + oy); p1 = (pts[k + 1][0] + ox, pts[k + 1][1] + oy)
                dc.line([p0, p1], fill=(g, int(g * 0.93), int(g * 0.86)), width=wid)
                da.line([p0, p1], fill=int(255 * (1.0 - 0.35 * t)), width=wid)
col = col.crop((N, N, 2 * N, 2 * N)); cov = cov.crop((N, N, 2 * N, 2 * N))
cov = cov.filter(ImageFilter.GaussianBlur(0.6))
c = np.asarray(col).astype(np.float32); a = np.asarray(cov).astype(np.float32) / 255.0
# где волосков нет, тон — средний (чтобы при фильтрации на краях не темнело)
mean = c[a > 0.5].mean(0)
c = np.where(a[..., None] > 0.05, c / np.maximum(a[..., None], 0.05) * np.minimum(a[..., None], 1.0) + mean * (1 - np.minimum(a[..., None], 1.0)), mean)
img = np.dstack([np.clip(c, 0, 255), a * 255]).astype(np.uint8)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
Image.fromarray(img, "RGBA").save(OUT)
print("сохранено", OUT, "покрытие", round(float(a.mean()), 3))
