"""Правая бровь = левая по длине и форме: исходное фото (<id>_<id>_photo_orig.jpg) → область правой брови, куда попадает
левая бровь при зеркальном совпадении ориентиров (аффинно по парам 70↔300, 63↔293, 105↔334, 66↔296, 107↔336 и т.д.),
переносится пиксельно с выравниванием тона кожи по кольцу вокруг. Правая бровь на фото не меняется вне своей зоны.
Запуск: python3 brow_match.py <id> <landmarks.json>"""
import sys, json, os, numpy as np
from PIL import Image, ImageDraw, ImageFilter
hid, lmp = sys.argv[1], sys.argv[2]
H = __file__.rsplit("/tools/", 1)[0] + "/game/assets/heads/"
ph = H + "%s_%s_photo.jpg" % (hid, hid); orig = H + "%s_%s_photo_orig.jpg" % (hid, hid)
im = Image.open(orig).convert("RGB"); W, Hh = im.size
d = json.load(open(lmp))[hid]; lm = np.array(d["lm"])
x0, x1 = lm[:468, 0].min(), lm[:468, 0].max(); y0, y1 = lm[:468, 1].min(), lm[:468, 1].max(); mx, my = (x1 - x0) * 0.2, (y1 - y0) * 0.2
bx0, bx1 = max(0, x0 - mx), min(1, x1 + mx); by0, by1 = max(0, y0 - my), min(1, y1 + my)
L = np.stack([(lm[:, 0] - bx0) / (bx1 - bx0) * W, (lm[:, 1] - by0) / (by1 - by0) * Hh], 1)
R_up, R_lo = [70, 63, 105, 66, 107], [46, 53, 52, 65, 55]
L_up, L_lo = [300, 293, 334, 296, 336], [276, 283, 282, 295, 285]
Rp = L[R_up + R_lo]; Lp = L[L_up + L_lo]
def ext(up, lo):
    eu = up[0] + (up[0] - up[1]) * 0.6; el = lo[0] + (lo[0] - lo[1]) * 0.5
    return [tuple(eu)] + [tuple(p) for p in up] + [tuple(p) for p in lo[::-1]] + [tuple(el)]
xm = (L[70, 0] + L[300, 0]) / 2.0                             # осевая линия лица: середина между внешними концами бровей
def mir(P): return np.c_[2 * xm - P[:, 0], P[:, 1]]
# подобие (поворот, масштаб, сдвиг; без искажения формы): F(mir(p)) ≈ q  для пар R↔L (Umeyama)
X = mir(Rp); Y = Lp
mx_, my_ = X.mean(0), Y.mean(0); Xc, Yc = X - mx_, Y - my_
U, S_, Vt = np.linalg.svd(Yc.T @ Xc / len(X)); Dg = np.diag([1, np.sign(np.linalg.det(U @ Vt))])
Rot = U @ Dg @ Vt; sc = (S_ * np.diag(Dg)).sum() / ((Xc ** 2).sum() / len(X))
def F(P): return (sc * (Rot @ (P - mx_).T)).T + my_                 # mir-пространство → L
def Finv(Q): return ((Rot.T @ ((Q - my_) / sc).T)).T + mx_
def to_R(Q): return mir(Finv(Q))                                    # точки L → места на R
Lpoly = ext(L[L_up], L[L_lo])
Zpts = [tuple(p) for p in to_R(np.array(Lpoly))]
mz = Image.new("L", (W, Hh), 0); ImageDraw.Draw(mz).polygon(Zpts, fill=255)
Z = np.asarray(mz.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2.0))).astype(np.float32) / 255
ring = np.asarray(Image.fromarray((Z * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(31))).astype(np.float32) / 255
ring = np.clip(ring - Z, 0, 1) > 0.5
ys, xs = np.mgrid[0:Hh, 0:W]
Pm = np.c_[xs.ravel().astype(float), ys.ravel().astype(float)]
src_xy = F(mir(Pm)); sx = src_xy[:, 0].reshape(Hh, W); sy = src_xy[:, 1].reshape(Hh, W)
sxi = np.clip(sx.round().astype(int), 0, W - 1); syi = np.clip(sy.round().astype(int), 0, Hh - 1)
a = np.asarray(im).astype(np.float32); warp = a[syi, sxi]
off = a[ring].mean(0) - warp[ring].mean(0)                    # тон кожи вокруг правой брови — как на ней
warp = np.clip(warp + off, 0, 255)
k = Z[..., None]
out = a * (1 - k) + warp * k
Image.fromarray(out.astype(np.uint8)).save(ph, quality=97, subsampling=0)
print("правая бровь = левая; пикселей в зоне", int((Z > 0.5).sum()))
