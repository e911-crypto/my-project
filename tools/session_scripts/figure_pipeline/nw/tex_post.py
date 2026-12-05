"""После tex_fix: (1) убрать с текстуры лица волосы с фото (виски, края овала) — заменить чистой кожей;
(2) тон: черты лица насыщеннее и контрастнее (без смены оттенка кожи). photo_fix_base.jpg -> photo_fix.jpg"""
import cv2, json, os, numpy as np
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/nw/"
im = cv2.imread(S + "photo_fix_base.jpg").astype(np.float32) / 255
D = json.load(open(S + "lm.json")); lm = np.array(D["lm"]); W, H = D["w"], D["h"]; P = lm[:, :2] * [W, H]
lab = cv2.cvtColor(im, cv2.COLOR_BGR2Lab)
OV = [10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
EYE = [[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246], [263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466]]
BROW = [[70,63,105,66,107,55,65,52,53,46], [300,293,334,296,336,285,295,282,283,276]]
def poly(idx, k=1.0):
    m = np.zeros((H, W), np.uint8); p = P[idx]; c = p.mean(0); cv2.fillPoly(m, [np.round(c + (p - c) * k).astype(np.int32)], 255); return m
def dil(m, r): return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
prot = np.zeros((H, W), np.uint8)
for e in EYE: prot |= dil(poly(e), 24)
for b in BROW: prot |= dil(poly(b), 9)
ov = poly(OV); ov_out = poly(OV, 1.04); ov_in = poly(OV, 0.93)
# ---- 1. волосы с фото: низкий a* (желтовато-серые), связаны с волосами вне овала
A_T = float(os.environ.get("TP_A", 8.6))
a_s = cv2.GaussianBlur(lab[..., 1], (0, 0), 2.0)
b_s = cv2.GaussianBlur(lab[..., 2], (0, 0), 2.0); L_s = cv2.GaussianBlur(lab[..., 0], (0, 0), 2.0)
hue = np.degrees(np.arctan2(b_s, np.maximum(a_s, 1e-3)))
H_T = float(os.environ.get("TP_H", 58.5))
rim = poly(OV, float(os.environ.get("TP_RIM", 0.86))) == 0          # оттенок как признак — только у края овала (лоб в центре не трогаем)
m0 = (((a_s < A_T) | ((hue > H_T) & rim) | (L_s < 58)) & (prot == 0)).astype(np.uint8)
n, lb = cv2.connectedComponents(m0, connectivity=8)
touch = np.unique(lb[(ov == 0) & (m0 > 0)]); hair = np.isin(lb, touch[touch > 0]).astype(np.uint8) * 255
hair = cv2.morphologyEx(hair, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
hair = dil(hair, int(os.environ.get("TP_DIL", 13))) & ~prot
# освещённые пряди у правого виска по оттенку не отличаются от кожи — контур задан вручную (координаты фото)
MAN = (np.array([(160,215),(168,170),(210,118),(252,92),(302,92),(292,118),(270,146),(240,180),(216,202),(190,222)], np.float32) / 0.6).astype(np.int32)
mm = np.zeros((H, W), np.uint8); cv2.fillPoly(mm, [MAN], 255); hair |= mm & ~prot
# тень от волос на коже рядом с прядями: темнее оценки чистой кожи -> тоже под замену
v0 = (hair == 0).astype(np.float32); Lr = lab[..., 0]
est = cv2.GaussianBlur(Lr * v0, (0, 0), 24) / np.maximum(cv2.GaussianBlur(v0, (0, 0), 24), 1e-6)
near = (dil(hair, 30) > 0) | ((dil(hair, 50) > 0) & (poly(OV, 0.80) == 0))
hair |= ((near & (cv2.GaussianBlur(Lr, (0, 0), 1.5) < est - float(os.environ.get("TP_SH", 4.0))) & (prot == 0)).astype(np.uint8) * 255)
hair = dil(cv2.morphologyEx(hair, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))), 3) & ~prot
hair[ov_out == 0] = 255                                            # всё вне овала тоже заполняется кожей
valid = (hair == 0).astype(np.float32)
fill = np.zeros_like(im); done = np.zeros((H, W), np.float32)
for sg in (6, 12, 24, 48, 96, 200):
    wv = cv2.GaussianBlur(valid, (0, 0), sg); c = cv2.GaussianBlur(im * valid[..., None], (0, 0), sg) / np.maximum(wv, 1e-6)[..., None]
    k = np.clip((wv - 0.04) / 0.10, 0, 1) * (1 - done); fill += c * k[..., None]; done += k
fill += (1 - done)[..., None] * c
rng = np.random.default_rng(3)
hp = im - cv2.GaussianBlur(im, (0, 0), 1.6); sd = float(hp[(ov_in > 0) & (prot == 0) & (hair == 0)].std())
g = cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), 0.9); g *= sd / g.std()
fill = fill + g[..., None] * np.array([0.9, 1.0, 1.0], np.float32)
soft = cv2.GaussianBlur((hair > 0).astype(np.float32), (0, 0), 3.0)[..., None]
out = im * (1 - soft) + fill * soft
cv2.imwrite(S + "tp_mask.png", hair)
ovl = im.copy(); ovl[hair > 0] = ovl[hair > 0] * 0.45 + np.array([0.55, 0, 0.55], np.float32); ovl[prot > 0] = ovl[prot > 0] * 0.7 + np.array([0, 0.3, 0], np.float32)
cv2.imwrite(S + "tp_ovl.jpg", cv2.resize((ovl * 255).astype(np.uint8), None, fx=0.6, fy=0.6))
# ---- 2. тон: локальный контраст по яркости + насыщенность, оттенок не трогаем
K1, K2, KC, KL = [float(os.environ.get(k, v)) for k, v in (("TP_K1", 0.30), ("TP_K2", 0.18), ("TP_KC", 1.16), ("TP_KL", 0.985))]
lab2 = cv2.cvtColor(np.clip(out, 0, 1), cv2.COLOR_BGR2Lab); L = lab2[..., 0]
d1 = L - cv2.GaussianBlur(L, (0, 0), 14); d2 = L - cv2.GaussianBlur(L, (0, 0), 55)
dark = lambda d: np.where(d < 0, d, 0.35 * d)                     # усиливаем в основном тёмные детали (брови, ресницы, губы, складки)
L2 = (L + K1 * dark(d1) + K2 * dark(d2)) * KL
ch = np.hypot(lab2[..., 1], lab2[..., 2]); kc = 1 + (KC - 1) * np.clip(ch / 14, 0, 1)        # нейтральные (белки, блики) не окрашиваем
lab2[..., 0] = np.clip(L2, 0, 100); lab2[..., 1] *= kc; lab2[..., 2] *= kc
res = np.clip(cv2.cvtColor(lab2, cv2.COLOR_Lab2BGR), 0, 1)
cv2.imwrite(S + "photo_fix.jpg", (res * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 97])
z = lambda x: cv2.resize((np.clip(x, 0, 1) * 255).astype(np.uint8), None, fx=0.6, fy=0.6, interpolation=cv2.INTER_AREA)
cv2.imwrite(S + "tp_cmp.jpg", np.hstack([z(im), z(res)]), [cv2.IMWRITE_JPEG_QUALITY, 90])
print("hair px in oval", int(((hair > 0) & (ov > 0)).sum()), "grain sd %.4f" % sd)
