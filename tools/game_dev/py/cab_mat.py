# Материалы салонов из сканов ambientCG (CC0): нормали, впадины рисунка (множитель цвета) и шероховатость — 1024 × 1024, бесшовные
import sys, glob, numpy as np
from PIL import Image
S, O = sys.argv[1:3]
def rd(n, t, mode="RGB"): return Image.open(glob.glob(f"{S}/dl_acg_{n}/*_{t}.jpg")[0]).convert(mode)
def sm(a, r):      # размытие с заворотом краёв
    f = np.fft.rfft2(a); y = np.fft.fftfreq(a.shape[0])[:, None]; x = np.fft.rfftfreq(a.shape[1])[None]; return np.fft.irfft2(f * np.exp(-2 * (np.pi * r) ** 2 * (x * x + y * y)), a.shape)
def cell(h):      # характерный размер рисунка, точек
    f = np.abs(np.fft.rfft2(h - h.mean())) ** 2; y = np.fft.fftfreq(h.shape[0])[:, None]; x = np.fft.rfftfreq(h.shape[1])[None]; r = np.hypot(x, y); k = np.histogram(r, 200, (0, .5), weights=f * r)[0]; return 1 / ((np.argmax(k[2:]) + 2.5) * .0025)
for out, src, gain, cav, alb in (("hide", "Leather037", 1., .30, 0), ("fine", "Plastic012A", 1., .22, 0), ("hard", "Plastic018A", 1., .15, 0), ("cloth", "Fabric030", .60, .0, 1), ("weave", "Fabric062", 1., .0, 1), ("felt", "Fabric034", .8, .0, 1)):
    n = np.asarray(rd(src, "NormalGL").resize((1024, 1024), 4)).astype(float) / 127.5 - 1; n[..., 2] = np.maximum(n[..., 2], .05); g = n[..., :2] / n[..., 2:]; g -= sm(g[..., 0], 60)[..., None] * [1, 0] + sm(g[..., 1], 60)[..., None] * [0, 1]; g *= gain      # длинные волны скана убраны: плитка не читается
    v = np.dstack([g, np.ones(g.shape[:2])]); v /= np.linalg.norm(v, axis=2, keepdims=True); Image.fromarray(((v + 1) * 127.5 + .5).clip(0, 255).astype(np.uint8)).save(f"{O}/{out}_n.png")
    h = np.asarray(rd(src, "Displacement", "I" if False else "L").resize((1024, 1024), 4)).astype(float) / 255; h = h - sm(h, 24); s = h.std() + 1e-6
    if alb: a = np.asarray(rd(src, "Color", "L").resize((1024, 1024), 4)).astype(float) / 255; a = a / sm(a, 70); a = np.clip(a ** 1.1, 0, 2); a = a / np.percentile(a, 97)
    else: a = 1 - cav * np.clip(-h / s * .5, 0, 1)
    Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8)).save(f"{O}/{out}_a.png")
    r = np.asarray(rd(src, "Roughness", "L").resize((1024, 1024), 4)).astype(float) / 255; t = np.hypot(g[..., 0], g[..., 1]); print(out, src, "рисунок ≈ %.1f т." % cell(h), "уклон ср %.3f 95%% %.3f" % (t.mean(), np.percentile(t, 95)), "шерох. %.2f ± %.2f" % (r.mean(), r.std()), "множитель %.2f" % a.clip(0, 1).mean())
# сетка динамиков: отверстия Ø2,0 через 3,2 мм в шахматном порядке; плитка 7 × 8 рядов
W = 512; n, r = 7, 8; y, x = np.mgrid[0:W, 0:W] / W; X = x * n; Y = y * r; d = np.full((W, W), 9.)
for j in range(-1, r + 1):
    for i in range(-1, n + 1): d = np.minimum(d, np.hypot(X - i - .5 - .5 * (j % 2), (Y - j - .5) * .866))
h = np.clip((d - .27) / .10, 0, 1); h = h * h * (3 - 2 * h); gx = np.roll(h, -1, 1) - np.roll(h, 1, 1); gy = np.roll(h, -1, 0) - np.roll(h, 1, 0); v = np.dstack([-gx * 5, gy * 5, np.ones_like(h)]); v /= np.linalg.norm(v, axis=2, keepdims=True)
Image.fromarray(((v + 1) * 127.5 + .5).astype(np.uint8)).save(f"{O}/perf_n.png"); Image.fromarray(((.06 + .94 * h) * 255).astype(np.uint8)).save(f"{O}/perf_a.png")
