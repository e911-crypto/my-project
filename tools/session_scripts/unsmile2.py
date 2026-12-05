## Нейтральный рот: собственный рот лица деформируется по точкам MediaPipe — губы смыкаются, уголки опускаются к линии рта
import json, os, sys, numpy as np, cv2
S = '/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad'
lm = json.load(open(S + '/faces/lm.json')); out = S + '/faces/neutral'; os.makedirs(out, exist_ok=True)
UP_IN = [78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308]; LO_IN = [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308]
UP_OUT = [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291]; LO_OUT = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291]
RING = [1, 2, 98, 327, 205, 425, 207, 427, 214, 434, 32, 262, 152, 199, 200, 175, 148, 377, 136, 365, 57, 287, 212, 432, 164, 167, 393]
REAL_OK = {'head_a', 'head_b'}
res = {}
for fn, d in lm.items():
    if 'lm' not in d: continue
    n = fn[:-4]
    if not n.startswith('npc') and n not in REAL_OK: continue
    w, h = d['w'], d['h']; P = np.array([[p[0] * w, p[1] * h] for p in d['lm']], np.float32)
    mw = np.linalg.norm(P[291] - P[61]); gap = np.linalg.norm(P[13] - P[14]) / mw
    mid = (P[13] + P[14]) / 2
    lift = ((mid[1] - P[61][1]) + (mid[1] - P[291][1])) / 2 / mw       # уголки выше середины рта — улыбка
    if gap < 0.06 and lift < 0.04 and n not in REAL_OK: continue
    Q = P.copy()
    # линия смыкания: середина между внутренними губами
    for a, b in zip(UP_IN, LO_IN):
        c = (P[a] + P[b]) / 2; Q[a] = c; Q[b] = c
    for a, b, ai, bi in zip(UP_OUT, LO_OUT, UP_IN, LO_IN):
        Q[a] = P[a] + (Q[ai] - P[ai]) * 1.0; Q[b] = P[b] + (Q[bi] - P[bi]) * 1.0    # толщина губ сохраняется
    # уголки: вниз к линии рта и чуть внутрь (улыбка растягивает рот)
    for k, kin in ((61, 78), (291, 308)):
        tgt_y = mid[1] + 0.015 * mw
        dx = (mid[0] - P[k][0]) * 0.07
        for idx in (k, kin):
            Q[idx] = np.array([Q[idx][0] + dx, max(Q[idx][1], tgt_y)], np.float32)
    idxs = sorted(set(UP_IN + LO_IN + UP_OUT + LO_OUT + RING + [186, 92, 165, 410, 322, 391]))
    src = np.array([P[i] for i in idxs] + [[0, 0], [w - 1, 0], [0, h - 1], [w - 1, h - 1]], np.float32)
    dst = np.array([Q[i] for i in idxs] + [[0, 0], [w - 1, 0], [0, h - 1], [w - 1, h - 1]], np.float32)
    img = cv2.imread(d['file']); outimg = img.copy()
    sub = cv2.Subdiv2D((0, 0, w, h))
    for p in dst: sub.insert((float(min(max(p[0], 0), w - 1)), float(min(max(p[1], 0), h - 1))))
    for t in sub.getTriangleList():
        tri = t.reshape(3, 2)
        ids = [int(np.argmin(np.linalg.norm(dst - v, axis=1))) for v in tri]
        if np.abs(src[ids] - dst[ids]).max() < 0.3: continue            # треугольник не сдвигается
        r = cv2.boundingRect(np.float32(dst[ids]))
        if r[2] <= 0 or r[3] <= 0: continue
        dl = dst[ids] - r[:2]; M = cv2.getAffineTransform(np.float32(src[ids]), np.float32(dl))
        patch = cv2.warpAffine(img, M, (r[2], r[3]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        mask = np.zeros((r[3], r[2]), np.uint8); cv2.fillConvexPoly(mask, np.int32(np.round(dl)), 255)
        roi = outimg[r[1]:r[1] + r[3], r[0]:r[0] + r[2]]
        if roi.shape[:2] != mask.shape: continue
        roi[mask > 0] = patch[mask > 0]
    # остатки зубов на линии смыкания — тёмная щель губ
    teeth = np.zeros((h, w), np.uint8)
    poly = np.int32(np.round([Q[i] for i in UP_OUT] + [Q[i] for i in LO_OUT[::-1]]))
    cv2.fillPoly(teeth, [poly], 255)
    hsv = cv2.cvtColor(outimg, cv2.COLOR_BGR2HSV)
    bright = ((hsv[..., 2] > 125) & (hsv[..., 1] < 95) & (teeth > 0)).astype(np.uint8) * 255
    if bright.any(): outimg = cv2.inpaint(outimg, cv2.dilate(bright, np.ones((5, 5), np.uint8)), 6, cv2.INPAINT_TELEA)
    cv2.imwrite(os.path.join(out, fn), outimg, [cv2.IMWRITE_JPEG_QUALITY, 93])
    res[n] = (round(float(gap), 3), round(float(lift), 3))
print(len(res), res)
