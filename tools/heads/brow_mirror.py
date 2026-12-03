"""Достройка брови по зеркальной: на фото хвост брови закрыт прядью волос — бровь с другой стороны отражается,
подгоняется аффинным преобразованием по ориентирам (70,63,105,66,107 / 46,53,52,65,55 ↔ 300,293,334,296,336 /
276,283,282,295,285) и вписывается там, где на фото кожа светлее (не поверх своей брови). Оригинал фото сохраняется
как <id>_<id>_photo_orig.jpg. Запуск: python3 brow_mirror.py <id> <landmarks.json> R|L (какую бровь достроить)"""
import sys, json, os, numpy as np
from PIL import Image, ImageDraw, ImageFilter
hid, lmp, side = sys.argv[1], sys.argv[2], sys.argv[3]
H = __file__.rsplit("/tools/", 1)[0] + "/game/assets/heads/"
ph = H + "%s_%s_photo.jpg" % (hid, hid); orig = H + "%s_%s_photo_orig.jpg" % (hid, hid)
if not os.path.exists(orig): Image.open(ph).save(orig, quality=98, subsampling=0)
im = Image.open(orig).convert("RGB"); W, Hh = im.size
d = json.load(open(lmp))[hid]; lm = np.array(d["lm"])
x0, x1 = lm[:468, 0].min(), lm[:468, 0].max(); y0, y1 = lm[:468, 1].min(), lm[:468, 1].max(); mx, my = (x1 - x0) * 0.2, (y1 - y0) * 0.2
bx0, bx1 = max(0, x0 - mx), min(1, x1 + mx); by0, by1 = max(0, y0 - my), min(1, y1 + my)
L = np.stack([(lm[:, 0] - bx0) / (bx1 - bx0) * W, (lm[:, 1] - by0) / (by1 - by0) * Hh], 1)
R_ = [70, 63, 105, 66, 107, 46, 53, 52, 65, 55]; L_ = [300, 293, 334, 296, 336, 276, 283, 282, 295, 285]
dst, src = (R_, L_) if side == "R" else (L_, R_)
# аффинное преобразование: точка назначения → точка источника (для обратного отображения)
A = np.c_[L[dst], np.ones(len(dst))]; Mx, *_ = np.linalg.lstsq(A, L[src][:, 0], rcond=None); My, *_ = np.linalg.lstsq(A, L[src][:, 1], rcond=None)
ys, xs = np.mgrid[0:Hh, 0:W]
sx = Mx[0] * xs + Mx[1] * ys + Mx[2]; sy = My[0] * xs + My[1] * ys + My[2]
a = np.asarray(im).astype(np.float32)
sxi = np.clip(sx.round().astype(int), 0, W - 1); syi = np.clip(sy.round().astype(int), 0, Hh - 1)
warp = a[syi, sxi]
up, lo = dst[:5], dst[5:]
eu = L[up[0]] + (L[up[0]] - L[up[1]]) * 0.5; el = L[lo[0]] + (L[lo[0]] - L[lo[1]]) * 0.4
m = Image.new("L", (W, Hh), 0); ImageDraw.Draw(m).polygon([tuple(eu)] + [tuple(L[i]) for i in up] + [tuple(L[i]) for i in lo[::-1]] + [tuple(el)], fill=255)
m = np.asarray(m.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255
lum = lambda x: x @ np.array([.299, .587, .114])
darker = np.clip((lum(a) - lum(warp)) / 25.0, 0, 1)             # вписывать только там, где зеркальная бровь темнее (нет своей)
k = (m * darker)[..., None]
out = a * (1 - k) + warp * k
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(ph, quality=97, subsampling=0)
print("бровь", side, "достроена; затронуто пикселей", int((k[..., 0] > 0.1).sum()))
