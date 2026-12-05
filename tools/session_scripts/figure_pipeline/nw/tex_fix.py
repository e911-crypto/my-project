# even out the hair-shadow band on the forehead / nose bridge in the face photo (texture only)
import json, numpy as np, cv2
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
im = cv2.imread(S + "nw/photo.jpg").astype(np.float32)          # BGR
H, W = im.shape[:2]
d = json.load(open(S + "nw/lm.json")); P = np.array(d["lm"])[:, :2] * [W, H]
O = (P[468] + P[473]) / 2; e1 = P[473] - P[468]; IPD = np.linalg.norm(e1); e1 /= IPD
e2 = np.array([e1[1], -e1[0]]);  e2 *= np.sign(np.dot(P[10] - O, e2))
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
u = ((xx - O[0]) * e2[0] + (yy - O[1]) * e2[1]) / IPD
v = ((xx - O[0]) * e1[0] + (yy - O[1]) * e1[1]) / IPD
sm = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))

def poly(ids, grow=0.0, hull=True):
    pts = P[ids].copy()
    if grow:
        c = pts.mean(0); pts = c + (pts - c) * (1 + grow)
    m = np.zeros((H, W), np.uint8)
    pp = cv2.convexHull(pts.astype(np.int32)) if hull else pts.astype(np.int32)
    cv2.fillPoly(m, [pp], 1); return m

OVAL = [10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
ov = P[OVAL].copy()
uo = (ov - O) @ e2 / IPD
ov += np.outer(np.clip((uo - 0.2) / 0.5, 0, 1) * 0.30 * IPD, e2)      # extend forehead upward to the hairline
face = np.zeros((H, W), np.uint8); cv2.fillPoly(face, [ov.astype(np.int32)], 1)
feat = np.zeros((H, W), np.uint8)
for ids in ([70,63,105,66,107,55,65,52,53,46], [300,293,334,296,336,285,295,282,283,276],
            [33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246],
            [263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466],
            [61,146,91,181,84,17,314,405,321,375,291,409,270,269,267,0,37,39,40,185]):
    feat |= poly(ids, 0.0, hull=False)
k = int(0.045 * IPD) | 1
feat = cv2.dilate(feat, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
b, g, r = im[..., 0], im[..., 1], im[..., 2]
skinc = ((r - g > 26) & (r - b > 34) & (r > 120)).astype(np.uint8)
skinc = cv2.morphologyEx(skinc, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
m_est = (face & skinc & (1 - feat)).astype(np.float32)
m_app = cv2.GaussianBlur((face & (skinc | feat)).astype(np.float32), (0, 0), 7)

def nconv(X, w, s):
    return cv2.GaussianBlur(X * w, (0, 0), s) / (cv2.GaussianBlur(w, (0, 0), s) + 1e-4)

s_s, s_b = 0.045 * IPD, 0.42 * IPD
import os
BAND = float(os.environ.get("BAND", 1.0))
# where to correct: forehead + glabella strongly, nose bridge moderately, the rest lightly
Wt = 0.92 * sm((u - 0.16) / 0.14)
Wt = np.maximum(Wt, 0.75 * sm((u + 0.05) / 0.2) * sm((0.34 - np.abs(v)) / 0.10))    # between the brows
Wt = np.maximum(Wt, 0.55 * sm((u + 0.50) / 0.25) * sm((0.24 - np.abs(v)) / 0.10))   # nose bridge
Wt = np.maximum(Wt, 0.22)
Wt = cv2.GaussianBlur(Wt.astype(np.float32), (0, 0), 0.03 * IPD) * m_app
# диагональная тень от пряди: от внутреннего конца брови через уголок глаза по щеке к челюсти (левая на кадре сторона)
BL = np.array([(-0.22, 0.30), (-0.28, -0.05), (-0.33, -0.45), (-0.42, -0.85), (-0.55, -1.25), (-0.66, -1.55)])   # (v, u) в долях IPD
db = np.full((H, W), 9.0, np.float32)
for (v0, u0), (v1, u1) in zip(BL[:-1], BL[1:]):
    dv, du = v1 - v0, u1 - u0; k = np.clip(((v - v0) * dv + (u - u0) * du) / (dv * dv + du * du), 0, 1)
    db = np.minimum(db, np.hypot(v - v0 - k * dv, u - u0 - k * du))
Wb = BAND * sm((0.44 - db) / 0.18)
Wb = cv2.GaussianBlur(Wb.astype(np.float32), (0, 0), 0.04 * IPD) * m_app
s_s2 = 0.075 * IPD
out = im.copy()
L = np.log(np.maximum(im, 1.0))
lum = L.mean(2)
lb = nconv(lum, m_est, s_b)
w2 = m_est * (0.15 + 0.85 * sm((lum - lb + 0.03) / 0.08))           # target follows the lit skin, not the shadow
for c in range(3):
    Ls = nconv(L[..., c], m_est, s_s)
    Lt = nconv(L[..., c], w2, s_b)
    Ls2 = nconv(L[..., c], m_est, s_s2)
    gain = np.clip(Wt * (Lt - Ls) + Wb * (1 - Wt) * (Lt - Ls2), np.log(0.88), np.log(1.5))
    out[..., c] = im[..., c] * np.exp(gain)
out = np.clip(out, 0, 255).astype(np.uint8)
cv2.imwrite(S + "nw/photo_fix.jpg", out, [cv2.IMWRITE_JPEG_QUALITY, 97])
x0, x1, y0, y1 = 150, 1000, 120, 1100
old_ = cv2.imread(S + "nw/photo_fix_prev.jpg") if os.path.exists(S + "nw/photo_fix_prev.jpg") else im.astype(np.uint8)
cmp_ = cv2.resize(np.hstack([old_[y0:y1, x0:x1], out[y0:y1, x0:x1]]), None, fx=0.75, fy=0.75, interpolation=cv2.INTER_AREA)
cv2.imwrite(S + "nw/photo_cmp.jpg", cmp_, [cv2.IMWRITE_JPEG_QUALITY, 90])
zz = lambda A_: cv2.resize(A_[380:900, 230:640], None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
cv2.imwrite(S + "nw/photo_cmp2.jpg", np.hstack([zz(im.astype(np.uint8)), zz(out)]), [cv2.IMWRITE_JPEG_QUALITY, 90])
print("ok IPD", IPD, "mask", m_est.mean())
