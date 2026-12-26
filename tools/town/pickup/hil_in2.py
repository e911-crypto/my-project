"""Toyota Hilux: обшивки дверей, стоек, потолка и задней стенки, ремни, козырьки, зеркало, плафоны, ручки. Состав — по снимку салона, не попавшее в снимок — ОЦЕНКА."""
from hil_in import *
import icons
from pillar import apillar, tweeter
def _top(z):      # верх проёмов дверей по длине машины
    o = np.concatenate([OUT["f"], OUT["r"]]); m = np.abs(-o[:, 0] - z) < .035; return float(o[m][:, 1].max())
ytop = lambda z: np.array([_top(v) for v in np.atleast_1d(z)])
def onto(f, z, y, d=0.):      # место на внутренней обшивке: z — внутрь салона, y — вверх
    P, n = f(np.array([-z]), np.array([y]))[0], -f.n(np.array([-z]), np.array([y]))[0]; u = np.array([0, 1., 0]); u = unit(u - n * (u @ n)); return P + n * d, np.stack([np.cross(u, n), u, n], 1)
up = lambda q, y: cl(np.array([p for p in q if p[1] < y]))
AR = {"f": (.80, .13), "r": (-.06, -.62)}; SH = .100; SILL = {"f": 1.226, "r": 1.288}
for k in "fr":
    nd("trim_" + k + "l"); z1, z0 = AR[k]; o = shrink(OUT[k], .034); h = shrink(WIN[k], -.010)
    patch("trimd", o, [h], lift(SD, -.046), st=.022, fl=.016, flh=.030, back=True)      # рамка двери изнутри
    def arm(a, b):      # подлокотник, карман, утопленная вставка
        b = b + SH
        z = -a; e = step(z0 - .02, z0 + .05, z) * (1 - step(z1 - .10, z1 + .02, z)); top_ = step(1.150, 1.060, b) * 1. if False else 1 - step(1.062, 1.150, b); low = step(.965, 1.030, b); q = e * top_ * low * .062
        pk = (1 - step(.835, .862, b)) * step(.690, .720, b) * step(z0 - .02, z0 + .03, z) * (1 - step(z1 - .10, z1 - .04, z)) * .030; ins = -.006 * step(.0, .010, np.minimum(np.minimum(b - 1.165, 1.292 - b), np.minimum(z - z0 - .01, z1 + .03 - z)))
        return -(.060 + .012 * step(1.345, 1.300, b) * 0 + .010 * (1 - step(1.30, 1.335, b)) + q + pk + ins)
    TR = lift(SD, arm); lo = up(shrink(OUT[k], .026), SILL[k]); patch("dash", lo, [], TR, st=.0085, fl=.020, back=True)
    ins = zy([(z0 + .016, 1.071), (z0 + .012, 1.186), (z1 + .022, 1.186), (z1 + .012, 1.071)][::-1], .012); patch("seats", ins, [], lift(TR, -.0025), st=.012, fl=.004, back=True); si = shrink(ins, .010); PS = lift(TR, -.003); Ps = PS(np.r_[si[:, 0], si[:1, 0]], np.r_[si[:, 1], si[:1, 1]]); stitches(Ps, -PS.n(np.r_[si[:, 0], si[:1, 0]], np.r_[si[:, 1], si[:1, 1]]))
    zz = np.linspace(z0 + .05, z1 - .16, 30); al = np.stack([-zz, np.full(30, 1.008)], 1); sweep("silver", al[::-1], [(-.016, 0), (.016, 0), (.014, -.006), (-.014, -.006)], TR, closed=False)      # серебристая полоса ручки
    c, R = onto(TR, z1 - .115, 1.125, .003); K.at(c, R); K.plate("black", rrect(.115, .058, .016, 6), .004, (0, 0, .004), ch=.001); s_ = 1; K.sweep("chrome", [(-.040, -.004, .010), (-.015, .000, .020), (.028, .004, .019), (.044, .004, .014)], [(.012 * np.cos(v), .0042 * np.sin(v)) for v in np.linspace(0, 2 * np.pi, 20, endpoint=False)], (0, 1, 0), cr=60.)      # внутренняя ручка
    K.lathe("btn", [(0, 0), (.0050, 0), (.0050, .008), (.0040, .010), (0, .010)], (.046, -.018, .004), (0, 0, 1), 16)
    c, R = onto(TR, (z1 - .175 if k == "f" else z1 - .12), 0.975, .002); K.at(c, R); nb = 4 if k == "f" else 1; K.plate("black", rrect(.030 * max(nb, 1.6) + .014, .044, .010, 6), .006, (0, 0, .005), ch=.0012)      # стеклоподъёмники
    for i in range(nb): x = (i - (nb - 1) / 2) * .030; K.rbox("btn", (x, 0, .007), (.0235, .030, .010), .003, 4, None, None, lambda P, N: -.0022 * np.clip(N[..., 2], 0, 1) * np.exp(-((P[..., 1] + .004) / .007) ** 2)); ic("window", (x, .0065, .0124), .0105)
    sz, sy, sr = ((.845, .715, .086) if k == "f" else (-.150, .715, .066)); c, R = onto(TR, sz, sy, .0035); K.at(c, R); K.lathe("trimd", [(sr - .012, .004), (sr - .008, .010), (sr, .010), (sr + .006, .004), (sr + .007, -.030)], (0, 0, 0), (0, 0, 1), 72); K.lathe("perf", [(0, .0098), (.020, .0095), (.040, .0084), (sr - .024, .0066), (sr - .0135, .0044)], (0, 0, 0), (0, 0, 1), 96, cr=60.); K.lathe("trimd", [(sr - .0150, .0030), (sr - .0140, .0062), (sr - .0115, .0076), (sr - .0085, .0066), (sr - .0075, .0040)], (0, 0, 0), (0, 0, 1), 96, cr=60.)      # сетка динамика с отверстиями, ободок
    K.at()
    mirror("trim_" + k + "l", "trim_" + k + "r"); icons.mirror("trim_" + k + "l", "trim_" + k + "r")
# ------------------------------------------------------------ потолок, стойки, задняя стенка
nd("head"); zs = np.linspace(.500, -.862, 90); xq = np.linspace(-.54, .54, 41); TL_ = lift(TP, -.034); Zg, Xg = np.meshgrid(zs, xq, indexing="ij"); PT = TL_(Zg, Xg); K.surf("headl", PT, out=np.array([0, 3., -.4]))
# передняя кромка потолка: загиб обшивки к рамке лобового стекла, от стойки до стойки
_c = ws[ws[:, 0] > .001]; _c = _c[np.argsort(-_c[:, 1])]; _c = _c[_c[:, 1] > 1.652]; _c = _c[np.lexsort((_c[:, 1], -np.round(_c[:, 0], 4)))]; H0 = cr_(np.concatenate([_c, (_c * [-1, 1, 1])[::-1]]) + [0, -.016, -.016], 161)
_a = TL_(np.full(24, .500), np.linspace(.54, 0, 24)); _b = lift(SD, -.034)(np.array([-.500]), ytop(.500) - .024)[0]; _m = np.array([_b[0] - .012, _a[0, 1] - .004, .500]); _t = np.linspace(0, 1, 16)[:, None]; _e = _b * (1 - _t) ** 2 + 2 * _m * _t * (1 - _t) + _a[0] * _t ** 2; _h = np.concatenate([_e[:-1], _a]); H1 = cr_(np.concatenate([_h, (_h * [-1, 1, 1])[::-1][1:]]), 161)
_t = np.linspace(0, 1, 12)[None, :, None]; _q = H1 + (H1 - np.concatenate([TL_(np.full(161, .478), np.clip(H1[:, 0], -.54, .54))])) * [0, .4, 1.] ; K.surf("headl", H1[:, None] * (1 - _t) ** 2 + 2 * _q[:, None] * _t * (1 - _t) + H0[:, None] * _t ** 2, out=np.array([0, 3., -.4]))
_v = np.linspace(0, 1, 34)[:, None]
for sg in (1, -1):
    A_ = TL_(zs, np.full(90, .54 * sg)); yt_ = np.convolve(np.pad(ytop(zs) - .024, 5, 'edge'), np.ones(11) / 11, 'valid'); B0 = lift(SD, -.034)(-zs, yt_) * [sg, 1, 1]; C_ = np.stack([B0[:, 0] - sg * .012, A_[:, 1] - .004, zs], 1); t = np.linspace(0, 1, 18)[None, :, None]; K.surf("headl", A_[:, None] * (1 - t) ** 2 + 2 * C_[:, None] * t * (1 - t) + B0[:, None] * t ** 2, out=np.array([0, 3., -.4]) + np.array([sg * 3., 0, 0]))
    # стойка лобового стекла: см. pillar.py
    _E = (H1[0] * (1 - _v) ** 2 + 2 * _q[0] * _v * (1 - _v) + H0[0] * _v ** 2)[::-1]
    S_ = apillar(K, sg, ws, OUT["f"], lambda d: lift(SD, -d), _E, 1.225, .40, B0=B0)
    tweeter(K, S_)      # пищалка у основания стойки
nd("pillars")
def strip_(m, zf0, zf1, y0, y1, d, ny=50, nx=14, cr_w=.010):      # обшивка стойки: лист между линиями z по высоте, кромки отогнуты к борту
    y = np.linspace(y0, y1, ny); u = np.linspace(0, 1, nx); Z = np.array([zf0(v) + (zf1(v) - zf0(v)) * u for v in y]); Y = np.repeat(y[:, None], nx, 1); e = 1 - np.minimum(u, 1 - u) * 2; dd = d - .022 * step(.70, 1., e)[None]; P = SD(-Z.ravel(), Y.ravel()).reshape(ny, nx, 3); N = SD.n(-Z.ravel(), Y.ravel()).reshape(ny, nx, 3); P = P - N * np.broadcast_to(dd, Y.shape)[..., None]
    for sg in (1, -1): K.surf(m, P * [sg, 1, 1], out=np.array([sg * 4., 1.2, -.3]))
zb = lambda y: float(np.interp(y, [.55, .80, 1.10, 1.42, 1.73], [.012, .038, .060, .040, .018])); strip_("pillar", lambda y: zb(y) + .036, lambda y: zb(y) - .036, 1.00, 1.705, .072); strip_("trimd", lambda y: zb(y) + .044, lambda y: zb(y) - .044, FLR + .03, 1.005, .080)
zr = lambda y: float(np.interp(y, [.60, .67, .92, 1.18, 1.43, 1.69], [-.74, -.778, -.827, -.856, -.873, -.829]))
for m, y0, y1, d in (("pillar", 1.04, 1.700, .060), ("trimd", FLR + .02, 1.045, .066)):      # задняя стойка: от двери к стенке одним листом с плавным углом
    y = np.linspace(y0, y1, 50); za_ = np.array([zr(v) for v in y]) + .036; pa = lift(SD, -d)(-za_, y); xe = np.interp(y, CR[:, 1], CR[:, 0]) - .125; pe = lift(RC, -.046)(-xe, y); t = np.linspace(0, 1, 22)[None, :, None]; pm = np.stack([pa[:, 0] + .004, y, pe[:, 2]], 1); P = pa[:, None] * (1 - t) ** 2 + 2 * pm[:, None] * t * (1 - t) + pe[:, None] * t ** 2
    for sg in (1, -1): K.surf(m, P * [sg, 1, 1], out=np.array([sg * 4., 1.2, -4.]))
hf2 = shrink(cl(np.concatenate([hf, (hf * [-1, 1])[::-1]])), .030); patch("pillar", hf2, [shrink(wr, -.012)], lift(RC, -.040), st=.03, fl=.004, flh=.030, back=True)
# ------------------------------------------------------------ ремни
nd("belts")
def strap(L, up_, m="strap", w=.0235): L = cr_(L, 60); K.sweep(m, L, [(-w, -.0007), (w, -.0007), (w, .0007), (-w, .0007)], up_, cr=20.)
for sg in (1, -1):
    z = zb(1.50); P0 = lift(SD, -.090)(np.array([-z]), np.array([1.500]))[0] * [sg, 1, 1]; Pl = lift(SD, -.092)(np.array([-(zb(.75))]), np.array([.75]))[0] * [sg, 1, 1]
    strap([P0 + [-sg * .010, -.012, 0], (P0 + Pl) / 2 + [-sg * .014, 0, .004], Pl + [-sg * .012, 0, 0]], (sg, 0, 0)); strap([P0 + [-sg * .012, -.010, .003], (P0 + Pl) / 2 + [-sg * .026, 0, .012], Pl + [-sg * .022, .06, .020]], (sg, 0, 0)); K.rbox("black", P0 + [-sg * .008, .012, 0], (.018, .062, .070), .008); K.rbox("chrome", P0 + [-sg * .020, -.006, 0], (.004, .010, .056), .0018); K.rbox("black", P0 * [1, 0, 1] + [sg * .006, 1.545, 0], (.014, .150, .034), .006); K.rbox("trimd", Pl + [-sg * .004, -.02, 0], (.040, .10, .090), .012)
    Pt = (P0 + Pl) / 2 + [-sg * .026, .02, .012]; K.rbox("chrome", Pt, (.004, .058, .052), .002); K.rbox("black", Pt + [0, .020, 0], (.012, .028, .058), .004)
    z = -.790; Q0 = lift(SD, -.080)(np.array([-z]), np.array([1.52]))[0] * [sg, 1, 1]; Q1 = np.array([sg * .58, .955, -.655]); K.rbox("black", Q0 + [-sg * .006, .010, 0], (.018, .060, .066), .008); strap([Q0 + [-sg * .010, -.012, .004], np.array([sg * .635, 1.24, -.735]), Q1], (sg, 0, .6))
# ------------------------------------------------------------ козырьки, зеркало, плафон, ручки
nd("roofbits"); yv = lambda x: float(TL_(np.array([.410]), np.array([x]))[0, 1])
for sg in (1, -1):
    R = rot((1, 0, 0), 19); c = np.array([sg * .355, yv(.355) - .016, .410]); K.rbox("headl", c, (.360, .017, .155), .0080, 6, R, None, None, .02); L = np.array(rrect(.342, .137, .012, 5)); P = c + np.c_[L[:, 0], np.full(len(L), -.0092), L[:, 1]] @ R.T; stitches(np.r_[P, P[:1]], np.tile(R @ [0, -1., 0], (len(P) + 1, 1)), m="stitchd")
    K.tube("black", bend([c + R @ [sg * .145, .006, .077], c + R @ [sg * .19, .006, .077], [c[0] + sg * .19, float(TL_(np.array([c[2] + .080]), np.array([c[0] + sg * .19]))[0, 1]) - .004, c[2] + .080]], .01), .0045, 12); K.plate("label", rrect(.085, .055, .003, 4), .0006, c + R @ [sg * .06, -.0090, -.01], (1, 0, 0), R @ [0, 0, 1.], ch=.0001)
gm = FW(np.array([0.]), np.array([1.640]))[0] + [0, -.006, -.012]; c = np.array([0, 1.588, gm[2] - .085]); K.rbox("btn", c, (.255, .072, .030), .018, 7, rot((1, 0, 0), -8)); K.rbox("mirror", c + [0, .001, -.0135], (.240, .058, .006), .0028, 6, rot((1, 0, 0), -8)); K.tube("btn", cr_([c + [0, .012, .012], c + [0, .038, .040], gm + [0, -.004, -.012]], 14), .0085, 14); K.rbox("btn", gm, (.046, .060, .016), .005, 5, rot((1, 0, 0), 60)); K.rbox("trimd", gm + [0, .024, -.030], (.120, .040, .070), .014, 6, rot((1, 0, 0), 28))
c = np.array([0, float(TL_(np.array([.33]), np.array([0.]))[0, 1]), .33]); K.rbox("pillar", c + [0, -.008, 0], (.190, .030, .120), .012); K.rbox("lampw", c + [0, -.022, -.005], (.120, .012, .072), .005); [K.rbox("btn", c + [s * .076, -.024, 0], (.018, .008, .030), .003) for s in (-1, 1)]
c = np.array([0, float(TL_(np.array([-.42]), np.array([0.]))[0, 1]), -.42]); K.rbox("pillar", c + [0, -.006, 0], (.130, .026, .090), .010); K.rbox("lampw", c + [0, -.018, 0], (.100, .010, .062), .004)
for sg, z in ((-1, .26), (-1, -.38), (1, -.38)): c = B0 = lift(SD, -.040)(np.array([-z]), ytop(z) - .020)[0] * [sg, 1, 1] + [-sg * .028, .018, 0]; n_ = np.array([-sg * .8, -.6, 0]); K.sweep("pillar", bend([c + [0, 0, -.098], c + n_ * .036 + [0, 0, -.070], c + n_ * .036 + [0, 0, .070], c + [0, 0, .098]], .022), [(.0125 * np.cos(v), .0068 * np.sin(v)) for v in np.linspace(0, 2 * np.pi, 18, endpoint=False)], n_, cr=60.)
