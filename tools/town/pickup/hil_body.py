"""Toyota Hilux: капот, крылья, боковина с крышей, арки. Форма — hil_f.py, линии с двух фото — hil_ln.py, радиусы арок — hil_arch.py. Правый борт — зеркало левого."""
import sys
from pk_lib import *
import hil_f as U
from hil_f import W, HX, HE, hood, RT, ZF, ZR, RW, ZG, back_z
import hil_ln
L = hil_ln.get(); G = .0020
def Fc(P): P = np.asarray(P, float); return np.minimum(smax(U.lower(P), -(P[..., 2] - back_z(P[..., 1])), .055), U.cab(P))
def Fb(P): P = np.asarray(P, float); return smax(U.lower(P), P[..., 2] - ZG(P[..., 1]), .016)
FA = U.F; SD, SB, DG, TP, FR_ = side(Fc), side(Fb), diag(Fc, R=2.1), top(FA), front(FA); RC, WB, RB = rear(Fc), wrap(Fb, -2.0, R=.95, Rm=2.0, back=True), rear(Fb); WF = wrap(FA, 1.2, R=1.1, Rm=2.3)
# ---------- линии борта: y → z (среднее двух снимков)
Y1 = [.505, .518, .567, .632, .697, .762, .826, .891, .954, 1.017, 1.080, 1.142, 1.203, 1.257, 1.289]; Z1 = [.990, 1.012, 1.044, 1.067, 1.074, 1.079, 1.087, 1.094, 1.101, 1.107, 1.110, 1.107, 1.099, 1.093, 1.088]
Y2 = [.515, .590, .650, .709, .768, .827, .887, .946, 1.005, 1.064, 1.123, 1.181, 1.236, 1.285, 1.331, 1.398, 1.466, 1.534, 1.602, 1.670, 1.745]; Z2 = [.012, .024, .030, .032, .035, .040, .047, .053, .058, .061, .060, .054, .048, .046, .043, .040, .036, .032, .027, .023, .017]
Y3 = [.553, .631, .728, .826, .924, 1.023, 1.122, 1.219, 1.317, 1.413, 1.508, 1.602, 1.679, 1.714]; Z3 = [-.699, -.765, -.793, -.813, -.827, -.840, -.850, -.860, -.868, -.873, -.870, -.858, -.833, -.812]
YB = tab([-.90, -.70, 0, 1.0, 1.1], [.530, .527, .518, .508, .506])      # низ дверей
def sp(z, y): z, y = np.broadcast_arrays(np.asarray(z, float), np.asarray(y, float)); return SD(-z, y)
def ln(Y, Z, a, b, n=90): y = np.linspace(a, b, n); return sp(pchip(Y, Z, y), y)
dF, dM = ln(Y1, Z1, .512, 1.300), ln(Y2, Z2, .518, 1.738)
r_ = smooth(np.array([(1.300, 1.082), (1.324, 1.055), (1.382, .971), (1.447, .879), (1.507, .790), (1.561, .710), (1.613, .633), (1.655, .562), (1.690, .486), (1.714, .393), (1.728, .270), (1.735, .150), (1.738, .017)]), 4); dA = sp(r_[:, 1], r_[:, 0])      # рама передней двери вдоль стойки и крыши
t_ = smooth(np.array([(.017, 1.738), (-.20, 1.741), (-.45, 1.742), (-.66, 1.740), (-.735, 1.733), (-.784, 1.720), (-.812, 1.698)]), 3); dT = sp(t_[:, 0], t_[:, 1]); y = np.linspace(.600, 1.698, 100); dR = sp(pchip(Y3, Z3, y), y)
c_ = smooth(np.array([(-.560, YB(-.56)), (-.650, .531), (-.700, .546), (-.735, .572), (-.752, .600)]), 2, .006); dC = sp(c_[:, 0], c_[:, 1])      # нижний задний угол задней двери
lin = lambda a, b, n=60: (lambda z: sp(z, YB(z)))(np.linspace(a, b, n))
ZE = 2.338; zc = np.linspace(1.231, ZE, 120); HED = np.stack([HX(zc), hood(HX(zc), zc), zc], 1)
# ---------- арки: радиус от оси колеса по углу (0 — вперёд, 90 — вверх), среднее двух снимков
AO = tab([-6, 0, 13, 23, 31, 38, 45, 52, 58, 67, 75, 83, 92, 100, 107, 114, 122, 130, 139, 150, 160, 171, 184], [.512, .503, .489, .490, .499, .510, .520, .525, .521, .510, .499, .493, .492, .497, .501, .495, .481, .470, .465, .453, .449, .445, .446])
BO = tab([-4, 6, 16, 26, 33, 43, 50, 58, 66, 74, 83, 96, 104, 112, 122, 132, 143, 158, 172], [.500, .506, .515, .537, .550, .564, .578, .590, .588, .581, .575, .576, .576, .566, .547, .535, .512, .490, .480])
def arc_(R, z0, a, b, n=130): t = np.linspace(a, b, n); r = R(t); t = np.radians(t); return z0 + r * np.cos(t), RW + r * np.sin(t)
# ---------- капот
nd("hood"); xs = np.linspace(-.683, .683, 90); zr = lambda x: 1.318 - .185 * x * x
xe = float(HX(ZE)); fz = lambda x: 2.392 - .054 * (np.abs(x) / xe) ** 2.2; x2 = np.linspace(xe - .003, -xe + .003, 90)
q = cl(np.concatenate([np.stack([zr(xs), xs], 1)[::-1], np.stack([zc, -HX(zc) + G], 1), np.stack([fz(x2), x2], 1)[::-1], np.stack([zc, HX(zc) - G], 1)[::-1]]))
def crease(a, b):      # продольные складки капота: от решётки расходятся к стойкам (снимок А)
    d = np.abs(b) - np.interp(a, [1.25, 1.6, 2.0, 2.35], [.545, .500, .425, .330]); return -.0060 * step(.0, .045, d) * step(.11, .045, d) * step(1.28, 1.45, a) * step(2.40, 2.25, a)
patch("body", q, fm=lift(TP, crease), st=.018, fl=.016)
# ---------- крыло
nd("shell_l"); LMP = smooth(np.concatenate([L["лампа"], L["лампа"][:1]]), 2, .007); lt, lr, sb = smooth(L["лампа"][1:9], 3), smooth(L["лампа"][8:16], 3, .006), smooth(L["шов бампера"], 3, .008)
a0 = np.degrees(np.arctan2(sb[-1][1] - RW, sb[-1][2] - ZF)); z, y = arc_(AO, ZF, 163., a0); ar = sp(z, y); fl_ = sp(np.linspace(z[0] - .003, .994, 8), np.linspace(y[0] - .002, .502, 8))
top_r = DG(*DG.uv(np.stack([np.linspace(.804, .704, 14), np.linspace(1.302, 1.300, 14), np.linspace(1.082, 1.225, 14)], 1)).T); i = int(np.argmin(np.abs(HED[:, 2] - lt[-1][2])))
fend = poly(DG, fl_, dF, top_r, HED[2:i], lr, sb, ar[::-1]); patch("body", shrink(fend, G), fm=DG, st=.011, fl=.014, rings=(.004, .009, .014, .020, .027, .035))
# ---------- боковина: порог, стойка, крыша, задняя четверть
W0 = L["лобовое"]; ws = smooth(np.array([(.690, 1.296, 1.190), (.662, 1.330, 1.085), (.632, 1.399, .982), (.600, 1.490, .845), (.574, 1.590, .690), (.560, 1.645, .600), (.545, 1.666, .565), (.500, 1.672, .570), (.425, 1.676, .587), (.290, 1.680, .606), (.148, 1.682, .620), (0, 1.683, .625)]), 3); FW = front(Fc); WSO = FW(ws[:, 0], ws[:, 1])
def corner():      # задний угол кабины: снизу по зазору с кузовом, вверх и через крышу до середины
    o = []
    for y in np.linspace(.50, 1.69, 96): o.append(((float(W(y)) - .012, y, float(back_z(np.array(y))) + .012), (1., 0.)))
    for a in np.linspace(8, 82, 9): r = np.radians(a); o.append(((.620 + .045 * np.cos(r), 1.715 + .045 * np.sin(r), -.905), (np.cos(r), np.sin(r))))
    for x in np.linspace(.59, 0, 44): o.append(((x, 1.780 - .020 * (x / .6) ** 2, -.905), (0., 1.)))
    P = np.array([q[0] for q in o]); n = np.array([(q[1][0], q[1][1], -1.) for q in o]); n /= np.linalg.norm(n, axis=1, keepdims=True); return hit(Fc, P + n * .12, -n, .4, 200)
CR = dens(corner(), .012, False)
for _ in range(14):
    e = np.abs(DG(*DG.uv(CR).T) - CR).max(1) > .006
    if not e.any(): break
    CR[e, 2] += .003
q_ = DG(*DG.uv(CR).T); CR = q_; z_ = np.convolve(np.pad(CR[:, 2], 4, "edge"), np.hanning(11)[1:-1] / np.hanning(11).sum(), "valid"); CR[:, 2] = np.maximum(z_, CR[:, 2]); CR = DG(*DG.uv(CR).T); print("угол кабины: наибольший промах %.3f" % np.abs(np.diff(CR, axis=0)).max())
bot = sp(np.linspace(CR[0][2] + .006, .985, 90), np.full(90, .462)); base = DG(*DG.uv(np.stack([np.linspace(.804, .690, 12), np.linspace(1.302, 1.296, 12), np.linspace(1.082, 1.190, 12)], 1)).T)
def on_axis(P):
    P = np.array(P, float); P[:, 0] = 0.
    for _ in range(6): Q = DG(*DG.uv(P).T); P[:, 1] += Q[:, 1] - P[:, 1]; P[:, 0] = 0.
    return P
roofc = on_axis(np.stack([np.zeros(90), np.full(90, 1.8), np.linspace(-.90, .625, 90)], 1)); CR[-1:] = on_axis(CR[-1:]); roofc = roofc[roofc[:, 2] > CR[-1, 2] + .004]
print("ось крыши: x до %.4f" % np.abs(DG(*DG.uv(roofc).T)[:, 0]).max())
sidep = poly(DG, bot, sp(np.linspace(.990, .994, 5), np.linspace(.468, .500, 5)), lin(.985, -.560, 100), dC, dR, dT[::-1], dA[::-1], base[1:], WSO[1:], roofc[::-1], CR[::-1])
def ribs(a, b):      # крыша: четыре продольных желоба (снимок А, ОЦЕНКА глубины)
    P = DG(a, b); x, z = np.abs(P[..., 0]), P[..., 2]; f = step(.42, .30, z) * step(-.80, -.68, z) * (P[..., 1] > 1.70); return -.0055 * f * (step(.024, .006, np.abs(x - .13)) + step(.024, .006, np.abs(x - .38)))
patch("body", sidep, fm=lift(DG, ribs), st=.017, fl=.014)
# молдинг водостока вдоль крыши
g_ = smooth(np.array([(.300, .560), (.200, .582), (0, .592), (-.30, .592), (-.60, .588), (-.80, .574)]), 3); gz = np.stack([-g_[:, 0], g_[:, 1]], 1); gu = DG.uv(np.stack([g_[:, 1], np.full(len(g_), 1.76), g_[:, 0]], 1))
GP = TP(g_[:, 0], g_[:, 1]); sweep("trim", DG.uv(GP), [(-.0085, -.004), (.0085, -.004), (.0085, .0012), (.005, .0040), (-.005, .0040), (-.0085, .0012)], DG, closed=False)
# ---------- кромка арок: завальцовка и подкрылок
def lip(R, z0, a, b, pr, m="body", n=130):
    z, y = arc_(R, z0, a, b, n); P = pr(-z, y); c = np.array([0, RW, z0]); d = unit((P - c) * [0, 1, 1]); o = []
    for w in np.radians([0, 18, 36, 54, 72, 90]): o.append(P - d * .008 * np.sin(w) - np.array([.008, 0, 0]) * (1 - np.cos(w)))
    o += [P - d * .008 - [.020, 0, 0], P + d * .006 - [.030, 0, 0]]; K.surf(m, np.stack(o, 1), out=np.array([.5, RW, z0])); return P
lip(AO, ZF, a0, 163., side(FA)); lip(BO, ZR, float(np.degrees(np.arctan2(.520 - RW, ZG(.52) - .004 - ZR))), 158., SB)
for z0, R, a, b in ((ZF, AO, 8., 176.), (ZR, BO, 6., 160.)):
    t = np.linspace(a, b, 70); r = R(t) + .012; X = np.interp(np.linspace(0, 1, 8), [0, 1], [.885, .52]); P = np.stack([np.stack([np.minimum(np.full(70, x), .885 - (.115 * step(70, 12, t) + .040 * step(34, 14, t)) * (z0 > 0) - .0005 * j), RW + (r + .008 * (1 - j / 7.)) * np.sin(np.radians(t)), z0 + (r + .008 * (1 - j / 7.)) * np.cos(np.radians(t))], -1) for j, x in enumerate(X)], 1); K.surf("black", P, sgn=1); K.surf("black", P, sgn=-1)
    P = np.stack([np.stack([np.full(70, .52), RW + r * k * np.sin(np.radians(t)), z0 + r * k * np.cos(np.radians(t))], -1) for k in (1., .5, .02)], 1); K.surf("black", P, N=np.broadcast_to([1., 0, 0], P.shape))
mirror("shell_l", "shell")
