"""Замер пикапа по двум фото с разных сторон: положение камер и точки кузова подбираются вместе (уравнивание связок). Опоры — база, радиус колеса, номерной знак,
полная длина и ширина, симметрия левого и правого. python3 pick_ph.py uaz|hil. Имя точки с «*» — та же точка на другом борту."""
import sys, numpy as np
from scipy.optimize import least_squares
K = sys.argv[1]
if K == "uaz":
    ZF, ZR, RW = 1.38, -1.62, .3745; SZ = ((1920, 1285), (1920, 1182)); L, Wd = 5.125, 1.915
    A = {"hub_f": (1122, 1022), "hub_r": (1752, 750), "dA_belt": (1232, 383), "dA_cr": (1243, 500), "dB_belt": (1467, 370), "dB_cr": (1477, 450), "dC_cr": (1665, 420), "dC_low": (1605, 690), "h_f": (1440, 418), "h_r": (1620, 392), "key": (1474, 494),
         "roof_r": (1598, 113), "bed_f": (1668, 330), "win_ft": (1345, 122), "win_fb": (1430, 118), "win_rt": (1580, 125), "ws_t": (1280, 112), "ws_t*": (745, 112), "ws_b": (1175, 372), "ws_b*": (540, 345), "hl_tip": (912, 592), "hl_ib": (588, 672), "hl_it": (600, 558), "hl_it*": (207, 515), "hl_ib*": (160, 620),
         "fog": (740, 893), "pl0": (425, 820), "pl0*": (183, 782), "pl1": (422, 905), "pl1*": (185, 855), "arch_ft": (1130, 590), "gr_b": (470, 712), "gr_b*": (195, 680), "arch_rt": (1762, 478)}
    B = {"hub_f": (115, 738), "hub_r": (770, 952), "dA_cr": (205, 455), "dB_belt": (410, 395), "dB_cr": (385, 470), "dB_low": (382, 728), "dC_cr": (608, 492), "dC_low": (545, 770), "dC_belt": (625, 400), "h_f": (352, 428), "h_r": (568, 443), "key": (351, 500), "win_rt": (655, 137),
         "bed_f": (690, 412), "bed_r": (1350, 435), "bed_r*": (1848, 408), "tl0": (1250, 557), "tl1": (1355, 555), "tl1*": (1857, 505), "tl2": (1342, 740), "tl2*": (1850, 650), "tl3": (1235, 738), "tg_b": (1342, 795), "arch_rt": (765, 612), "rb_t": (1355, 805), "rb_b": (1345, 945), "rb_t*": (1878, 700),
         "rp0": (1545, 622), "rp0*": (1735, 605), "rp1": (1545, 710), "rp1*": (1735, 680)}
    MID = {"pl0": .26, "pl1": .26, "rp0": .26, "rp1": .26}
    PH, XD, XH = .112, .905, .875
elif K == "hil":      # фото B (сзади справа) отражено по горизонтали: x = 1920 − x
    ZF, ZR, RW = 1.5425, -1.5425, .376; SZ = ((1920, 1064), (1920, 887)); L, Wd = 5.325, 1.855; PH, XD, XH = .13, .895, .86
    A = {"hub_f": (783, 833), "hub_r": (1642, 729), "dA_low": (964, 755), "dB_belt": (1238, 383), "dB_low": (1262, 714), "dC_low": (1447, 688), "hf_r": (1247, 450), "hf_f": (1172, 458), "hr_f": (1414, 428), "hr_r": (1481, 422),
         "win_frt": (1172, 203), "win_frb": (1202, 383), "win_rft": (1223, 201), "win_rfb": (1261, 377), "win_rrb": (1414, 358), "ws_t": (1003, 215), "ws_t*": (656, 206), "ws_b": (842, 392), "ws_b*": (442, 371), "tl_tip": (1844, 476), "tl_low": (1851, 514),
         "bed_lf": (1474, 700), "arch_rt": (1675, 510), "arch_ft": (842, 600), "hl_t": (671, 482), "hl_low": (621, 580), "hl_in": (366, 524), "pl0": (207.7, 717), "pl0*": (94, 703.5), "pl1": (207.7, 776.5), "pl1*": (96, 763), "emb": (165, 561), "gr_t": (315, 531), "gr_t*": (82.7, 515),
         "lg_e": (294, 767), "lg_e*": (42, 738)}
    B = {"hub_f": (1701, 614), "hub_r": (868, 653), "dA_low": (1570, 562), "dB_belt": (1294, 278), "dB_low": (1306, 569), "dC_low": (1103, 569), "hf_r": (1328, 332), "hf_f": (1398, 342.5), "hr_f": (1155, 324), "hr_r": (1078, 316),
         "win_frt": (1270, 125), "win_frb": (1320, 277.5), "win_rft": (1222, 115), "win_rfb": (1262, 269), "win_rrb": (1109, 260), "tl_tip": (580, 414), "tl_low": (558, 442), "tl_ib": (440, 441), "tl_it": (437, 275), "tl_ib*": (108, 445), "tl_it*": (106, 292), "bed_lf": (1057, 592), "arch_rt": (850, 415), "arch_ft": (1706, 430),
         "hl_t": (1750, 341), "hl_low": (1815, 412), "tg_b": (439, 478), "tg_b*": (110, 479), "rbl": (259, 297), "toy": (262, 383), "rw_t": (944, 107), "rw_b": (973, 231), "rw_b*": (649, 244)}
    B = {k: (1920 - x, y) for k, (x, y) in B.items()}
    MID = {"pl0": .18, "pl1": .18, "emb": 0., "rbl": 0., "toy": 0.}
elif K == "l2":      # L200 2019: оба снимка с левого борта, точки сняты в вырезке (250, 400)
    ZF, ZR, RW = 1.5, -1.5, .376; SZ = ((2400, 1600), (2400, 1600)); L, Wd = 5.305, 1.815; PH, XD, XH = .111, .885, .84
    A = {"hub_f": (1075, 838), "hub_r": (1743, 728), "dA_low": (1229, 748), "dB_belt": (1455, 343), "dB_low": (1486, 703), "dC_low": (1590, 712), "hf_f": (1411, 430), "hf_r": (1470, 428), "hr_f": (1594, 411), "hr_r": (1644, 410),
         "win_frt": (1364, 150), "win_frb": (1420, 338), "win_rft": (1398, 153), "win_rfb": (1465, 336), "win_rrt": (1530, 178), "win_rrb": (1583, 292), "ws_t": (1224, 148), "ws_b": (1146, 318), "ws_b*": (552, 365), "ws_t*": (750, 205),
         "hl_in": (624, 508), "hl_tip": (950, 408), "hl_low": (918, 450), "fog_t": (858, 533), "fog_b": (870, 682), "fog_i": (750, 543), "pl0*": (210, 592), "pl0": (447, 580), "pl1": (448, 643), "pl1*": (214, 655),
         "arch_ft": (1095, 522), "arch_rt": (1752, 490), "tl_ft": (1877, 376), "tl_fb": (1917, 520), "bed_f": (1642, 315), "fl1_a": (1684, 384), "fl1_b": (1736, 455), "fl2_a": (1773, 395), "st_f": (1230, 845), "st_r": (1682, 745)}
    B = {"hub_f": (93, 536), "hub_r": (768, 786), "dA_low": (205, 543), "dB_belt": (463, 262), "dB_low": (412, 592), "dC_low": (572, 625), "hf_f": (356, 333), "hf_r": (413, 336), "hr_f": (582, 348), "hr_r": (657, 355),
         "win_frt": (528, 89), "win_frb": (446, 255), "win_rft": (570, 88), "win_rfb": (499, 256), "win_rrt": (766, 103), "win_rrb": (703, 222), "tl_ft": (1296, 393), "tl_fb": (1310, 655), "tl_it": (1448, 410), "tl_it*": (1867, 455),
         "tl_ib": (1437, 668), "tl_ib*": (1857, 650), "tg_t": (1420, 350), "tg_t*": (1855, 403), "tg_b": (1437, 712), "tg_b*": (1850, 685), "arch_rt": (800, 481), "arch_ft": (95, 343), "bed_f": (755, 254),
         "fl1_a": (738, 338), "fl1_b": (766, 433), "fl2_a": (925, 376), "st_f": (152, 583), "st_r": (605, 742)}
    A = {k: (x + 250, y + 400) for k, (x, y) in A.items()}; B = {k: (x + 250, y + 400) for k, (x, y) in B.items()}; MID = {"pl0": .26, "pl1": .26}
N = sorted({k.rstrip("*") for k in list(A) + list(B)}); I = {k: i for i, k in enumerate(N)}
def cam(p, P, sz):      # фокус, повороты, центр
    f = np.exp(p[0]) * 1000; C = p[4:7]; cy, sy, cp, sp, cr, sr = np.cos(p[1]), np.sin(p[1]), np.cos(p[2]), np.sin(p[2]), np.cos(p[3]), np.sin(p[3])
    fw = np.array([sy * cp, sp, cy * cp]); r = np.cross(fw, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, fw); r, u = cr * r + sr * u, -sr * r + cr * u; q = P - C; d = q @ fw; return np.stack([sz[0] / 2 + f * (q @ r) / d, sz[1] / 2 - f * (q @ u) / d], -1), d
X0 = np.zeros((len(N), 3))
g0 = {"hub_f": (.86, RW, ZF), "hub_r": (.86, RW, ZR), "hf": (.9, .97, .1), "hr": (.9, .98, -.8), "win_f": (.75, 1.5, 0.), "win_r": (.75, 1.5, -.5), "tl": (.8, 1., -2.7), "ws": (.6, 1.4, .6), "emb": (0., .95, 2.5), "gr_t": (.45, 1., 2.4), "lg": (.5, .6, 2.5), "rbl": (0., 1.05, -2.75), "toy": (0., .9, -2.77), "rw": (.6, 1.4, -1.25), "tg_b": (.7, .65, -2.7), "bed_l": (.9, .5, -1.1), "dA": (.93, 1.0, .75), "dB": (.93, 1., -.25), "dC": (.93, 1., -1.1), "h_f": (.93, 1.05, -.05), "h_r": (.93, 1.05, -.95), "key": (.93, .95, -.1), "roof": (.6, 1.85, -1.2), "bed_f": (.9, 1.25, -1.3), "bed_r": (.85, 1.25, -2.8), "win": (.7, 1.75, -.4), "ws_t": (.6, 1.75, .1), "ws_b": (.7, 1.2, .8),
      "hl": (.75, .95, 2.0), "fog": (.65, .6, 2.1), "pl": (.26, .62, 2.25), "arch_f": (.95, .85, ZF), "arch_r": (.95, .85, ZR), "bump": (.9, .75, 2.), "gr": (.35, .75, 2.2), "tl": (.85, 1., -2.8), "tg": (.8, .6, -2.85), "rb": (.9, .6, -2.8), "rp": (.26, .85, -2.88)}
for k in N:
    for h, v in g0.items():
        if k.startswith(h): X0[I[k]] = v
def unpack(v): return v[:7], v[7:14], v[14:].reshape(-1, 3)
def res(v, full=False):
    ca, cb, X = unpack(v); R = []; E = {}
    for c, Q, sz, t in ((ca, A, SZ[0], "A"), (cb, B, SZ[1], "B")):
        P = np.array([X[I[k.rstrip("*")]] * ([-1, 1, 1] if k.endswith("*") else [1, 1, 1]) for k in Q]); uv, d = cam(c, P, sz); e = uv - np.array(list(Q.values()), float); R.append((e / 4.).ravel()); R.append(np.minimum(d - .5, 0) * 100)
        for k, x in zip(Q, e): E[t + ":" + k] = x
    pr = lambda k, j, val, s: R.append(np.array([(X[I[k], j] - val) / s])) if k in I else None
    for k, z in (("hub_f", ZF), ("hub_r", ZR)): pr(k, 0, XH, .03); pr(k, 1, RW, .006); pr(k, 2, z, .004)
    for k, h in MID.items(): pr(k, 0, h, .001)
    for a, b in (("pl0", "pl1"), ("rp0", "rp1")): R.append(np.array([(np.linalg.norm(X[I[a]] - X[I[b]]) - PH) / .004])) if a in I else None
    for k in N:      # борт почти плоский: слабая связь по ширине
        if k[:2] in ("dA", "dB", "dC", "hf", "hr") or k in ("h_f", "h_r", "key", "bed_f"): pr(k, 0, XD, .025)
        if k.startswith("arch"): pr(k, 0, Wd / 2 - .005, .015)
        if k == "arch_ft": pr(k, 2, ZF, .01)
        if k == "arch_rt": pr(k, 2, ZR, .01)
        if len([1 for Q in (A, B) for q in Q if q.rstrip("*") == k]) < 2: R.append((X[I[k]] - X0[I[k]]) / .35)
    r = np.concatenate(R); return (r, E, X) if full else r
import itertools
best = None
for fa, fb, ya, yb in ((2.2, 2.2, 215, -30),):
    a = np.radians(ya); ca = np.array([np.log(fa), a, -.08, 0, *(-np.array([np.sin(a), 0, np.cos(a)]) * 6 + [0, 1.6, .4])]); a = np.radians(yb + 0); cb = np.array([np.log(fb), a, -.08, 0, *(-np.array([np.sin(a), 0, np.cos(a)]) * 6 + [0, 1.6, -.8])])
    try: s = least_squares(res, np.concatenate([ca, cb, X0.ravel()]), loss="soft_l1", x_scale="jac", max_nfev=900)
    except Exception as ex: continue
    if best is None or s.cost < best.cost: best = s; print("цена", round(s.cost, 1), "f", np.exp(s.x[[0, 7]]).round(2), "камеры", s.x[4:7].round(2), s.x[11:14].round(2), flush=True)
r, E, X = res(best.x, True); ca, cb, _ = unpack(best.x)
print("невязка, точек:", round(float(np.mean([np.hypot(*e) for e in E.values()])), 1), "хуже 10:", {k: tuple(e.round(0)) for k, e in E.items() if np.hypot(*e) > 10})
for k in N: print("%-9s x %6.3f  y %6.3f  z %6.3f  %s" % (k, *X[I[k]], "".join(t for t, Q in (("A", A), ("B", B)) if any(q.rstrip("*") == k for q in Q)) + ("*" if k + "*" in A or k + "*" in B else "")))
np.savez(K + "_cam.npz", ca=ca, cb=cb, sz=np.array(SZ))
