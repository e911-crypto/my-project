"""УАЗ Пикап: грузовой кузов — борта, вкладыш с нишами колёс, откидной борт, фонари, задний бампер, пороги-подножки, брызговики. Места — uaz_ln.py (снимок Б); 1,375 × 1,5 × 0,65 м — паспорт."""
from uaz_body import *
def ccw(q): return q if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]) > 0 else q[::-1]
def cl(q): return ccw(q[np.linalg.norm(q - np.roll(q, 1, 0), axis=1) > 1.5e-3])
def wb(P): return WB.uv(np.asarray(P, float))
YT, FLR, XI, ZI0, ZI1, YC = 1.300, .668, .750, -1.300, -2.672, 1.146
def ring_(y, x1=.7025, n=150):      # линия борта на высоте y: от кабины за угол до откидного борта, точки на поверхности
    s0 = wb(Fb_side(y))[0]; s1 = wb(RB(np.array([-x1]), np.array([y])))[0]; s = np.linspace(s0[0], s1[0], n); return WB(s, np.full(n, y))
def Fb_side(y): return side(Fb)(np.array([1.2605]), np.array([y]))
nd("bed_l"); lam_ = L["фонарь Б"]
tp = ring_(YT); z, y = arc_(mid(BO, BI, .35), ZR, 138., 50.); m = z < -1.2625; ar = side(Fb)(-z[m], y[m])      # арка: от бампера вперёд к кабине
lo = smooth(np.array([(.934, .803, -2.10), (.934, .809, -2.22), (.931, .815, -2.445), (.906, .813, -2.628), (.852, .800, -2.694), (.788, .792, -2.713), (.7025, .789, -2.7205)]), 3); lo = WB(*wb(lo).T)
rv = lambda y0, y1, n=20: RB(np.full(n, -.7025), np.linspace(y0, y1, n)); LA = [.840, .866, .860, .848]
lampo = wb(np.concatenate([RB(np.linspace(-.7025, -.80, 12), np.full(12, YC)), WB(*wb(smooth(np.array([(.812, YC, -2.690), (.842, 1.120, -2.672), (.850, 1.060, -2.666), (.860, .980, -2.660), (.864, .915, -2.658), (.856, .884, -2.664), (.835, .876, -2.681)]), 3)).T), RB(np.linspace(-.80, -.7025, 12), np.linspace(.872, .869, 12))]))      # от верха у откидного борта за угол и вниз обратно
o = np.concatenate([wb(tp), wb(rv(YT, YC)), lampo, wb(rv(.868, .790)), wb(lo[::-1]), wb(ar)]); o = cl(o); patch("body", shrink(o, .0012), [], WB, st=.018, fl=.012)
# верхний пояс борта: скругление, полка, отгиб внутрь
P = tp; n = WB.n(wb(P)[:, 0], wb(P)[:, 1]) * [1, 0, 1]; n = unit(n); up = np.array([0, 1., 0]); C_ = [(0, 0)] + [(-.014 * (1 - np.cos(a)), .014 * np.sin(a)) for a in np.radians([15, 30, 45, 60, 75, 90])] + [(-.030, .0150), (-.050, .0150)]
def inn(P): Q = P.copy(); Q[:, 0] = np.where(P[:, 2] > ZI1 - .0, XI, np.minimum(P[:, 0], XI)); return Q
R = [P + n * a + up * b for a, b in C_]; Q = np.stack([np.minimum(P[:, 0] - .05, XI + .012), np.full(len(P), YT + .0150), np.maximum(P[:, 2], ZI1 - .012)], 1); k = P[:, 2] < ZI1 - .05; R += [Q, Q + [-.006, -.003, 0], Q + [-.008, -.040, 0]]; K.surf("body", np.stack(R, 1), out=(.80, 1.24, -2.0))
# задний торец борта у проёма откидного борта
yy = np.linspace(.655, YT + .013, 30); r0 = RB(np.full(30, -.7025), np.clip(yy, .66, YT)); r0[:, 1] = yy; K.surf("body", np.stack([r0, r0 * [1, 1, 0] + [0, 0, ZI1 + .0]], 1), N=np.broadcast_to([-1., 0, 0], (30, 2, 3)))
# вкладыш: борт с вертикальными рёбрами, ниша колеса, крючки
def wall(u, v): z_ = -u; r = .006 * (step(.30, .42, np.abs(((z_ + 1.30) / .098) % 1 - .5) * 1.0 + 0)) * step(FLR + .02, FLR + .06, v) * step(1.235, 1.205, v); return np.stack([XI - .004 - r + .012 * step(FLR + .05, 1.30, v), v, z_], -1)
u = np.arange(-ZI0, -ZI1 + .001, .0055); v = np.r_[FLR, FLR + .02, FLR + .04, FLR + .06, np.linspace(.76, 1.19, 8), 1.205, 1.22, 1.235, 1.275]; U_, V_ = np.meshgrid(u, v, indexing="ij"); K.surf("liner", wall(U_, V_), out=(3., 1, -2)) if False else K.surf("liner", wall(U_, V_), sgn=1) ; g_ = NODES["bed_l"]["liner"][-1]
if g_[1][:, 0].mean() > 0: NODES["bed_l"]["liner"][-1] = (g_[0], -g_[1], g_[2][:, ::-1])
hw = np.array([(-1.262, FLR), (-1.262, .700), (-1.300, .792), (-1.385, .862), (-1.49, .892), (-1.75, .892), (-1.855, .862), (-1.940, .792), (-1.978, .700), (-1.978, FLR)]); hw = smooth(hw, 3, .012); XW = .545
c_ = np.array([-1.62, FLR]); nn = np.stack([-np.gradient(hw[:, 1]), np.gradient(hw[:, 0])], 1); nn = unit(nn); nn = nn * np.sign((nn * (hw - c_)).sum(1).mean()); R = []
for x, i_ in [(XI, 0)] + [(XW + .030, 0)] + [(XW + .030 - .030 * np.sin(a), .030 * (1 - np.cos(a))) for a in np.radians([18, 36, 54, 72, 90])]: R.append(np.stack([np.full(len(hw), x), np.maximum(hw[:, 1] - nn[:, 1] * i_, FLR), hw[:, 0] - nn[:, 0] * i_], 1))
R = np.stack(R, 1); K.surf("liner", R, out=(.75, FLR, -1.62)); e = R[:, -1]; K.surf("liner", np.stack([e, e * [1, 0, 1] + [0, FLR, 0]], 1), N=np.broadcast_to([-1., 0, 0], (len(e), 2, 3)))
for z_ in (-1.42, -2.50):      # крючки крепления груза
    p = np.array([XI - .008, 1.170, z_]); K.rbox("chassis", p, (.006, .055, .045), .002); K.tube("chassis", bend([p + [-.002, .012, -.014], p + [-.034, .006, -.014], p + [-.034, -.020, .0], p + [-.034, .006, .014], p + [-.002, .012, .014]], .010, 5), .0045, 10); [K.bolt(p + [-.003, -.017, d], (-1, 0, 0), .005, hexa=True) for d in (-.013, .013)]
# ---------- фонарь: рассеиватель тремя поясами, корпус
nd("tail_l"); lp = np.concatenate([lampo, wb(rv(.869, YC, 14))[1:-1]]); lp = cl(lp); lp = shrink(lp, .0022); y0 = lp[:, 1]
from uaz_front import clip
def cut(P, a, b):      # полоса контура между высотами a и b
    for h, s_ in ((a, 1), (b, -1)):
        d = (P[:, 1] - h) * s_; o_ = []
        for j in range(len(P)):
            k_ = (j + 1) % len(P)
            if d[j] >= 0: o_.append(P[j])
            if d[j] * d[k_] < 0: o_.append(P[j] + (P[k_] - P[j]) * d[j] / (d[j] - d[k_]))
        P = np.array(o_)
    return cl(dens(P, .010))
rb_ = lambda a, b: .0035 + .0009 * np.cos(2 * np.pi * b / .0062)
for a, b, mt in ((.85, .9525, "red"), (.9535, 1.0525, "clear"), (1.0535, 1.16, "red")): patch(mt, cut(lp, a, b), [], lift(WB, rb_), st=.0032, fl=.006)
patch("refl", lp, [], lift(WB, -.030), st=.02, fl=0.); p, n, mm, _ = frame(lp, WB); BL.band("black", p - n * .002, -mm, p - n * .031, -mm); sweep("seal", lp, [(-.001, -.006), (.0022, -.006), (.0022, .001), (-.001, .001)], WB)
for yb in (.905, 1.0, 1.10): c = RB(np.array([-.765]), np.array([yb]))[0] + [0, 0, .028]; K.lathe("glass_bulb", [(.010, 0), (.011, .010), (.007, .019), (0, .021)], c, (0, 0, -1), 14)
# ---------- угол заднего бампера
nd("rbump_l"); tb_ = lo + 0; bb = smooth(np.array([(.900, .510, -2.105), (.902, .514, -2.20), (.903, .528, -2.301), (.900, .549, -2.519), (.863, .560, -2.687), (.776, .556, -2.724), (.700, .560, -2.731)]), 3); q_ = L["бампер зад низ Б"]
a_ = side(Fb)(-(OR[:, 2] + .020), OR[:, 1]); o = cl(np.concatenate([wb(tb_), wb(RB(np.full(14, -.7025), np.linspace(.785, .562, 14))), wb(bb[::-1]), wb(a_[::-1])])); PB = o
bf = lift(WB, lambda a, b: .004 + .014 * step(.0, .030, sdf(st_(a, b), PB))) if False else lift(WB, lambda a, b: (lambda d: .003 + .016 * step(.0, .032, d) - .008 * step(.044, .058, d))(sdf(np.stack(np.broadcast_arrays(a, b), -1), PB))); patch("body", shrink(o, .0015), [], bf, st=.014, fl=.022)
rf = wb(RB(-np.array([.795, .862, .862, .795]), np.array([.634, .634, .725, .725]))); rf = cl(dens(bend_loop(list(rf), .006, 4), .010)); patch("red", rf, [], lift(WB, lambda a, b: .022 + .0006 * np.cos(2 * np.pi * b / .005)), st=.0035, fl=.012)
for q, r, mt in (((.700, .60, -2.700), .02, "black"),): pass
for a, b in (("bed_l", "bed_r"), ("tail_l", "tail_r"), ("rbump_l", "rbump_r")): mirror(a, b)
# ---------- дно, передняя стенка
nd("bed"); x = np.linspace(-XI, XI, 281); hr = .007 * step(.22, .32, np.abs((x / .075) % 1 - .5)); zz = np.r_[ZI0, ZI0 - .03, np.linspace(ZI0 - .06, ZI1 + .06, 14), ZI1 + .03, ZI1]; X, Z = np.meshgrid(x, zz, indexing="ij"); H = FLR + hr[:, None] * step(0, .5, np.minimum((ZI0 - Z) / .06, (Z - ZI1) / .06)); P = np.stack([X, H, Z], -1); K.surf("liner", P, out=(0, 0, -2.))
xf = np.arange(-XI, XI + .001, .0055); vv = np.r_[FLR, FLR + .03, FLR + .06, np.linspace(.8, 1.17, 6), 1.205, 1.235, 1.275]; X, V = np.meshgrid(xf, vv, indexing="ij"); r = .006 * step(.30, .42, np.abs((X / .098) % 1 - .5)) * step(FLR + .02, FLR + .06, V) * step(1.235, 1.205, V); P = np.stack([X, V, ZI0 - .002 - r], -1); K.surf("liner", P, N=None, sgn=1); g_ = NODES["bed"]["liner"][-1]
if g_[1][:, 2].mean() > 0: NODES["bed"]["liner"][-1] = (g_[0], -g_[1], g_[2][:, ::-1])
K.rbox("body", (0, 1.294, -1.279), (1.62, .042, .044), .010, st=.2); K.rbox("body", (0, .98, -1.2655), (1.70, .62, .012), .003, st=.2); K.rbox("chassis", (0, FLR - .030, -1.98), (1.46, .044, 1.36), .006, st=.3)
for x in (-.70, -.35, 0, .35, .70): K.bolt((x, 1.3155, -1.279), (0, 1, 0), .006, hexa=True)
# ограждение заднего окна: труба с сеткой (ОЦЕНКА — частое дооснащение карьерных пикапов)
rl = bend([(-.735, 1.315, -1.315), (-.735, 1.80, -1.335), (.735, 1.80, -1.335), (.735, 1.315, -1.315)], .10, 10); K.tube("chassis", rl, .0205, 20); K.tube("chassis", [(-.735, 1.40, -1.3185), (.735, 1.40, -1.3185)], .0125, 14)
for x in np.arange(-.66, .67, .11): K.tube("chassis", [(x, 1.40, -1.3185), (x, 1.79, -1.3345)], .0050, 8)
for y in (1.50, 1.60, 1.70): K.tube("chassis", [(-.73, y, -1.3185 - .016 * (y - 1.4) / .4), (.73, y, -1.3185 - .016 * (y - 1.4) / .4)], .0045, 8)
for s in (1, -1): K.rbox("chassis", (.735 * s, 1.3185, -1.318), (.085, .006, .075), .002); [K.bolt((.735 * s + a, 1.3215, -1.318 + b), (0, 1, 0), .006, hexa=True) for a in (-.030, .030) for b in (-.026, .026)]
# ---------- откидной борт
nd("tailgate"); y0, y1 = .655, 1.3115; to = rr(-.6985, y0, .6985, y1 - .010, (.012, .012, .010, .010), .012); hd_ = rr(-.142, 1.186, .142, 1.257, .012, .006); tf = lift(RB, lambda a, b: .0045 * step(1.150, 1.156, b) - .0060 * step(.812 + .010 * np.abs(a), .800 + .010 * np.abs(a), b))
patch("body", to, [hd_], tf, st=.016, fl=.040, flh=.022); patch("body", hd_, [], lift(RB, -.017), st=.02, fl=0.); K.rbox("trim", RB(np.array([0.]), np.array([1.226]))[0] + [0, .008, .008], (.236, .030, .022), .007)
q = RB(np.linspace(-.6985, .6985, 60), np.full(60, y1 - .010)); K.surf("body", np.stack([q, q + [0, .0085, .004], q + [0, .0125, .014], q + [0, .0125, .034], q + [0, .006, .044], q + [0, -.010, .046]], 1), out=(0, 1.2, -2.70))
xg = np.arange(-.690, .6901, .0055); vv = np.r_[.672, .70, .73, np.linspace(.80, 1.17, 6), 1.205, 1.235, 1.296]; X, V = np.meshgrid(xg, vv, indexing="ij"); r = .006 * step(.30, .42, np.abs((X / .098) % 1 - .5)) * step(.69, .73, V) * step(1.235, 1.205, V); b0 = RB(-X.ravel(), V.ravel()).reshape(X.shape + (3,))[..., 2] + .046; P = np.stack([X, V, b0 + r], -1); K.surf("liner", P, sgn=1); g_ = NODES["tailgate"]["liner"][-1]
if g_[1][:, 2].mean() < 0: NODES["tailgate"]["liner"][-1] = (g_[0], -g_[1], g_[2][:, ::-1])
# козырёк номера с подсветкой, рамка, номер
xc, zc = -.030, float(RB(np.array([.03]), np.array([1.05]))[0, 2]); t = np.linspace(-1, 1, 49); w = .290; top_y = 1.096 - .018 * np.abs(t) ** 3; bot_y = 1.026 - .006 * np.abs(t) ** 4; dp = .058 * (1 - np.abs(t) ** 6) + .003; X = xc + w * t; R = []
for a, h in ((0, 0), (.30, .02), (.62, .12), (.88, .34), (1.0, .62), (1.0, .86), (.94, 1.0), (.80, 1.0)): R.append(np.stack([X, top_y + (bot_y - top_y) * h, zc - dp * a], 1))
R = np.stack(R, 1); K.surf("trim", R, out=(xc, 1.05, zc + .02)); K.surf("black", np.stack([R[:, -1], R[:, 0] - [0, .012, 0]], 1), sgn=1); K.surf("black", np.stack([R[:, -1], R[:, 0] - [0, .012, 0]], 1), sgn=-1)
for x in (xc - .10, xc + .10): K.rbox("clear", (x, 1.034, zc - .030), (.045, .010, .018), .003)
pz = float(RB(np.array([.03]), np.array([.933]))[0, 2]) - .010; tl_ = lambda q, h: np.stack([-q[:, 0] + xc, .933 + q[:, 1], pz - h - 0 * q[:, 0]], 1); K.plate("trim", rp([(-.268, -.064), (.268, -.064), (.268, .064), (-.268, .064)], .008, .02), .012, fm=tl_); K.plate("plate_r", rp([(-.260, -.056), (.260, -.056), (.260, .056), (-.260, .056)], .008, .02), .002, fm=lambda q, h: tl_(q, h + .0025))
for x in (-.45, .45): K.cyl("chassis", (x - .05, .662, -2.700), (x + .05, .662, -2.700), .011, 16)      # петли
# ---------- труба защиты сзади, поперечина, буксирный шар
nd("rear_bar"); K.tube("chassis", [(-.83, .505, -2.862), (.83, .505, -2.862)], .0315, 28); [K.lathe("trim", [(.0325, 0), (.0325, .012), (.028, .017), (0, .018)], (.829 * s, .505, -2.862), (s, 0, 0), 28) for s in (1, -1)]
for s in (1, -1):
    K.plate("chassis", dens(np.array([(-2.862 + .022, .486), (-2.862 + .022, .528), (-2.62, .625), (-2.50, .625), (-2.50, .565), (-2.66, .545)]), .05), .008, o=(.46 * s + .004, 0, 0), u=(0, 0, 1), v=(0, 1, 0)); [K.bolt((.46 * s + s * .006, .597, z), (s, 0, 0), .008, hexa=True) for z in (-2.535, -2.60)]
K.rbox("chassis", (0, .600, -2.600), (1.36, .090, .070), .010, st=.2); K.rbox("chassis", (0, .545, -2.68), (.070, .060, .230), .006); K.tube("chassis", bend([(0, .540, -2.77), (0, .530, -2.83), (0, .585, -2.835)], .03, 6), .013, 16); K.lathe("chrome", [(.012, -.012), (.0145, 0), (.0215, .008), (.025, .025), (.0215, .042), (.012, .049), (0, .050)], (0, .588, -2.835), (0, 1, 0), 28)
# ---------- подножки, брызговики
nd("steps")
for s in (1, -1):
    z = np.linspace(.900, -.800, 46); yt = np.interp(z, [-.80, .9], [.532, .545]); prof = [(.870, .028), (.905, .012), (.935, .000), (.958, -.0005), (.972, -.006), (.980, -.018), (.981, -.036), (.974, -.052), (.955, -.066), (.915, -.074), (.880, -.074)]; e_ = np.clip(np.minimum((.90 - z), (z + .80)) / .045, 0, 1); f_ = np.sqrt(1 - (1 - e_) ** 2)
    P = np.stack([np.stack([s * (.870 + (x - .870) * (.86 + .14 * f_)), yt + y, z], 1) for x, y in prof], 1); K.surf("trim", P, out=(.92 * s, .505, 0.05))
    for i in (0, -1): e = P[i]; c = e.mean(0); n = np.array([0, 0, 1. if i == 0 else -1.]); K.put("trim", np.concatenate([[c], e]), np.repeat(n[None], len(e) + 1, 0), [(0, 1 + j, 2 + j) for j in range(len(e) - 1)])
    for x in (.908, .921, .934, .947): K.sweep("rubber", np.stack([np.full(40, x * s), np.interp(np.linspace(.82, -.72, 40), [-.80, .9], [.532, .545]) + np.interp(x, [p[0] for p in prof], [p[1] for p in prof]), np.linspace(.82, -.72, 40)], 1), [(-.0040, -.002), (.0040, -.002), (.0032, .0032), (-.0032, .0032)], (0, 1, 0))
    for z_, y0, y1, x0, x1 in ((.735, .205, .520, .655, .945), (-2.232, .205, .575, .640, .925)):
        u, v = np.meshgrid(np.linspace(x0, x1, 9), np.linspace(y0, y1, 12), indexing="ij"); bz = -.018 * ((y1 - v) / (y1 - y0)) ** 2; P = np.stack([u * s, v, z_ + bz], -1); K.surf("rubber", P, N=np.broadcast_to([0, 0, 1.], P.shape)); K.surf("rubber", P - [0, 0, .006], N=np.broadcast_to([0, 0, -1.], P.shape))
        ed = np.concatenate([P[0], P[1:, -1], P[::-1][1:, ::-1][:0].reshape(-1, 3)]) if False else np.concatenate([P[:, 0], P[-1, 1:], P[::-1][1:, -1], P[0, ::-1][1:]]); K.surf("rubber", np.stack([ed, ed - [0, 0, .006]], 1), out=(np.mean([x0, x1]) * s, (y0 + y1) / 2, z_)); K.rbox("chassis", (s * (x0 + x1) / 2, y1 - .02, z_ + .004), (x1 - x0 - .02, .030, .005), .0015); [K.bolt((s * x, y1 - .02, z_ + .0065), (0, 0, 1), .005, hexa=True) for x in (x0 + .04, (x0 + x1) / 2, x1 - .04)]
# лючок бака — справа (ОЦЕНКА)
nd("bed_r"); fl_ = rr(1.40, 1.000, 1.545, 1.140, .022, .008); SR = Proj(Fb, lambda a, b: (st_(-1.6 + 0 * a, b, -a), np.array([1., 0, 0])), lambda P: np.stack([-P[..., 2], P[..., 1]], -1), 1.6); sweep("seal", fl_, [(-.0018, -.001), (.0018, -.001), (.0018, .0007), (-.0018, .0007)], SR); patch("body", shrink(fl_ if False else fl_[::-1], .0) , [], lift(SR, .0022), st=.03, fl=.002) if False else None
