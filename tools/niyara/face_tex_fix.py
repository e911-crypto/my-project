"""Текстура лица ближе к фото ИИ 1: (1) запечённые тени и тёмные пятна сняты (вне бровей и глаз); (2) брови светлее и мягче;
(3) розовые ободки век приглушены до тона кожи. python face_tex_fix.py in.png out.png"""
import sys, os, numpy as np
from PIL import Image
from scipy import ndimage as ndi
Image.MAX_IMAGE_PIXELS = None; E = lambda k, d: float(os.environ.get(k, d))
im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float32) / 255; N = im.shape[0]; f = N / 4096
yy, xx = np.mgrid[0:N, 0:N] / f
def box(x0, x1, y0, y1, soft=90):
    m = np.clip(np.minimum.reduce([xx - x0, x1 - xx, yy - y0, y1 - yy]) / soft, 0, 1); return m
brow = np.maximum(box(1300, 1880, 1090, 1380), box(2240, 2740, 1100, 1380))
eye = np.maximum(box(1220, 1770, 1400, 1610, 30), box(2310, 2870, 1400, 1610, 30))
L = im.mean(2); base = ndi.gaussian_filter(L, 60 * f)
r, g, b = im[..., 0], im[..., 1], im[..., 2]; lip = (r - g) > 0.16
prot = np.maximum(brow, eye)
clip_lo = E("CLIPO", 0.70) * (1 - prot) + 0.97 * prot                  # вне бровей/глаз тёмные пятна считаются тенью и снимаются
Lc = np.clip(L, base * clip_lo, base * 1.08); Lc = np.where(lip & (eye < 0.5), base, Lc)
S = ndi.gaussian_filter(Lc, E("SIG", 22) * f); T = ndi.gaussian_filter(Lc, 160 * f)
gain = np.clip((T / np.maximum(S, 1e-3)) ** E("K", 0.85), 0.75, 1.35)
pd = ndi.gaussian_filter(prot * np.clip((0.93 - L / np.maximum(base, 1e-3)) / 0.06, 0, 1), 4 * f)   # в бровях/глазах не трогаем только сами тёмные черты
gain = gain * (1 - pd) + pd
out = im * gain[..., None]
# высветленные тени не должны рыжеть: оттенок там — как у окружающей кожи
Lm = out.mean(2, keepdims=True) + 1e-4; ch = out / Lm; chT = ndi.gaussian_filter(ch, (40 * f, 40 * f, 0))
wch = np.clip((gain - 1.0) / 0.12, 0, 1)[..., None] * (1 - eye[..., None])
out = Lm * (ch * (1 - wch) + chT * wch)
# брови: светлее и мягче (как на фото — тонкие светлые дуги)
Lo = out.mean(2); bb = ndi.gaussian_filter(Lo, 30 * f); dk = np.clip(bb - Lo, 0, None)
out = out + (brow * E("BROWL", 0.40))[..., None] * dk[..., None] * np.array([1.0, 0.95, 0.9])
out = out * (1 - brow[..., None] * 0.15) + ndi.gaussian_filter(out, (2 * f, 2 * f, 0)) * brow[..., None] * 0.15
# ободки век: розовый → тон кожи
sat = out.max(2) - out.min(2); pink = (out[..., 0] - out[..., 1] > 0.10) & (sat > 0.18) & (eye > 0)
pk = ndi.gaussian_filter(pink.astype(np.float32), 3 * f) * eye
skin = ndi.gaussian_filter(np.where(pink[..., None], np.nan_to_num(0), out), (0, 0, 0))
tone = np.array([0.80, 0.62, 0.56]) * Lo[..., None] / 0.66
out = out * (1 - pk[..., None] * E("PINK", 0.8)) + np.clip(tone * 0.92, 0, 1) * pk[..., None] * E("PINK", 0.8)
Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).save(sys.argv[2]); print("готово")
