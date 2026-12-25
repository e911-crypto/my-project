"""Текстуры отделки (расчётные, бесшовные): керамогранит «соль-перец», плита потолка, накатка краски, шлифованная сталь, потёртости."""
import numpy as np, cv2, sys, os
O = sys.argv[1] + "/"; os.makedirs(O, exist_ok=True); r = np.random.RandomState(4)
def nz(n, lo, hi, ax=1.0, ay=1.0, p=0.0, seed=None):
    q = np.random.RandomState(seed) if seed is not None else r; f = np.fft.rfft2(q.randn(n, n)); y = np.fft.fftfreq(n)[:, None] * n * ay; x = np.fft.rfftfreq(n)[None] * n * ax; k = np.sqrt(x * x + y * y); w = np.exp(-(k / hi) ** 2) * (1 - np.exp(-(k / lo) ** 2)) / np.maximum(k, 1) ** p; a = np.fft.irfft2(f * w, (n, n)); return a / a.std()
def nor(h, k): gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; l = np.sqrt(gx * gx + gy * gy + 1); return np.stack([(1 / l) * .5 + .5, (gy / l) * .5 + .5, (-gx / l) * .5 + .5], -1)      # BGR, ось y вверх
sv = lambda f, a: cv2.imwrite(O + f, (np.clip(a, 0, 1) * 255 + r.rand(*a.shape) * 0.999).astype('u1'))
n = 1024; a = np.full((n, n), 0.80)
for lo, hi, th, d in ((60, 170, 1.75, -0.30), (90, 260, 1.9, -0.42), (70, 200, 1.6, 0.13), (140, 420, 1.9, -0.25)): k = nz(n, lo, hi); a += d * np.clip((k - th) * 2.2, 0, 1)
a += nz(n, 200, 500) * 0.012 + nz(n, 2, 9) * 0.008; sv("speckle.png", np.stack([a * .985, a * .995, a], -1))
h = nz(n, 40, 220) * .5 + nz(n, 8, 40) * .4; hole = np.clip((nz(n, 60, 200) - 2.05) * 2, 0, 1) + np.clip((nz(n, 25, 90, 1.0, 3.0) - 2.35) * 2, 0, 1) * .8; hole = np.clip(hole, 0, 1); a = 0.95 + nz(n, 100, 400) * .008 - hole * .42; sv("ceil.png", np.stack([a * .985, a * .995, a], -1)); sv("ceil_n.png", nor(h * .4 - hole * 5, .35))
h = nz(n, 12, 75) + nz(n, 60, 200) * .22; sv("roller_n.png", nor(h, .55)); m = 512; sv("peel_n.png", nor(nz(m, 6, 30), .8))
h = nz(n, 40, 500, .02, 1.0) + nz(n, 80, 500, .006, 1.0) * .7; sv("brush_n.png", nor(h * 1.0, .10)); q = np.clip(.72 + nz(n, 40, 500, .015, 1.0) * .07 + nz(n, 2, 8) * .05, .4, 1); sv("brush_q.png", np.repeat(q[..., None], 3, 2))
q = np.clip(.70 + nz(n, 2, 14, p=.5) * .09 + np.clip(nz(n, 3, 30, 3, .6) - 1.2, 0, 1) * .12 + nz(n, 100, 400) * .02, .45, 1); sv("smudge.png", np.repeat(q[..., None], 3, 2)); print(os.listdir(O))
