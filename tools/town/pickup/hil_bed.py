"""Toyota Hilux: грузовой кузов 1,525 × 1,575 × 0,48 м — борта, вкладыш с нишами колёс, фонари, откидной борт, задний бампер, дуга и поручни, подножки, брызговики.
Места — hil_ln.py и hil_pt.py / hil_pt2.py (снимок Б); неснятое помечено ОЦЕНКА."""
from hil_body import *
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
wb = lambda P: WB.uv(np.asarray(P, float)); ww_ = lambda P: WB(*wb(P).T)
FLR, XI, ZI0, ZI1, XG = .845, .7875, -.985, -2.612, .6565
YTZ = lambda z: np.interp(z, [-2.65, -2.0, -1.42, -.97], [1.321, 1.320, 1.313, 1.303])
def ring_(n=170):      # верх борта: от кабины за угол до откидного борта
    s0 = wb(SB(np.array([-float(ZG(1.30)) + .022]), np.array([1.300])))[0]; s1 = wb(RB(np.array([-XG]), np.array([1.31])))[0]; s = np.linspace(s0[0], s1[0], n); y = np.full(n, 1.31)
    for _ in range(4): y = YTZ(WB(s, y)[:, 2])
    return WB(s, y)
rv = lambda y0, y1, n=20, x=XG: RB(np.full(n, -x), np.linspace(y0, y1, n))
nd("bed_l"); tp = ring_()
LP = np.array(L["фонарь"]); lampo = wb(ww_(smooth(np.concatenate([[[XG, 1.303, -2.652]], LP[2:13], [[.70, .908, -2.648], [XG, .908, -2.652]]]), 2, .007)))
pt = wb(ww_(smooth(np.array([(XG, .818, -2.652), (.735, .8175, -2.640), (.800, .8155, -2.612), (.843, .812, -2.581), (.866, .806, -2.545)]), 2, .008))); pf = wb(ww_(np.stack([np.linspace(.870, .8765, 24), np.linspace(.800, .590, 24), np.linspace(-2.539, -2.517, 24)], 1)))
lo = wb(ww_(smooth(np.array([(.8765, .586, -2.516), (.884, .577, -2.40), (.893, .560, -2.250), (.915, .540, -2.150), (.935, .5225, -2.059), (.936, .521, -2.018)]), 3, .009)))
z, y = arc_(BO, ZR, 162., float(np.degrees(np.arctan2(.522 - RW, -1.0325 - ZR)))); ar = wb(SB(-z, y)); a1 = z[-1]
fb = wb(SB(np.linspace(-a1 - .004, -float(ZG(.52)) + .024, 16), np.full(16, .519))); yy = np.linspace(.524, 1.297, 70); fe = wb(SB(-ZG(yy) + .022, yy))
o = cl(np.concatenate([wb(tp), lampo, wb(rv(.904, .822)), pt, pf, lo, ar, fb, fe])); print("контур борта", len(o))
LC = np.array(L["лючок"]); fd = cl(wb(ww_(smooth(np.concatenate([LC, LC[:1]]), 2, .008))))
patch("body", shrink(o, G), [fd], WB, st=.018, fl=.013, flh=[.010]); patch("body", shrink(fd, .0020), [], WB, st=.018, fl=.008); patch("black", fd, [], lift(WB, -.010), st=.03, fl=0.)
# верхний пояс: скругление, полка, отгиб внутрь
P = tp; n = WB.n(wb(P)[:, 0], wb(P)[:, 1]) * [1, 0, 1]; n = unit(n); up = np.array([0, 1., 0]); C_ = [(0, 0)] + [(-.012 * (1 - np.cos(a)), .012 * np.sin(a)) for a in np.radians([15, 30, 45, 60, 75, 90])]
R = [P + n * a + up * b for a, b in C_]; Q = np.stack([np.minimum(P[:, 0] - .014, XI + .004), P[:, 1] + .0125, np.maximum(P[:, 2], ZI1 - .010)], 1); R += [Q, Q + [-.004, -.003, 0], Q + [-.006, -.040, 0]]; K.surf("body", np.stack(R, 1), out=(.80, 1.24, -2.0))
yy = np.linspace(.820, 1.333, 30); r0 = RB(np.full(30, -XG), np.clip(yy, .66, 1.315)); r0[:, 1] = yy; K.surf("body", np.stack([r0, r0 * [1, 1, 0] + [0, 0, ZI1]], 1), N=np.broadcast_to([-1., 0, 0], (30, 2, 3))); r1 = r0 * [1, 1, 0] + [0, 0, ZI1]; K.surf("body", np.stack([r1, r1 + [XI - XG, 0, 0]], 1), N=np.broadcast_to([0., 0, 1.], (30, 2, 3)))
yy = np.linspace(.519, 1.310, 80); E0 = SB(-ZG(yy) + .022, yy); R = [SB(-ZG(yy) + .0243, yy) - [.0003, 0, 0], E0]      # передняя кромка борта: скругление и отгиб к кабине
for a in np.radians([15, 30, 45, 60, 75, 90]): R.append(E0 + np.stack([-.018 * (1 - np.cos(a)) + 0 * yy, 0 * yy, .0185 * np.sin(a) + 0 * yy], 1))
R += [R[-1] - [.05, 0, 0], R[-1] - [.14, 0, 0]]; K.surf("body", np.stack(R, 1), out=(.7, .9, -1.6))
# вкладыш: борт с вертикальными рёбрами, ниша колеса, петли крепления груза
def wall(u, v): z_ = -u; r = .006 * step(.30, .42, np.abs(((z_ + 1.30) / .098) % 1 - .5)) * step(FLR + .02, FLR + .06, v) * step(1.262, 1.235, v); return np.stack([XI - .004 - r, v, z_], -1)
def inw(g, ax, sgn):      # лицевая сторона последней поверхности — внутрь кузова
    a = NODES[g]["liner"][-1]
    if a[1][:, ax].mean() * sgn < 0: NODES[g]["liner"][-1] = (a[0], -a[1], a[2][:, ::-1])
u = np.arange(-ZI0, -ZI1 + .001, .0055); v = np.r_[FLR, FLR + .02, FLR + .04, FLR + .06, np.linspace(.93, 1.225, 7), 1.237, 1.250, 1.264, 1.300]; U_, V_ = np.meshgrid(u, v, indexing="ij"); K.surf("liner", wall(U_, V_), sgn=1); inw("bed_l", 0, -1)
zc0 = ZR; hw = smooth(np.array([(zc0 + .435, FLR), (zc0 + .432, .890), (zc0 + .385, .985), (zc0 + .285, 1.050), (zc0 + .17, 1.072), (zc0 - .17, 1.072), (zc0 - .285, 1.050), (zc0 - .385, .985), (zc0 - .432, .890), (zc0 - .435, FLR)]), 3, .012); XW = .5545
nn = unit(np.stack([-np.gradient(hw[:, 1]), np.gradient(hw[:, 0])], 1)); nn = nn * np.sign((nn * (hw - [zc0, FLR])).sum(1).mean()); R = []
for x, i_ in [(XI, 0), (XW + .030, 0)] + [(XW + .030 - .030 * np.sin(a), .030 * (1 - np.cos(a))) for a in np.radians([18, 36, 54, 72, 90])]: R.append(np.stack([np.full(len(hw), x), np.maximum(hw[:, 1] - nn[:, 1] * i_, FLR), hw[:, 0] - nn[:, 0] * i_], 1))
R = np.stack(R, 1); K.surf("liner", R, out=(.75, FLR, zc0)); e = R[:, -1]; K.surf("liner", np.stack([e, e * [1, 0, 1] + [0, FLR, 0]], 1), N=np.broadcast_to([-1., 0, 0], (len(e), 2, 3)))
for z_ in (-1.075, -2.52):
    p = np.array([XI - .008, 1.205, z_]); K.rbox("chassis", p, (.006, .055, .045), .002); K.tube("chassis", bend([p + [-.002, .012, -.014], p + [-.034, .006, -.014], p + [-.034, -.020, .0], p + [-.034, .006, .014], p + [-.002, .012, .014]], .010, 5), .0045, 10); [K.bolt(p + [-.003, -.017, d], (-1, 0, 0), .005, hexa=True) for d in (-.013, .013)]
# ---------- фонарь: красный рассеиватель с рельефом, прозрачная секция заднего хода, световоды-скобы, корпус
nd("tail_l"); lp = cl(np.concatenate([lampo, wb(rv(.910, 1.301, 40))[1:-1]])); lp = shrink(lp, .0022)
rc_ = np.array([(XG + .003, 1.079, -2.652), (.781, 1.075, -2.641), (.799, 1.061, -2.635), (.798, .934, -2.626), (.789, .923, -2.630), (XG + .003, .925, -2.652)]); rc = cl(dens(wb(ww_(rc_)), .008))
CS = [[(.835, 1.226, -2.583), (.752, 1.212, -2.62), (.752, 1.160, -2.63), (.862, 1.150, -2.56)], [(.893, 1.082, -2.49), (.838, 1.086, -2.605), (.838, .970, -2.59), (.893, .966, -2.43)]]; CS = [wb(ww_(rs(c, 40, 2))) for c in CS]
def lens_(a, b):
    q = np.stack(np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)), -1); d = np.min([np.abs(ldist(q, c)) for c in CS], 0); e = sdf(q, lp); return .0045 + .0050 * step(.0, .030, e) + .0040 * step(.0125, .0065, d) - .0045 * step(.010, .004, np.abs(b - 1.121)) + .0005 * np.cos(2 * np.pi * b / .0062) * step(.0065, .012, d)
patch("red", lp, [rc], lift(WB, lens_), st=.0048, fl=.010); patch("clear", shrink(rc, .0006), [], lift(WB, lambda a, b: .0085 + .0007 * np.cos(2 * np.pi * b / .0075)), st=.0035, fl=.010)
patch("refl", lp, [], lift(WB, -.030), st=.02, fl=0.); p, n, mm, _ = frame(lp, WB); BL.band("black", p - n * .002, -mm, p - n * .031, -mm); sweep("seal", lp, [(-.001, -.006), (.0020, -.006), (.0020, .0012), (-.001, .0012)], WB)
bt = wb(ww_(np.stack([np.linspace(XG + .006, .885, 40), np.full(40, 1.121), np.interp(np.linspace(XG, .885, 40), [.65, .78, .85, .886], [-2.652, -2.63, -2.585, -2.53])], 1))); sweep("frit", bt, [(-.0045, .002), (.0045, .002), (.0045, .0085), (.002, .0105), (-.002, .0105), (-.0045, .0085)], WB, closed=False)      # тёмная перемычка
for x, yb in ((.728, .975), (.728, 1.035), (.80, 1.03), (.73, 1.205)): c = ww_(np.array([(x, yb, -2.63)]))[0] + [0, 0, .028]; K.lathe("glass_bulb", [(.010, 0), (.011, .010), (.007, .019), (0, .021)], c, (0, 0, -1), 14)
# ---------- угол заднего бампера: матовый верх, глянцевая вставка, ступень к середине
nd("rbump_l"); bo_ = [(.427, .7925, -2.666), (.440, .7925, -2.665), (.591, .8055, -2.657), (.632, .8145, -2.654)]
top = np.concatenate([wb(ww_(rs(bo_, 26, 2))), pt + [0, .0]]); bb = wb(ww_(rs([(.876, .5865, -2.516), (.858, .590, -2.565), (.814, .592, -2.610), (.740, .578, -2.642), (.677, .5635, -2.651), (.461, .5525, -2.664), (.221, .5525, -2.673)], 60, 3)))
inn_ = wb(ww_(rs([(.205, .558, -2.673), (.203, .595, -2.673), (.222, .628, -2.673), (.246, .664, -2.673), (.252, .712, -2.672), (.272, .738, -2.672), (.330, .762, -2.670), (.410, .786, -2.667)], 40, 3)))
PB = cl(np.concatenate([top, pf, bb, inn_])); xw = lambda a, b: WB(a, b)[..., 0]
def bf(a, b): d = sdf(ab(a, b), PB); x = xw(a, b); f = step(.885, .800, x); return (.010 + .062 * f) * step(-.001, .030, d) ** .6 + .004 * step(.0, .010, d) - .004 * step(.752, .744, b) * step(.012, .020, d)
patch("trim", shrink(PB, .0015), [], lift(WB, bf), st=.012, fl=.03); GB = cl(np.concatenate([wb(ww_(rs([(.330, .742, -2.669), (.46, .742, -2.664), (.696, .742, -2.649), (.800, .739, -2.61), (.866, .734, -2.53)], 60, 2))), wb(ww_(rs([(.866, .625, -2.525), (.800, .622, -2.605), (.677, .600, -2.65), (.46, .590, -2.664), (.262, .590, -2.672)], 60, 2))), wb(ww_(rs([(.262, .60, -2.672), (.278, .655, -2.672), (.285, .705, -2.672)], 12, 1)))])); patch("frit", GB, [], lift(WB, lambda a, b: bf(a, b) + .0016 * step(0, .006, sdf(ab(a, b), GB))), st=.012, fl=.002)
rf = cl(dens(bend_loop(list(wb(ww_(np.array([(.800, .640, -2.60), (.862, .642, -2.53), (.862, .672, -2.53), (.800, .670, -2.60)])))), .006, 4), .010)); patch("red", rf, [], lift(WB, lambda a, b: bf(a, b) + .004), st=.004, fl=.006)      # световозвращатель
for x in (.40, .72): c = WB(*(q := wb(np.array([(x, .715, -2.655)]))).T)[0]; n = WB.n(q[:, 0], q[:, 1])[0]; K.lathe("trim", [(.0105, -.002), (.0105, .0022), (.0085, .0034), (0, .0034)], c + n * float(bf(q[:, 0], q[:, 1])[0]), n, 24)      # датчики парковки
for a, b in (("bed_l", "bed_r"), ("tail_l", "tail_r"), ("rbump_l", "rbump_r")): mirror(a, b)
# лючок бака только слева: справа поле сплошное — цвет один, шов убран накладной сеткой
# ---------- середина бампера: ступень, ниша номера
nd("rbump_c"); xs = np.linspace(-.262, .262, 45); PR = [(.800, -2.600), (.640, -2.600), (.6135, -2.612), (.6085, -2.640), (.6085, -2.728), (.604, -2.742), (.590, -2.747), (.560, -2.742), (.552, -2.728), (.552, -2.60)]; PR = np.array(rp([(a, b, 0) for a, b in PR], .004, .006))[:, :2] if False else dens(np.array(PR), .012, False)
Q = np.stack([np.stack([np.full(45, 0.) + xs, np.full(45, a), np.full(45, b)], -1) for a, b in PR], 1); K.surf("trim", Q, sgn=1); g_ = NODES["rbump_c"]["trim"][-1]; k = (np.abs(g_[0][:, 1] - .6085) < 1e-4)
if g_[1][k][:, 1].mean() < 0: NODES["rbump_c"]["trim"][-1] = (g_[0], -g_[1], g_[2][:, ::-1])
for z in np.arange(-2.722, -2.645, .014): K.rbox("rubber", (0, .6100, z), (.44, .004, .006), .0014, st=.1)      # насечка ступени
tl_ = lambda q, h: np.stack([-q[:, 0], .7075 + q[:, 1], -2.603 - h - 0 * q[:, 0]], 1); K.plate("black", rp([(-.268, -.0625), (.268, -.0625), (.268, .0625), (-.268, .0625)], .008, .02), .010, fm=tl_) if False else None
K.plate("plate_r", rp([(-.2585, -.056), (.2585, -.056), (.2585, .056), (-.2585, .056)], .008, .02), .003, fm=lambda q, h: tl_(q, h + .004)); [K.bolt((x, .7075, -2.6105), (0, 0, -1), .004, hexa=True) for x in (-.18, .18)]
for x in (-.12, .12): K.rbox("trim", (x, .789, -2.622), (.062, .022, .036), .006); K.rbox("clear", (x, .777, -2.626), (.044, .006, .020), .002)
# ---------- дно, передняя стенка
nd("bed"); x = np.linspace(-XI, XI, 281); hr = .007 * step(.22, .32, np.abs((x / .075) % 1 - .5)); zz = np.r_[ZI0, ZI0 - .03, np.linspace(ZI0 - .06, ZI1 + .06, 14), ZI1 + .03, ZI1]; X, Z = np.meshgrid(x, zz, indexing="ij"); H = FLR + hr[:, None] * step(0, .5, np.minimum((ZI0 - Z) / .06, (Z - ZI1) / .06)); K.surf("liner", np.stack([X, H, Z], -1), out=(0, 0, -2.))
xf = np.arange(-XI, XI + .001, .0055); vv = np.r_[FLR, FLR + .03, FLR + .06, np.linspace(.93, 1.215, 6), 1.235, 1.262, 1.300]; X, V = np.meshgrid(xf, vv, indexing="ij"); r = .006 * step(.30, .42, np.abs((X / .098) % 1 - .5)) * step(FLR + .02, FLR + .06, V) * step(1.262, 1.235, V); K.surf("liner", np.stack([X, V, ZI0 - .002 - r], -1), N=None, sgn=1); inw("bed", 2, -1)
K.rbox("body", (0, 1.302, -.972), (1.63, .032, .036), .009, st=.2); K.rbox("body", (0, 1.06, -.9585), (1.70, .50, .010), .003, st=.2); K.rbox("chassis", (0, FLR - .032, -1.80), (1.50, .046, 1.58), .006, st=.3)
nd("rack"); YB_ = 1.352; sq_ = lambda w, h: [(-w, -h), (w, -h), (w, h), (-w, h)]; rr_ = lambda w, h, r=.004: [(sx * (w - r) + r * np.cos(a), sy * (h - r) + r * np.sin(a)) for sx, sy, a0_ in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in np.radians([a0_, a0_ + 45, a0_ + 90])]
A = bend([(.838, 1.330, -1.020), (.655, 1.782, -1.020), (-.655, 1.782, -1.020), (-.838, 1.330, -1.020)], .055, 9); K.sweep("body", dens(np.array(A, float), .03, False), rr_(.0215, .0190, .006), (0, 0, 1), cr=60.)      # дуга за кабиной
for x in (-.29, 0., .29): K.sweep("body", np.array([(x, YB_, -1.020), (x, 1.56, -1.020), (x, 1.768, -1.020)]), rr_(.0165, .0125), (0, 0, 1), cr=60.)
K.sweep("body", np.linspace([-.826, YB_, -1.020], [.826, YB_, -1.020], 12), rr_(.0135, .0135), (0, 0, 1), cr=60.)
for s in (1, -1):
    K.rbox("body", (.836 * s, 1.326, -1.020), (.060, .010, .110), .003); [K.bolt((.836 * s, 1.331, -1.020 + d), (0, 1, 0), .006, hexa=True) for d in (-.040, .040)]
    T = bend([(.812 * s, 1.3185, -.912), (.806 * s, 1.338, -1.70), (.796 * s, 1.364, -2.585), (.745 * s, 1.3665, -2.655), (.672 * s, 1.3665, -2.668)], .035, 6); K.sweep("body", dens(np.array(T, float), .04, False), rr_(.0135, .0135), (0, 1, 0), cr=60.)      # поручень вдоль борта
    for z_, y_ in ((-1.36, 1.329), (-1.83, 1.342), (-2.30, 1.356)): xo = float(SB(np.array([-z_]), np.array([1.29]))[0][0]); K.sweep("body", np.array(bend([(.800 * s, y_ - .012, z_), ((xo + .006) * s, y_ - .014, z_), ((xo + .006) * s, y_ - .060, z_)], .008, 4), float), rr_(.016, .0022, .001), (s, .6, 0), cr=60.)
# ---------- откидной борт
nd("tailgate"); y0, y1 = .826, 1.3215; XT = XG - .0035; ST = smooth(np.array([(XT + .02, 1.255), (.356, 1.2515), (.300, 1.268), (.245, 1.292), (.0, 1.296), (-.245, 1.292), (-.300, 1.268), (-.356, 1.2515), (-XT - .02, 1.255)]), 4, .006)[::-1]
to = rr(-XT, y0, XT, y1 - .010, (.012, .012, .010, .010), .012); sl = rr(-.178, 1.245, .178, 1.281, .010, .006)
tf = lift(RB, lambda a, b: -.0150 * step(-.005, .005, ldist(ab(a, b), ST)) * step(.243, .262, np.abs(a)) + .0040 * step(.900, .870, b) * 0 - .0050 * step(.862, .850, b))
patch("body", to, [sl], tf, st=.012, fl=.040, flh=.016); patch("red", shrink(sl, .0015), [], lift(RB, lambda a, b: .0025 + .0006 * np.cos(2 * np.pi * a / .010)), st=.0035, fl=.012); patch("refl", sl, [], lift(RB, -.014), st=.02, fl=0.)
q = RB(np.linspace(-XT, XT, 60), np.full(60, 1.3115)); K.surf("body", np.stack([q, q + [0, .0085, .004], q + [0, .0125, .014], q + [0, .0125, .032], q + [0, .006, .042], q + [0, -.010, .044]], 1), out=(0, 1.2, -2.64))
xg = np.arange(-XT + .008, XT - .007, .0055); vv = np.r_[.846, .87, .90, np.linspace(.94, 1.20, 6), 1.225, 1.245, 1.300]; X, V = np.meshgrid(xg, vv, indexing="ij"); r = .006 * step(.30, .42, np.abs((X / .098) % 1 - .5)) * step(.86, .90, V) * step(1.245, 1.225, V); b0 = RB(-X.ravel(), V.ravel()).reshape(X.shape + (3,))[..., 2] + .044; K.surf("liner", np.stack([X, V, b0 + r], -1), sgn=1); inw("tailgate", 2, 1)
q2 = RB(np.linspace(-XT, XT, 60), np.full(60, y0)); K.surf("body", np.stack([q2, q2 + [0, -.003, .02], q2 + [0, .018, .044]], 1), out=(0, 1.2, -2.64))
for s in (1, -1):      # защёлки по углам: скоба с клавишей
    c = RB(np.array([-.592 * s]), np.array([1.284]))[0]; K.rbox("body", c + [0, 0, .004], (.112, .034, .022), .007, st=.02); K.rbox("body", c + [-.030 * s, -.0165, -.004], (.040, .010, .018), .004); K.rbox("black", c + [.0, -.019, -.001], (.060, .004, .008), .0015)
    K.sweep("body", dens(np.array([(.668 * s, 1.3665, -2.6695), (0 * s, 1.3690, -2.696)]), .05, False), rr_(.0135, .0135), (0, 1, 0), cr=60.); K.sweep("body", np.array(bend([(.46 * s, 1.356, -2.678), (.46 * s, 1.354, -2.700), (.46 * s, 1.318, -2.700)], .008, 4), float), rr_(.016, .0022, .001), (0, .5, -1), cr=60.)
cm = RB(np.array([-.047]), np.array([1.183]))[0]; K.loft = None if not hasattr(K, "loft") else K.loft
t = np.linspace(0, 2 * np.pi, 40, endpoint=False); tri = dens(bend_loop([np.array(p, float) for p in [(-.034, .030), (.034, .030), (.012, -.030), (-.012, -.030)]], .008, 5), .004); C2 = []      # корпус камеры заднего вида
for a, h in ((1., 0.), (1., .014), (.93, .022), (.70, .028), (.02, .029)): C2.append(np.stack([cm[0] + tri[:, 0] * a, cm[1] + tri[:, 1] * a, cm[2] - h - .012 * (tri[:, 1] * a + .03) / .06 * (h > 0)], 1))
K.surf("trim", np.array(C2), False, True, out=cm + [0, 0, .02]); K.lathe("glass_bulb", [(.0075, 0), (.0072, .003), (.004, .005), (0, .0055)], cm + [0, -.006, -.034], (0, -.5, -1), 20)
import txt3
txt3.word("frit", "TOYOTA", "sans", .1625, 0.0, 1.0585, RB, .0012, .0006, .914, -1); txt3.word("chrome", "HILUX", "ext", .036, -.500, 1.181, RB, .0045, .0035, .210, -1)
for x in (-.45, .45): K.cyl("chassis", (x - .05, .826, -2.640), (x + .05, .826, -2.640), .010, 16)
# ---------- фаркоп
nd("hitch"); K.rbox("chassis", (0, .505, -2.52), (1.10, .070, .070), .008, st=.2); K.rbox("chassis", (0, .470, -2.63), (.064, .064, .24), .006); K.tube("chassis", bend([(0, .470, -2.70), (0, .465, -2.80), (0, .435, -2.86), (0, .445, -2.905), (0, .470, -2.905)], .03, 6), .016, 16); K.lathe("chrome", [(.012, -.012), (.0165, 0), (.0215, .008), (.025, .025), (.0215, .042), (.012, .049), (0, .050)], (0, .482, -2.905), (0, 1, 0), 28); K.rbox("chassis", (.085, .455, -2.64), (.060, .055, .045), .006)
for s in (1, -1): K.plate("chassis", dens(np.array([(-2.555, .475), (-2.555, .56), (-2.30, .63), (-2.30, .55), (-2.46, .475)]), .05), .008, o=(.50 * s + .004, 0, 0), u=(0, 0, 1), v=(0, 1, 0)); [K.bolt((.50 * s + s * .006, .585, z), (s, 0, 0), .008, hexa=True) for z in (-2.34, -2.40)]
# ---------- подножки, брызговики
nd("steps")
for s in (1, -1):
    z = np.linspace(.985, -1.125, 60); yt = np.interp(z, [-1.125, .985], [.482, .470]); prof = [(.790, .004), (.835, .006), (.880, .006), (.920, .003), (.938, -.003), (.950, -.014), (.957, -.030), (.955, -.046), (.946, -.066), (.930, -.088), (.912, -.100), (.880, -.106), (.830, -.100), (.790, -.080)]; e_ = np.clip(np.minimum((.985 - z), (z + 1.125)) / .075, 0, 1); f_ = np.sqrt(1 - (1 - e_) ** 2)
    P = np.stack([np.stack([s * (.800 + (x - .800) * (.70 + .30 * f_)), yt + y * (.80 + .20 * f_), z], 1) for x, y in prof], 1); K.surf("trim", P, out=(.88 * s, .42, -.05))
    for i in (0, -1): e = P[i]; c = e.mean(0); n = np.array([0, 0, 1. if i == 0 else -1.]); f = tessellate_polygon([[Vector((s * p[0], p[1], 0)) for p in e]]); f = [q if (np.cross(e[q[1]] - e[q[0]], e[q[2]] - e[q[0]]) @ n) > 0 else (q[0], q[2], q[1]) for q in f]; K.put("trim", e, np.repeat(n[None], len(e), 0), f)
    zz = np.linspace(.86, -1.0, 40)
    for x in (.846, .860, .874, .888, .902, .916): K.sweep("rubber", np.stack([np.full(40, x * s), np.interp(zz, [-1.125, .985], [.482, .470]) + np.interp(x, [p[0] for p in prof[:6]], [p[1] for p in prof[:6]]), zz], 1), [(-.0040, -.002), (.0040, -.002), (.0032, .0030), (-.0032, .0030)], (0, 1, 0))
    for z_ in (.70, .02, -.72): K.rbox("chassis", (.70 * s, .400, z_), (.26, .030, .050), .005)
    for z_, y0_, y1_, x0, x1, lean in ((1.035, .290, .495, .735, .985, .010), (-2.045, .255, .600, .650, .925, -.075)):
        u, v = np.meshgrid(np.linspace(x0, x1, 9), np.linspace(y0_, y1_, 12), indexing="ij"); bz = lean * ((y1_ - v) / (y1_ - y0_)); P = np.stack([u * s, v, z_ + bz], -1); K.surf("rubber", P, N=np.broadcast_to([0, 0, 1.], P.shape)); K.surf("rubber", P - [0, 0, .006], N=np.broadcast_to([0, 0, -1.], P.shape))
        ed = np.concatenate([P[:, 0], P[-1, 1:], P[::-1][1:, -1], P[0, ::-1][1:]]); K.surf("rubber", np.stack([ed, ed - [0, 0, .006]], 1), out=(np.mean([x0, x1]) * s, (y0_ + y1_) / 2, z_)); K.rbox("chassis", (s * (x0 + x1) / 2, y1_ - .02, z_ + .004), (x1 - x0 - .02, .030, .005), .0015); [K.bolt((s * x, y1_ - .02, z_ + .0065), (0, 0, 1), .005, hexa=True) for x in (x0 + .03, (x0 + x1) / 2, x1 - .03)]
