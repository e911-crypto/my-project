"""Mitsubishi L200: капот, крылья, боковина с крышей, арки. Форма — l2_f.py, линии с двух фото — l2_ln.py. Правый борт — зеркало левого."""
import sys
from pk_lib import *
import l2_f as U
from l2_f import W, HX, HE, hood, RT, ZF, ZR, RW, ZG, back_z, half
import l2_ln
L = l2_ln.get(); G = .0020
def Fc(P): P = np.asarray(P, float); return np.minimum(smax(U.lower(P), -(P[..., 2] - back_z(P[..., 1])), .055), U.cab(P))
def Fb(P): P = np.asarray(P, float); return smax(U.lower(P), P[..., 2] - ZG(P[..., 1]), .016)
FA = U.F; SD, SB, DG, TP, FR_ = side(Fc), side(Fb), diag(Fc, R=2.1), top(FA), front(FA); RC, WB, RB = rear(Fc), wrap(Fb, -2.0, R=.95, Rm=2.0, back=True), rear(Fb); WF = wrap(FA, 1.2, R=1.1, Rm=2.3)
# ---------- линии борта: y → z (среднее двух снимков)
Y1 = [.482, .500, .530, .607, .667, .731, .794, .856, .919, .984, 1.047, 1.111, 1.169, 1.219, 1.255, 1.292]; Z1 = [.880, .912, .936, .964, .975, .986, .994, 1.000, 1.002, 1.000, .992, .983, .975, .967, .953, .926]
Y2 = [.507, .573, .642, .715, .790, .864, .941, 1.015, 1.088, 1.158, 1.224, 1.274, 1.318, 1.361, 1.402, 1.443, 1.482, 1.523, 1.562, 1.598, 1.634, 1.668, 1.703, 1.736]; Z2 = [-.163, -.158, -.152, -.150, -.148, -.143, -.138, -.137, -.140, -.146, -.154, -.163, -.170, -.175, -.177, -.180, -.181, -.186, -.189, -.190, -.191, -.191, -.193, -.195]
Y3 = [.576, .631, .697, .770, .851, .935, 1.023, 1.115, 1.208, 1.283, 1.35, 1.42, 1.50, 1.56, 1.607, 1.634]; Z3 = [-.804, -.844, -.879, -.918, -.955, -.989, -1.025, -1.053, -1.081, -1.094, -1.106, -1.116, -1.122, -1.120, -1.112, -1.096]
YB = tab([-.90, -.667, -.41, 0, .88, 1.0], [.517, .514, .510, .503, .483, .480])      # низ дверей
def sp(z, y): z, y = np.broadcast_arrays(np.asarray(z, float), np.asarray(y, float)); return SD(-z, y)
def ln(Y, Z, a, b, n=90): y = np.linspace(a, b, n); return sp(pchip(Y, Z, y), y)
dF, dM = ln(Y1, Z1, .484, 1.292), ln(Y2, Z2, .507, 1.734)
r_ = smooth(np.array([(1.292, .926), (1.320, .894), (1.409, .783), (1.518, .620), (1.618, .440), (1.686, .243), (1.717, .050), (1.731, -.110), (1.734, -.195)]), 4); dA = sp(r_[:, 1], r_[:, 0])      # рама передней двери вдоль стойки и крыши
t_ = smooth(np.array([(-.195, 1.734), (-.456, 1.732), (-.676, 1.724), (-.839, 1.716), (-.928, 1.710), (-1.000, 1.700), (-1.044, 1.684), (-1.074, 1.662), (-1.096, 1.634)]), 3); dT = sp(t_[:, 0], t_[:, 1]); y = np.linspace(.576, 1.634, 100); dR = sp(pchip(Y3, Z3, y), y)
c_ = smooth(np.array([(-.600, YB(-.60)), (-.690, .518), (-.746, .533), (-.780, .553), (-.804, .576)]), 2, .006); dC = sp(c_[:, 0], c_[:, 1])      # нижний задний угол задней двери
lin = lambda a, b, n=60: (lambda z: sp(z, YB(z)))(np.linspace(a, b, n))
ZE = 2.300; zc = np.linspace(1.172, ZE, 120); HED = np.stack([HX(zc), hood(HX(zc), zc), zc], 1)
# ---------- арки: радиус от оси колеса по углу (0 — вперёд, 90 — вверх): передняя половина по снимку А, задняя по Б
AO = tab([-6, 4, 11, 20, 28, 37, 46, 52, 58, 65, 75, 88, 98, 107, 113, 119, 124, 130, 136, 142, 150, 160, 170, 184], [.490, .489, .493, .515, .526, .543, .568, .576, .574, .562, .544, .535, .541, .549, .553, .549, .534, .510, .486, .466, .443, .416, .402, .398])
BO = tab([-4, 11, 23, 31, 38, 45, 52, 58, 66, 76, 88, 98, 105, 112, 119, 124, 130, 135, 141, 147, 154, 160, 172], [.470, .472, .475, .486, .505, .523, .538, .547, .553, .558, .560, .567, .572, .576, .573, .563, .546, .530, .509, .492, .475, .464, .462])
def arc_(R, z0, a, b, n=130): t = np.linspace(a, b, n); r = R(t); t = np.radians(t); return z0 + r * np.cos(t), RW + r * np.sin(t)
# ---------- капот
nd("hood"); xs = np.linspace(-.750, .750, 90); zr = lambda x: 1.236 - .112 * x * x
xe = float(HX(ZE)); fz = lambda x: 2.376 - (2.376 - ZE) * (np.abs(x) / xe) ** 2.0; x2 = np.linspace(xe - .003, -xe + .003, 90)
q = cl(np.concatenate([np.stack([zr(xs), xs], 1)[::-1], np.stack([zc, -HX(zc) + G], 1), np.stack([fz(x2), x2], 1)[::-1], np.stack([zc, HX(zc) - G], 1)[::-1]]))
def crease(a, b):      # продольные складки капота от фар к стойкам (снимки А и C)
    d = np.abs(b) - np.interp(a, [1.20, 1.6, 2.0, 2.30], [.655, .610, .520, .400]); return -.0070 * step(.0, .050, d) * step(.13, .050, d) * step(1.22, 1.45, a) * step(2.32, 2.10, a)
patch("body", q, fm=lift(TP, crease), st=.018, fl=.016)
# ---------- крыло
nd("shell_l"); LMP = smooth(np.concatenate([L["лампа"], L["лампа"][:1]]), 2, .007); lt, lr, sb = smooth(L["лампа"][3:8], 3), smooth(L["лампа"][7:10], 2, .006), smooth(L["шов крыла"], 3, .008)
a0 = np.degrees(np.arctan2(sb[-1][1] - RW, sb[-1][2] - ZF)); z, y = arc_(AO, ZF, 163., a0); ar = sp(z, y); fl_ = sp(np.linspace(z[0] - .003, .892, 12), np.linspace(y[0] - .002, .482, 12)); print("шов крыла у арки: угол %.1f, радиус %.3f против %.3f" % (a0, np.hypot(sb[-1][1] - RW, sb[-1][2] - ZF), AO(a0)))
top_r = DG(*DG.uv(smooth(np.array([(.786, 1.292, .926), (.768, 1.296, .985), (.756, 1.292, 1.070), (.754, 1.276, 1.172)]), 3)).T); i = int(np.argmin(np.abs(HED[:, 2] - lt[-1][2])))
fend = poly(DG, fl_, dF, top_r, HED[2:i], lr, sb, ar[::-1]); patch("body", shrink(fend, G), fm=DG, st=.011, fl=.014, rings=(.004, .009, .014, .020, .027, .035))
# ---------- боковина: порог, стойка, крыша, задняя четверть
ws = smooth(np.array([(.743, 1.296, .985), (.714, 1.350, .895), (.679, 1.430, .765), (.643, 1.530, .600), (.611, 1.625, .445), (.598, 1.660, .392), (.578, 1.676, .380), (.500, 1.684, .400), (.290, 1.694, .450), (0, 1.698, .470)]), 3); FW = front(Fc); WSO = FW(ws[:, 0], ws[:, 1])
def corner():      # задний угол кабины: снизу по зазору с кузовом, вверх и через крышу до середины
    o = []
    for y in np.linspace(.47, 1.640, 96): o.append(((float(half(np.array(y), np.array(-1.0))) - .012, y, float(back_z(np.array(y))) + .012), (1., 0.)))
    for a in np.linspace(8, 82, 9): r = np.radians(a); o.append(((.590 + .045 * np.cos(r), 1.652 + .045 * np.sin(r), -1.140), (np.cos(r), np.sin(r))))
    for x in np.linspace(.56, 0, 44): o.append(((x, 1.712 - .020 * (x / .6) ** 2, -1.140), (0., 1.)))
    P = np.array([q[0] for q in o]); n = np.array([(q[1][0], q[1][1], -1.) for q in o]); n /= np.linalg.norm(n, axis=1, keepdims=True); return hit(Fc, P + n * .12, -n, .4, 200)
CR = dens(corner(), .012, False)
for _ in range(14):
    e = np.abs(DG(*DG.uv(CR).T) - CR).max(1) > .006
    if not e.any(): break
    CR[e, 2] += .003
q_ = DG(*DG.uv(CR).T); CR = q_; z_ = np.convolve(np.pad(CR[:, 2], 4, "edge"), np.hanning(11)[1:-1] / np.hanning(11).sum(), "valid"); CR[:, 2] = np.maximum(z_, CR[:, 2]); CR = DG(*DG.uv(CR).T); print("угол кабины: наибольший промах %.3f" % np.abs(np.diff(CR, axis=0)).max())
bot = sp(np.linspace(CR[0][2] + .006, .886, 90), np.full(90, .440)); base = DG(*DG.uv(np.stack([np.linspace(.786, .743, 8), np.linspace(1.292, 1.296, 8), np.linspace(.926, .985, 8)], 1)).T)
def on_axis(P):
    P = np.array(P, float); P[:, 0] = 0.
    for _ in range(6): Q = DG(*DG.uv(P).T); P[:, 1] += Q[:, 1] - P[:, 1]; P[:, 0] = 0.
    return P
roofc = on_axis(np.stack([np.zeros(90), np.full(90, 1.8), np.linspace(-1.135, .470, 90)], 1)); CR[-1:] = on_axis(CR[-1:]); roofc = roofc[roofc[:, 2] > CR[-1, 2] + .004]
print("ось крыши: x до %.4f" % np.abs(DG(*DG.uv(roofc).T)[:, 0]).max())
sidep = poly(DG, bot, sp(np.linspace(.889, .884, 5), np.linspace(.446, .478, 5)), lin(.878, -.600, 100), dC, dR, dT[::-1], dA[::-1], base[1:], WSO[1:], roofc[::-1], CR[::-1])
patch("body", sidep, fm=DG, st=.017, fl=.014)
# молдинг водостока вдоль крыши
g_ = smooth(np.array([(.350, .562), (.200, .578), (0, .586), (-.40, .586), (-.80, .572), (-1.02, .548)]), 3); gz = np.stack([-g_[:, 0], g_[:, 1]], 1); gu = DG.uv(np.stack([g_[:, 1], np.full(len(g_), 1.76), g_[:, 0]], 1))
GP = TP(g_[:, 0], g_[:, 1]); sweep("trim", DG.uv(GP), [(-.0085, -.004), (.0085, -.004), (.0085, .0012), (.005, .0040), (-.005, .0040), (-.0085, .0012)], DG, closed=False)
# ---------- кромка арок: завальцовка и подкрылок
def lip(R, z0, a, b, pr, m="body", n=130):
    z, y = arc_(R, z0, a, b, n); P = pr(-z, y); c = np.array([0, RW, z0]); d = unit((P - c) * [0, 1, 1]); o = []
    for w in np.radians([0, 18, 36, 54, 72, 90]): o.append(P - d * .008 * np.sin(w) - np.array([.008, 0, 0]) * (1 - np.cos(w)))
    o += [P - d * .008 - [.020, 0, 0], P + d * .006 - [.030, 0, 0]]; K.surf(m, np.stack(o, 1), out=np.array([.5, RW, z0])); return P
lip(AO, ZF, a0, 163., side(FA)); lip(BO, ZR, float(np.degrees(np.arctan2(.520 - RW, ZG(.52) - .004 - ZR))), 158., SB)
for z0, R, a, b in ((ZF, AO, 8., 176.), (ZR, BO, 6., 160.)):
    t = np.linspace(a, b, 70); r = R(t) + .012; X = np.interp(np.linspace(0, 1, 8), [0, 1], [.885, .52]); P = np.stack([np.stack([np.minimum(np.full(70, x), .885 - (.115 * step(70, 12, t) + .040 * step(34, 14, t)) * (z0 > 0) - .110 * step(30, 14, t) * (z0 < 0) - .0005 * j), RW + (r + .008 * (1 - j / 7.)) * np.sin(np.radians(t)), z0 + (r + .008 * (1 - j / 7.)) * np.cos(np.radians(t))], -1) for j, x in enumerate(X)], 1); K.surf("black", P, sgn=1); K.surf("black", P, sgn=-1)
    P = np.stack([np.stack([np.full(70, .52), RW + r * k * np.sin(np.radians(t)), z0 + r * k * np.cos(np.radians(t))], -1) for k in (1., .5, .02)], 1); K.surf("black", P, N=np.broadcast_to([1., 0, 0], P.shape))
mirror("shell_l", "shell")
