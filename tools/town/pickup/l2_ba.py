"""L200: совместный расчёт четырёх камер (A, B — борт спереди и сзади, C, D — перёд) и точек кузова. Имя с «*» — та же точка правого борта. Пишет l2_cam.npz (A, B) и l2f_cam.npz (C, D)."""
import re, numpy as np
from scipy.optimize import least_squares
from pcam import proj
src = open("pick_ph.py").read(); blk = src[src.index('elif K == "l2"'):src.index("N = sorted(")]; g = {}; exec("if 1:\n" + blk.split("\n", 1)[1], g)
c_ = lambda x, y: (x / .85, y / .85 + 100); d_ = lambda x, y: (x + 200, y + 100); a_ = lambda x, y: (x + 250, y + 400)
Q = {"A": dict(g["A"]), "B": dict(g["B"])}; Q["A"].pop("dC_low")
Q["A"].update({k: a_(*v) for k, v in {"em_t": (362, 476), "em_l*": (299, 548), "em_l": (372, 542), "cr_i": (558, 547), "cr_e": (862, 737), "cr_b": (583, 710), "win_c": (1100, 146)}.items() if k != "win_c"})
Q["C"] = {k: c_(*v) for k, v in {"hub_f": (1150, 924), "hub_r": (1541, 856), "ws_t": (1332, 350), "ws_b": (1272, 504), "ws_t*": (905, 283), "ws_b*": (718, 392), "hl_in": (890, 614), "hl_tip": (1149, 578), "hl_low": (1131, 611), "fog_t": (1072, 672), "fog_b": (1058, 800), "fog_i": (987, 668),
     "pl0": (740, 636), "pl0*": (503, 586), "pl1": (722, 690), "pl1*": (498, 642), "em_t": (660, 519), "em_l*": (598, 574), "em_l": (663, 580), "cr_i": (832, 640), "cr_e": (1043, 843), "cr_b": (826, 770), "win_frt": (1417, 367), "win_rft": (1437, 372), "win_rrb": (1522, 506), "dB_belt": (1448, 545)}.items()}
Q["D"] = {k: d_(*v) for k, v in {"ws_t": (1165, 28), "ws_b": (1368, 158), "ws_t*": (505, 312), "ws_b*": (562, 522), "pl0": (1375, 447), "pl1": (1393, 511), "pl0*": (1070, 590), "pl1*": (1090, 645), "hl_in": (1478, 326), "hl_tip": (1548, 190), "hl_low": (1580, 228), "hl_tip*": (625, 617), "hl_low*": (648, 658),
     "fog_t": (1655, 288), "fog_b": (1708, 424), "fog_i": (1585, 322), "em_t": (1160, 413), "em_l*": (1155, 498), "em_l": (1238, 455), "cr_i": (1460, 376), "cr_b": (1535, 524)}.items()}
z = np.load("l2_cam.npz"); SZ = np.array([2400., 1600.]); W = "ABCD"
N = sorted({k.rstrip("*") for q in Q.values() for k in q}); I = {k: i for i, k in enumerate(N)}
out = open("l2_pts0.txt").read() if False else None
def ini(k):
    for h, v in {"em_t": (0, .97, 2.44), "em_l": (.06, .89, 2.46), "cr_i": (.50, .92, 2.28), "cr_e": (.80, .62, 2.1), "cr_b": (.50, .68, 2.33), "hl": (.75, 1.05, 2.0), "fog": (.75, .8, 2.05), "pl": (.26, .8, 2.44), "ws_t": (.6, 1.66, .38), "ws_b": (.72, 1.3, .94), "win_f": (.75, 1.5, -.1), "win_r": (.72, 1.5, -.6)}.items():
        if k.startswith(h): return v
    return (.88, .9, 0.)
def cam0(q, ya, dist, f): a = np.radians(ya); return np.array([np.log(f), a, -.08, 0, *(-np.array([np.sin(a), 0, np.cos(a)]) * dist + [0, 1.6, 1.0])])
import cv2
# точки A/B из прежнего решения — для первого приближения C и D
import subprocess, sys
P0 = np.array([ini(k) for k in N], float)
for l in open("l2_pts.txt"):
    m = re.match(r"(\S+)\s+x\s+(\S+)\s+y\s+(\S+)\s+z\s+(\S+)", l)
    if m and m[1] in I: P0[I[m[1]]] = [float(m[i]) for i in (2, 3, 4)]
def pts(P, q): return np.array([P[I[k.rstrip("*")]] * ([-1, 1, 1] if k.endswith("*") else [1, 1, 1]) for k in q])
C0 = {"A": z["ca"], "B": z["cb"]}
for w, ya, f, dist, rl in (("C", 205, 2.6, 6, 0), ("D", 190, 4.5, 9, .45), ):
    best = None
    for s in (rl, -rl):
        for ya_ in (ya, 360 - ya, 180):
            c = cam0(w, ya_, dist, f); c[3] = s; X = pts(P0, Q[w]); uv = np.array(list(Q[w].values()))
            r = least_squares(lambda v: ((proj((v, SZ), X) - uv) / 20).ravel(), c, loss="soft_l1", x_scale="jac", max_nfev=400)
            if best is None or r.cost < best.cost: best = r
    C0[w] = best.x; print(w, "начало: цена %.1f f %.2f место %s крен %.2f" % (best.cost, np.exp(best.x[0]), best.x[4:7].round(2), best.x[3]))
def res(v, full=False):
    c = v[:28].reshape(4, 7); X = v[28:].reshape(-1, 3); R = []; E = {}
    for i, w in enumerate(W):
        q = Q[w]; e = proj((c[i], SZ), pts(X, q)) - np.array(list(q.values())); R.append((e / 4).ravel())
        for k, x in zip(q, e): E[w + ":" + k] = x
    p = lambda k, j, val, s: R.append(np.array([(X[I[k], j] - val) / s]))
    for k, zz in (("hub_f", 1.5), ("hub_r", -1.5)): p(k, 0, .84, .03); p(k, 1, .376, .012); p(k, 2, zz, .004)
    p("pl0", 0, .26, .001); p("pl1", 0, .26, .001); p("em_t", 0, 0, .001); R.append(np.array([(np.linalg.norm(X[I["pl0"]] - X[I["pl1"]]) - .111) / .004]))
    for k in N:
        if k[:2] in ("dA", "dB", "dC", "hf", "hr") or k == "bed_f": p(k, 0, .885, .025)
        if k.startswith("arch"): p(k, 0, .903, .004)
        if len([1 for q in Q.values() for t in q if t.rstrip("*") == k]) < 2: R.append((X[I[k]] - P0[I[k]]) / .35)
    r = np.concatenate(R); return (r, E, X, c) if full else r
s = least_squares(res, np.concatenate([np.concatenate([C0[w] for w in W]), P0.ravel()]), loss="soft_l1", x_scale="jac", max_nfev=600); r, E, X, c = res(s.x, True)
print("цена %.1f, f %s" % (s.cost, np.exp(c[:, 0]).round(2)), "места", c[:, 4:7].round(2).tolist()); print("невязка по снимкам:", {w: round(float(np.mean([np.hypot(*e) for k, e in E.items() if k[0] == w])), 1) for w in W}, "хуже 8:", {k: tuple(e.round(0).tolist()) for k, e in E.items() if np.hypot(*e) > 8})
for k in N: print("%-9s x %6.3f  y %6.3f  z %6.3f  %s" % (k, *X[I[k]], "".join(w for w in W for t in Q[w] if t.rstrip("*") == k)))
sz = np.array([SZ, SZ]); np.savez("l2_cam.npz", ca=c[0], cb=c[1], sz=sz); np.savez("l2f_cam.npz", ca=c[2], cb=c[3], sz=sz)
