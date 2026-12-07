"""Убрать нарисованные верхние ресницы с текстуры фото (их заменяют 3D-ресницы, которые двигаются с веком). Стираются только сами
волоски: маска ресниц из reom/lash_field.npz, расширенная на DIL px (ореол размытия), выше кромки века (h > HKEEP px — тёмная
линия кромки остаётся, она двигается с веком). На их месте кожа: нормированная свёртка соседней кожи (между ресницами и выше;
глаз под контуром не участвует), в два масштаба (S1, если рядом мало кожи — S2). За наружным концом дуги не трогается.
Пишет nw/photo_clean_x3_nl.png и reom/_nl_{key}.png (было | стало). python lash_inpaint.py"""
import os, json, numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)); K = 3
img = np.asarray(Image.open(S + "nw/photo_clean_x3.png").convert("RGB")).astype(np.float32); out = img.copy()
F = np.load(S + "reom/lash_field.npz"); DIL, HKEEP = E("DIL", 1.0), E("HKEEP", 0.8)
for key in ("-1", "1"):
    P = F[key + "_P"]; nr = F[key + "_nr"]; hs = F[key + "_hs"]; msk = F[key + "_msk"]
    md = ndi.binary_dilation(msk, np.ones((int(2 * DIL * K) + 1, int(2 * DIL * K) + 1))).astype(np.float32)
    x0, x1 = int((P[:, 0].min() - 25) * K), int((P[:, 0].max() + 25) * K); y0, y1 = int((P[:, 1].min() - 35) * K), int((P[:, 1].max() + 10) * K)
    yy, xx = np.mgrid[y0:y1, x0:x1]; X = (xx + .5) / K; Y = (yy + .5) / K
    dist, j = cKDTree(P).query(np.c_[X.ravel(), Y.ravel()]); j = j.reshape(X.shape)
    v = np.stack([X - P[j, 0], Y - P[j, 1]], -1); hh = (v * nr[j]).sum(-1); tt = np.abs((v * np.c_[-nr[:, 1], nr[:, 0]][j]).sum(-1))
    endp = ((j == 0) | (j == len(P) - 1)) & (tt > 0.5)
    mval = ndi.map_coordinates(md, [j.astype(float), hh * K - .5], order=1, mode="constant", cval=0)   # маска в точке (дуга, высота)
    R = (mval > 0.5) & (hh > HKEEP) & (hh < hs[-1]) & ~endp
    below = (hh < 0) & ~endp
    Wv = (~R & ~below).astype(np.float32); sub = img[y0:y1, x0:x1]
    def nconv(sg):
        num = np.stack([ndi.gaussian_filter(sub[..., c] * Wv, sg * K) for c in range(3)], -1); den = ndi.gaussian_filter(Wv, sg * K)
        return num / np.maximum(den, 1e-5)[..., None], den
    f1, d1 = nconv(E("S1", 1.2)); f2, d2 = nconv(E("S2", 3.5)); t = np.clip(d1 / 0.25, 0, 1)[..., None]; fill = f1 * t + f2 * (1 - t)
    a = np.clip(ndi.gaussian_filter(R.astype(np.float32), 0.35 * K), 0, 1)[..., None] * (~below)[..., None]
    out[y0:y1, x0:x1] = sub * (1 - a) + fill * a
    cmp_ = np.concatenate([sub, out[y0:y1, x0:x1]], 1); Image.fromarray(np.clip(cmp_, 0, 255).astype(np.uint8)).resize((cmp_.shape[1] * 2, cmp_.shape[0] * 2), Image.LANCZOS).save(S + "reom/_nl_%s.png" % key)
    print("глаз %s: восстановлено пикселей ×3: %d" % (key, int(R.sum())))
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(S + "nw/photo_clean_x3_nl.png")
