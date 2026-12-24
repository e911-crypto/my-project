"""Чертёж габаритов брошюры как источник размеров (векторные линии PDF, стр. 14; 24.12.2026). Оси машины, м: вид сбоку (z, y), вид спереди (x, y).
  python3 brochure_lines.py list s|f a0 a1 y0 y1 [мин. длина]          — отрезки в окне
  python3 brochure_lines.py draw s|f a0 a1 y0 y1 пкс/м файл.png        — окно с сеткой 0,1 м
Масштаб проверен напечатанными размерами 5050, 4295, 4950 (±3 мм)."""
import os
import sys

import cv2
import numpy as np
import pdfplumber

K, GL = 15.6141, 380.954; ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
pg = pdfplumber.open(os.path.join(ROOT, "docs/reference/HD785-7_brochure_komatsu.pdf")).pages[13]
mode, v = sys.argv[1:3]; a0, a1, y0, y1 = map(float, sys.argv[3:7]); L = []
for o in pg.lines + pg.curves + pg.rects:
    p = np.array(o.get("pts") or [(o["x0"], o["top"]), (o["x1"], o["bottom"])], float); fill = o.get("non_stroking_color") if o.get("fill") else None
    if v == "s" and p[:, 0].min() < 270 or v == "f" and p[:, 0].max() > 232 or p[:, 1].min() < 290 or p[:, 1].max() > 384: continue
    m = np.c_[2.85 - (p[:, 0] - 316.877) / K if v == "s" else (171.13 - p[:, 0]) / K, (GL - p[:, 1]) / K]
    if m[:, 0].max() < a0 or m[:, 0].min() > a1 or m[:, 1].max() < y0 or m[:, 1].min() > y1: continue
    L.append((m, fill))
if mode == "list":
    ml = float(sys.argv[7]) if len(sys.argv) > 7 else 0.03; S = {(tuple(map(tuple, np.round(m, 4))), str(f)[:28]) for m, f in L if np.hypot(*np.ptp(m, 0)) >= ml and m[:, 0].min() > a0 - 1 and m[:, 0].max() < a1 + 1}
    for m, f in sorted(S, key=lambda s: -s[0][0][0]): print(" ".join("(%.3f;%.3f)" % t for t in m[:14]), len(m), f)
else:
    s = float(sys.argv[7]); W, H = int((a1 - a0) * s), int((y1 - y0) * s); im = np.full((H, W, 3), 255, np.uint8)
    for m, f in L:
        c = np.round(np.c_[(a1 - m[:, 0]) * s, (y1 - m[:, 1]) * s] * 8).astype(np.int32); cv2.polylines(im, [c.reshape(-1, 1, 2)], False, (0, 0, 0) if f is None else (200, 170, 120), 1, cv2.LINE_AA, 3)
    for g in np.arange(np.ceil(a0 * 10) / 10, a1, 0.1): x = int((a1 - g) * s); cv2.line(im, (x, 0), (x, H), (210, 210, 255), 1); cv2.putText(im, "%.1f" % g, (x + 2, 12), 0, 0.42, (0, 0, 255), 1)
    for g in np.arange(np.ceil(y0 * 10) / 10, y1, 0.1): y = int((y1 - g) * s); cv2.line(im, (0, y), (W, y), (210, 210, 255), 1); cv2.putText(im, "%.1f" % g, (2, y - 2), 0, 0.42, (0, 0, 255), 1)
    cv2.imwrite(sys.argv[8], im)
