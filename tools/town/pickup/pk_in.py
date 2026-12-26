"""Салоны пикапов: общие детали — местные оси, строчка, мягкие подушки, подголовник, переднее сиденье, дефлектор. Место сидений и пол задаёт cabin()."""
from pk_lib import *
from mesh_lib import unit, bend, rrect, rot
DS = np.zeros(3); FLR = .6
def cabin(ds, flr):
    global DS, FLR
    DS = np.array(ds, float); FLR = flr
def fr(c, tilt=0., yaw=0.):      # местные оси: x вправо от водителя, y вверх, z к водителю; tilt — наклон лица вверх, yaw — разворот к середине
    R0 = np.array([[-1., 0, 0], [0, 1, 0], [0, 0, -1]]).T; R = rot((0, 1, 0), yaw) @ rot((1, 0, 0), tilt) @ R0; return np.array(c, float), R
def crvp(t, x, y): return pchip(np.asarray(x, float), np.asarray(y, float), np.asarray(t, float))
def cr_(P, n):      # гладкая линия через точки, n точек с ровным шагом
    P = np.array(P, float); q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; u = np.linspace(0, q[-1], 400); Q = np.stack([pchip(q, P[:, c], u) for c in range(P.shape[1])], 1); q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; u = np.linspace(0, q[-1], n); return np.stack([np.interp(u, q, Q[:, c]) for c in range(P.shape[1])], 1)
def stitches(L, N, st=.0056, ln_=.0042, r=.00038, m="stitch"):      # строчка: короткие стежки вдоль линии L с нормалями N
    L = np.array(L, float); q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]; V, NN, F = [], [], []; k = 0
    for a in np.arange(.004, q[-1] - ln_, st):
        p, e = (np.array([np.interp(v, q, L[:, c]) for c in range(3)]) for v in (a, a + ln_)); n = unit(np.array([np.interp(a, q, N[:, c]) for c in range(3)])); t = unit(e - p); b = np.cross(t, n)
        S_ = [p - n * r, p + n * r * .9 + t * r * 1.5, e + n * r * .9 - t * r * 1.5, e - n * r]; v = np.array([s + b * r * g for g in (-1, 1) for s in S_]); V.append(v); NN.append(unit(v - (p + e) / 2 + n * r)); F.append(np.array([(0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (0, 3, 2), (0, 2, 1), (4, 5, 6), (4, 6, 7)]) + k); k += 8
    if V: K.put(m, np.concatenate(V), np.concatenate(NN), np.concatenate(F))
# ------------------------------------------------------------ мягкие подушки: сечение ходит вдоль линии C(v); середина — ткань с точками, бока — гладкая ткань, двойная белая строчка
def soft(C, U, W, X0, HB, T, r=.05, mc="seatc", ms="seats", xt=.05, seams=(), double=True, crown=.010, x_c=0.):
    n = len(C); q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; d = np.minimum(q, q[-1] - q); e = np.sqrt(np.clip(1 - (1 - np.clip(d / r, 0, 1)) ** 2, 0, 1)); X = np.array([1., 0, 0]); f = lambda a: np.broadcast_to(np.asarray(a, float), (n,)); W, X0, HB, T = map(f, (W, X0, HB, T))
    A, B_, D = [], [], []
    for i in range(n):
        w = W[i] * (1 - xt * (1 - e[i]) / .5 * .5); x0 = min(X0[i], w - .05); hb = HB[i]; t = T[i]; mid_ = -t * .45; g = lambda P: np.stack([P[:, 0], mid_ + (P[:, 1] - mid_) * e[i]], 1)
        a = np.linspace(-x0, x0, 27); ha = crown * (1 - (a / x0) ** 2) - .0050 * np.exp(-((x0 - np.abs(a)) / .0045) ** 2)
        for s_ in seams: ha = ha - .006 * np.exp(-((q[i] - s_) / .006) ** 2)
        s = cr_([(x0, -.0050), (x0 + .004, -.0012), (x0 + (w - x0) * .30, hb * .55 + .001), (x0 + (w - x0) * .60, hb), (w - .018, hb * .80), (w - .001, hb * .10 - t * .10), (w, -t * .45), (w - .008, -t * .80), (w - .035, -t)], 44)
        A.append(g(np.stack([a, ha], 1))); B_.append(g(s)); D.append(g(np.stack([np.linspace(w - .035, -w + .035, 9), np.full(9, -t)], 1)))
    P3 = lambda Q: C[:, None] + X * (np.array(Q)[..., 0:1] + x_c) + U[:, None] * np.array(Q)[..., 1:2]; o = C[:, None] - U[:, None] * (T[:, None, None] * .45) + X * x_c
    a, b, c = P3(A), P3(B_), P3(D); K.surf(mc, a, out=o); K.surf(ms, b, out=o); bm = np.array(B_) * [-1, 1]; bm = P3(bm); K.surf(ms, bm, out=o); K.surf("seatb", c, out=o)
    for S_, sg in ((b, 1), (bm, -1)):      # две строчки по боку у шва
        dN = unit(np.cross(np.gradient(S_, axis=0), np.gradient(S_, axis=1))); dN = dN * np.sign((dN * (S_ - o)).sum(-1, keepdims=True)); lo, hi = np.searchsorted(q, r * .55), np.searchsorted(q, q[-1] - r * .55)
        for j in ((5, 9) if double else (5,)): stitches(S_[lo:hi, j] + dN[lo:hi, j] * .0010, dN[lo:hi, j])
def frame2(P): t = unit(np.gradient(P, axis=0)); return np.cross(t, [1., 0, 0])      # нормаль линии в плоскости y–z, «вверх» для хода назад
def head(c, w=.27, x_c=0.):      # подголовник на двух стержнях
    c = np.array(c, float); R = rot((1, 0, 0), -12); f = lambda P, N: .006 * np.clip(N[..., 2], 0, 1) * np.cos(P[..., 0] / w * 2.6) - .004 * np.exp(-((np.abs(P[..., 0]) - w * .30) / .004) ** 2) * np.clip(N[..., 2] * 2, 0, 1)
    K.rbox("seats", c, (w, .175, .100), .040, 8, R, None, f, .008); [K.cyl("chrome", c + [x, -.17, -.030], c + [x, -.05, -.004], .0062, 14) for x in (-.06, .06)]; [K.lathe("black", [(0, 0), (.015, 0), (.015, .006), (.011, .010), (0, .010)], c + [x, -.155, -.027], (0, 1, .2), 20) for x in (-.06, .06)]
def front_seat(nm, xc, inn):      # inn — сторона середины машины (−1 для левого)
    nd(nm); K.at((xc, DS[1], DS[2])); g = np.linspace(0, 1, 64)
    C = np.stack([0 * g, crvp(g, [0, .10, .35, .8, 1], [.955, .985, .985, .950, .940]), .235 - .515 * g], 1); U_ = -frame2(C[::-1])[::-1]; U_ = U_ * np.sign(U_[:, 1:2]); soft(C, U_, crvp(g, [0, .12, .5, 1], [.235, .258, .262, .245]), .158, crvp(g, [0, .3, 1], [.012, .030, .034]), .125, .055)
    B = np.stack([0 * g, .945 + .585 * g, crvp(g, [0, .25, .6, 1], [-.225, -.262, -.340, -.440])], 1); Ub = frame2(B); Ub = Ub * np.sign(Ub[:, 2:3]); soft(B, Ub, crvp(g, [0, .3, .7, 1], [.235, .262, .250, .205]), crvp(g, [0, 1], [.150, .128]), crvp(g, [0, .4, 1], [.030, .042, .018]), crvp(g, [0, .5, 1], [.120, .115, .085]), .05)
    head((0, 1.655, -.458)); K.surf("seatb", np.stack([np.stack([np.linspace(-.17, .17, 5), np.full(5, 1.02 + .40 * v), np.full(5, -.372 - .125 * v)], 1) for v in np.linspace(0, 1, 9)]), out=np.array([0, 1.2, 0.]))      # карман спинки
    for x in (-.205, .205):      # салазки, стойки
        K.sweep("steel", [(x, FLR + .016, .20), (x, FLR + .016, -.30)], [(-.019, 0), (.019, 0), (.019, .026), (.013, .026), (.013, .006), (-.013, .006), (-.013, .026), (-.019, .026)], (0, 1, 0)); K.rbox("black", (x, FLR + .062, -.03), (.022, .046, .46), .006)
        [K.bolt((x, FLR + .023, z), (0, 1, 0), .006, "steel", True) for z in (.185, -.285)]
        K.plate("black", rp([(-.215, .775), (.20, .775), (.235, .835), (.215, .870), (-.24, .905), (-.275, .855)], .03), .016, (x + (.036 if x > 0 else -.036), 0, 0), (0, 0, 1) if x < 0 else (0, 0, -1), (0, 1, 0)) if x < 0 else K.plate("black", rp([(-.20, .775), (.215, .775), (.275, .855), (.24, .905), (-.215, .870), (-.235, .835)], .03), .016, (x + .036, 0, 0), (0, 0, -1), (0, 1, 0))
    out_ = -inn; K.lathe("black", [(0, 0), (.032, 0), (.036, .006), (.036, .018), (.030, .026), (0, .026)], (out_ * .243, .835, -.235), (out_, 0, 0), 36); [K.rbox("black", (out_ * .262, .835 + .034 * np.sin(a), -.235 + .034 * np.cos(a)), (.016, .009, .009), .003) for a in np.linspace(0, 2 * np.pi, 12, endpoint=False)]
    K.tube("steel", bend([(-.17, FLR + .06, .19), (-.17, FLR + .045, .275), (.17, FLR + .045, .275), (.17, FLR + .06, .19)], .03), .0065, 12); K.rbox("black", (out_ * .249, .855, .04), (.012, .022, .155), .006)
    bz = inn * .285; K.sweep("black", bend([(bz, .80, -.21), (bz, .93, -.195), (bz, .985, -.185)], .05), [(-.014, -.006), (.014, -.006), (.014, .006), (-.014, .006)], (1, 0, 0)); K.rbox("black", (bz, 1.000, -.182), (.030, .070, .046), .007, 5, rot((1, 0, 0), 9)); K.rbox("red", (bz, 1.036, -.176), (.022, .010, .034), .003, 4, rot((1, 0, 0), 9))      # замок ремня с красной клавишей
    K.at()
def vent(w, h, n, tab=0., house=None, wheel=True):      # дефлектор: рамка, ламели, за ними отвесные, движок и колёсико
    o = rrect(w + .010, h + .010, .007, 5); i = rrect(w, h, .004, 5); K.plate(house or "black", o, .012, (0, 0, .004), holes=[i], ch=.0016); K.rbox("black", (0, 0, -.034), (w, h, .004), .001)
    for s in (-1, 1): K.rbox("black", (s * w / 2, 0, -.016), (.002, h, .036), .0005); K.rbox("black", (0, s * h / 2, -.016), (w, .002, .036), .0005)
    for k in range(n): y = -h / 2 + h * (k + .5) / n; K.sweep("trimd", [(-w / 2, y, -.002), (w / 2, y, -.002)], [(-.0085, -.0009), (-.004, -.0016), (.006, -.0012), (.0085, 0), (.006, .0012), (-.004, .0016), (-.0085, .0009)], (0, 1, .16), cr=50.)
    for k in range(6): x = -w / 2 + w * (k + .5) / 6; K.rbox("black", (x, 0, -.020), (.0016, h - .002, .016), .0006)
    K.rbox("trimd", (tab, 0, .0055), (.030, .009, .012), .003)
    if wheel: K.plate("black", rrect(.042, .008, .004, 5), .004, (0, -h / 2 - .017, .0046)); a = np.linspace(.35, np.pi - .35, 20); K.surf("trimd", np.stack([np.stack([.024 * np.cos(a), np.full(20, -h / 2 - .017 + y), .0245 * np.sin(a) - .0145 - .0010 * (np.arange(20) % 2)], 1) for y in (-.0026, .0026)]), out=np.array([0, -h / 2 - .017, -.1]))
