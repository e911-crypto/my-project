#!/usr/bin/env python3
"""Карта перистых облаков 2048×2048 без шва (40 × 40 км). Волокна — не растянутый шум: ледяные кристаллы выпадают из «зародышей» и сносятся ветром,
поэтому каждая точка — сумма источников выше по потоку с затуханием (свёртка вдоль линий тока). Поле ветра слегка закручено — отсюда «крючья» и расхождение прядей.
r — волокна, g — густота поля (крупные пятна), b — рябь перисто-кучевых. python3 cirrus.py <выход.png>"""
import sys, numpy as np
sys.path.insert(0, '/tmp/claude-0/s/858335381994/scratchpad/cv_site')
import cv2
N = 2048; KM = 40.0; PX = KM * 1000 / N; R = np.random.default_rng(20)
def fbm(n, beta, lo, hi, sx=1.0, sy=1.0, seed=0):
    """шум без шва: спектр f^-beta между lo и hi (волн на карту), sx, sy — растяжение"""
    r = np.random.default_rng(seed); fy = np.fft.fftfreq(n) * n; fx = np.fft.rfftfreq(n) * n; f = np.hypot(fx[None] * sx, fy[:, None] * sy); a = np.where((f >= lo) & (f <= hi), np.maximum(f, 1e-3) ** -beta, 0)
    z = np.fft.irfft2(a * np.exp(2j * np.pi * r.random(a.shape)) * np.sqrt(r.exponential(1, a.shape)), (n, n)); return ((z - z.mean()) / z.std()).astype(np.float32)
def wrap(im, x, y): return cv2.remap(np.pad(im, 1, mode='wrap'), (x % im.shape[1] + 1).astype(np.float32), (y % im.shape[0] + 1).astype(np.float32), cv2.INTER_LINEAR)
rank = lambda a: (np.argsort(np.argsort(a.ravel())) / a.size).reshape(a.shape).astype(np.float32)
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
ang = 0.30 * fbm(N, 2.6, 1, 6, seed=1) + 0.10 * fbm(N, 2.0, 5, 22, seed=2)      # поворот ветра, рад
vx, vy = np.cos(ang), np.sin(ang)
out = np.zeros((N, N), np.float32)
# [размер источника м, длина хвоста км, доля, редкость]
for wd, L, w, rare, sd in [(420, 6.5, .34, 1.1, 11), (170, 4.2, .34, 1.3, 12), (70, 2.4, .22, 1.2, 13), (36, 1.1, .10, .8, 14)]:
    src = cv2.GaussianBlur(np.pad(R.standard_normal((N, N)).astype(np.float32), 64, mode='wrap'), (0, 0), max(wd / PX / 2.35, .55))[64:-64, 64:-64]; src = np.maximum(src / src.std() - rare, 0)
    src *= np.clip(fbm(N, 1.7, 2, 40, .8, 1.3, seed=sd) * .55 + .55, 0, 1.6)      # зародыши — гнёздами
    # свёртка вдоль линий тока удвоением: сумма по 2^k шагам = сумма по 2^(k-1) + она же, сдвинутая по потоку; шаг меньше половины источника — без гребёнки
    st = min(wd / PX * .20, 1.0); K = int(np.ceil(np.log2(L * 1000 / PX * 2.6 / st))); q = np.exp(-st / (L * 1000 / PX)); dx, dy = -vx * st, -vy * st; acc = src.copy()
    for i in range(K):
        acc = acc + q ** (2 ** i) * wrap(acc, xx + dx, yy + dy); dx, dy = dx + wrap(dx, xx + dx, yy + dy), dy + wrap(dy, xx + dx, yy + dy)
    acc = acc / np.percentile(acc, 99.2); out += w * np.clip(acc, 0, 1.4)
f = rank(out); f = np.clip(f, 0, 1)
g = rank(fbm(N, 2.1, 1, 60, 1.0, 1.7, seed=5) + .30 * fbm(N, 1.6, 10, 200, .7, 1.8, seed=6))
rip = fbm(N, .6, 90, 170, 1.0, .55, seed=8); b = rank(rip * np.clip(fbm(N, 2, 1, 8, seed=9) + .3, 0, None))
im = np.dstack([b, g, f]); cv2.imwrite(sys.argv[1], (im * 255 + R.random(im.shape) * .999).astype(np.uint8)); print('ok')
