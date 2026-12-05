"""Сверка в миллиметрах. 1) Форма без текстуры: разметка анфаса модели против целевой 3D-формы. 2) Каждый из четырёх ракурсов:
разметка кадра модели против разметки изображения после совмещения подобием (сдвиг, поворот, масштаб). python verify_m.py outdir"""
import json, sys, os, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; d = sys.argv[1]
REG = {"брови": [70, 63, 105, 66, 107, 55, 65, 52, 53, 46, 300, 293, 334, 296, 336, 285, 295, 282, 283, 276],
       "веки": [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246, 263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466],
       "нос": [1, 2, 4, 5, 6, 19, 94, 168, 195, 197, 48, 278, 64, 294, 98, 327, 129, 358, 49, 279, 220, 440],
       "губы": [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185, 78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308, 415, 310, 311, 312, 13, 82, 81, 80, 191],
       "подбородок и челюсть": [152, 148, 176, 149, 150, 136, 172, 377, 400, 378, 379, 365, 397, 175, 199, 200],
       "скулы и щёки": [50, 280, 205, 425, 101, 330, 117, 346, 123, 352, 187, 411, 207, 427],
       "контур лица": [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]}
def lmk(p):
    r = json.load(open(p))["front.png"]; return np.array(r["lm"])[:, :2] * [r["w"], r["h"]]
def simil(X, Y, w):                                          # подобие X → Y (2D), веса w
    xm, ym = (X * w[:, None]).sum(0) / w.sum(), (Y * w[:, None]).sum(0) / w.sum(); Xc, Yc = X - xm, Y - ym
    a = ((Xc * Yc).sum(1) * w).sum(); b = ((Xc[:, 0] * Yc[:, 1] - Xc[:, 1] * Yc[:, 0]) * w).sum(); n = ((Xc ** 2).sum(1) * w).sum()
    R = np.array([[a, -b], [b, a]]) / n; return Xc @ R.T + ym, np.hypot(a, b) / n
def rep(title, res, okm):
    print(title); print("   все точки лица: среднее %.2f мм, p90 %.2f мм, макс %.2f мм" % (res[okm].mean(), np.percentile(res[okm], 90), res[okm].max()))
    print("   " + "; ".join("%s %.2f" % (k, res[v].mean()) for k, v in REG.items()))
P = np.load(S + "reom/P478.npy"); OS = 0.34
m = lmk(os.path.join(d, "plain.json")); mm = OS / 1024 * 1e3
X = np.c_[(m[:, 0] - 512) * mm, -(m[:, 1] - 512) * mm]; Y = np.c_[P[:, 0], P[:, 2] - 1.70] * 1e3
w = np.ones(468); A, s = simil(X[:468], Y[:468], w); rep("1) ФОРМА БЕЗ ТЕКСТУРЫ (анфас, только геометрия) против целевой формы; масштаб совмещения %.4f" % s, np.linalg.norm(A - Y[:468], axis=1), np.ones(468, bool))
D = json.load(open(S + "ref/landmarks.json")); mm = 0.40 / 1024 * 1e3
for i, k in enumerate(("face0.png", "face1.png", "face2.png", "face3.png")):
    r = D[k]; ph = np.array(r["lm"])[:, :2] * [r["w"], r["h"]]; mo = lmk(os.path.join(d, "v%d.json" % i))
    A, s = simil(ph[:468], mo[:468], np.ones(468)); res = np.linalg.norm(A - mo[:468], axis=1) * mm
    okm = np.ones(468, bool); note = ""
    if abs(r["yaw"]) > 20:                                  # поворот: сверяется обращённая к камере половина лица (дальняя перекрыта носом и волосами)
        left = P[:468, 0] < P[1, 0]; wl = np.abs(ph[:468][left, 0] - ph[1, 0]).mean(); wr = np.abs(ph[:468][~left, 0] - ph[1, 0]).mean()
        okm = left if wl > wr else ~left; note = " — ближняя половина лица"
        A, s = simil(ph[:468], mo[:468], okm.astype(float)); res = np.linalg.norm(A - mo[:468], axis=1) * mm
        for kk in list(REG): REG[kk] = [j for j in REG[kk] if okm[j]]
    rep("2.%d) РАКУРС %s (поворот %.0f°): модель с текстурой против изображения%s" % (i + 1, k, r["yaw"], note), res, okm)
    ea = lambda p, u, l, a_, b_: np.linalg.norm(p[u] - p[l]) / np.linalg.norm(p[a_] - p[b_])
    print("   раскрытие глаз (высота/ширина): изображение Л %.3f П %.3f; модель Л %.3f П %.3f" % (ea(ph, 159, 145, 33, 133), ea(ph, 386, 374, 362, 263), ea(mo, 159, 145, 33, 133), ea(mo, 386, 374, 362, 263)))
