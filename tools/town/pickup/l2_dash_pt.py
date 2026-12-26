"""L200: положение камер двух снимков салона (праворульный — зеркально) и места деталей торпедо по ним. Масштаб — руль Ø380 (ОЦЕНКА по классу) и кузов: рамка лобового стекла, подоконники дверей. Пары деталей — симметрично середине машины."""
import bpy, numpy as np
from scipy.optimize import least_squares
from l2_cab import ws, WIN, SD
from pcam import proj, dist
Ic, Ac = (lambda x, y: (2400 - (x / .9 + 450), y / .9 + 280)), (lambda x, y: (2400 - (x / .9 + 380), y / .9 + 180))
# имя: (I, A) в точках вырезок; пары «_l» (x > 0, у водителя) и «_r» — зеркальны
PT = {"tach": ((969, 214), (853, 280)), "speedo": ((1160, 225), (1129, 281)), "knob_l": ((688, 308), (434, 428)), "knob_r": ((529, 298), (183, 424)), "haz": ((620, 383), (309, 552)), "line_l": ((711, 423), (481, 608)), "line_r": ((536, 405), (206, 601)),
      "leg_l": ((733, 532), (530, 780)), "leg_r": ((540, 508), (222, 766)), "knee_l": ((735, 310), (503, 430)), "knee_r": ((490, 290), (128, 420)), "top_r": ((436, 115), (35, 165)), "top_l": ((866, 126), None),
      "vo_l": ((1462, 186), (1543, 197)), "vo_r": ((60, 115), None), "vb_l": ((1455, 240), (1530, 285)), "vb_r": ((55, 175), None), "vi_l": ((1311, 179), None), "vi_r": ((145, 121), None),
      "dg_l": ((1434, 160), (1493, 163)), "dg_r": ((93, 97), None), "dh_l": ((1315, 131), (1328, 138)), "dh_r": ((180, 83), None), "msw": ((1381, 353), (1465, 437))}
RIM = {"I": [(790, 350), (1330, 330), (1062, 52), (1045, 570), (870, 150), (1262, 160), (845, 480), (1255, 485)], "A": [(588, 400), (1400, 400), (992, 2), (985, 795), (692, 120), (1295, 120), (700, 680), (1285, 690)]}
f16 = lambda L: [(2400 - 1.5 * x, 1.5 * y) for x, y in L]
PIL_R, PIL_L = f16([(290, 45), (345, 120), (436, 207)]), f16([(1410, 20), (1398, 70), (1357, 213)])
BLT_R, BLT_L = f16([(0, 365), (100, 337), (200, 315), (275, 297)]), f16([(1505, 367), (1550, 400), (1600, 437)])
w = ws[np.argsort(ws[:, 1])]; w = w[(w[:, 0] > .40) & (w[:, 1] > 1.30)]; w = w - [.022, 0, .030]
b = WIN["f"]; b = b[(b[:, 1] < 1.245) & (-b[:, 0] < .86)]; b = b[np.argsort(b[:, 0])]; bl = SD(b[:, 0], b[:, 1]) + [-.050, .010, 0]
names = list(PT); base = sorted({n[:-2] if n[-2:] in ("_l", "_r") else n for n in names}); ix = {n: i for i, n in enumerate(base)}
def pt(X, n): p = X[ix[n[:-2] if n[-2:] in ("_l", "_r") else n]]; return p * [-1, 1, 1] if n.endswith("_r") else p
def ring(c, t, R=.190): a = np.linspace(0, 2 * np.pi, 121); t = np.radians(t); return np.array(c) + np.c_[R * np.cos(a), R * np.sin(a) * np.cos(t), R * np.sin(a) * np.sin(t)]
def un(v): return (v[:7], (2400, 1680)), (v[7:14], (2400, 1600)), v[14:18], v[18:22], v[22:].reshape(-1, 3)
def res(v):
    ci, ca, wi, wa, X = un(v); r = []
    for n in names:
        p = pt(X, n)[None]; I, A = PT[n]; r += list((proj(ci, p)[0] - Ic(*I)) / 2.5)
        if A: r += list((proj(ca, p)[0] - Ac(*A)) / 2.5)
    for c, k, W, F in ((ci, "I", wi, Ic), (ca, "A", wa, Ac)):
        q = proj(c, ring(W[:3], W[3])); r += [dist(np.array(F(*p)), q) / 4 for p in RIM[k]]
    for sg, L, m in ((1, PIL_L, w), (-1, PIL_R, w), (1, BLT_L, bl), (-1, BLT_R, bl)): q = proj(ci, m * [sg, 1, 1]); r += [dist(np.array(p), q) / 12 for p in L]
    r += list((wi[:3] - [.37, 1.12, .36]) / .04) + list((wa[:3] - [.37, 1.12, .36]) / .04) + [(wi[3] - 25) / 4, (wa[3] - 25) / 4, (wi[0] - wa[0]) / .003]
    pr = {"tach": .62, "speedo": .62, "knob": .52, "haz": .50, "line": .50, "leg": .46, "knee": .52, "top": .58, "vo": .60, "vb": .60, "vi": .55, "dg": .70, "dh": .66, "msw": .56}
    r += [(X[ix[n]][2] - pr[n]) / .12 for n in base]; r += [(ca[0][3]) / .03, ci[0][3] / .03]; return np.array(r)
G0 = {"tach": (.48, 1.15), "speedo": (.27, 1.15), "knob": (.08, 1.05), "haz": (0, .98), "line": (.08, .95), "leg": (.10, .80), "knee": (.12, 1.05), "top": (.17, 1.2), "vo": (.74, 1.18), "vb": (.74, 1.12), "vi": (.60, 1.18), "dg": (.72, 1.24), "dh": (.6, 1.25), "msw": (.66, 1.02)}
G0["tach"], G0["speedo"] = (.45, 1.15), (.27, 1.15); X0 = np.array([(*G0[n], .55) for n in base]); best = None
for f in (1.0, 1.5):
    v0 = np.r_[[np.log(f), 0, -.45, 0, .05, 1.55, -.45], [np.log(f * 1.3), .1, -.35, 0, .2, 1.45, -.45], [.37, 1.12, .36, 25], [.37, 1.12, .36, 25], X0.ravel()]
    s = least_squares(res, v0, loss="soft_l1", x_scale="jac", max_nfev=400)
    if best is None or s.cost < best.cost: best = s
ci, ca, wi, wa, X = un(best.x); print("цена", round(best.cost, 2)); print("I: фокус", round(np.exp(ci[0][0]) * 1000), "углы", np.degrees(ci[0][1:4]).round(2), "место", ci[0][4:7].round(3)); print("A: фокус", round(np.exp(ca[0][0]) * 1000), "углы", np.degrees(ca[0][1:4]).round(2), "место", ca[0][4:7].round(3)); print("руль I", wi.round(3), "A", wa.round(3))
for n in names:
    p = pt(X, n)[None]; print(f"{n:7s}", p[0].round(3), "I", (proj(ci, p)[0] - Ic(*PT[n][0])).round(1), "A", (proj(ca, p)[0] - Ac(*PT[n][1])).round(1) if PT[n][1] else "")
np.savez("l2in_cam.npz", ca=ci[0], cb=ca[0], sz=np.array([(2400, 1680), (2400, 1600)]))
