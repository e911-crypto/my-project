"""УАЗ Пикап (23632): наружные панели по замерам docs/measure/uaz_pickup.md. Форма — uaz_f.py, линии с фото — uaz_ln.py, арки — uaz_arch.py.
Правый борт — зеркало левого. Запуск: python3 uaz_body.py <куда.glb>"""
import sys, numpy as np, body_lib as BL
from body_lib import *
from imp_lib import *
from imp_lib import smax, step, st as st_
import uaz_f as U
from uaz_f import W, HX, HE, hood, RT, ZF, ZR, RW, WS
import uaz_ln
from mesh_lib import Kit, unit, bend, bend_loop
_n = BL.nrm; BL.nrm = lambda fm, s, t, e=.0025: fm.n(s, t) if hasattr(fm, "n") else _n(fm, s, t, e); nrm = BL.nrm
K = Kit(); K.N = NODES
def nd(n): node(n); K.node(n)
L = uaz_ln.get(); G = .0022      # половина зазора между панелями
# ---------- формы: кабина, кузов, весь борт
def bk(P): x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]; return -(z + 1.222 - .13 * np.maximum(y - 1.33, 0) + .02 * (x / .8) ** 2)
def Fc(P): P = np.asarray(P, float); return np.minimum(smax(U.lower(P), bk(P), .030), U.cab(P))
def Fb(P): P = np.asarray(P, float); return smax(U.lower(P), P[..., 2] + 1.254, .022)
FA = U.F; SD, DG, TP, FR_, WR = side(Fc), diag(Fc, R=2.1), top(FA), front(FA), wrap(FA, 1.0, R=1.1, Rm=2.3); RC, WB, RB = rear(Fc), wrap(Fb, -2.0, R=.95, Rm=2.0, back=True), rear(Fb)
def i1(y, x, v): return np.interp(y, x, v)
def crv(P, d=.012): P = np.asarray(P, float); return dens(P, d, False)
def smooth(P, k=6, d=.010):      # линия с фото: сглажена, шаг d
    P = crv(P, d); w = np.hanning(2 * k + 3)[1:-1]; w /= w.sum(); Q = np.concatenate([2 * P[0] - P[k:0:-1], P, 2 * P[-1] - P[-2:-k - 2:-1]]); o = np.stack([np.convolve(Q[:, i], w, "valid") for i in range(P.shape[1])], 1); o[0], o[-1] = P[0], P[-1]; return o
def poly(pr, *C):      # контур проекции pr из трёхмерных кусков
    q = np.concatenate([pr.uv(np.asarray(c, float)) for c in C]); k = np.linalg.norm(q - np.roll(q, 1, 0), axis=1) > 1.5e-3; q = q[k]; a = .5 * np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]); return q if a > 0 else q[::-1]
def sdf(q, P):      # расстояние до контура, внутри — плюс
    s = q.shape; q = q.reshape(-1, 2); a, b = P, np.roll(P, -1, 0); ab = b - a; o = np.empty(len(q))
    for i in range(0, len(q), 6000): z = q[i:i + 6000]; t = np.clip(((z[:, None] - a) * ab).sum(2) / np.maximum((ab ** 2).sum(1), 1e-12), 0, 1); o[i:i + 6000] = np.linalg.norm(z[:, None] - a - t[..., None] * ab, axis=2).min(1)
    return (np.where(inside(q, P), 1, -1) * o).reshape(s[:-1])
def dent(P, d, w=.010): return lambda a, b: d * step(-w * .2, w, sdf(np.stack(np.broadcast_arrays(a, b), -1), P))      # выемка (d < 0) по контуру
def rp(P, r, d=.012): return dens(bend_loop([np.array(p, float) for p in P], r, 7), d)
def mirror(a, b):      # левое → правое
    g = NODES[a]; o = NODES.setdefault(b, {})
    for m in g: o.setdefault(m, []).extend((v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]) for v, n, f in list(g[m]))
# ---------- общие линии
YD = [.59, .71, .81, .91, 1.0, 1.10, 1.165, 1.29, 1.345]; ZD = [.808, .848, .865, .868, .871, .873, .862, .839, .806]      # передний край передней двери
RAMA = np.array([(1.345, .806), (1.408, .735), (1.491, .641), (1.577, .542), (1.665, .441), (1.746, .350), (1.790, .292), (1.812, .230), (1.823, .150), (1.826, .05)])
YM = [.591, .809, .855, 1.007, 1.104, 1.167, 1.339, 1.593, 1.826]; ZM = [-.083, -.064, -.073, -.076, -.079, -.087, -.106, -.151, -.165]      # шов между дверями
YR = [.588, .705, .807, .907, 1.0, 1.10, 1.165, 1.33, 1.6, 1.826]; ZN = [-.778, -.820, -.872, -.935, -1.000, -1.043, -1.046, -1.047, -1.014, -.984]      # задний край задней двери
def sp(z, y): z, y = np.broadcast_arrays(np.asarray(z, float), np.asarray(y, float)); return SD(-z, y)
def ln(Y, Z, a, b, n=90): y = np.linspace(a, b, n); return sp(pchip(Y, Z, y), y)
dF, dM, dR = ln(YD, ZD, .592, 1.345), ln(YM, ZM, .592, 1.826), ln(YR, ZN, .592, 1.826); q = smooth(RAMA, 4); dA = sp(q[:, 1], q[:, 0]); lin = lambda a, b, y, n=60: sp(np.linspace(a, b, n), np.full(n, y))
zc = np.linspace(.80, 1.935, 100); HED = np.stack([HX(zc), hood(HX(zc), zc), zc], 1)
lamp = L["лампа"]; LT, LO, LB = smooth(lamp[3:9], 3), smooth(lamp[8:15], 3, .006), smooth(lamp[14:22], 5)      # верх, внешний острый конец, низ
LAMP = np.concatenate([smooth(lamp[:4], 3), LT, LO, LB, smooth(np.concatenate([lamp[21:], lamp[:1]]), 3, .006)]); SEAM = smooth(L["шов крыла"], 5)
# арки: радиус по углу
AO = tab([15, 40, 52, 58, 64, 71, 77, 84, 92, 101, 107, 113, 120, 127, 135, 143, 150, 157, 165, 174, 182], [.70, .690, .700, .728, .738, .728, .705, .693, .686, .688, .695, .702, .700, .688, .668, .645, .624, .606, .600, .604, .610]); AI = tab([10, 19, 26, 33, 41, 46, 52, 62, 70, 82, 91, 101, 109, 117, 125, 135, 148, 160, 170, 182], [.655, .634, .612, .606, .606, .604, .600, .604, .593, .567, .553, .550, .558, .554, .530, .495, .466, .443, .438, .436])
BO = tab([-3, 5, 23, 35, 46, 56, 66, 75, 86, 97, 106, 113, 119, 125, 131, 139, 150, 165], [.548, .552, .575, .606, .636, .643, .633, .619, .611, .613, .626, .641, .647, .644, .638, .630, .622, .62]); BI = tab([-3, 5, 18, 30, 42, 50, 61, 72, 85, 97, 106, 113, 120, 127, 134, 143, 151, 161, 170], [.384, .388, .405, .442, .505, .526, .514, .494, .483, .485, .489, .490, .489, .487, .482, .473, .468, .475, .49])
def arc_(R, z0, a, b, n=120): t = np.linspace(a, b, n); r = R(t); t = np.radians(t); return z0 + r * np.cos(t), RW + r * np.sin(t)
def mid(O, I, k): return lambda t: O(t) + (I(t) - O(t)) * k
# ---------- капот
nd("hood"); xs = np.linspace(-.700, .700, 90); zr = lambda x: 1.015 - .36 * x * x
fr = L["капот перёд"]; fx = np.abs(fr[:, 0]); i = np.argsort(fx); fz = lambda x: np.interp(np.abs(x), np.r_[0, fx[i][2:], .619], np.r_[2.013, fr[i, 2][2:], 1.935]); x2 = np.linspace(.617, -.617, 80)
e1 = np.stack([HX(zc[8:]) - G, zc[8:]], 1); q = np.concatenate([np.stack([zr(xs), xs], 1)[::-1], np.stack([zc[8:], -HX(zc[8:]) + G], 1), np.stack([fz(x2) - .004, x2], 1)[::-1], np.stack([zc[8:], HX(zc[8:]) - G], 1)[::-1]])
k = np.linalg.norm(q - np.roll(q, 1, 0), axis=1) > 1.5e-3; q = q[k]; q = q if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]) > 0 else q[::-1]; patch("body", q, fm=TP, st=.020, fl=.016)
for x in (-.30, .30): K.rbox("black", (x, float(hood(np.array([x]), np.array([.96]))[0]) + .006, .955), (.030, .012, .018), .004, 3); K.cyl("chrome", (x, float(hood(np.array([x]), np.array([.96]))[0]) + .008, .947), (x, float(hood(np.array([x]), np.array([.96]))[0]) + .009, .9445), .002, 8)
# ---------- крыло
nd("shell_l"); a0, a1 = 54., 176.; z, y = arc_(mid(AO, AI, .35), ZF, a1, a0); ar = sp(z, y)
cap = SD(np.linspace(-.806, -.80, 6), np.linspace(1.345, 1.352, 6)); rear_top = np.stack([np.linspace(.815, HX(.80), 12), np.full(12, 1.36), np.linspace(.806, .80, 12)], 1); rear_top = DG(*DG.uv(rear_top).T)
fend = poly(DG, sp(np.linspace(z[0], .800, 8), np.linspace(y[0], .575, 8)), dF[2:], rear_top, HED, LT, LO, SEAM, ar[::-1]); patch("body", shrink(fend, G), fm=DG, st=.018, fl=.014)
# ---------- боковина: крыша, стойка, задняя четверть, порог
ws = smooth(np.array([(.688, 1.371, .84), (.712, 1.385, .815), (.717, 1.424, .766), (.710, 1.508, .666), (.692, 1.629, .525), (.669, 1.755, .378), (.655, 1.807, .322), (.622, 1.832, .306), (.56, 1.840, .315), (.451, 1.845, .330), (.178, 1.852, .360), (0, 1.854, .366)]), 3); FW = front(Fc); WSO = FW(ws[:, 0], ws[:, 1])
sx = lambda t: np.stack([.735 * np.sin(t) ** .32 if False else t], 0)
def corner():      # задний угол кабины: от пояса вверх через крышу до середины
    o = []
    for y in np.linspace(.93, 1.80, 74): o.append(((float(W(y)), y, float(-1.222 + .13 * max(y - 1.33, 0)) - .02 * (float(W(y)) / .8) ** 2), (1., 0.)))
    for a in np.linspace(8, 82, 9): r = np.radians(a); o.append(((.690 + .045 * np.cos(r), 1.838 + .045 * np.sin(r) - .0, -1.158 - .015), (np.cos(r), np.sin(r))))
    for x in np.linspace(.66, 0, 46): o.append(((x, 1.893 - .014 * (x / .7) ** 2, -1.150 - .02 * (x / .8) ** 2), (0., 1.)))
    P = np.array([q[0] for q in o]); n = np.array([(q[1][0], q[1][1], -1.) for q in o]); n /= np.linalg.norm(n, axis=1, keepdims=True); return hit(Fc, P + n * .12, -n, .4, 200)
CR = corner(); CR = dens(CR, .012, False)
for _ in range(14):      # угол скруглён в трёх направлениях: точку, мимо которой проходит луч, сдвигаем вперёд до поверхности
    e = np.abs(DG(*DG.uv(CR).T) - CR).max(1) > .007
    if not e.any(): break
    CR[e, 2] += .003
q_ = DG(*DG.uv(CR).T); CR = q_; z_ = np.convolve(np.pad(CR[:, 2], 4, "edge"), np.hanning(11)[1:-1] / np.hanning(11).sum(), "valid"); CR[:, 2] = np.maximum(z_, CR[:, 2]); CR = DG(*DG.uv(CR).T); print("угол кабины: наибольший промах %.3f" % np.abs(np.diff(CR, axis=0)).max()); z, y = arc_(mid(BO, BI, .35), ZR, 57., -1.); m = z > -1.225; ar = sp(z[m], y[m]); P0 = CR[0]
bot = sp(np.linspace(ar[-1][2], .90, 90), np.full(90, .455)); i0 = int(np.argmin(np.abs(CR[:, 1] - ar[0][1]))) if ar[0][1] > CR[0, 1] else 0
base = DG(*DG.uv(np.stack([np.linspace(.832, .690, 12), np.linspace(1.352, 1.371, 12), np.linspace(.800, .84, 12)], 1)).T)
def on_axis(P):      # точка поверхности точно на оси машины: проекция идёт под 45°, высоту уточняем повтором
    P = np.array(P, float); P[:, 0] = 0.
    for _ in range(6): Q = DG(*DG.uv(P).T); P[:, 1] += (Q[:, 1] - P[:, 1]) * .9 if False else (Q[:, 1] - P[:, 1]); P[:, 0] = 0.
    return P
roofc = on_axis(np.stack([np.zeros(90), np.full(90, 1.9), np.linspace(-1.150, .366, 90)], 1)); CR[-1:] = on_axis(CR[-1:]); roofc = roofc[roofc[:, 2] > CR[-1, 2] + .004]
print("ось крыши: x до %.4f" % np.abs(DG(*DG.uv(roofc).T)[:, 0]).max())
sidep = poly(DG, bot, sp(np.linspace(.895, .815, 9), np.linspace(.47, .586, 9)), lin(.81, -.776, .586, 80), dR, lin(-.985, .05, 1.826, 60), dA[::-1], base, WSO[2:], roofc[::-1], CR[::-1][:len(CR) - i0], ar); patch("body", sidep, fm=DG, st=.020, fl=.014)
# решётка стойки: чёрная накладка с рёбрами
yv = np.linspace(1.330, 1.822, 40); zv0 = np.interp(yv, [1.33, 1.6, 1.826], [-1.052, -1.019, -.989]); zv1 = np.interp(yv, [1.33, 1.82], [-1.146, -1.078]); q = np.concatenate([np.stack([-zv0, yv], 1), np.stack([-zv1, yv], 1)[::-1]]); q = rp(q[[0, 39, 40, 79]][::-1], .012, .010) if False else dens(q[::-1], .012); a = np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]); q = q if a > 0 else q[::-1]
patch("trim", q, fm=lift(SD, .0045), st=.020, fl=.006)
for k in range(6): u = (k + .5) / 6; c = np.stack([-(zv0 + (zv1 - zv0) * u), yv], 1)[2:-2]; sweep("trim", c, box(.0065, .0065, .002), lift(SD, .004), closed=False)
# ---------- арочные накладки
def roll(P0_, P1_, n):      # завёрнутая кромка: полка внутрь арки
    d = unit((P1_ - P0_) * [0, 1, 1]); o = [P1_ + d * .012 * (np.sin(w) - 1) - [.012 * (1 - np.cos(w)), 0, 0] for w in np.radians(np.linspace(15, 90, 6))]
    return o + [P1_ - [.030, 0, 0], P1_ + d * .004 - [.085, 0, 0]]
def cap_(m, e, s):      # торец накладки: между сечением и его хордой
    e = np.asarray(e); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]; h = e[0] + (e[-1] - e[0]) * (u / u[-1])[:, None]; K.surf(m, np.stack([e, h], 1), N=np.broadcast_to(np.asarray(s, float), (len(e), 2, 3)))
def lip(Op, Ip, m, stp=0., ends=(None, None), k=.97):      # накладка между двумя линиями: O — на кузове, I — кромка арки
    n = len(Op); R = []
    if stp: R.append(Op - [.004, 0, 0])
    for q in np.linspace(0, 1, 15): P = Op + (Ip - Op) * q * k; P[:, 0] = Op[:, 0] + stp + (Ip[:, 0] - Op[:, 0] - stp) * np.sin(np.pi / 2 * min(q / .80, 1)) ** 1.15; R.append(P)
    R += roll(Op, Ip, n); P = np.stack(R, 1); mid_ = np.array([0., RW, np.median(Ip[:, 2])]); K.surf(m, P, out=mid_)
    for i, e in ((0, ends[0]), (-1, ends[1])):
        if e is not None: cap_(m, P[i], e)
    return P
def flare(O, I, z0, ao, ai, m, stp, n=110, xi=.965, ends=(None, None)):      # углы концов у внешней и внутренней линий свои: шов с бампером горизонтальный
    to, ti = np.linspace(*ao, n), np.linspace(*ai, n); r0, r1 = O(to), I(ti); pr = side(FA); Op = pr(-(z0 + r0 * np.cos(np.radians(to))), RW + r0 * np.sin(np.radians(to))); Ip = np.stack([np.full(n, xi), RW + r1 * np.sin(np.radians(ti)), z0 + r1 * np.cos(np.radians(ti))], 1); return lip(Op, Ip, m, stp, ends)
flare(AO, AI, ZF, (51.55, 178.), (61.9, 178.), "body", .006, ends=(None, (0, -1, 0))); flare(BO, BI, ZR, (1., 137.0), (1., 126.8), "body", .006, ends=((0, -1, 0), None))
# накладка на бампере: обе линии — с фото (снимок А, снимок Б), кромка к низу подходит к кузову
def rs(P, n=50): P = smooth(np.array(P, float), 3, .004); q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; u = np.linspace(0, q[-1], n); return np.stack([np.interp(u, q, P[:, c]) for c in range(3)], 1)
OF = rs([(.855, .912, 1.803), (.862, .844, 1.824), (.859, .770, 1.843), (.843, .680, 1.859), (.823, .604, 1.878), (.790, .520, 1.885)])
IF = rs([(.965, .910, 1.663), (.963, .863, 1.739), (.955, .794, 1.791), (.940, .709, 1.832), (.922, .640, 1.855), (.900, .566, 1.880)])
OR = rs([(.932, .802, -2.085), (.927, .768, -2.083), (.922, .711, -2.090), (.913, .622, -2.106), (.901, .516, -2.130)])
IR = rs([(.965, .784, -1.930), (.965, .753, -1.942), (.962, .698, -1.963), (.955, .619, -1.998), (.945, .516, -2.038)])
OF[:, 0] = np.maximum(side(FA)(-OF[:, 2], OF[:, 1])[:, 0], .5); OR[:, 0] = side(Fb)(-OR[:, 2], OR[:, 1])[:, 0]
pf = lip(OF, IF, "body", 0., (None, (0, -1, 0))); pr_ = lip(OR, IR, "body", .010, (None, (0, -1, 0)))
def edge_r(I, P, z0):      # радиус кромки арки с учётом накладки на бампере
    t = np.degrees(np.arctan2(P[:, 1] - RW, P[:, 2] - z0)); r = np.hypot(P[:, 1] - RW, P[:, 2] - z0); k = np.argsort(t); t, r = t[k], r[k]; return lambda a: np.where((a >= t[0]) & (a <= t[-1]), np.interp(a, t, r), I(a))
AI2, BI2 = edge_r(AI, IF, ZF), edge_r(BI, IR, ZR)
# подкрылки: кончаются выше нижних кромок накладок
for z0, I, a, b in ((ZF, AI2, 24., 176.), (ZR, BI2, 3., 158.)):
    t = np.linspace(a, b, 60); r = I(t) + .006; X = [np.interp(t, [24, 58], [.735, .870]) * (1 - j / 7.) + .52 * j / 7. for j in range(8)]; P = np.stack([np.stack([x, RW + (r + .010 * (1 - j / 7.)) * np.sin(np.radians(t)), z0 + (r + .010) * np.cos(np.radians(t))], -1) for j, x in enumerate(X)], 1); K.surf("black", P, out=None, sgn=1); K.surf("black", P, out=None, sgn=-1)
    P = np.stack([np.stack([np.full(60, .52), RW + r * k * np.sin(np.radians(t)), z0 + r * k * np.cos(np.radians(t))], -1) for k in (1., .5, .02)], 1); K.surf("black", P, N=np.broadcast_to([1., 0, 0], P.shape))
mirror("shell_l", "shell")
