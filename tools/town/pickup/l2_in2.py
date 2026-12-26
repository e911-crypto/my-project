"""Mitsubishi L200: обшивки дверей, стоек, потолка и задней стенки, ремни, козырьки, зеркало, плафоны, ручки. Двери и потолок — по снимкам cb/interior_img_01 (водительская) и ae/a03 (задняя, стойки, поручни), не попавшее в снимки — ОЦЕНКА."""
from l2_in import *
import icons
from pillar import apillar, tweeter
def _top(z):      # верх проёмов дверей по длине машины
    o = np.concatenate([OUT["f"], OUT["r"]]); m = np.abs(-o[:, 0] - z) < .035; return float(o[m][:, 1].max())
ytop = lambda z: np.array([_top(v) for v in np.atleast_1d(z)])
def onto(f, z, y, d=0.):      # место на внутренней обшивке: z — внутрь салона, y — вверх
    P, n = f(np.array([-z]), np.array([y]))[0], -f.n(np.array([-z]), np.array([y]))[0]; u = np.array([0, 1., 0]); u = unit(u - n * (u @ n)); return P + n * d, np.stack([np.cross(u, n), u, n], 1)
up = lambda q, y: cl(np.array([p for p in q if p[1] < y]))
def edge_(o, y, s): z = -o[:, 0]; return np.array([(lambda q: q.min() if s < 0 else q.max())(z[np.abs(o[:, 1] - v) < .025]) for v in np.atleast_1d(y)])
def sill(k):      # низ стекла по длине двери
    q = WIN[k]; zq = -q[:, 0]; Z = np.linspace(zq.min() + .012, zq.max() - .012, 40); Y = np.array([q[np.abs(zq - z) < .016][:, 1].min() for z in Z]); return lambda z: np.interp(z, Z, Y)
AR = {"f": (.415, -.105), "r": (-.255, -.70)}; YA = {"f": lambda z: np.interp(z, [-.12, .10, .40], [1.000, 1.022, 1.050]), "r": lambda z: np.interp(z, [-.70, -.45, -.25], [1.005, 1.018, 1.030])}; HZ = {"f": (.412, 1.138), "r": (-.300, 1.186)}
def capz(z1, z0, w, n=9): t = np.linspace(-90, 90, n) * np.pi / 180; r = w / 2; return np.concatenate([np.stack([z1 - r + r * np.cos(t), r * np.sin(t)], 1), [(z0, r), (z0, -r)]])      # полоса со скруглённым передним концом
DR = {}
for k in "fr":
    nd("trim_" + k + "l"); z1, z0 = AR[k]; o = shrink(OUT[k], .034); h = shrink(WIN[k], -.010); SL = sill(k); ya = YA[k]
    patch("trimd", o, [h], lift(SD, lambda a, b, SL=SL: -.026 - .020 * step(-.030, -.006, b - SL(-a))), st=.022, fl=.016, flh=.030, back=True)      # рамка двери изнутри
    lo = shrink(OUT[k], .026); lo = cl(dens(cl(np.array([p for p in lo if p[1] < SL(-p[0]) - .010])), .012)); ins = zy({"f": [(.175, 1.180), (.095, 1.092), (-.075, 1.080), (-.082, 1.170)], "r": [(-.385, 1.186), (-.480, 1.100), (-.860, 1.110), (-.905, 1.196)]}[k], .016)
    za0 = z1 - .028 - (.300 if k == "f" else .270)
    def arm(a, b, k=k, lo=lo, SL=SL, ya=ya, z0=z0, z1=z1, ins=ins, za0=za0, chev=False):      # толщина двери внутрь салона: скруглённый борт, подлокотник, карман, вставка с прошивкой, ямка ручки
        a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); z = -a; q = np.stack([a, b], -1); e = np.clip(sdf(q, lo) / .062, 0, 1); d = .050 + (.068 + (.020 * step(.02, .34, z) if k == "f" else 0.)) * np.sin(e * np.pi / 2) * (1 - step(.495, .625, z) if k == "f" else 1.)
        y = ya(z) + .010 * (1 - step(za0 - .010, za0 + .004, z)); end = step(z0 - .05, z0 + .09, z) * (1 - step(z1 - .045, z1 + .030, z)); d = d + (.076 - (.016 * step(.02, .34, z) if k == "f" else 0.)) * end * (1 - step(y - .011, y + .010, b)) * step(y - .150, y - .028, b) ** .8
        s = np.clip(sdf(q, ins), -.02, .03); d = d + .0075 * step(-.004, .014, s)
        if chev: d = d + .0012 * step(.0, .004, s); sg_ = -1 if k == "f" else 1; [None for _ in ()]; zt, y0_, dy = ((.050, 1.128, .026) if k == "f" else (-.520, 1.134, .026)); d = d - sum(.0046 * step(.006, .014, s) * np.exp(-((b - (y0_ + i_ * dy) - .55 * np.maximum(z - (zt - .035 * i_), 0)) / .0036) ** 2) for i_ in (0, 1))
        hz, hy = HZ[k]; r_ = np.hypot(np.maximum(np.abs(z - hz) - .040, 0), np.maximum(np.abs(b - hy) - .006, 0)); d = d - .026 * (1 - step(.018, .030, r_)) - .0030 * np.exp(-((r_ - .034) / .004) ** 2)
        p1 = .56 if k == "f" else -.27; p0 = -.10 if k == "f" else -.60; pk = step(p0, p0 + .05, z) * (1 - step(p1 - .06, p1, z)) * (1 - step(.822, .846, b)) * step(.655, .700, b); return -(d + .034 * pk)
    TR = lift(SD, arm); DR[k] = TR; patch("dash", lo, [], TR, st=.0074, fl=.034, back=True, rings=(.003, .007, .012, .018, .025, .032, .039, .046, .053, .060, .067)); TI = lift(SD, lambda a, b, f_=arm: f_(a, b, chev=True)); patch("leather2", ins, [], TI, st=.0036, fl=.004, back=True)      # вставка с двумя простроченными изломами
    for m_, dd in ((.0095, 0.), ):      # двойная строчка по краю вставки
        si = shrink(ins, m_); PS = lift(TI, -.0006); si = np.r_[si, si[:1]]; stitches(PS(si[:, 0], si[:, 1]), -PS.n(si[:, 0], si[:, 1]), .0085, .0055, .0005, "stitchd")
    hz, hy = HZ[k]; c, R = onto(TR, hz, hy, .001); K.at(c, R); K.plate("black", rrect(.122, .054, .024, 8), .016, (0, 0, .012), holes=[rrect(.106, .039, .017, 8)], ch=.0025); K.plate("dial", rrect(.110, .042, .018, 8), .002, (0, 0, -.004)); f = 1      # ручка открывания: рамка, хромированный рычаг, кнопка замка
    K.sweep("chrome", [(-.046, -.003, .004), (-.036, -.002, .012), (-.010, .000, .016), (.022, .002, .015), (.030, .002, .010)], [(.0105 * np.cos(v), .0036 * np.sin(v)) for v in np.linspace(0, 2 * np.pi, 20, endpoint=False)], (0, 1, 0), cr=60.); K.rbox("btn", (.041, .000, .007), (.013, .021, .008), .0028); K.rbox("red", (.041, .013, .0072), (.009, .0022, .0066), .0008, 2); K.at()
    # накладка подлокотника сверху: глянец, серебристый борт со стороны салона, хромированный овал ручки-кармана
    zc = (z1 + z0) / 2; L_ = (.300 if k == "f" else .270); za = z1 - .028; zm = za - L_ / 2; P0 = TR(np.array([-(zm)]), np.array([float(ya(zm)) - .030]))[0]; tl_ = np.array([0, float(ya(za) - ya(za - L_)) / L_, 1.]); u = unit(tl_); v = unit(np.array([1., .02, 0])); n = np.cross(u, v); n = n * np.sign(n[1]); w_ = .066; c = np.array([P0[0] + .0385, float(ya(zm)) + .0040, zm]); R = np.stack([u, np.cross(n, u), n], 1); sg = np.sign(R[0, 1]); DR[k + "p"] = (c, R, sg, L_)
    K.at(c, R); O = capz(L_ / 2, -L_ / 2, w_); O = ccw(np.array(rp([(L_ / 2 - .030, w_ / 2 * sg), (L_ / 2 - .004, .006 * sg), (L_ / 2 - .018, -w_ / 2 * sg), (-L_ / 2, -w_ / 2 * sg), (-L_ / 2 + .020, w_ / 2 * sg)], [.022, .020, .022, .004, .004]))); cup = rrect(.108, .042, .020, 9, -L_ / 2 + .078, .004 * sg)
    K.plate("frit", O, .016, (0, 0, .0050), holes=[cup], ch=.0016); K.plate("chrome", shrink(cup, -.0024), .010, (0, 0, .0066), holes=[shrink(cup, .0006)], ch=.0010); K.plate("dial", shrink(cup, -.001), .002, (0, 0, -.0080))
    E_ = np.array([(-L_ / 2, -w_ / 2 * sg), (L_ / 2 - .040, -w_ / 2 * sg), (L_ / 2 - .016, (-w_ / 2 + .008) * sg), (L_ / 2 - .003, -.004 * sg), (L_ / 2 - .010, .016 * sg), (L_ / 2 - .034, (w_ / 2 - .001) * sg)]); E_ = cr_(np.c_[E_, np.full(len(E_), .0010)], 60); K.sweep("silver", E_, [(-.0055, -.012), (.0050, -.012), (.0060, .002), (.0035, .0072), (-.0030, .0078), (-.0062, .003)], (0, 0, 1), cr=40.); K.at()      # борт огибает передний конец
    if k == "f": K.at(*onto(TR, .735, .742, .0035)); sr = .084
    else: K.at(*onto(TR, -.360, .742, .0035)); sr = .066
    K.lathe("trimd", [(sr - .012, .004), (sr - .008, .010), (sr, .010), (sr + .006, .004), (sr + .007, -.030)], (0, 0, 0), (0, 0, 1), 72); K.lathe("perf", [(0, .0098), (.020, .0095), (.040, .0084), (sr - .024, .0066), (sr - .0135, .0044)], (0, 0, 0), (0, 0, 1), 96, cr=60.); K.lathe("trimd", [(sr - .0150, .0030), (sr - .0140, .0062), (sr - .0115, .0076), (sr - .0085, .0066), (sr - .0075, .0040)], (0, 0, 0), (0, 0, 1), 96, cr=60.)      # сетка динамика с отверстиями, ободок
    K.at()
    mirror("trim_" + k + "l", "trim_" + k + "r"); icons.mirror("trim_" + k + "l", "trim_" + k + "r")
def key(x, y, n_, w=.0215, l=.027): K.rbox("btn", (x, y, .0078), (l, w, .0100), .0030, 5, None, None, lambda P, N: .0022 * np.clip(N[..., 2], 0, 1) * np.exp(-((P[..., 0] - .008) / .005) ** 2) - .0014 * np.clip(N[..., 2], 0, 1) * np.exp(-((P[..., 0] + .005) / .006) ** 2)); K.rbox("silver", (x + .0115, y, .0150), (.0030, w * .72, .0012), .0005, 2)      # клавиша стеклоподъёмника с серебристой кромкой
for nm in ("trim_fl", "trim_fr", "trim_rl", "trim_rr"):      # у водителя пять клавиш, у остальных по одной
    nd(nm); c, R, sg, L_ = DR[nm[5] + "p"]
    if nm[6] == "r": c, R = c * [-1, 1, 1], R * np.array([[-1.], [1], [1]]) * [1, -1, 1]; sg = -sg
    K.at(c, R)
    if nm == "trim_fl": [key(x, y * sg, "window", .0225) for x in (.048, .012) for y in (-.0135, .0130)]; K.rbox("btn", (.093, .004 * sg, .0068), (.016, .026, .0070), .0024)
    else: key(.040, .002 * sg, "window", .030); nm == "trim_fr" and K.rbox("btn", (.085, .004 * sg, .0068), (.016, .026, .0070), .0024)
    K.at()
# ------------------------------------------------------------ потолок, стойки, задняя стенка
nd("head"); zs = np.linspace(.300, -1.095, 90); xq = np.linspace(-.54, .54, 41); TL_ = lift(TP, -.034); Zg, Xg = np.meshgrid(zs, xq, indexing="ij"); PT = TL_(Zg, Xg); K.surf("headl", PT, out=np.array([0, 3., -.4]))
# передняя кромка потолка: загиб обшивки к рамке лобового стекла, от стойки до стойки
_c = ws[ws[:, 0] > .001]; _c = _c[np.argsort(-_c[:, 1])]; _c = _c[_c[:, 1] > 1.668]; _c = _c[np.lexsort((_c[:, 1], -np.round(_c[:, 0], 4)))]; H0 = cr_(np.concatenate([_c, (_c * [-1, 1, 1])[::-1]]) + [0, -.016, -.016], 161)
_a = TL_(np.full(24, .300), np.linspace(.54, 0, 24)); _b = lift(SD, -.034)(np.array([-.300]), ytop(.300) - .024)[0]; _m = np.array([_b[0] - .012, _a[0, 1] - .004, .300]); _t = np.linspace(0, 1, 16)[:, None]; _e = _b * (1 - _t) ** 2 + 2 * _m * _t * (1 - _t) + _a[0] * _t ** 2; _h = np.concatenate([_e[:-1], _a]); H1 = cr_(np.concatenate([_h, (_h * [-1, 1, 1])[::-1][1:]]), 161)
_t = np.linspace(0, 1, 12)[None, :, None]; _q = H1 + (H1 - np.concatenate([TL_(np.full(161, .278), np.clip(H1[:, 0], -.54, .54))])) * [0, .4, 1.] ; K.surf("headl", H1[:, None] * (1 - _t) ** 2 + 2 * _q[:, None] * _t * (1 - _t) + H0[:, None] * _t ** 2, out=np.array([0, 3., -.4]))
_v = np.linspace(0, 1, 34)[:, None]
for sg in (1, -1):
    A_ = TL_(zs, np.full(90, .54 * sg)); yt_ = np.convolve(np.pad(ytop(zs) - .024, 5, 'edge'), np.ones(11) / 11, 'valid'); B0 = lift(SD, -.034)(-zs, yt_) * [sg, 1, 1]; C_ = np.stack([B0[:, 0] - sg * .012, A_[:, 1] - .004, zs], 1); t = np.linspace(0, 1, 18)[None, :, None]; K.surf("headl", A_[:, None] * (1 - t) ** 2 + 2 * C_[:, None] * t * (1 - t) + B0[:, None] * t ** 2, out=np.array([0, 3., -.4]) + np.array([sg * 3., 0, 0]))
    # стойка лобового стекла: см. pillar.py
    _E = (H1[0] * (1 - _v) ** 2 + 2 * _q[0] * _v * (1 - _v) + H0[0] * _v ** 2)[::-1]
    S_ = apillar(K, sg, ws, OUT["f"], lambda d: lift(SD, -d), _E, 1.235, .20, B0=B0)
    tweeter(K, S_)      # пищалка у основания стойки
nd("pillars")
def strip_(m, zf0, zf1, y0, y1, d, ny=50, nx=14, cr_w=.010):      # обшивка стойки: лист между линиями z по высоте, кромки отогнуты к борту
    y = np.linspace(y0, y1, ny); u = np.linspace(0, 1, nx); Z = np.array([zf0(v) + (zf1(v) - zf0(v)) * u for v in y]); Y = np.repeat(y[:, None], nx, 1); e = 1 - np.minimum(u, 1 - u) * 2; dd = d - .022 * step(.70, 1., e)[None]; P = SD(-Z.ravel(), Y.ravel()).reshape(ny, nx, 3); N = SD.n(-Z.ravel(), Y.ravel()).reshape(ny, nx, 3); P = P - N * np.broadcast_to(dd, Y.shape)[..., None]
    for sg in (1, -1): K.surf(m, P * [sg, 1, 1], out=np.array([sg * 4., 1.2, -.3]))
_yb = np.linspace(.60, 1.68, 24); _zb = (edge_(OUT["f"], _yb, -1) + edge_(OUT["r"], _yb, 1)) / 2; zb = lambda y: float(np.interp(y, _yb, _zb)); strip_("pillar", lambda y: zb(y) + .030, lambda y: zb(y) - .046, 1.00, 1.705, .072); strip_("trimd", lambda y: zb(y) + .044, lambda y: zb(y) - .044, FLR + .03, 1.005, .080)
_yr = np.linspace(.62, 1.66, 24); _zr = np.convolve(np.pad(edge_(OUT["r"], _yr, -1), 2, "edge"), np.ones(5) / 5, "valid"); zr = lambda y: float(np.interp(y, _yr, _zr))
for m, y0, y1, d in (("pillar", 1.04, 1.700, .060), ("trimd", FLR + .02, 1.045, .066)):      # задняя стойка: от двери к стенке одним листом с плавным углом
    y = np.linspace(y0, y1, 50); za_ = np.array([zr(v) for v in y]) + .014; pa = lift(SD, -d)(-za_, y); xe = np.interp(y, CR[:, 1], CR[:, 0]) - .125; pe = lift(RC, -.046)(-xe, y); t = np.linspace(0, 1, 22)[None, :, None]; pm = np.stack([pa[:, 0] + .004, y, pe[:, 2]], 1); P = pa[:, None] * (1 - t) ** 2 + 2 * pm[:, None] * t * (1 - t) + pe[:, None] * t ** 2
    for sg in (1, -1): K.surf(m, P * [sg, 1, 1], out=np.array([sg * 4., 1.2, -4.]))
hf2 = shrink(cl(np.concatenate([hf, (hf * [-1, 1])[::-1]])), .030); patch("pillar", hf2, [shrink(wr, -.012)], lift(RC, -.040), st=.03, fl=.004, flh=.030, back=True)
# ------------------------------------------------------------ ремни
nd("belts")
def strap(L, up_, m="strap", w=.0235): L = cr_(L, 60); K.sweep(m, L, [(-w, -.0007), (w, -.0007), (w, .0007), (-w, .0007)], up_, cr=20.)
for sg in (1, -1):
    z = zb(1.50); P0 = lift(SD, -.090)(np.array([-z]), np.array([1.500]))[0] * [sg, 1, 1]; Pl = lift(SD, -.092)(np.array([-(zb(.75))]), np.array([.75]))[0] * [sg, 1, 1]
    strap([P0 + [-sg * .010, -.012, 0], (P0 + Pl) / 2 + [-sg * .014, 0, .004], Pl + [-sg * .012, 0, 0]], (sg, 0, 0)); strap([P0 + [-sg * .012, -.010, .003], (P0 + Pl) / 2 + [-sg * .026, 0, .012], Pl + [-sg * .022, .06, .020]], (sg, 0, 0)); K.rbox("black", P0 + [-sg * .008, .012, 0], (.018, .062, .070), .008); K.rbox("chrome", P0 + [-sg * .020, -.006, 0], (.004, .010, .056), .0018); K.rbox("black", P0 * [1, 0, 1] + [sg * .006, 1.545, 0], (.014, .150, .034), .006); K.rbox("trimd", Pl + [-sg * .004, -.02, 0], (.040, .10, .090), .012)
    Pt = (P0 + Pl) / 2 + [-sg * .026, .02, .012]; K.rbox("chrome", Pt, (.004, .058, .052), .002); K.rbox("black", Pt + [0, .020, 0], (.012, .028, .058), .004)
    z = -1.055; Q0 = lift(SD, -.080)(np.array([-z]), np.array([1.52]))[0] * [sg, 1, 1]; Q1 = np.array([sg * .56, .960, -.985]); K.rbox("black", Q0 + [-sg * .006, .010, 0], (.018, .060, .066), .008); strap([Q0 + [-sg * .010, -.012, .004], np.array([sg * .610, 1.24, -1.030]), Q1], (sg, 0, .6))
# ------------------------------------------------------------ козырьки, зеркало, плафон, ручки
nd("roofbits"); yv = lambda x: float(TL_(np.array([.215]), np.array([x]))[0, 1])
for sg in (1, -1):
    R = rot((1, 0, 0), 19); c = np.array([sg * .355, yv(.355) - .016, .215]); K.rbox("headl", c, (.360, .017, .155), .0080, 6, R, None, None, .02); L = np.array(rrect(.342, .137, .012, 5)); P = c + np.c_[L[:, 0], np.full(len(L), -.0092), L[:, 1]] @ R.T; stitches(np.r_[P, P[:1]], np.tile(R @ [0, -1., 0], (len(P) + 1, 1)), m="stitchd")
    K.tube("black", bend([c + R @ [sg * .145, .006, .077], c + R @ [sg * .19, .006, .077], [c[0] + sg * .19, float(TL_(np.array([c[2] + .080]), np.array([c[0] + sg * .19]))[0, 1]) - .004, c[2] + .080]], .01), .0045, 12); K.plate("label", rrect(.085, .055, .003, 4), .0006, c + R @ [sg * .06, -.0090, -.01], (1, 0, 0), R @ [0, 0, 1.], ch=.0001)
gm = FW(np.array([0.]), np.array([1.655]))[0] + [0, -.006, -.012]; c = np.array([0, 1.606, gm[2] - .085]); K.rbox("btn", c, (.255, .072, .030), .018, 7, rot((1, 0, 0), -8)); K.rbox("mirror", c + [0, .001, -.0135], (.240, .058, .006), .0028, 6, rot((1, 0, 0), -8)); K.tube("btn", cr_([c + [0, .012, .012], c + [0, .038, .040], gm + [0, -.004, -.012]], 14), .0085, 14); K.rbox("btn", gm, (.046, .060, .016), .005, 5, rot((1, 0, 0), 60)); K.rbox("trimd", gm + [0, .024, -.030], (.120, .040, .070), .014, 6, rot((1, 0, 0), 28))
c = np.array([0, float(TL_(np.array([.20]), np.array([0.]))[0, 1]), .20]); K.rbox("pillar", c + [0, -.008, 0], (.190, .030, .120), .012); K.rbox("lampw", c + [0, -.022, -.005], (.120, .012, .072), .005); [K.rbox("btn", c + [s * .076, -.024, 0], (.018, .008, .030), .003) for s in (-1, 1)]
c = np.array([0, float(TL_(np.array([-.60]), np.array([0.]))[0, 1]), -.60]); K.rbox("pillar", c + [0, -.006, 0], (.130, .026, .090), .010); K.rbox("lampw", c + [0, -.018, 0], (.100, .010, .062), .004)
for sg, z in ((-1, .10), (-1, -.60), (1, -.60)): c = B0 = lift(SD, -.040)(np.array([-z]), ytop(z) - .020)[0] * [sg, 1, 1] + [-sg * .028, .018, 0]; n_ = np.array([-sg * .8, -.6, 0]); K.sweep("pillar", bend([c + [0, 0, -.098], c + n_ * .036 + [0, 0, -.070], c + n_ * .036 + [0, 0, .070], c + [0, 0, .098]], .022), [(.0125 * np.cos(v), .0068 * np.sin(v)) for v in np.linspace(0, 2 * np.pi, 18, endpoint=False)], n_, cr=60.)

for sg in (1, -1):      # вертикальный поручень на средней стойке для задних пассажиров
    pg = [lift(SD, -.074)(np.array([-(zb(v) - .034)]), np.array([v]))[0] * [sg, 1, 1] for v in (1.300, 1.560)]; n_ = np.array([-sg * 1., 0, -.25]); K.sweep("pillar", bend([pg[0], pg[0] + n_ * .042 + [0, .022, 0], pg[1] + n_ * .042 + [0, -.022, 0], pg[1]], .020), [(.0130 * np.cos(v), .0080 * np.sin(v)) for v in np.linspace(0, 2 * np.pi, 18, endpoint=False)], n_, cr=60.)
