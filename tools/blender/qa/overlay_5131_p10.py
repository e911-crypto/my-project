"""Наложение модели концевой секции 6215-11-5131 на фото komatsu.com p10 (вид сбоку, вдоль оси y) — шаг 5.
5131 — зеркальная пара 5111; этот вид даёт вторую ось (глубину d) для трубы, колена, стоек и ниппеля.
Запуск: PHOTO_DIR=<папка с 6215-11-5131_PB-JPG-*.jpg> OUT_DIR=<папка вывода> PYTHONPATH=<opencv>:<scikit-image> \
        python3 overlay_5131_p10.py [RB=34,TD=36 ...]   — необязательные варианты констант модуля отливки для перебора.
Камера: solvePnP по 12 точкам — центры торцов 6 стоек (Hough), углы торца ниппеля, 4 угла фланцев по привалочной плоскости
(без углов фланцев фокус не определяется: остальные точки почти в одной плоскости y ≈ 52); модель проецируется этой камерой."""
import os, sys, json
import numpy as np, cv2
sys.path.insert(0, "/home/user/my-project/tools/blender")
import hd785_exhaust_cast as C

PH = os.environ["PHOTO_DIR"]; OUT = os.environ.get("OUT_DIR", ".")
im = cv2.imread(PH + "/6215-11-5131_PB-JPG-10.jpg")
g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)

# ---- маска фото
pm = ((g < 235) | (hsv[..., 1] > 30)).astype(np.uint8)
pm = cv2.morphologyEx(pm, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); pm = cv2.morphologyEx(pm, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(pm); pm = (lab == 1 + np.argmax(st[1:, 4])).astype(np.uint8)
ff = pm.copy(); cv2.floodFill(ff, None, (0, 0), 2); pm = (ff != 2).astype(np.uint8)

# ---- точки фото: торцы стоек (Hough, r 30–38,5 пкс, сортировка по x, затем по y) и углы торца ниппеля (крайний левый столбец маски)
cc = cv2.HoughCircles(cv2.GaussianBlur(g, (5, 5), 1.5), cv2.HOUGH_GRADIENT, 1, 40, param1=80, param2=25, minRadius=22, maxRadius=40)[0]
cc = cc[(cc[:, 2] >= 30) & (cc[:, 2] <= 38.5)]
cc = cc[np.lexsort((cc[:, 1], np.round(cc[:, 0] / 100)))]   # по станциям слева направо, в паре сверху вниз
assert len(cc) == 6, cc
discs = [tuple(c[:2]) for c in cc]
ys_, xs_ = np.where(pm); x0 = xs_.min()
col = np.where(pm[:, x0 + 20])[0]                       # полная высота ниппеля за скруглением торца
# углы фланцев по верхней кромке (привалочная плоскость d = T_G): крайние столбцы маски в полосе фланца у его верха
top = ys_.min()
row = np.where(pm[top + 3])[0]; runs = np.split(row, np.where(np.diff(row) > 1)[0] + 1)
runs = [r for r in runs if len(r) > 150]                # два фланца (узкие перемычки отброшены)
assert len(runs) == 2, [(r[0], r[-1]) for r in runs]
fl = [(runs[0][0], top + 3), (runs[0][-1], top + 3), (runs[1][0], top + 3), (runs[1][-1], top + 3)]
img = np.array(discs + [(x0, col.min()), (x0, col.max())] + fl, float)

L = C.POST_D[0][1] / 2
obj = []
for uc in C.POST_U:
    obj += [(uc, L, C.POST_D[0][0]), (uc, L, C.POST_D[1][0])]
obj += [(C.NOSE, 0, C.DC - C.R_SPG), (C.NOSE, 0, C.DC + C.R_SPG)]
yf = C.FV - C.FR                                        # ближняя к камере прямая часть торца фланца
obj += [(-C.FU, yf, C.T_G), (C.FU, yf, C.T_G), (C.PITCH - C.FU, yf, C.T_G), (C.UE, yf, C.T_G)]
obj = np.array(obj, float)
best = None
for f in np.arange(600, 30001, 100):
    K = np.array([[f, 0, 1000], [0, f, 1000], [0, 0, 1]], float)
    ok, rv, tv = cv2.solvePnP(obj, img, K, None)
    if tv[2] <= 0:
        continue
    pr, _ = cv2.projectPoints(obj, rv, tv, K, None); e = np.sqrt(((pr[:, 0] - img) ** 2).sum(1)); r = np.sqrt((e ** 2).mean())
    if best is None or r < best[0]:
        best = (r, f, rv, tv, e)
rms, f, rv, tv, e = best
rv, tv = rv.ravel(), tv.ravel()
K = np.array([[f, 0, 1000], [0, f, 1000], [0, 0, 1]], float)
print("камера: f %.0f пкс, расстояние %.0f мм, ошибка %.2f пкс; по точкам" % (f, np.linalg.norm(tv), rms), np.round(e, 1))
json.dump(dict(f=float(f), rv=rv.ravel().tolist(), tv=tv.ravel().tolist()), open(OUT + "/cam5131_10.json", "w"))
mmpx = float(tv[2]) / f   # мм на пиксель на глубине центра детали

ce_p = cv2.Canny(pm * 255, 50, 150) > 0
dt_p = cv2.distanceTransform((~ce_p).astype(np.uint8), cv2.DIST_L2, 5)
ZONES = {  # зоны контура по фото (x0, x1, y0, y1), пкс
    "колено (низ/торец)": (1300, 1505, 930, 1140),
    "низ трубы": (700, 1290, 1090, 1140),
    "верх трубы между фланцами": (940, 1290, 860, 935),
    "ниппель и бурт": (495, 640, 860, 1140),
    "фланцы (верх)": (700, 1505, 860, 885),
}


def project(mask_fn):
    us, ys, ds = C.grid(); V = C.sample(mask_fn)[0]; I = np.argwhere(V < 0)
    P = np.stack([us[I[:, 0]], ys[I[:, 1]], ds[I[:, 2]]], 1).astype(float)
    pr, _ = cv2.projectPoints(P, rv, tv, K, None); pr = np.round(pr[:, 0]).astype(int)
    ok = (pr[:, 0] >= 0) & (pr[:, 0] < 2000) & (pr[:, 1] >= 0) & (pr[:, 1] < 2000)
    mm = np.zeros_like(pm); mm[pr[ok, 1], pr[ok, 0]] = 1
    mm = cv2.morphologyEx(cv2.dilate(mm, np.ones((3, 3), np.uint8)), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    ff = mm.copy(); cv2.floodFill(ff, None, (0, 0), 2)
    return (ff != 2).astype(np.uint8)


def report(tag):
    mm = project(C.outer)
    ce = cv2.Canny(mm * 255, 50, 150) > 0; dev = dt_p * mmpx
    iou = (mm & pm).sum() / (mm | pm).sum()
    print("%s: IoU %.3f; контур модели -> фото: медиана %.1f мм, 90%% %.1f, макс %.1f" % (tag, iou, np.median(dev[ce]), np.percentile(dev[ce], 90), dev[ce].max()))
    for k, (a, b, c, d) in ZONES.items():
        z = np.zeros_like(ce); z[c:d, a:b] = True; z &= ce
        if z.any():
            # знак: модель снаружи фото (+) или внутри (−)
            s = np.where(pm[z] > 0, -1, 1)
            print("   %-28s ср %+.1f мм, макс |%.1f|" % (k, (s * dev[z]).mean(), dev[z].max()))
    return mm, ce, iou


args = sys.argv[1:] or ["base"]
for a in args:
    if a != "base":
        for kv in a.split(","):
            k, v = kv.split("="); setattr(C, k, float(v))
        C.U1, C.DK = C.PITCH - C.RB, C.DC - C.RB
    mm, ce, iou = report(a)

ov = im.copy(); ov[cv2.dilate(ce.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0] = (0, 0, 255); ov[ce_p] = (255, 140, 0)
for x, y in img:
    cv2.drawMarker(ov, (int(x), int(y)), (0, 160, 0), cv2.MARKER_CROSS, 18, 2)
x0b, y0b, w, h = cv2.boundingRect(pm); crop = ov[y0b - 60:y0b + h + 60, x0b - 60:x0b + w + 60].copy()
cv2.putText(crop, "5131 p10 side (camera by 12 points, %.1f px): blue - photo, red - model, IoU %.3f" % (rms, iou), (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
cv2.imwrite(OUT + "/ovl_5131_p10.png", crop)
