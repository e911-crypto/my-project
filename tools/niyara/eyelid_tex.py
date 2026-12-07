"""Веки в текстуре лица: розовые ободки — в тон кожи; по краю верхнего века — тёмная линия ресниц (толще к внешнему уголку),
как на фото ИИ 1. python eyelid_tex.py in.png out.png   env: LASH (px при 4096), LDARK (0..1)"""
import sys, os, numpy as np
from PIL import Image
from scipy import ndimage as ndi
Image.MAX_IMAGE_PIXELS = None; E = lambda k, d: float(os.environ.get(k, d))
im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float32) / 255; N = im.shape[0]; f = N / 4096
out = im.copy()
for (x0, x1, y0, y1, outer_right) in ((1220, 1770, 1400, 1610, False), (2310, 2870, 1400, 1610, True)):
    X0, X1, Y0, Y1 = [int(v * f) for v in (x0, x1, y0, y1)]; P = im[Y0:Y1, X0:X1]; L = P.mean(2); rg = P[..., 0] - P[..., 1]
    hole = (L < 0.66) & (rg < 0.14); lab, n = ndi.label(hole); sz = ndi.sum(hole, lab, range(1, n + 1)); hole = lab == (np.argmax(sz) + 1)
    hole = ndi.binary_closing(hole, iterations=int(3 * f) + 1)
    pink = (rg > 0.16) & ~hole & ndi.binary_dilation(hole, iterations=int(14 * f) + 1)
    pk = ndi.gaussian_filter(pink.astype(np.float32), 2 * f)
    ring = ndi.binary_dilation(hole, iterations=int(40 * f)) & ~ndi.binary_dilation(hole, iterations=int(16 * f))
    skin = P[ring].mean(0)
    Q = P * (1 - pk[..., None] * 0.85) + (skin * 0.88) * pk[..., None] * 0.85
    # верхнее веко: пиксели над отверстием на расстоянии до LASH
    ys, xs = np.nonzero(hole); top = np.full(hole.shape[1], -1)
    for x in np.unique(xs): top[x] = ys[xs == x].min()
    cols = np.nonzero(top >= 0)[0]; xa, xb = cols.min(), cols.max()
    yy, xx = np.mgrid[0:hole.shape[0], 0:hole.shape[1]]; tt = np.clip((xx - xa) / max(1, xb - xa), 0, 1); tt = tt if outer_right else 1 - tt
    th = E("LASH", 9) * f * (0.6 + 0.9 * tt ** 1.5)                 # толще к внешнему уголку
    d = top[np.clip(xx, 0, hole.shape[1] - 1)] - yy                  # расстояние вверх от края отверстия
    lash = ((d > -1) & (d < th) & (top[np.clip(xx, 0, hole.shape[1] - 1)] >= 0)).astype(np.float32)
    lash = ndi.gaussian_filter(lash, 1.2 * f) * np.clip(np.minimum(tt, 1 - tt) * 12 + 0.2, 0, 1)
    dk = np.array([0.16, 0.12, 0.11])
    Q = Q * (1 - lash[..., None] * E("LDARK", 0.8)) + dk * lash[..., None] * E("LDARK", 0.8)
    out[Y0:Y1, X0:X1] = Q
    print("глаз: отверстие %d px, розовых %d px, линия ресниц до %.0f px" % (hole.sum(), pink.sum(), th.max()))
Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).save(sys.argv[2])
