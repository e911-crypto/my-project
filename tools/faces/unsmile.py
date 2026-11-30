"""Нейтральный рот вместо улыбки: рот донора с сомкнутыми губами (мужской/женский) совмещается по точкам MediaPipe
(уголки — на линию смыкания, верх и низ губ), цвет подгоняется в Lab в узких пределах, переход растушёвывается.
Запуск: сначала landmarks.py по текстурам голов (faces/tex → faces/lm.json), затем этот скрипт; S — рабочий каталог."""
import json, os, numpy as np, cv2
import sys
S = sys.argv[1] if len(sys.argv) > 1 else "."
lm = json.load(open(S + '/faces/lm.json')); out = S + '/faces/neutral3'; os.makedirs(out, exist_ok=True)
LIPS = [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291, 375, 321, 405, 314, 17, 84, 181, 91, 146]
REAL_OK = {'ivanova', 'zhakhina'}
def P(fn):
    d = lm[fn]; return np.array([[p[0] * d['w'], p[1] * d['h']] for p in d['lm']], np.float32)
DON = {'m': 'npc_m21.jpg', 'f': 'npc_f07.jpg'}
res = []
for fn, d in lm.items():
    n = fn[:-4]
    if 'lm' not in d or not (n.startswith('npc') or n in REAL_OK) or fn in DON.values(): continue
    T = P(fn); mw = np.linalg.norm(T[291] - T[61]); gap = np.linalg.norm(T[13] - T[14]) / mw
    mid = (T[13] + T[14]) / 2; lift = ((mid[1] - T[61][1]) + (mid[1] - T[291][1])) / 2 / mw
    if gap < 0.04 and lift < 0.09 and n not in REAL_OK: continue
    sex = 'f' if ('_f' in n or n in REAL_OK) else 'm'
    dfn = DON[sex]; D = P(dfn); dimg = cv2.imread(lm[dfn]['file']); img = cv2.imread(d['file']); h, w = img.shape[:2]
    # целевые точки нейтрального рта: уголки — на линии смыкания, ширина рта чуть меньше (улыбка растягивает)
    c = mid; half = (T[291] - T[61]) / 2 * 0.92
    tl = c - half; tr = c + half
    up = T[0] + (mid - (T[13])) * 0.6; lo = T[17] + (mid - T[14]) * 0.6
    dst = np.float32([tl, tr, up, lo]); src = np.float32([D[61], D[291], D[0], D[17]])
    M, _ = cv2.estimateAffine2D(src, dst)
    warped = cv2.warpAffine(dimg, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    Dl = cv2.transform(D[LIPS][None], M)[0]
    mask = np.zeros((h, w), np.float32)
    hull = cv2.convexHull(np.vstack([Dl, T[LIPS]]).astype(np.int32))
    cv2.fillConvexPoly(mask, hull, 1.0)
    k = int(mw * 0.18) | 1; mask = cv2.dilate(mask, np.ones((k, k), np.uint8)); mask = cv2.GaussianBlur(mask, (0, 0), mw * 0.09)
    # цвет: перенос средних и разброса (Lab) по области вокруг рта
    m8 = (mask > 0.3)
    wl = cv2.cvtColor(warped, cv2.COLOR_BGR2LAB).astype(np.float32); tlab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    ring = (cv2.dilate(m8.astype(np.uint8), np.ones((k, k), np.uint8)) > 0) & ~m8
    for ch in range(3):
        a = wl[..., ch][ring]; b = tlab[..., ch][ring]
        if a.size > 10: wl[..., ch] = (wl[..., ch] - a.mean()) * float(np.clip(max(1.0, b.std()) / max(1.0, a.std()), 0.75, 1.15)) + b.mean()   # разброс — в узких пределах (без «малиновых» губ)
    wcol = cv2.cvtColor(np.clip(wl, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
    res_img = (img * (1 - mask[..., None]) + wcol * mask[..., None]).astype(np.uint8)
    cv2.imwrite(os.path.join(out, fn), res_img, [cv2.IMWRITE_JPEG_QUALITY, 93]); res.append(n)
print(len(res))
