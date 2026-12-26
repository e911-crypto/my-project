"""УАЗ Пикап: обшивки дверей, стоек, потолка и задней стенки, ремни, козырьки, зеркало, плафон, ручки. Состав — по снимку салона, не попавшее в снимок — ОЦЕНКА."""
from uaz_in import *
def onto(f, z, y, d=0.):      # место на внутренней обшивке: z — внутрь салона, y — вверх
    P, n = f(np.array([-z]), np.array([y]))[0], -f.n(np.array([-z]), np.array([y]))[0]; u = np.array([0, 1., 0]); u = unit(u - n * (u @ n)); return P + n * d, np.stack([np.cross(u, n), u, n], 1)
up = lambda q, y: cl(np.array([p for p in q if p[1] < y]))
AR = {"f": (.62, -.03), "r": (-.24, -.80)}; ZR_ = {"f": (.735, -.060), "r": (-.155, -.960)}
for k in "fr":
    nd("trim_" + k + "l"); z1, z0 = AR[k]; o = shrink(OUT[k], .034); h = shrink(WIN[k], -.010)
    patch("trimd", o, [h], lift(SD, -.046), st=.022, fl=.016, flh=.030, back=True)      # рамка двери изнутри
    def arm(a, b):      # подлокотник, карман, утопленная вставка
        z = -a; e = step(z0 - .02, z0 + .05, z) * (1 - step(z1 - .10, z1 + .02, z)); top_ = step(1.150, 1.060, b) * 1. if False else 1 - step(1.062, 1.150, b); low = step(.965, 1.030, b); q = e * top_ * low * .062
        pk = (1 - step(.835, .862, b)) * step(.690, .720, b) * step(z0 - .02, z0 + .03, z) * (1 - step(z1 - .10, z1 - .04, z)) * .030; ins = -.006 * step(.0, .010, np.minimum(np.minimum(b - 1.165, 1.292 - b), np.minimum(z - z0 - .01, z1 + .03 - z)))
        return -(.060 + .012 * step(1.345, 1.300, b) * 0 + .010 * (1 - step(1.30, 1.335, b)) + q + pk + ins)
    TR = lift(SD, arm); lo = up(shrink(OUT[k], .026), 1.334); patch("dash", lo, [], TR, st=.0085, fl=.020, back=True)
    ins = zy([(z0 + .016, 1.171), (z0 + .012, 1.286), (z1 + .022, 1.286), (z1 + .012, 1.171)][::-1], .012); patch("seats", ins, [], lift(TR, -.0025), st=.012, fl=.004, back=True); si = shrink(ins, .010); PS = lift(TR, -.003); Ps = PS(np.r_[si[:, 0], si[:1, 0]], np.r_[si[:, 1], si[:1, 1]]); stitches(Ps, -PS.n(np.r_[si[:, 0], si[:1, 0]], np.r_[si[:, 1], si[:1, 1]]))
    zz = np.linspace(z0 + .05, z1 - .16, 30); al = np.stack([-zz, np.full(30, 1.108)], 1); sweep("silver", al[::-1], [(-.016, 0), (.016, 0), (.014, -.006), (-.014, -.006)], TR, closed=False)      # серебристая полоса ручки
    c, R = onto(TR, z1 - .115, 1.225, .003); K.at(c, R); K.plate("black", rrect(.115, .058, .016, 6), .004, (0, 0, .004), ch=.001); s_ = 1; K.sweep("chrome", [(-.040, -.004, .010), (-.015, .000, .020), (.028, .004, .019), (.044, .004, .014)], [(.012 * np.cos(v), .0042 * np.sin(v)) for v in np.linspace(0, 2 * np.pi, 20, endpoint=False)], (0, 1, 0), cr=60.)      # внутренняя ручка
    K.lathe("btn", [(0, 0), (.0050, 0), (.0050, .008), (.0040, .010), (0, .010)], (.046, -.018, .004), (0, 0, 1), 16)
    c, R = onto(TR, (z1 - .175 if k == "f" else z1 - .12), 1.075, .002); K.at(c, R); nb = 4 if k == "f" else 1; K.plate("black", rrect(.030 * max(nb, 1.6) + .014, .044, .010, 6), .006, (0, 0, .005), ch=.0012)      # стеклоподъёмники
    for i in range(nb): x = (i - (nb - 1) / 2) * .030; K.rbox("btn", (x, 0, .007), (.0235, .030, .010), .003, 4, None, None, lambda P, N: -.0022 * np.clip(N[..., 2], 0, 1) * np.exp(-((P[..., 1] + .004) / .007) ** 2)); K.rbox("icon", (x, .0065, .0122), (.006, .004, .0006), .0003, 2)
    sz, sy, sr = ((.600, .792, .082) if k == "f" else (-.300, .782, .066)); c, R = onto(TR, sz, sy, .0035); K.at(c, R); K.lathe("trimd", [(sr - .012, .004), (sr - .008, .010), (sr, .010), (sr + .006, .004), (sr + .007, -.030)], (0, 0, 0), (0, 0, 1), 72); K.lathe("perf", [(0, .0098), (.020, .0095), (.040, .0084), (sr - .024, .0066), (sr - .0135, .0044)], (0, 0, 0), (0, 0, 1), 96, cr=60.); K.lathe("trimd", [(sr - .0150, .0030), (sr - .0140, .0062), (sr - .0115, .0076), (sr - .0085, .0066), (sr - .0075, .0040)], (0, 0, 0), (0, 0, 1), 96, cr=60.)      # сетка динамика с отверстиями, ободок
    K.at(); zc_ = z0 + .012; c = SD(np.array([-zc_]), np.array([1.350]))[0]; K.lathe("btn", [(0, 0), (.0058, 0), (.0052, .012), (.0060, .020), (.0040, .024), (0, .024)], c + [-.052, .0, 0], (0, 1, 0), 18)      # кнопка замка
    mirror("trim_" + k + "l", "trim_" + k + "r")
# ------------------------------------------------------------ потолок, стойки, задняя стенка
nd("head"); zs = np.linspace(.262, -1.160, 90); xq = np.linspace(-.60, .60, 41); TL_ = lift(TP, -.034); Zg, Xg = np.meshgrid(zs, xq, indexing="ij"); PT = TL_(Zg, Xg); K.surf("headl", PT, out=np.array([0, 3., -.4]))
# передняя кромка потолка: загиб обшивки к рамке лобового стекла, от стойки до стойки
_c = ws[ws[:, 0] > .001]; _c = _c[np.argsort(-_c[:, 1])]; _c = _c[_c[:, 1] > 1.786]; _c = _c[np.lexsort((_c[:, 1], -np.round(_c[:, 0], 4)))]; H0 = cr_(np.concatenate([_c, (_c * [-1, 1, 1])[::-1]]) + [0, -.020, -.014], 161)
_a = TL_(np.full(24, .262), np.linspace(.60, 0, 24)); _b = lift(SD, -.034)(np.array([-.262]), np.array([1.792]))[0]; _m = np.array([_b[0] - .012, _a[0, 1] - .004, .262]); _t = np.linspace(0, 1, 16)[:, None]; _e = _b * (1 - _t) ** 2 + 2 * _m * _t * (1 - _t) + _a[0] * _t ** 2; _h = np.concatenate([_e[:-1], _a]); H1 = cr_(np.concatenate([_h, (_h * [-1, 1, 1])[::-1][1:]]), 161)
_t = np.linspace(0, 1, 12)[None, :, None]; _q = H1 + (H1 - np.concatenate([TL_(np.full(161, .240), np.clip(H1[:, 0], -.6, .6))])) * [0, 0, 1.] ; K.surf("headl", H1[:, None] * (1 - _t) ** 2 + 2 * _q[:, None] * _t * (1 - _t) + H0[:, None] * _t ** 2, out=np.array([0, 3., -.4]))
for sg in (1, -1):
    A_ = TL_(zs, np.full(90, .60 * sg)); B0 = lift(SD, -.034)(-zs, np.full(90, 1.792)) * [sg, 1, 1]; C_ = np.stack([B0[:, 0] - sg * .012, A_[:, 1] - .004, zs], 1); t = np.linspace(0, 1, 18)[None, :, None]; K.surf("headl", A_[:, None] * (1 - t) ** 2 + 2 * C_[:, None] * t * (1 - t) + B0[:, None] * t ** 2, out=np.array([0, 3., -.4]) + np.array([sg * 3., 0, 0]))
    K.tube("trimd", B0 + [-sg * .004, .002, 0], .0055, 10)
    # стойка лобового стекла: от кромки стекла до рамки двери
    y_ = np.linspace(1.375, 1.800, 40); W1 = np.stack([np.interp(y_, ws[:, 1][:len(ws)], ws[:, i][:len(ws)]) for i in (0, 2)], 1) if False else None
    q = ws[np.argsort(ws[:, 1])]; q = q[(q[:, 1] > 1.372) & (q[:, 0] > .60)]; a = np.stack([np.interp(y_, q[:, 1], q[:, 0]) - .030, y_, np.interp(y_, q[:, 1], q[:, 2]) - .030], 1); f_ = OUT["f"][OUT["f"][:, 1] > 1.36]; zf_ = -np.array([f_[np.abs(f_[:, 1] - y) < .02][:, 0].min() if (np.abs(f_[:, 1] - y) < .02).any() else -.30 for y in np.minimum(y_, 1.79)]); b = lift(SD, -.052)(-(zf_ - .030), y_); m_ = (a + b) / 2 + [-.022, 0, -.012]; t = np.linspace(0, 1, 14)[None, :, None]; Pp = a[:, None] * (1 - t) ** 2 + 2 * m_[:, None] * t * (1 - t) + b[:, None] * t ** 2; K.surf("pillar", Pp * [sg, 1, 1], out=np.array([sg * 3., 1.6, 2.]))
nd("pillars")
def strip_(m, zf0, zf1, y0, y1, d, ny=50, nx=14, cr_w=.010):      # обшивка стойки: лист между линиями z по высоте, кромки отогнуты к борту
    y = np.linspace(y0, y1, ny); u = np.linspace(0, 1, nx); Z = np.array([zf0(v) + (zf1(v) - zf0(v)) * u for v in y]); Y = np.repeat(y[:, None], nx, 1); e = 1 - np.minimum(u, 1 - u) * 2; dd = d - .022 * step(.70, 1., e)[None]; P = SD(-Z.ravel(), Y.ravel()).reshape(ny, nx, 3); N = SD.n(-Z.ravel(), Y.ravel()).reshape(ny, nx, 3); P = P - N * np.broadcast_to(dd, Y.shape)[..., None]
    for sg in (1, -1): K.surf(m, P * [sg, 1, 1], out=np.array([sg * 4., 1.2, -.3]))
zb = lambda y: float(np.interp(y, [.592, 1.826], [-.083, -.165])); strip_("pillar", lambda y: zb(y) + .036, lambda y: zb(y) - .036, 1.10, 1.795, .072); strip_("trimd", lambda y: zb(y) + .044, lambda y: zb(y) - .044, FLR + .03, 1.105, .080)
zr = lambda y: float(np.interp(y, [.592, 1.10, 1.826], [-.80, -.965, -.984])); strip_("pillar", lambda y: zr(y) + .034, lambda y: -1.195, 1.12, 1.795, .062, nx=22); strip_("trimd", lambda y: zr(y) + .040, lambda y: -1.21, FLR + .03, 1.125, .068, nx=22)
hf2 = shrink(cl(np.concatenate([hf, (hf * [-1, 1])[::-1]])), .030); patch("pillar", hf2, [shrink(wr, -.012)], lift(RC, -.040), st=.03, fl=.004, flh=.030, back=True)
# ------------------------------------------------------------ ремни
nd("belts")
def strap(L, up_, m="strap", w=.0235): L = cr_(L, 60); K.sweep(m, L, [(-w, -.0007), (w, -.0007), (w, .0007), (-w, .0007)], up_, cr=20.)
for sg in (1, -1):
    z = zb(1.56); P0 = lift(SD, -.090)(np.array([-z]), np.array([1.560]))[0] * [sg, 1, 1]; Pl = lift(SD, -.092)(np.array([-(zb(.80))]), np.array([.80]))[0] * [sg, 1, 1]
    strap([P0 + [-sg * .010, -.012, 0], (P0 + Pl) / 2 + [-sg * .014, 0, .004], Pl + [-sg * .012, 0, 0]], (sg, 0, 0)); strap([P0 + [-sg * .012, -.010, .003], (P0 + Pl) / 2 + [-sg * .026, 0, .012], Pl + [-sg * .022, .06, .020]], (sg, 0, 0)); K.rbox("black", P0 + [-sg * .008, .012, 0], (.018, .062, .070), .008); K.rbox("chrome", P0 + [-sg * .020, -.006, 0], (.004, .010, .056), .0018); K.rbox("black", P0 * [1, 0, 1] + [sg * .006, 1.60, 0], (.014, .150, .034), .006); K.rbox("trimd", Pl + [-sg * .004, -.02, 0], (.040, .10, .090), .012)
    Pt = (P0 + Pl) / 2 + [-sg * .026, .02, .012]; K.rbox("chrome", Pt, (.004, .058, .052), .002); K.rbox("black", Pt + [0, .020, 0], (.012, .028, .058), .004)
    z = -1.10; Q0 = lift(SD, -.075)(np.array([-z]), np.array([1.58]))[0] * [sg, 1, 1]; Q1 = np.array([sg * .60, 1.02, -.93]); K.rbox("black", Q0 + [-sg * .006, .010, 0], (.018, .060, .066), .008); strap([Q0 + [-sg * .010, -.012, .004], np.array([sg * .665, 1.30, -1.00]), Q1], (sg, 0, .6))
# ------------------------------------------------------------ козырьки, зеркало, плафон, ручки
nd("roofbits"); yv = lambda x: float(TL_(np.array([.19]), np.array([x]))[0, 1])
for sg in (1, -1):
    R = rot((1, 0, 0), 24); c = np.array([sg * .385, yv(.385) - .014, .195]); K.rbox("headl", c, (.390, .017, .165), .0080, 6, R, None, None, .02); L = np.array(rrect(.372, .147, .012, 5)); P = c + np.c_[L[:, 0], np.full(len(L), -.0092), L[:, 1]] @ R.T; stitches(np.r_[P, P[:1]], np.tile(R @ [0, -1., 0], (len(P) + 1, 1)), m="stitchd")
    K.tube("black", bend([c + R @ [sg * .16, .006, .082], c + R @ [sg * .196, .006, .082], [c[0] + sg * .196, yv(.385 + .196) - .004, c[2] + .085]], .01), .0045, 12); K.plate("label", rrect(.085, .055, .003, 4), .0006, c + R @ [sg * .06, -.0090, -.01], (1, 0, 0), R @ [0, 0, 1.], ch=.0001)
c = np.array([0, 1.735, .315]); K.rbox("btn", c, (.250, .070, .030), .016, 7, rot((1, 0, 0), -8)); K.rbox("mirror", c + [0, .001, -.0135], (.236, .056, .006), .0028, 6, rot((1, 0, 0), -8)); K.tube("btn", cr_([c + [0, .02, .012], c + [0, .055, .045], [0, 1.800, .372]], 14), .0085, 14); K.rbox("btn", (0, 1.803, .374), (.040, .012, .050), .005, 5, rot((1, 0, 0), 40))
c = np.array([0, float(TL_(np.array([.05]), np.array([0.]))[0, 1]), .05]); K.rbox("pillar", c + [0, -.008, 0], (.190, .030, .120), .012); K.rbox("lampw", c + [0, -.022, -.005], (.120, .012, .072), .005); [K.rbox("btn", c + [s * .076, -.024, 0], (.018, .008, .030), .003) for s in (-1, 1)]
c = np.array([0, float(TL_(np.array([-.72]), np.array([0.]))[0, 1]), -.72]); K.rbox("pillar", c + [0, -.006, 0], (.130, .026, .090), .010); K.rbox("lampw", c + [0, -.018, 0], (.100, .010, .062), .004)
for sg, z in ((-1, .08), (-1, -.56), (1, -.56)): c = B0 = lift(SD, -.040)(np.array([-z]), np.array([1.800]))[0] * [sg, 1, 1] + [-sg * .028, .018, 0]; n_ = np.array([-sg * .8, -.6, 0]); K.sweep("pillar", bend([c + [0, 0, -.098], c + n_ * .036 + [0, 0, -.070], c + n_ * .036 + [0, 0, .070], c + [0, 0, .098]], .022), [(.0125 * np.cos(v), .0068 * np.sin(v)) for v in np.linspace(0, 2 * np.pi, 18, endpoint=False)], n_, cr=60.)
