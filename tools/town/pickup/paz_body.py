"""ПАЗ-32053: борта, крыша, корма, двери, колёсные ниши, зеркала и внутренняя обшивка. Места окон, дверей и лючков сняты с фото гомографией (paz_ph.py, таблица docs/measure/paz32053.md),
сечение борта и крыши общее с маской (paz_front.py). python3 paz_body.py <body.glb>. Оси игры: x — влево, y — вверх, z — вперёд."""
import sys, numpy as np
from body_lib import *
import mesh_lib as ml
K = ml.Kit()
def nd(n): node(n); K.at(); K.N[n] = CUR[0]; K.cur = CUR[0]
ZC, ZB, YB, YG = 2.4965, -3.420, .66, 2.735      # шов с маской, шов с кормой, верх чёрного низа, водосток
YS = [.30, .42, .6, .8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.4, 2.6, 2.70, 2.75, 2.794, 2.832, 2.855, 2.878, 2.897, 2.917, 2.929, 2.934, 2.9365]
XL = [1.169, 1.171, 1.174, 1.179, 1.183, 1.187, 1.189, 1.188, 1.180, 1.171, 1.161, 1.150, 1.142, 1.134, 1.118, 1.092, 1.046, 1.0, .905, .80, .60, .40, .20, .10]
XR = [1.169, 1.171, 1.176, 1.186, 1.194, 1.201, 1.202, 1.198, 1.187, 1.178, 1.169, 1.157, 1.142, 1.132, 1.114, 1.090, 1.046, 1.0, .905, .80, .60, .40, .20, .10]
Y = np.arange(.30, 2.9365, .0004); PR = {}
for g, X in ((1, XL), (-1, XR)):      # профиль борта и крыши: (x, y) по длине дуги
    x = pchip(YS, X, Y); C = np.concatenate([np.c_[x, Y], [[0., 2.9372]]]); q = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(C, axis=0).T))]); PR[g] = (q, C[:, 0], C[:, 1])
def ty(g, y): return np.interp(y, PR[g][2][:-1], PR[g][0][:-1])      # высота → длина дуги
def side(g):
    q, X, W = PR[g]
    def f(s, t): s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float)); return np.stack([g * np.interp(t, q, X), np.interp(t, q, W), -g * s], -1)
    return f
LS, RS = side(1), side(-1); FM = {1: LS, -1: RS}
def box_(g, z0, z1, y0, y1, r=.05, st=.012):      # прямоугольник на борту: z0 < z1
    s = sorted((-g * z0, -g * z1)); return rr(s[0], ty(g, y0), s[1], ty(g, y1), r, st)
def poly(g, P, st=.012):      # контур [(z, y)] → координаты листа, против часовой
    P = np.array(P, float); L = np.c_[-g * P[:, 0], ty(g, P[:, 1])]; a = np.sum(L[:, 0] * np.roll(L[:, 1], -1) - np.roll(L[:, 0], -1) * L[:, 1]); return dens(L if a > 0 else L[::-1], st)
def arc(c, r, a0, a1, n=48): a = np.radians(np.linspace(a0, a1, n)); return [(c[0] + r * np.cos(q), c[1] + r * np.sin(q)) for q in a]
# ------------------------------------------------------------ корма: борт поджимается на 10°, угол, лицо с наклоном вперёд
ZRY = [.30, .42, .8, 1.0, 1.3, 1.6, 2.0, 2.4, 2.6, 2.70, 2.75, 2.794, 2.832, 2.855, 2.878, 2.897, 2.917, 2.929, 2.934, 2.9365]
ZRZ = [-3.862, -3.870, -3.885, -3.885, -3.873, -3.855, -3.825, -3.790, -3.772, -3.760, -3.750, -3.735, -3.712, -3.690, -3.660, -3.620, -3.560, -3.500, -3.465, -3.440]
YR = np.arange(.30, 2.9365, .0008); ZR = pchip(ZRY, ZRZ, YR); xl, xr = pchip(YS, XL, YR), pchip(YS, XR, YR); TR = np.concatenate([[0], np.cumsum(np.maximum(np.hypot(np.diff(YR), np.diff(ZR)), np.hypot(np.diff(YR), np.diff(xl))))]); RT = np.arange(0, TR[-1], .004); RY = np.interp(RT, TR, YR)
def row(y):
    o = []
    for X, sg in ((np.interp(y, YR, xr), -1), (np.interp(y, YR, xl), 1)):      # s > 0 — правый борт (x < 0)
        z0 = np.interp(y, YR, ZR); D = ZB - z0; k = np.clip(D / .33, .05, 1); a, b = min(.080 * k, .3 * X), min(.105 * k, .45 * D); tp = .062 * k; th = np.arctan2(1., tp / max(D - b, 1e-3)); U1 = X - tp - a * np.sin(th); w = np.linspace(0, th, 60); c = .022 * (X / 1.19) ** 2
        u = np.concatenate([np.linspace(0, U1, 160, endpoint=False), U1 + a * np.sin(w), [X, X]]); z = np.concatenate([z0 - c + c * (np.linspace(0, U1, 160, endpoint=False) / U1) ** 2, z0 + b * (1 - np.cos(w)), [ZB, ZB + .10]]); s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(u), np.diff(z)))]); o.append((s, u * sg, z, s[-2]))
    return o
ROW = [row(y) for y in RY]; LAM = np.array([[r[0][3], r[1][3]] for r in ROW]); UC = np.array([[r[0][0][219], r[1][0][219]] for r in ROW])
def lam(t, sd): return np.interp(t, RT, LAM[:, 0 if sd > 0 else 1])
def tr(y): return np.interp(y, YR, TR)
def rear(s, t):
    s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float)); sh = s.shape; s, t = s.ravel(), t.ravel(); f = np.clip(t / .004, 0, len(RT) - 1.001); i0 = f.astype(int); w = f - i0; o = np.zeros((len(s), 3))
    for k in (0, 1):
        ii = i0 + k; ww = w if k else 1 - w
        for i in np.unique(ii):
            q = np.nonzero(ii == i)[0]
            for sd, h in ((1, 0), (-1, 1)):
                j = q[s[q] >= 0] if sd > 0 else q[s[q] < 0]
                if len(j): S, U, Z, _ = ROW[i][h]; a = np.abs(s[j]); o[j, 0] += ww[j] * np.interp(a, S, U); o[j, 1] += ww[j] * RY[i]; o[j, 2] += ww[j] * np.interp(a, S, Z)
    return o.reshape(sh + (3,))
# ------------------------------------------------------------ окна и двери (z, y), м
AF, AR, RA, YA = 1.797, -1.800, .560, .475      # колёсные арки: центры, радиус, высота центра
W0, W1 = 1.665, 2.672                            # низ и верх проёмов окон
WIN = {1: [(.39, 1.59, 0), (-.82, .32, 1), (-2.06, -.90, 1), (-3.28, -2.14, 0)], -1: [(1.345, 2.440, 0), (1.005, 1.265, 0), (-1.22, -.03, 1), (-2.52, -1.30, 1)]}
DZ0, DZ1, DY0, DY1 = .138, .944, .455, 2.575      # проём пассажирской двери: по ступеням салона
GSK = [(-.034, .001), (-.034, .0065), (-.030, .0095), (-.0215, .0110), (-.0195, .0085), (-.0165, .0085), (-.0145, .0118), (-.004, .0126), (.006, .0110), (.0105, .0075), (.0125, .0025), (.0125, 0.), (0., -.006), (-.020, -.010)]
GS2 = [(a * .72, h * .8) for a, h in GSK]
drv = [(2.468, .995), (2.468, 2.545), (1.622, 2.545), (1.622, 1.205), (1.745, 1.205)] + [(z, y) for z, y in ((1.80, 1.185), (1.86, 1.135), (1.93, 1.080), (2.01, 1.035), (2.10, 1.005), (2.18, .995))]      # дверь водителя обходит арку
def rnd(g, P, R, st=.012):      # контур с радиусами в углах
    L = np.array([(-g * z, float(ty(g, y)), 0.) for z, y in P]); Q = ml.bend_loop([tuple(p) for p in L], R, 8)[:, :2]; a = np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1]); return dens(Q if a > 0 else Q[::-1], st)
DRV = rnd(1, drv, [.05, .075, .075, .05, .06] + [.0] * 5 + [.0]); PAS = box_(-1, DZ0, DZ1, DY0, DY1, .012); EMG_ = (-3.360, -2.640, .405, 2.545); EMG = rnd(-1, [(EMG_[0], YB + .003), (EMG_[0], EMG_[3]), (EMG_[1], EMG_[3]), (EMG_[1], YB + .003)], [.0, .05, .05, .0])
def arch(z, up=True): return arc((z, YA), RA, np.degrees(np.arcsin((YB - YA) / RA)), 180 - np.degrees(np.arcsin((YB - YA) / RA)), 60)
nd("shell")
HL = {1: [(.205, .780, .515, 1.062)], -1: [(-.770, -.245, .515, 1.062), (-1.215, -.785, .515, 1.062)]}      # лючки: аккумулятор и бак слева, отопитель справа
def lid(g, q, m="body"):      # лючок: белый верх и чёрный низ одной крышкой, петли и замок
    z0, z1, y0, y1 = q; fm = off(-.0008, FM[g]); patch(m, box_(g, z0, z1, YB + .0004, y1, (.001, .001, .012, .012)), fm=fm, st=.03, fl=.010); patch("bumper", box_(g, z0, z1, y0, YB - .0004, (.012, .012, .001, .001)), fm=fm, st=.03, fl=.010)
    for z in (z0 + .09, z1 - .09): p = FM[g](np.array([-g * z]), np.array([ty(g, y1 + .006)]))[0]; K.cyl("body", p + [0, 0, -.030], p + [0, 0, .030], .0055, 14); [K.rbox("body", p + [g * .001, dy, 0], (.0035, .022, .050), .001) for dy in (-.013, .013)]
    p = FM[g](np.array([-g * (z0 + z1) / 2]), np.array([ty(g, y0 + .045)]))[0]; K.lathe("bright", [(0, 0), (.014, 0), (.014, .002), (.011, .0035), (0, .0035)], p, (g, 0, 0), 24); K.rbox("black", p + [g * .0036, 0, 0], (.0006, .009, .0025), .0002)
for g in (1, -1):
    fm = FM[g]; H = []; ar1, ar2 = arch(AF), arch(AR); e0, e1 = ZB + .0025, ZC - .0025
    out = [(e0, YB)] + [(z, y) for z, y in ar2[::-1]] + ([] if g > 0 else [(DZ0 - .004, YB), (DZ0 - .004, DY1 + .004), (DZ1 + .004, DY1 + .004), (DZ1 + .004, YB)]) + [(z, y) for z, y in ar1[::-1]] + [(e1, YB), (e1, YG), (e0, YG)]
    if g < 0: out = [(e0, YB), (EMG_[0] - .0045, YB), (EMG_[0] - .0045, EMG_[3] - .045), (EMG_[0] + .0095, EMG_[3] - .009), (EMG_[0] + .05, EMG_[3] + .0045), (EMG_[1] - .05, EMG_[3] + .0045), (EMG_[1] - .0095, EMG_[3] - .009), (EMG_[1] + .0045, EMG_[3] - .045), (EMG_[1] + .0045, YB)] + out[1:]
    H += [box_(g, a, b, W0, W1, .062 if b - a > .5 else .050) for a, b, _ in WIN[g]]; WH = [shrink(L, .004) for L in H]; hl = [box_(g, z0 - .003, z1 + .003, YB + .0004, y1 + .003, (.001, .001, .014, .014)) for z0, z1, y0, y1 in HL[g]]
    ex = [gap(DRV, .005)] if g > 0 else []; LOU = box_(-1, 1.572, 2.440, 1.128, 1.592, .016)
    if g < 0: ex.append(gap(LOU, .003))
    # лючки доходят до чёрного низа: вырез сливается с нижней кромкой
    def notch(P):
        P = list(P); o = []
        for i, p in enumerate(P):
            o.append(p); n = P[(i + 1) % len(P)]
            if abs(p[1] - YB) < 1e-9 and abs(n[1] - YB) < 1e-9 and n[0] > p[0]:
                for z0, z1, y0, y1 in sorted(HL[g]):
                    if p[0] < z0 - .004 and n[0] > z1 + .004: o += [(z0 - .003, YB), (z0 - .003, y1 + .003), (z1 + .003, y1 + .003), (z1 + .003, YB)]
        return o
    O = poly(g, notch(out)); patch("body", O, WH + ex, fm=fm, st=.030, fl=.010, flh=.022)
    # чёрный низ бортов
    yb = .385; a_ = lambda z, y: [(z, y)]; dx = lambda y: np.sqrt(RA ** 2 - (YA - y) ** 2) if y < YA else np.sqrt(RA ** 2 - (y - YA) ** 2)
    al = lambda zc, sg: [(zc + sg * dx(y), y) for y in np.linspace(yb, YB, 10)]
    seg = [[(ZC - .0025, .480), (ZC - .0025, YB)] + [(AF + dx(y), y) for y in np.linspace(YB, .480, 8)]]
    mid0, mid1 = al(AR, 1), al(AF, -1)
    if g > 0: seg.append(mid0 + mid1[::-1])
    else: seg += [mid0 + [(DZ0 - .004, YB), (DZ0 - .004, yb)], [(DZ1 + .004, yb), (DZ1 + .004, YB)] + mid1[::-1], [(DZ0 - .004, yb), (DZ1 + .004, yb), (DZ1 + .004, DY0 - .004), (DZ0 - .004, DY0 - .004)]]
    re_ = al(AR, -1); seg.append([(ZB + .0025, yb + .015), (ZB + .0025, YB)] + re_[::-1] if g > 0 else [(EMG_[1] + .0045, yb + .015), (EMG_[1] + .0045, YB)] + re_[::-1])
    if g < 0: seg.append([(ZB + .0025, yb + .015), (ZB + .0025, YB), (EMG_[0] - .0045, YB), (EMG_[0] - .0045, yb + .015)])
    for P in seg:
        P = [(z, y) for z, y in P]; lo, hi = min(p[0] for p in P), max(p[0] for p in P); hh = [box_(g, z0 - .003, z1 + .003, y0 - .003, YB - .002, (.014, .014, .001, .001)) for z0, z1, y0, y1 in HL[g] if lo < z0 and hi > z1]; L = poly(g, P); k = np.linalg.norm(L - np.roll(L, 1, 0), axis=1) > 1e-4; patch("bumper", L[k], hh, fm=fm, st=.030, fl=.012, flh=.012)
    for q in HL[g]: lid(g, q)
    for z0, z1, y0, y1 in HL[g]: patch("black", box_(g, z0 - .01, z1 + .01, y0 - .01, y1 + .01, .01), fm=off(-.018, fm), st=.05, fl=0)
    # накладки арок: чёрный пластик с отбортовкой
    for zc in (AF, AR):
        A = arc((zc, YA), RA, -4, 184, 90); L = np.array([(-g * z, ty(g, y)) for z, y in A]); L = L if g > 0 else L[::-1]; L = L[::-1]; q = fm(L[:, 0], L[:, 1]); mm = frame(L, fm, False)[2]; ce = np.array([0, YA, zc]); sg = np.sign(((q - ce) * mm * [0, 1, 1]).sum(1).mean())
        sweep("trimp", L, [(sg * a, h) for a, h in ((-.004, -.030), (-.004, .012), (.004, .021), (.020, .024), (.034, .019), (.041, .009), (.043, .000), (.030, -.001), (.004, -.002), (.002, -.030))], fm=fm, closed=False)
    # окна: резина, стёкла, форточки
    for (a, b, v), L in zip(WIN[g], H):
        sweep("rubber", L, GSK, fm=fm)
        if not v: patch("glass", shrink(L, .024), fm=off(-.0005, fm), st=.10, fl=0); continue
        yt = 2.325; zm = (a + b) / 2; patch("glass", box_(g, a + .024, b - .024, W0 + .024, yt, (.040, .040, .001, .001)), fm=off(-.0015, fm), st=.12, fl=0)
        patch("glass", box_(g, a + .024, zm + .012, yt, W1 - .024, (.001, .001, .040, .040) if g > 0 else (.001,) * 2 + (.040, .040)), fm=off(-.0040, fm), st=.12, fl=0); patch("glass", box_(g, zm - .012, b - .024, yt, W1 - .024, (.001, .001, .040, .040)), fm=off(-.0120, fm), st=.12, fl=0)
        ln = lambda P: np.array([(-g * z, ty(g, y)) for z, y in P]); bar = lambda P, w, h, d=.0: sweep("alum", ln(P), [(-w, -.016 + d), (w, -.016 + d), (w, h - .002 + d), (w - .002, h + d), (-w + .002, h + d), (-w, h - .002 + d)], fm=fm, closed=False)
        zz = np.linspace(a + .010, b - .010, 12); bar([(z, yt) for z in zz], .0125, .0095); bar([(z, yt + .030) for z in np.linspace(a + .022, b - .022, 12)], .004, .004); bar([(z, W1 - .022) for z in np.linspace(a + .040, b - .040, 12)], .009, .006)
        yy = np.linspace(yt + .010, W1 - .018, 8); bar([(zm, y) for y in yy], .0110, .0060); bar([(zm - .012, y) for y in yy], .0060, -.0060); [bar([(z, y) for y in np.linspace(yt + .01, W1 - .045, 7)], .0070, .0050) for z in (a + .020, b - .020)]
        for z in (zm + .045, zm - .045): p = fm(np.array([-g * z]), np.array([ty(g, yt + .13)]))[0]; K.rbox("black", p + [g * .003, 0, 0], (.012, .060, .016), .004)
    # водосток, шов с маской, крепёж низа
    zz = np.arange(ZB, ZC, .05); zz = np.append(zz, ZC); sweep("body", np.array([(-g * z, ty(g, YG)) for z in (zz if g < 0 else zz[::-1])]), [(-.011, -.002), (.004, -.002), (.0055, .012), (.0055, .024), (.0035, .024), (.0010, .013), (-.006, .006), (-.011, .001)] if True else [], fm=fm, closed=False)
    for z in (ZB, ZC): yy = np.linspace(.50, YG, 40); sweep("rubber", np.array([(-g * z, ty(g, y)) for y in yy]), [(-.012, -.012), (.012, -.012), (.012, -.0035), (-.012, -.0035)], fm=fm, closed=False)
    # фонари и повторители: корпус, рифлёное стекло
    for z, y, w, h in [(1.064, .982, .100, .044), (1.030, .610, .090, .042), (-1.440 + (.62 if False else 0) - (0 if g < 0 else 0), .700, .070, .040)] if True else []:
        if abs(z - AR) < RA + .06 and abs(y - YA) < .3: z = AR + RA + .085
        rn = lambda s, t: .021 + .0009 * np.cos(2 * np.pi * np.asarray(s) / .0075) + 0 * np.asarray(t); patch("black", box_(g, z - w / 2 - .007, z + w / 2 + .007, y - h / 2 - .006, y + h / 2 + .006, .008, .006), fm=off(.008, fm), st=.02, fl=.008); patch("olens", box_(g, z - w / 2, z + w / 2, y - h / 2, y + h / 2, .006, .006), fm=off(rn, fm), st=.0022, fl=.014)
# ------------------------------------------------------------ правый борт: жалюзи моторного отсека, молдинг, аварийная дверь
fm = RS; SL = [box_(-1, 1.655 + i * .0315, 1.655 + i * .0315 + .015, 1.180, 1.540, .007, .006) for i in range(17)]
def lou(s, t):      # каждая щель прикрыта выштампованной губой
    z = np.asarray(s, float); y = np.interp(t, PR[-1][0], PR[-1][2]); u = (z - 1.655) / .0315; f = u - np.floor(u); w = np.clip((y - 1.172) / .012, 0, 1) * np.clip((1.548 - y) / .012, 0, 1) * ((u > -.35) & (u < 17.0)); return .0062 * w * np.clip((f - .50) / .42, 0, 1) ** 1.5 + .0006
patch("body", LOU, SL, fm=off(lou, fm), st=.0052, fl=.012, flh=.012); patch("black", gap(LOU, .008), fm=off(-.030, fm), st=.06, fl=0)
for z in (1.60, 2.41): p = RS(np.array([z]), np.array([ty(-1, 1.36)]))[0]; K.lathe("bright", [(0, 0), (.0105, 0), (.0105, .002), (.008, .003), (0, .003)], p - [.0006, 0, 0], (-1, 0, 0), 20); K.rbox("black", p - [.0040, 0, 0], (.0006, .002, .012), .0002)
MLD = [(-.015, 0), (.015, 0), (.0135, .0085), (.0095, .0115), (.0065, .0115), (.0050, .0095), (-.0050, .0095), (-.0065, .0115), (-.0095, .0115), (-.0135, .0085)]
for a, b in ((DZ1 + .03, 2.480), (-2.560, DZ0 - .03), (EMG_[0] + .02, EMG_[1] - .02)): z = np.linspace(a, b, max(6, int((b - a) / .06))); sweep("trimp", np.c_[z, np.full(len(z), ty(-1, 1.098))], MLD, fm=RS, closed=False)
patch("bumper", box_(-1, 1.012, 1.182, 1.502, 1.526, .010, .006), fm=off(.0045, RS), st=.02, fl=.0045); [patch("black", box_(-1, 1.024 + i * .030, 1.024 + i * .030 + .022, 1.509, 1.519, .004, .004), fm=off(.0048, RS), st=.02, fl=0) for i in range(5)]
EWN = box_(-1, -3.225, -2.775, W0 + .015, 2.405, .062); patch("body", EMG, [shrink(EWN, .004)], fm=off(.0010, RS), st=.030, fl=.014, flh=.022); sweep("rubber", EWN, GSK, fm=off(.0010, RS)); patch("glass", shrink(EWN, .024), fm=off(.0005, RS), st=.1, fl=0)
patch("bumper", rnd(-1, [(EMG_[0], EMG_[2]), (EMG_[0], YB + .0022), (EMG_[1], YB + .0022), (EMG_[1], EMG_[2])], [.02, .0, .0, .02]), fm=off(.0010, RS), st=.030, fl=.014); L = gap(EMG, .003); sweep("rubber", np.array([(z, ty(-1, y)) for y in np.linspace(.41, 2.50, 40) for z in (EMG_[0] - .002,)]), [(-.006, -.014), (.006, -.014), (.006, -.006), (-.006, -.006)], fm=RS, closed=False); sweep("rubber", np.array([(EMG_[1] + .002, ty(-1, y)) for y in np.linspace(.41, 2.50, 40)]), [(-.006, -.014), (.006, -.014), (.006, -.006), (-.006, -.006)], fm=RS, closed=False)
def handle(g, z, y, d, node_fm):      # ручка-рычаг в штампованной чашке, под ней замок
    p = node_fm(np.array([-g * z]), np.array([ty(g, y)]))[0]; K.rbox("black", p + [g * .003, 0, 0], (.008, .042, .165), .012); K.rbox("black", p + [g * .024, .002, d * .012], (.014, .022, .150), .006); K.rbox("black", p + [g * .014, .002, d * .068], (.024, .024, .024), .006)
    q = p + [0, -.105, d * .062]; K.lathe("bright", [(0, 0), (.0135, 0), (.0135, .0025), (.0105, .004), (0, .004)], q, (g, 0, 0), 24); K.rbox("black", q + [g * .0042, 0, 0], (.0006, .009, .0022), .0002)
handle(-1, -3.225, 1.530, -1, RS)
for z in (-2.640,):
    for y in (2.42, 1.95, .80): p = RS(np.array([z]), np.array([ty(-1, y)]))[0]; K.cyl("body", p + [-.008, -.045, 0], p + [-.008, .045, 0], .0085, 18, ch=.002)
# ------------------------------------------------------------ крыша: поперечные выштамповки, люки
def roof(s, t):
    t = np.asarray(t, float); T1, T2 = PR[1][0][-1], PR[-1][0][-1]; s, t = np.broadcast_arrays(np.asarray(s, float), t); l = t <= T1; o = np.where(l[..., None], LS(s, np.minimum(t, T1)), 0.); r = RS(-s, np.clip(T1 + T2 - t, 0, T2)); o = np.where(l[..., None], o, r)
    z = -s; u = (z + 3.17) / .4985; d = np.abs(u - np.round(u)) * .4985; e = np.clip((1.085 - np.abs(o[..., 0])) / .05, 0, 1); o = o.copy(); o[..., 1] += .0085 * np.exp(-(d / .024) ** 2) * e * e * (3 - 2 * e); return o
t0, t1 = ty(1, YG), PR[1][0][-1] + PR[-1][0][-1] - ty(-1, YG); u = (np.arange(-3.44, 2.51, .5) + 3.17); zs = np.unique(np.concatenate([np.arange(ZB, ZC, .045), [ZC]] + [-3.17 + i * .4985 + np.linspace(-.07, .07, 15) for i in range(12)]).round(4)); zs = zs[(zs >= ZB) & (zs <= ZC)]
grid("body", roof, -zs[::-1], np.concatenate([np.linspace(t0, t0 + .36, 46), np.linspace(t0 + .36, t1 - .36, 40)[1:-1], np.linspace(t1 - .36, t1, 46)]))
grid("body", off(-.0032, roof), -np.linspace(ZC - .01, 2.60, 8)[::-1], np.linspace(PR[1][0][-1] - .42, PR[1][0][-1] + .42, 30))      # под верхней кромкой маски: щели на крыше нет
def hatch(z):      # вентиляционный люк: юбка, купольная крышка с крестовиной, ручка-подъёмник закрыта
    w, l, y0 = .435, .385, 2.930; a = np.linspace(0, 2 * np.pi, 96, endpoint=False); n = 7.; e = np.stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** (2 / n), np.sign(np.sin(a)) * np.abs(np.sin(a)) ** (2 / n)], 1)
    P = [(1.00, -.040), (1.00, .018), (1.015, .020), (1.030, .016), (1.045, .020), (1.050, .034), (1.045, .046), (1.025, .055), (.98, .0615), (.90, .068), (.75, .0755), (.55, .081), (.30, .0845), (.10, .0855), (0, .0856)]
    V = np.stack([np.stack([e[:, 0] * w * k, np.full(96, y0 + h), z + e[:, 1] * l * k], 1) for k, h in P]); rb = np.array([k for k, _ in P]); X_, Z_ = V[..., 0], V[..., 2] - z; rid = .006 * (np.exp(-((np.abs(X_) - .15) / .012) ** 2) + np.exp(-((np.abs(Z_)) / .012) ** 2)) * np.clip((.88 - rb[:, None]) / .1, 0, 1); V[..., 1] += rid; K.surf("hatch", V, False, True, out=(0, 2.5, z))
    for sx in (-1, 1): K.rbox("black", (sx * .455, y0 + .010, z), (.030, .030, .180), .008)
for z in (.63, -.4625, -1.555): hatch(z)
# ------------------------------------------------------------ корма
tg = tr(YG); tb = tr(.40); yy = np.linspace(tb, RT[-2], 230)
def edge(sd, d=.0025): return [(sd * (lam(t, sd) - d), t) for t in yy]
def flat_x(x, y, sd): return sd * abs(x)      # лицо кормы почти плоское: s ≈ x
OUT = dens(np.array([(-lam(tb, -1) + .0025, tb), (lam(tb, 1) - .0025, tb)] + edge(1)[1:] + edge(-1)[::-1][:-1]), .014); sq = lambda x0, x1, y0, y1, r=.02, st=.012: rr(x0, tr(y0), x1, tr(y1), r, st)
RW = sq(-.985, .985, 1.625, 2.615, .085); TG = sq(-.520, .520, .985, 1.520, .022); LMP = [sq(.655, 1.012, .765, .975, .014), sq(-1.012, -.655, .765, .975, .014)]
def ribs(sd):      # выштамповки на угловой стойке: семь коротких рёбер с острой нижней кромкой
    e = lambda t: lam(t, sd); s1 = lam(tr(2.2), sd) - .030; s0 = s1 - .125; L = rr(s0, tr(1.850), s1, tr(2.560), .006, .010) if sd > 0 else rr(-s1, tr(1.850), -s0, tr(2.560), .006, .010)
    def h(s, t):
        y = np.interp(t, TR, YR); v = (y - 1.880) / .094; f = v - np.floor(v); on = (v > 0) & (v < 7); a = np.abs(np.asarray(s, float)); w = np.clip((a - s0 - .010) / .016, 0, 1) * np.clip((s1 - .010 - a) / .016, 0, 1); w = w * w * (3 - 2 * w); return on * w * .0085 * np.clip(f / .10, 0, 1) * np.clip((.62 - f) / .52, 0, 1) ** 1.2
    return L, h
RB = [ribs(1), ribs(-1)]
patch("body", OUT, [shrink(RW, .004), gap(TG, .003)] + LMP + [q[0] for q in RB], fm=rear, st=.030, fl=.010, flh=.022)
for L, h in RB: patch("body", L, fm=off(h, rear), st=.0042, fl=0)
sweep("rubber", RW, GSK, fm=rear); patch("glass", shrink(RW, .024), fm=off(-.0005, rear), st=.08, fl=0)
GR = sq(-.085, .085, 1.004, 1.048, .016, .008); patch("body", TG, [GR], fm=off(.0012, rear), st=.040, fl=.014, flh=.026); patch("black", gap(GR, .004), fm=off(-.026, rear), st=.03, fl=0); patch("black", gap(TG, .008), fm=off(-.030, rear), st=.10, fl=0); rp = lambda x, y: rear(np.array([-x]), np.array([tr(y)]))[0]
for x in (-.360, .360):      # петли крышки
    p = rp(x, 1.526); K.cyl("black", p + [-.040, 0, -.008], p + [.040, 0, -.008], .0085, 18, ch=.002); [K.rbox("black", p + [0, dy, -.004], (.060, .044, .005), .0015) for dy in (-.026, .026)]; [K.bolt(p + [dx, dy, -.0065], (0, 0, -1), .0052, "bright", True, False) for dx in (-.018, .018) for dy in (-.032, .032)]
for L, sd in zip(LMP, (1, -1)):      # задние фонари: чёрная ниша, красное, белое и оранжевое рифлёные стёкла
    patch("bumper", shrink(L, .001), fm=off(-.024, rear), st=.05, fl=0); sweep("bumper", shrink(L, .004), [(-.004, -.026), (.005, -.026), (.005, .0035), (.002, .0050), (-.004, .0030)], fm=rear)
    for m, a, b in (("rlens", .682, .782), ("wlens", .787, .872), ("olens", .877, .985)): q = rr(a, tr(.800), b, tr(.940), .006, .006); q = q if sd > 0 else (q * [-1, 1])[::-1]; patch(m, q, fm=off(lambda s, t: .004 + .0010 * np.cos(2 * np.pi * np.asarray(s) / .0080) + 0 * np.asarray(t), rear), st=.0024, fl=.020)
for x in (-.930, .930): p = rp(x, 2.800); K.rbox("black", p + [0, 0, -.010], (.105, .050, .028), .007); K.rbox("rlens", p + [0, 0, -.022], (.090, .037, .026), .007)      # контурные огни
for x in (-.30, .30): p = rp(x, .985 - .022); K.rbox("black", p + [0, 0, -.016], (.074, .030, .034), .008); K.rbox("wlens", p + [0, -.0155, -.018], (.054, .006, .024), .002)      # фонари номера
p = rp(.145, 1.026); K.lathe("bright", [(0, 0), (.0135, 0), (.0135, .0025), (.0105, .004), (0, .004)], p, (0, 0, -1), 24)
# задний бампер: сталь, заходит за углы, концы на болтах
tB = tr(.580); sB = np.concatenate([np.arange(-lam(tB, -1) + .165, lam(tB, 1) - .165, .012), [lam(tB, 1) - .165]]); prof = [(-.095, .004), (.095, .004), (.098, .050), (.090, .064), (.040, .071), (.032, .066), (-.032, .066), (-.040, .071), (-.090, .064), (-.098, .050)]; sweep("body", np.c_[sB, np.full(len(sB), tB)], prof, fm=rear, closed=False)
for sd in (1, -1):
    s_ = sd * (lam(tB, sd) - .185); q = off(.066, rear)(np.array([s_, s_]), np.array([tB - .050, tB + .050])); n = nrm(rear, np.array([s_]), np.array([tB]))[0]; [K.bolt(p, n, .008, "steel", True) for p in q]; p = off(.012, rear)(np.array([sd * (lam(tB, sd) - .075)]), np.array([tr(.735)]))[0]; n = nrm(rear, np.array([sd * (lam(tB, sd) - .075)]), np.array([tr(.735)]))[0]; yw = np.degrees(np.arctan2(n[0], n[2])); R = ml.rot((0, 1, 0), yw); K.rbox("black", p, (.100, .050, .016), .005, R=R); K.rbox("olens", p + n * .010, (.086, .038, .018), .005, R=R)
cyl("steel", (0, .455, -3.80), (0, .455, -3.96), .013, 16); K.tube("steel", [(np.cos(a) * .034, .455 + np.sin(a) * .034, -3.985) for a in np.linspace(0, 2 * np.pi, 28, endpoint=False)], .010, 12, True)      # буксирная петля
# ------------------------------------------------------------ двери
IN = lambda g, d=-.040: off(d, FM[g])
def leaf(nm, a, b):      # створка: окно со скруглением, выштампованный низ, резина по стыку
    nd(nm); a, b = a + .004, b - .004; F = off(-.012, RS); L = box_(-1, a, b, DY0 + .004, DY1 - .004, .012); w = box_(-1, a + .082, b - .082, 1.335, 2.420, .070)
    def h(s, t):
        z = np.asarray(s, float); y = np.interp(t, PR[-1][0], PR[-1][2]); o = -.012 * np.ones(np.broadcast(z, y).shape)
        for y0, y1 in ((.530, .840), (.890, 1.225)): d = np.minimum.reduce([z - a - .060, b - .060 - z, y - y0, y1 - y]); k = np.clip(d / .022, 0, 1); o = o - .0075 * k * k * (3 - 2 * k)
        return o
    lo = box_(-1, a, b, DY0 + .004, 1.270, (.012, .012, .001, .001)); up = box_(-1, a, b, 1.270, DY1 - .004, (.001, .001, .012, .012)); patch("body", lo, fm=off(h, RS), st=.0095, fl=.0); patch("body", up, [shrink(w, .003)], fm=F, st=.03, fl=0, flh=.022)
    p, n, mm, _ = frame(L, F); q = p - n * .032; band("body", p, mm, q, mm); patch("wall", L, [shrink(w, .010)], fm=off(-.044, RS), st=.03, fl=0, back=True); p, n, mm, _ = frame(shrink(w, .010), off(-.044, RS)); band("wall", p, -mm, p + n * .030, -mm)
    sweep("rubber", w, GS2, fm=F); patch("glass", shrink(w, .018), fm=off(-.0005, F), st=.1, fl=0)
    z = b if nm == "door_b" else a; yy = np.linspace(DY0 + .01, DY1 - .01, 30); sweep("rubber", np.c_[np.full(30, z), ty(-1, yy)], [(-.011, -.030), (.011, -.030), (.011, .004), (.006, .009), (-.006, .009), (-.011, .004)], fm=F, closed=False)
    zz = (a + .03) if nm == "door_a" else (b - .03); K.tube("bright", ml.bend([(-1.128 + .0, 1.10, zz), (-1.085, 1.10, zz), (-1.085, 1.62, zz), (-1.128, 1.62, zz)], .035), .0095, 14)
leaf("door_a", .541, DZ1); leaf("door_b", DZ0, .541)
nd("door_drv"); DW = rnd(1, [(2.405, 1.705), (2.405, 2.470), (1.735, 2.470), (1.735, 1.705)], [.055, .095, .095, .055]); F = off(.0008, LS)
sweep("rubber", shrink(DW, .008), [(-.0055, -.0405), (.0055, -.0405), (.0055, -.010), (-.0055, -.010)], fm=F); patch("body", DRV, [shrink(DW, .004)], fm=F, st=.022, fl=.040, flh=.022); sweep("rubber", DW, GSK, fm=F); patch("wall", shrink(DRV, .001), [shrink(DW, .012)], fm=off(-.040, LS), st=.03, fl=0, back=True); p, n, mm, _ = frame(shrink(DW, .012), off(-.040, LS)); band("wall", p, -mm, p + n * .034, -mm)
sl = lambda P: np.array([(-z, ty(1, y)) for z, y in P]); yy = np.linspace(1.722, 2.452, 16)
for a, b, d in ((1.759, 2.095, -.004), (2.070, 2.381, -.013)): patch("glass", box_(1, a, b, 1.729, 2.446, (.03, .03, .07, .07)), fm=off(d, LS), st=.1, fl=0)
for z, w, h in ((2.083, .0125, .008), (2.058, .006, .000)): sweep("alum", sl([(z, y) for y in yy]), [(-w, -.018), (w, -.018), (w, h - .002), (w - .002, h), (-w + .002, h), (-w, h - .002)], fm=LS, closed=False)
for y in (1.727, 2.448): sweep("alum", sl([(z, y) for z in np.linspace(1.800, 2.340, 14)]), [(-.006, -.018), (.006, -.018), (.006, .004), (-.006, .004)], fm=LS, closed=False)
handle(1, 1.745, 1.585, -1, F)
for y in (2.260, 1.240):      # наружные петли двери
    p = LS(np.array([-2.476]), np.array([ty(1, y)]))[0]; K.cyl("black", p + [.012, -.060, 0], p + [.012, .060, 0], .011, 20, ch=.002); K.rbox("black", p + [.006, 0, -.035], (.008, .070, .060), .003); [K.bolt(p + [.010, dy, -.044], (1, 0, 0), .006, "bright", True, False) for dy in (-.020, .020)]
K.rbox("dash", (1.128, 1.560, 1.990), (.050, .050, .420), .020); K.rbox("black", (1.118, 1.420, 1.800), (.026, .030, .110), .008); K.lathe("black", [(0, 0), (.030, 0), (.030, .010), (.024, .014), (0, .014)], (1.142, 1.440, 2.200), (-1, 0, 0), 24); K.tube("bright", ml.bend([(1.128, 1.440, 2.200), (1.108, 1.440, 2.200), (1.100, 1.400, 2.140)], .01), .006, 10)
# ------------------------------------------------------------ зеркала: труба на двух хомутах, корпус, стекло
nd("shell")
for g in (1, -1):
    x0 = g * 1.175; T = ml.bend([(x0, 2.470, 2.520), (g * 1.275, 2.500, 2.560), (g * 1.395, 2.500, 2.610), (g * 1.395, 1.820, 2.610), (g * 1.275, 1.820, 2.560), (x0, 1.850, 2.520)], .070, 10); K.tube("mtube", T, .0105, 16)
    for y in (2.470, 1.850): K.rbox("black", (g * 1.172, y, 2.516), (.020, .080, .046), .006); [K.bolt((g * 1.182, y + dy, 2.516), (g, 0, 0), .0055, "bright", True) for dy in (-.026, .026)]
    R = ml.rot((0, 1, 0), g * 7) @ ml.rot((1, 0, 0), 2.); c = np.array([g * 1.420, 2.160, 2.560])
    def tp(V): V = V.copy(); k = 1 - .20 * np.clip(V[..., 2:] / .045, 0, 1) ** 2; V[..., :2] *= k; return V
    K.rbox("trimp", c, (.205, .440, .090), .030, 6, R, tp, None, .02); q = ml.rrect(.176, .408, .022, 8); K.plate("trimp", ml.rrect(.198, .430, .030, 8), .010, c + R @ [0, 0, -.0445], R @ [-1, 0, 0], R @ [0, 1, 0], [q]); K.plate("mirror", q, .002, c + R @ [0, 0, -.0420], R @ [-1, 0, 0], R @ [0, 1, 0], back=False)
    for y in (2.255, 2.065): K.rbox("black", (g * 1.402, y, 2.610), (.036, .050, .036), .008)
# ------------------------------------------------------------ колёсные ниши и днище
def well(z, yc, R, x0, x1):      # дуга над колесом: снизу металл, сверху коврик салона; внутренняя щека
    a0 = np.degrees(np.arcsin((.50 - yc) / R)); A = np.array(arc((z, yc), R, a0, 180 - a0, 48)); xs = np.linspace(x0, x1, 5); V = np.stack([np.c_[np.full(48, x), A[:, 1], A[:, 0]] for x in xs]); ce = np.array([0, yc, z]); N = V - ce; N[..., 0] = 0; N /= np.linalg.norm(N, axis=-1, keepdims=True); K.surf("chassis", V, N=-N); K.surf("lino", V + N * .004, N=N)
    C = np.c_[np.full(48, x1), A[:, 1], A[:, 0]]; D = C.copy(); D[:, 1] = .50; n = np.zeros((48, 2, 3)); n[..., 0] = np.sign(x0); K.surf("chassis", np.stack([C, D], 1), N=n); K.surf("lino", np.stack([C, D], 1) - [np.sign(x0) * .004, 0, 0], N=-n); K.sweep("strip", C + [0, .005, 0], [(-.012, -.003), (.012, -.003), (.012, .002), (-.012, .002)], unit3(C - [x1, yc, z]))
unit3 = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
WELL = [(AF, .470, .620, 1.165, .600), (AF, .470, .560, -1.165, -.700), (AR, .450, .578, 1.165, .470), (AR, .450, .578, -1.165, -.470)]
[well(*q) for q in WELL]
for z, yc, R, x0, x1 in WELL:      # кольцо от кромки арки до дуги ниши
    a = np.array(arc((z, YA), RA - .003, -6, 186, 60)); g = np.sign(x0); d = a - [z, yc]; b = np.array([z, yc]) + d / np.linalg.norm(d, axis=1, keepdims=True) * (R + .002); b[:, 1] = np.where(a[:, 1] < .50, a[:, 1], b[:, 1]); xs = FM[g](-g * a[:, 0], ty(g, a[:, 1]))[:, 0] - g * .024
    K.surf("chassis", np.stack([np.c_[xs, a[:, 1], a[:, 0]], np.c_[np.full(60, x0 - g * .004), b[:, 1], b[:, 0]]], 1), N=np.tile([g, 0., 0.], (60, 2, 1)))
K.plate("chassis", [(-1.14, -3.80), (1.14, -3.80), (1.14, -2.29), (.46, -2.29), (.46, -1.31), (1.14, -1.31), (1.14, 1.25), (.59, 1.25), (.59, 2.34), (1.14, 2.34), (1.14, 2.44), (-1.14, 2.44), (-1.14, 2.27), (-.69, 2.27), (-.69, 1.32), (-1.14, 1.32), (-1.14, 1.0), (-.60, 1.0), (-.60, .13), (-1.14, .13), (-1.14, -1.31), (-.46, -1.31), (-.46, -2.29), (-1.14, -2.29)], .020, (0, .772, 0), (1, 0, 0), (0, 0, -1) if False else (0, 0, 1))
for z in np.arange(-3.6, 2.3, .62):      # поперечины основания
    if min(abs(z - AF), abs(z - AR)) > .62 and not .05 < z < 1.02: K.rbox("chassis", (0, .715, z), (2.24, .075, .050), .006)
# выпуск: глушитель за задним мостом, труба под бампер, хомуты на резиновых подвесах
K.tube("exhaust", ml.bend([(.474, .455, -2.55), (.474, .455, -2.72), (.560, .470, -2.84)], .06), .032, 20); K.lathe("exhaust", [(0, 0), (.080, 0), (.098, .012), (.100, .020), (.098, .030), (.098, .490), (.100, .500), (.098, .508), (.080, .520), (0, .520)], (.600, .480, -2.82), (0, 0, -1), 48)
Tb = ml.bend([(.620, .480, -3.33), (.620, .480, -3.50), (.620, .400, -3.66), (.620, .365, -3.93)], .09, 10); K.tube("exhaust", Tb, .031, 28, False); K.tube("black", [np.array(Tb[-1]) + [0, -.0004, .06], np.array(Tb[-1]) + [0, -.0006, -.0006]], .0275, 28)
for z, y in ((-2.93, .582), (-3.24, .582), (-3.60, .465)): K.rbox("black", (.606, y + .040, z), (.030, .060, .022), .006); K.rbox("steel", (.606, y - .002, z), (.050, .006, .030), .002); K.rbox("steel", (.606, y + .078, z), (.060, .030, .034), .004)
# ------------------------------------------------------------ обшивка салона: стены, потолок, откосы окон
nd("lining"); FL = .796; YW = 2.660
# уплотнители дверей и подкладка стыка с маской: без них сквозь стойку из салона видна улица
sweep("rubber", gap(DRV, .0055), [(-.0090, -.050), (.0090, -.050), (.0090, -.013), (-.0045, -.013)], fm=LS)
for g in (1, -1): yy = np.linspace(.80, YG, 40); BL_ = [off(d, FM[g])(np.full(40, -g * z), ty(g, yy)) for d, z in ((-.0275, ZC - .024 if g > 0 else ZC - .05), (-.0275, ZC + .035))]; K.surf("wall", np.stack(BL_, 1), N=np.tile([-g * 1., 0., 0.], (40, 2, 1)))
def dep(t, g): y = np.interp(t, PR[g][0], PR[g][2]); k = np.clip((y - YW) / .19, 0, 1); k = k * k * (3 - 2 * k); return -(.090 * (1 - k) + .018 * k)
for g in (1, -1):
    fm = off(lambda s, t, g=g: dep(t, g), FM[g]); H = [box_(g, a, b, W0, W1 - .012 if False else 2.640, .062 if b - a > .5 else .050) for a, b, _ in WIN[g]]; O = [(ZB - .02, FL - .02), (ZC, FL - .02), (ZC, YW), (ZB - .02, YW)]
    if g < 0: O = [(ZB - .02, FL - .02), (DZ0 - .004, FL - .02), (DZ0 - .004, 2.590), (DZ1 + .004, 2.590), (DZ1 + .004, FL - .02), (ZC, FL - .02), (ZC, YW), (ZB - .02, YW)]
    hd = [gap(DRV, .010)] if g > 0 else [box_(-1, -3.225, -2.775, W0 + .015, 2.405, .062)]
    if g > 0: hd = [rnd(1, [(z + (.02 if z > 2.4 else -.012 if z < 1.7 else 0), y + (.012 if y > 2 else -.012)) for z, y in drv], [.05, .075, .075, .05, .06] + [.0] * 6)]; hd[0][:, 0] = np.maximum(hd[0][:, 0], -ZC + .004)
    patch("wall", poly(g, O), [shrink(L, .012) for L in H] + hd, fm=fm, st=.05, fl=0, back=True)
    for L in H + (hd if g < 0 else []): a = shrink(L, .012 if L is not hd[0] else 0.); p, n, mm, _ = frame(a, fm); q = FM[g](a[:, 0], a[:, 1]) - nrm(FM[g], a[:, 0], a[:, 1]) * .012; band("wall", p, -mm, q, -mm); sweep("trimp", a, [(-.004, -.020), (.004, -.020), (.004, -.0010), (-.012, -.0010), (-.012, -.0060), (-.004, -.0060)] if False else [(.012, -.001), (-.003, -.001), (-.003, .004), (.012, .004)], fm=lambda s, t, f=fm: f(s, t))
    if g > 0: a = hd[0]; p, n, mm, _ = frame(a, fm); q = FM[g](a[:, 0], a[:, 1]) - nrm(FM[g], a[:, 0], a[:, 1]) * .012; band("wall", p, -mm, q, -mm)
    # подоконная планка, плинтус, поперечные планки потолка
    for y, m, w in ((W0 - .045, "alum", .012), (FL + .045, "strip", .020)):
        for a, b in (((ZB, 1.60),) if g > 0 else ((ZB, DZ0 - .02), (DZ1 + .02, 1.76))):
            zz = np.linspace(a, b, max(4, int((b - a) / .08))); zz = zz if y > 1.1 else zz[np.abs(zz - AR) > .50]
            for Q in np.split(zz, np.nonzero(np.diff(zz) > .3)[0] + 1): sweep(m, np.c_[-g * Q[::1], np.full(len(Q), ty(g, y))] if True else 0, [(-w, .0), (w, .0), (w, -.0035), (-w, -.0035)], fm=fm, closed=False)
    # стыки листов обшивки под окнами: алюминиевые раскладки на саморезах (фото салона, места ОЦЕНКА)
    ww = sorted(WIN[g]); jz = [(ww[i][1] + ww[i + 1][0]) / 2 for i in range(len(ww) - 1)]
    for z in jz:
        if g < 0 and DZ0 - .10 < z < DZ1 + .10 or abs(z - AR) < .54: continue
        tq = np.linspace(ty(g, FL + .075), ty(g, W0 - .065), 24); sweep("alum", np.c_[np.full(24, -g * z), tq], [(-.013, .0), (.013, .0), (.011, -.0030), (-.011, -.0030)], fm=fm, closed=False)
        for tv in np.linspace(tq[1], tq[-2], 5): q0 = fm(np.array([-g * z]), np.array([tv]))[0]; nq = nrm(FM[g], np.array([-g * z]), np.array([tv]))[0]; K.bolt(tuple(q0 - nq * .0030), tuple(-nq), .0045)
    tt = np.unique(np.concatenate([np.linspace(ty(g, YW), ty(g, 2.90), 40), np.linspace(ty(g, 2.90), PR[g][0][-1], 24)])); grid("ceil", fm, -g * np.linspace(ZB - .02, ZC, 60)[::-g], tt, back=True)
    for z in np.arange(-3.16, 2.4, .9): sweep("alum", np.c_[np.full(len(tt), -g * z), tt], [(-.016, .0), (.016, .0), (.014, -.0032), (-.014, -.0032)], fm=fm, closed=False)
    # уступ у маски: торец обшивки до внутренней поверхности стоек
    yy = np.linspace(.80, 2.93, 70); t = ty(g, yy); a = fm(np.full(70, -g * ZC), t); b = off(-.012, FM[g])(np.full(70, -g * ZC), t); K.surf("trimp", np.stack([a, b], 1), N=np.tile([0., 0., 1.], (70, 2, 1)))
RIN = off(-.030, rear); tw = tr(FL - .02); yy2 = np.linspace(tw, RT[-2], 120); e2 = lambda sd: [(sd * (lam(t, sd) - .004), t) for t in yy2]; O = dens(np.array([(-lam(tw, -1) + .004, tw), (lam(tw, 1) - .004, tw)] + e2(1)[1:] + e2(-1)[::-1][:-1]), .03); patch("wall", O, [shrink(RW, .012)], fm=RIN, st=.05, fl=0, back=True); a = shrink(RW, .012); p, n, mm, _ = frame(a, RIN); band("wall", p, -mm, p + n * .022, -mm)
for g in (1, -1):      # переход обшивки борта к корме
    yy = np.linspace(FL - .02, 2.93, 70); t = ty(g, yy); a = off(lambda s, t, g=g: dep(t, g), FM[g])(np.full(70, -g * (ZB - .02)), t); b = RIN(-g * np.array([lam(tr(y), -g) for y in yy]), tr(yy)); K.surf("wall", np.stack([a, b], 1), N=np.tile([-g * .3, 0., .954], (70, 2, 1)))
export(sys.argv[1])
o = lambda f, S, T: (np.round(f(np.asarray(S, float), np.asarray(T, float)), 4)).tolist()
print("номер", o(rear, [0.], [tr(.880)]), "знак сзади", [[float(rear(np.array([s]), np.array([tr(y)]))[0][2].round(4)) for s in (-.31, 0, .31)] for y in (1.02, 1.235, 1.45)])
print("знак слева x", [round(float(np.interp(y, YS, XL)), 4) for y in (.70, 1.175, 1.64)], "справа", [round(float(np.interp(y, YS, XR)), 4) for y in (1.13, 1.385, 1.64)])
