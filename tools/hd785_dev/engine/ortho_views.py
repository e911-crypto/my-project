"""Виды двигателя из мануала (PDF стр. 328, лист C4H15020) в осях двигателя: поворот на 5,07°, масштаб по кольцу SAE 0 Ø711,2, сетка 100 мм.

  python3 ortho_views.py L|R|B x0 x1 y0 y1 мм_на_пиксель out.png
L — левый борт, R — правый, B — сзади (по горизонтали z; влево на листе — правый борт). x назад вдоль коленвала, y вверх, мм.
Готовые листы — docs/reference/engine_views/ (R и L: −900 900 −820 520 1.1; B: −520 520 −760 520 0.8). Лист рендерится pdftoppm 600 dpi во временную папку.
"""
import glob
import math
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
PDF = os.path.join(ROOT, "docs/reference/hd785_manual/HD785-7_shop_manual.pdf")
KR = 0.6053                                   # пкс листа 600 dpi на мм (кольцо картера SAE 0 на виде сзади)
T, XF = math.radians(5.07), 1122.0            # наклон двигателя; x торца выходного фланца демпфера
Q = 600 / 90
CROP = {"L": (410, 190, 655, 425), "R": (365, 480, 630, 725), "B": (100, 490, 330, 725)}      # окна видов, пкс при 90 dpi
C0 = {"L": (1553, 963.5, 1), "R": (219, 972, -1), "B": (881.5, 1033, 0)}                       # ось коленвала на виде, ширина вида = 1700


def main():
    v, x0, x1, y0, y1, S, out = sys.argv[1], *map(float, sys.argv[2:7]), sys.argv[7]
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["pdftoppm", "-r", "600", "-f", "328", "-l", "328", "-gray", "-png", PDF, d + "/p"], check=True)
        im = Image.open(glob.glob(d + "/p*.png")[0]).convert("L").crop([int(q * Q) for q in CROP[v]]); a = np.asarray(im).astype(float)
    z = a.shape[1] / 1700.0; cx, cy, sg = C0[v]; cx, cy = cx * z, cy * z; W, H = int((x1 - x0) / S), int((y1 - y0) / S)
    X, Y = np.meshgrid(x0 + np.arange(W) * S, y1 - np.arange(H) * S)
    if v == "B":
        px, py = cx - X * KR, cy - Y * KR
    else:
        d, h = (X - XF) * KR, Y * KR; px, py = cx + sg * (d * math.cos(T) + h * math.sin(T)), cy + d * math.sin(T) - h * math.cos(T)
    px, py = np.clip(px, 0, a.shape[1] - 2), np.clip(py, 0, a.shape[0] - 2); i, j = px.astype(int), py.astype(int); fx, fy = px - i, py - j
    o = a[j, i] * (1 - fx) * (1 - fy) + a[j, i + 1] * fx * (1 - fy) + a[j + 1, i] * (1 - fx) * fy + a[j + 1, i + 1] * fx * fy
    I = Image.fromarray(o.astype(np.uint8)).convert("RGB"); D = ImageDraw.Draw(I)
    for g in range(int(math.ceil(x0 / 100)) * 100, int(x1) + 1, 100):
        q = (g - x0) / S; D.line([(q, 0), (q, H)], fill=(255, 170, 170) if g else (255, 0, 0)); D.text((q + 2, 2), str(g), fill=(200, 0, 0))
    for g in range(int(math.ceil(y0 / 100)) * 100, int(y1) + 1, 100):
        q = (y1 - g) / S; D.line([(0, q), (W, q)], fill=(170, 170, 255) if g else (0, 0, 255)); D.text((2, q + 1), str(g), fill=(0, 0, 200))
    I.save(out); print(out, I.size)


if __name__ == "__main__":
    main()
