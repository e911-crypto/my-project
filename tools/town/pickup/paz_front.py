"""ПАЗ-3205: передняя часть кузова (маска) гладкой поверхностью — стойки, крыша, рама стёкол с резиной, стёкла за угол, капот, решётки, бампер.
Размеры: сечения бортов и крыши — с модели (sec.py), места деталей — с фото ПАЗ-32053 спереди (масштаб по ширине кузова 2,41 м). Оси игры: x — влево, y — вверх, z — вперёд.
python3 paz_front.py <front.glb>"""
import bpy, sys, numpy as np
from mathutils.geometry import delaunay_2d_cdt
from mathutils import Vector
OUT = sys.argv[1]; ZC = 2.4965
def pchip(x, y, q):
    x, y = np.asarray(x, float), np.asarray(y, float); h = np.diff(x); d = np.diff(y) / h; m = np.zeros(len(x)); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0: a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    q = np.clip(q, x[0], x[-1]); i = np.clip(np.searchsorted(x, q) - 1, 0, len(h) - 1); t = (q - x[i]) / h[i]
    return (1 + 2 * t) * (1 - t) ** 2 * y[i] + t * (1 - t) ** 2 * h[i] * m[i] + t * t * (3 - 2 * t) * y[i + 1] + t * t * (t - 1) * h[i] * m[i + 1]
# --- сечение у шва с кузовом: полуширина по высоте (левый и правый борт модели чуть разные) и вынос середины вперёд
YS = [.42, .6, .8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.4, 2.6, 2.70, 2.75, 2.794, 2.832, 2.855, 2.878, 2.897, 2.917, 2.929, 2.934, 2.9365]
XL = [1.171, 1.174, 1.179, 1.183, 1.187, 1.189, 1.188, 1.180, 1.171, 1.161, 1.150, 1.142, 1.134, 1.118, 1.092, 1.046, 1.0, .905, .80, .60, .40, .20, .10]
XR = [1.171, 1.176, 1.186, 1.194, 1.201, 1.202, 1.198, 1.187, 1.178, 1.169, 1.157, 1.142, 1.132, 1.114, 1.090, 1.046, 1.0, .905, .80, .60, .40, .20, .10]
ZF = [2.966, 2.971, 2.976, 2.978, 2.979, 2.979, 2.972, 2.950, 2.926, 2.902, 2.877, 2.852, 2.839, 2.832, 2.8255, 2.817, 2.808, 2.792, 2.768, 2.715, 2.63, 2.55, 2.50]
Y = np.arange(.42, 2.9365, .0008); fl, fr, fz = pchip(YS, XL, Y), pchip(YS, XR, Y), pchip(YS, ZF, Y)
T = np.concatenate([[0], np.cumsum(np.maximum.reduce([np.hypot(np.diff(Y), np.diff(fz)), np.hypot(np.diff(Y), np.diff(fl))]))]) + .42
RT = np.arange(T[0], T[-1], .004); RY = np.interp(RT, T, Y); K = 420
def row(y):      # сечение на высоте y: от середины к шву, левая и правая половины
    R = []
    for f in (fl, fr):
        X, Z = np.interp(y, Y, f), np.interp(y, Y, fz); a, b, c = min(.275, .55 * X), min(.36, .80 * (Z - ZC)), .022 * (X / 1.19) ** 2; u = X - a * (1 - np.sin(np.linspace(0, np.pi / 2, 220)))
        u = np.concatenate([np.linspace(0, X - a, 160, endpoint=False), u]); w = np.clip((u - (X - a)) / a, 0, 1); z = Z - c * (u / max(X, 1e-6)) ** 2 - b * (1 - np.sqrt(np.clip(1 - w * w, 0, 1)))
        u, z = np.append(u, [X, X]), np.append(z, [ZC, ZC - .12]); s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(u), np.diff(z)))]); R.append((s, u, z, s[-2]))
    return R
ROW = [row(y) for y in RY]; LAM = np.array([[r[0][3], r[1][3]] for r in ROW])
def lam(t, side): return np.interp(t, RT, LAM[:, 0 if side > 0 else 1])
def T_(y): return np.interp(y, Y, T)
def P0(s, t):
    s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float)); sh = s.shape; s, t = s.ravel(), t.ravel(); f = np.clip((t - RT[0]) / .004, 0, len(RT) - 1.001); i0 = f.astype(int); w = f - i0; o = np.zeros((len(s), 3))
    for k in (0, 1):
        ii = i0 + k; ww = w if k else 1 - w
        for i in np.unique(ii):
            q = np.nonzero(ii == i)[0]
            for sd, h in ((1, 0), (-1, 1)):
                j = q[s[q] >= 0] if sd > 0 else q[s[q] < 0]
                if len(j): S, U, Z, _ = ROW[i][h]; a = np.abs(s[j]); o[j, 0] += ww[j] * sd * np.interp(a, S, U); o[j, 1] += ww[j] * RY[i]; o[j, 2] += ww[j] * np.interp(a, S, Z)
    return o.reshape(sh + (3,))
def nrm(fm, s, t, e=.0025):
    n = np.cross(fm(s + e, t) - fm(s - e, t), fm(s, t + e) - fm(s, t - e)); return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
def off(h, fm=P0):
    def g(s, t):
        d = h(s, t) if callable(h) else h; return fm(s, t) + nrm(fm, np.asarray(s, float), np.asarray(t, float)) * np.asarray(d)[..., None]
    return g
G = {}      # материал → [(V, N, F)]
def put(m, V, N, F): G.setdefault(m, []).append((np.asarray(V, float).reshape(-1, 3), np.asarray(N, float).reshape(-1, 3), np.asarray(F, int).reshape(-1, 3)))
def inside(p, poly):
    x, y = p[:, 0][:, None], p[:, 1][:, None]; a, b = poly, np.roll(poly, -1, 0); c = (a[None, :, 1] > y) != (b[None, :, 1] > y); xx = (b[:, 0] - a[:, 0])[None] * (y - a[None, :, 1]) / np.where(b[:, 1] == a[:, 1], 1e-12, b[:, 1] - a[:, 1])[None] + a[None, :, 0]
    return ((c & (x < xx)).sum(1) % 2) == 1
def far(p, loops, d):
    ok = np.ones(len(p), bool)
    for L in loops:
        a, b = L, np.roll(L, -1, 0); ab = b - a; q = np.clip(((p[:, None] - a[None]) * ab[None]).sum(2) / np.maximum((ab ** 2).sum(1), 1e-12)[None], 0, 1); ok &= (np.linalg.norm(p[:, None] - a[None] - q[..., None] * ab[None], axis=2).min(1) > d)
    return ok
def rr(x0, y0, x1, y1, r=(.03,) * 4, st=.012):      # прямоугольник со скруглениями: низ x0, низ x1, верх x1, верх x0; против часовой
    r = (r,) * 4 if np.isscalar(r) else r; o = []
    for (cx, cy, a0), q in zip([(x0, y0, 180), (x1, y0, 270), (x1, y1, 0), (x0, y1, 90)], r):
        sx, sy = (1 if cx == x0 else -1), (1 if cy == y0 else -1); n = max(3, int(q * 1.571 / min(st, .008)) + 1)
        o += [(cx + sx * q + q * np.cos(np.radians(a0 + 90 * i / n)), cy + sy * q + q * np.sin(np.radians(a0 + 90 * i / n))) for i in range(n + 1)]
    return dens(np.array(o), st)
def dens(L, st, closed=True):
    o = []; n = len(L)
    for i in range(n if closed else n - 1):
        a, b = L[i], L[(i + 1) % n]; m = max(1, int(np.ceil(np.linalg.norm(b - a) / st - 1e-6))); o += [a + (b - a) * j / m for j in range(m)]
    if not closed: o.append(L[-1])
    o = np.array(o); k = np.linalg.norm(o - np.roll(o, 1, 0), axis=1) > 1e-5
    if not closed: k[0] = True
    return o[k]
def frame(L, fm, closed=True):
    p = fm(L[:, 0], L[:, 1]); n = nrm(fm, L[:, 0], L[:, 1])
    if closed: t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    else: t = np.gradient(p, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12); m = np.cross(t, n); return p, n, m / np.linalg.norm(m, axis=1, keepdims=True), t      # m — вправо от хода: наружу у контура против часовой
def band(m, A, Na, B, Nb, closed=True, flip=False):
    n = len(A); V = np.concatenate([A, B]); N = np.concatenate([Na, Nb]); F = []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n; F += [(i, j, n + j), (i, n + j, n + i)] if not flip else [(i, n + j, j), (i, n + i, n + j)]
    put(m, V, N, F)
def fix(V, N, F):
    f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); b = (f * (N[F[:, 0]] + N[F[:, 1]] + N[F[:, 2]])).sum(1) < 0; F = F.copy(); F[b] = F[b][:, [0, 2, 1]]; return F
def patch(m, out, holes=(), fm=P0, st=.018, fl=.012, flh=None, rnd=.0015, back=False, only=None):      # лист по поверхности fm с вырезами и отгибами кромок внутрь
    L = [out] + list(holes); lo, hi = out.min(0), out.max(0); g = np.stack(np.meshgrid(np.arange(lo[0] + st * .5, hi[0], st), np.arange(lo[1] + st * .5, hi[1], st)), -1).reshape(-1, 2); g = g[inside(g, out)]
    for h in holes: g = g[~inside(g, h)]
    g = np.concatenate([g[i:i + 4000][far(g[i:i + 4000], L, st * .42)] for i in range(0, len(g), 4000)]) if len(g) else g
    P = np.concatenate(L + [g]); E = []; b = 0
    for l in L: E += [(b + i, b + (i + 1) % len(l)) for i in range(len(l))]; b += len(l)
    v, _, f, *_ = delaunay_2d_cdt([Vector(q) for q in P], E, [], 0, 1e-7); v = np.array([tuple(q) for q in v]); f = np.array([q for q in f if len(q) == 3]); c = v[f].mean(1); k = inside(c, out)
    for h in holes: k &= ~inside(c, h)
    f = f[k]; V = fm(v[:, 0], v[:, 1]); N = nrm(fm, v[:, 0], v[:, 1]) * (-1 if back else 1); put(m, V, N, fix(V, N, f))
    for i, l in enumerate(L):
        d = fl if i == 0 or flh is None else flh
        if d <= 0: continue
        p, n, mm, _ = frame(l, fm); s = 1 if i == 0 else -1; o = mm * s; h = 1 if not back else -1
        q = p + o * rnd - n * rnd * h; r = p + o * rnd - n * d * h; band(m, p, n * h, q, o, flip=(s * h) > 0); band(m, q, o, r, o, flip=(s * h) > 0)
def sweep(m, L, prof, fm=P0, closed=True, cr=35., caps=True):      # сечение prof [(поперёк, над поверхностью)] вдоль линии L; против часовой, если смотреть вдоль хода
    p, n, mm, t = frame(L, fm, closed); Q = np.array(prof, float); k = len(Q); e = np.roll(Q, -1, 0) - Q; en = np.stack([e[:, 1], -e[:, 0]], 1); en /= np.maximum(np.linalg.norm(en, axis=1, keepdims=True), 1e-12)
    ar = .5 * np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1]); en *= np.sign(ar)
    def vn(i, j): a, b = en[i], en[j]; return (a + b) / np.linalg.norm(a + b) if a @ b > np.cos(np.radians(cr)) else a
    for i in range(k):
        j = (i + 1) % k; na, nb = vn(i, (i - 1) % k), vn(i, j); A = p + mm * Q[i, 0] + n * Q[i, 1]; B = p + mm * Q[j, 0] + n * Q[j, 1]; NA, NB = mm * na[0] + n * na[1], mm * nb[0] + n * nb[1]
        c = len(p); V, N = np.concatenate([A, B]), np.concatenate([NA, NB]); F = np.array([x for a in range(c if closed else c - 1) for x in ((a, (a + 1) % c, c + (a + 1) % c), (a, c + (a + 1) % c, c + a))]); put(m, V, N, fix(V, N, F))
    if not closed and caps:
        for i, s in ((0, -1), (-1, 1)):
            V = p[i] + mm[i] * Q[:, :1] + n[i] * Q[:, 1:]; N = np.repeat(t[i][None] * s, k, 0); F = np.array([(0, a, a + 1) for a in range(1, k - 1)]); put(m, V, N, fix(V, N, F))
def circ(x, y, r, n=48): a = np.linspace(0, 2 * np.pi, n, endpoint=False); return np.stack([x + r * np.cos(a), y + r * np.sin(a)], 1)
def box(w, h, c=.001, y0=0.): return [(-w / 2 + c, y0), (w / 2 - c, y0), (w / 2, y0 + c), (w / 2, y0 + h - c), (w / 2 - c, y0 + h), (-w / 2 + c, y0 + h), (-w / 2, y0 + h - c), (-w / 2, y0 + c)]
def cyl(m, a, b, r, n=20, r2=None):
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); u = np.cross(d, [0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); v = np.cross(d, u); t = np.linspace(0, 2 * np.pi, n, endpoint=False); R = np.outer(np.cos(t), u) + np.outer(np.sin(t), v); r2 = r if r2 is None else r2
    A, B = a + R * r, b + R * r2; V, N = np.concatenate([A, B]), np.concatenate([R, R]); F = np.array([x for i in range(n) for x in ((i, (i + 1) % n, n + (i + 1) % n), (i, n + (i + 1) % n, n + i))]); put(m, V, N, fix(V, N, F))
    for C, c, s in ((A, a, -1), (B, b, 1)): V = np.concatenate([[c], C]); N = np.repeat((d * s)[None], n + 1, 0); F = np.array([(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]); put(m, V, N, fix(V, N, F))
def warp(L, side, m=.0):      # наружная кромка окна идёт по стойке: сдвиг контура к линии шва на этой высоте
    L = L.copy(); q = np.abs(L[:, 0]); w = np.clip((q - .05) / 1.35, 0, 1); L[:, 0] = side * (q + (lam(L[:, 1], side) - lam(T_(2.1), side)) * w); return L
ty = T_
# --- проёмы лобовых стёкол
W0, W1, WB, WT = .034, .115, ty(1.562), ty(2.742); WIN = []
for sd in (1, -1):
    e = lam(ty(2.1), sd) - W1; L = rr(W0, WB, e, WT, (.052, .205, .175, .052), .011); L = warp(L, sd); L = L if sd > 0 else L[::-1]; WIN.append(L)
def shrink(L, d, fm=P0):      # контур внутрь на d
    t = np.roll(L, -1, 0) - np.roll(L, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True); return L - np.stack([t[:, 1], -t[:, 0]], 1) * d
GSK = [(-.034, .001), (-.034, .0065), (-.030, .0095), (-.0215, .0110), (-.0195, .0085), (-.0165, .0085), (-.0145, .0118), (-.004, .0126), (.006, .0110), (.0105, .0075), (.0125, .0025), (.0125, 0.), (0., -.006), (-.020, -.010)]
for L in WIN:
    sweep("rubber", L, [(a, h) for a, h in GSK]); patch("glass", shrink(L, .024), fm=off(-.0005), st=.030, fl=0)
# --- капот, решётки, фары, заборник
HOOD = rr(-.560, ty(.752), .560, ty(1.478), .014); GM = rr(-.545, ty(1.022), .545, ty(1.262), .012); SG, LP, H = [], [], []
for sd in (1, -1):
    e = lam(ty(1.15), sd) - .295; L = rr(.580, ty(1.045), e, ty(1.282), .012); SG.append(L if sd > 0 else (L * [-1, 1])[::-1]); L = rr(.580, ty(.762), e, ty(1.036), (.012, .03, .012, .012)); LP.append(L if sd > 0 else (L * [-1, 1])[::-1])
AIR = rr(-1.185, ty(1.318), -.655, ty(1.486), .028)
# внешняя граница маски: шов с кузовом и низ за бампером
tb, tt = ty(.70), RT[-3]; tv = np.arange(tb, tt, .012); B = [(-s, tb) for s in np.arange(-lam(tb, -1) * 0 + 0, 0, 1)]
OUTL = np.array([(x, tb) for x in np.arange(-lam(tb, -1) + .012, lam(tb, 1), .012)] + [(lam(t, 1), t) for t in tv] + [(x, tt) for x in np.arange(lam(tt, 1), -lam(tt, -1), -.012)] + [(-lam(t, -1), t) for t in tv[::-1]]); OUTL = OUTL[np.linalg.norm(OUTL - np.roll(OUTL, 1, 0), axis=1) > 1e-4]
VENT = rr(-1.02, ty(2.795), 1.02, ty(2.876), .020)
WH = [shrink(L, .004) for L in WIN]
gap = lambda L, d: shrink(L, -d)
patch("body", OUTL, WH + [gap(HOOD, .003), AIR, VENT] + SG + LP, st=.016, fl=.010, flh=.022)
# изнутри: гладкая обшивка стоек и подоконника
IN = OUTL[(OUTL[:, 1] > ty(1.30)) | True]; tb2 = ty(1.30); IN = np.array([(x, tb2) for x in np.arange(-lam(tb2, -1) + .012, lam(tb2, 1), .012)] + [(lam(t, 1), t) for t in tv if t > tb2] + [(x, tt) for x in np.arange(lam(tt, 1), -lam(tt, -1), -.012)] + [(-lam(t, -1), t) for t in tv[::-1] if t > tb2])
patch("wall", IN, [shrink(L, .012) for L in WIN], fm=off(-.030), st=.022, fl=0, flh=.0, back=True)
for L in WIN:      # откос проёма изнутри
    a = shrink(L, .012); p, n, mm, _ = frame(a, off(-.030)); q = P0(a[:, 0], a[:, 1]) - nrm(P0, a[:, 0], a[:, 1]) * .004; f_ = np.array([x for i in range(len(p)) for j in ((i + 1) % len(p),) for x in ((i, j, len(p) + j), (i, len(p) + j, len(p) + i))])
    for m_, A_, B_, N_ in (("wall", p, q, -mm), ("rubber", p, p + mm * .010 - n * .001, -n)): V_, W_ = np.concatenate([A_, B_]), np.concatenate([N_, N_]); put(m_, V_, W_, fix(V_, W_, f_))      # обход граней — по нормали: откос был вывернут, из кабины сквозь него белела краска кузова
# капот
SL = [rr(-.355, ty(.828), -.130, ty(.862), .015, .006), rr(-.112, ty(.828), .112, ty(.862), .015, .006), rr(.130, ty(.828), .355, ty(.862), .015, .006)]
patch("body", HOOD, [GM] + SL, fm=off(.0015), st=.016, fl=.016, flh=.018)
DK = [(GM, .050), (SG[0], .055), (SG[1], .055), (AIR, .045), (HOOD, .075)]
for L, d in DK: patch("black", gap(L, .004), fm=off(-d), st=.05, fl=0)
sweep("rubber", gap(HOOD, .0015), box(.004, .006, .001, -.012))
def grille(L, s0, s1, t0, t1, nr, pitch):
    sweep("bumper", shrink(L, .0055), [(-.0055, -.030), (.0060, -.030), (.0060, .0012), (.0035, .0040), (-.0030, .0040), (-.0055, .0015)]); s0, s1 = s0 + .008, s1 - .008
    for i in range(1, nr):
        t = t0 + (t1 - t0) * i / nr; sg = np.arange(s0, s1 + .001, .020); sweep("bumper", np.stack([sg, np.full(len(sg), t)], 1), [(-.0020, -.026), (.0020, -.026), (.0032, -.004), (.0026, .0002), (0., .0014), (-.0026, .0002), (-.0032, -.004)], closed=False)
    n = max(2, int(round((s1 - s0) / pitch)))
    for i in range(1, n):
        s = s0 + (s1 - s0) * i / n; sweep("bumper", np.array([(s, t0 + .008), (s, (t0 + t1) / 2), (s, t1 - .008)]), [(-.0017, -.024), (.0017, -.024), (.0022, -.006), (0., -.0040), (-.0022, -.006)], closed=False)
grille(GM, -.545, .545, ty(1.022), ty(1.262), 9, .0435)
for sd, L in zip((1, -1), SG): a, b = L[:, 0].min(), L[:, 0].max(); grille(L, a, b, ty(1.045), ty(1.282), 9, .0435)
# знак завода: кольцо и ромб на средней решётке
c0 = ty(1.142); sweep("bumper", circ(0, c0, .056, 72), [(-.007, -.010), (.007, -.010), (.007, .008), (.004, .012), (-.004, .012), (-.007, .008)]); patch("bumper", circ(0, c0, .054, 64), fm=off(-.004), st=.012, fl=0)
D = dens(np.array([(0, c0 - .036), (.034, c0), (.012, c0 + .022), (.012, c0 + .040), (0, c0 + .034), (-.034, c0)]), .006); patch("bumper", D, fm=off(.010), st=.008, fl=.014)
# заборник отопителя: рамка и десять щелей
SLOT = [rr(-1.150 + i * .0465, ty(1.342), -1.150 + i * .0465 + .029, ty(1.462), .013, .006) for i in range(10)]; patch("bumper", shrink(AIR, .001), SLOT, fm=off(.0045), st=.014, fl=.010, flh=.016)
for x in (-1.165, -.675):
    for y in (1.338, 1.466): p = off(.0045)(np.array([x]), np.array([ty(y)]))[0]; n = nrm(P0, np.array([x]), np.array([ty(y)]))[0]; cyl("bright", p, p + n * .003, .0055, 14)
# блок фар: чёрная панель с гнездом фары, указатель поворота и габарит
for sd, L in zip((1, -1), LP):
    hl = circ(sd * .800, ty(.900), .118, 64); hl = hl if True else hl; e = L[:, 0].max() if sd > 0 else -L[:, 0].min(); a, b = 1.000, min(1.140, e - .030)
    TS = rr(a, ty(.898), b, ty(1.006), .006, .006); GS = rr(a, ty(.832), b, ty(.886), .006, .006); TS, GS = [(q if sd > 0 else (q * [-1, 1])[::-1]) for q in (TS, GS)]
    patch("bumper", shrink(L, .001), [hl, gap(TS, .003), gap(GS, .003)], fm=off(-.0035), st=.014, fl=.014, flh=.030)
    sweep("bumper", hl, [(-.004, -.004), (.004, -.004), (.004, .003), (0., .0055), (-.004, .003)]); sweep("black", circ(sd * .800, ty(.900), .113, 64), [(-.010, -.055), (.004, -.055), (.004, -.006), (0., -.004), (-.010, -.030)])
    rib = lambda s, t: .0060 + .0009 * np.cos(2 * np.pi * np.asarray(s) / .0085) + 0 * np.asarray(t)
    patch("olens", TS, fm=off(rib), st=.0022, fl=.014); patch("wlens", GS, fm=off(rib), st=.0022, fl=.014)
# петли капота: две карты, ось, болты
for x in (.370, -.370):
    for y0, y1 in ((1.418, 1.466), (1.482, 1.526)): patch("body", rr(x - .030, ty(y0), x + .030, ty(y1), .006, .006), fm=off(.0060), st=.012, fl=.0065)
    p = off(.0085)(np.array([x - .034, x + .034]), np.array([ty(1.474)] * 2)); cyl("body", p[0], p[1], .0085, 20); cyl("bright", p[0] - [.004, 0, 0], p[1] + [.004, 0, 0], .0040, 12)
    for dx in (-.016, .016):
        for y in (1.436, 1.508): p = off(.0060)(np.array([x + dx]), np.array([ty(y)]))[0]; n = nrm(P0, np.array([x + dx]), np.array([ty(y)]))[0]; cyl("bright", p, p + n * .0045, .0062, 6); cyl("bright", p + n * .0045, p + n * .0062, .0034, 10)
# буквы ПАЗ на капоте и замок
def let(pts, holes=()): patch("black", dens(np.array(pts, float), .006), [dens(np.array(h, float), .006) for h in holes], fm=off(.0095), st=.010, fl=.0085)
y0, y1 = ty(.884), ty(.940); w, b = .064, .019
x = -.209; let([(x, y0), (x + b, y0), (x + b, y1 - b * .9), (x + w - b, y1 - b * .9), (x + w - b, y0), (x + w, y0), (x + w, y1), (x, y1)])
x = -.032; let([(x - .003, y0), (x + b, y0), (x + b + .004, y0 + .014), (x + w - b - .004, y0 + .014), (x + w - b, y0), (x + w + .003, y0), (x + w - .013, y1), (x + .013, y1)], [[(x + b + .008, y0 + .026), (x + w - b - .008, y0 + .026), (x + w - b - .010, y1 - .015), (x + b + .010, y1 - .015)]])
x = .145; let([(x + q, r) for q, r in [(w, y0), (w, y1), (0, y1), (0, y1 - .018), (w - b, y1 - .018), (w - b, y1 - .0215), (.020, y1 - .0215), (.020, y0 + .0215), (w - b, y0 + .0215), (w - b, y0 + .018), (0, y0 + .018), (0, y0)]][::-1])
p = off(.0015)(np.array([0.]), np.array([ty(.790)]))[0]; cyl("bright", p, p + [0, 0, .004], .011, 24); cyl("black", p + [0, 0, .004], p + [0, 0, .0046], .005, 6)
# решётка вентиляции над стёклами с габаритными огнями
SV = []
for x0 in (-.800, -.262, .276):
    for i in range(3): SV.append(rr(x0, ty(2.806 + i * .0225), x0 + .524, ty(2.806 + i * .0225 + .0125), .005, .012))
LM = [rr(.862, ty(2.803), .990, ty(2.868), .008, .006), rr(-.990, ty(2.803), -.862, ty(2.868), .008, .006)]
patch("bumper", shrink(VENT, .001), SV + [gap(q, .003) for q in LM], fm=off(.0070), st=.012, fl=.016, flh=.016); patch("black", VENT, fm=off(-.020), st=.04, fl=0)
for q in LM: patch("wlens", q, fm=off(lambda s, t: .0125 + .0008 * np.cos(2 * np.pi * np.asarray(s) / .0085) + 0 * np.asarray(t)), st=.0024, fl=.014)
# --- бампер: сечение по высоте, к колёсам прижимается к борту
PR = np.array([(.772, .004), (.7735, .040), (.7720, .054), (.766, .062), (.757, .067), (.700, .074), (.640, .076), (.596, .0745), (.588, .0690), (.580, .0665), (.520, .060), (.498, .054), (.488, .046), (.483, .034), (.482, .004)]); pw = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(PR, axis=0).T))]); wt = pw[-1]
def bmp(s, w):
    s, w = np.broadcast_arrays(np.asarray(s, float), np.asarray(w, float)); q = wt - w; y = np.interp(q, pw, PR[:, 0]); o = np.interp(q, pw, PR[:, 1]); e = np.where(s > 0, lam(ty(.62), 1), lam(ty(.62), -1)); k = np.clip((e - np.abs(s) - .02) / .62, 0, 1); k = k * k * (3 - 2 * k)
    t = np.full(s.shape, ty(.62)); B0 = P0(s, t); n = nrm(P0, s, t); r = B0 + n * (o * (.30 + .70 * k))[..., None]; r[..., 1] = y; return r
wy = lambda y: wt - np.interp(-y, -PR[2:, 0], pw[2:])      # высота на лице бампера → координата вдоль сечения
el, er = lam(ty(.62), 1), lam(ty(.62), -1); OB = dens(np.array([(-er + .004, .001), (el - .004, .001), (el - .004, wt - .001), (-er + .004, wt - .001)]), .010); TH = [rr(a, wy(.565), a + .118, wy(.648), .010, .008) for a in (-.545, .427)]
patch("body", OB, TH, fm=bmp, st=.0095, fl=.006, flh=.060); [patch("black", gap(q, .003), fm=off(-.058, bmp), st=.03, fl=0) for q in TH]
for a in (-.486, .486):      # буксирные крюки в окнах бампера
    c = bmp(np.array([a]), np.array([wy(.606)]))[0] - [0, 0, .022]; tq = np.linspace(-.5, 4.3, 26); Q = np.stack([np.zeros(26), np.sin(tq) * .024, np.cos(tq) * .024 - .008], 1) + c
    for i in range(25): cyl("steel", Q[i], Q[i + 1], .0085, 12)
    cyl("steel", c + [0, .028, -.040], c + [0, .028, .004], .011, 14); cyl("steel", c + [-.020, -.004, -.036], c + [.020, -.004, -.036], .010, 12)
# щётки под осями дворников: пыльник на кузове
print("ось дворников:", off(0.)(np.array([.885, -.885]), np.array([ty(1.520)] * 2)).round(4).tolist(), "нормаль", nrm(P0, np.array([.5]), np.array([ty(2.1)])).round(4).tolist()); g = P0(np.array([0., .5, .8, 1.0, 1.2, 1.35]), np.full(6, ty(2.1))); print("стекло y 2.1", g.round(3).tolist(), "до шва", lam(ty(2.1), 1).round(3)); print("номер", bmp(np.array([0.]), np.array([wy(.545)])).round(4).tolist())
yy = np.linspace(.75, 2.90, 87); xx = np.linspace(-1.2, 1.2, 97); ZI = np.zeros((87, 97)); XI = np.zeros((87, 2))      # внутренний предел для торпедо и потолка
for i, y in enumerate(yy):
    R = row(y); XI[i] = [R[0][1][-1], R[1][1][-1]]
    for j, x in enumerate(xx): S_, U, Z, _ = R[0 if x >= 0 else 1]; ZI[i, j] = np.interp(min(abs(x), U[-3] - .001), U[:-2], Z[:-2])
np.savez(OUT.replace("front.glb", "") + "../../../../cars/front_in.npz", yy=yy, xx=xx, ZI=ZI, XI=XI)
bpy.ops.wm.read_factory_settings(use_empty=True); tot = 0
def emit(name, mats):
    global tot; me = bpy.data.meshes.new(name); V, N, F, M = [], [], [], []; b = 0; ks = [k for k in G if k in mats]
    for i, k in enumerate(ks):
        me.materials.append(bpy.data.materials.new(k))
        for v, n, f in G[k]: V.append(v); N.append(n); F.append(f + b); M.append(np.full(len(f), i)); b += len(v)
    V, N, F, M = np.concatenate(V), np.concatenate(N), np.concatenate(F), np.concatenate(M); a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) > 1e-10; F, M = F[a], M[a]
    me.from_pydata(np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1).tolist(), [], F.tolist()); me.polygons.foreach_set("material_index", M.astype(np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); me.normals_split_custom_set_from_vertices(np.stack([N[:, 0], -N[:, 2], N[:, 1]], 1).tolist())
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, me)); tot += len(F); print(name, len(F), {k: sum(len(f) for _, _, f in G[k]) for k in ks})
emit("front", set(G) - {"glass"}); emit("front_glass", {"glass"}); print("граней", tot)
bpy.ops.object.select_all(action="SELECT"); bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_yup=True, export_texcoords=False, export_normals=True)
