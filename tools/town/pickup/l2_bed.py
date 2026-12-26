"""Mitsubishi L200: грузовой кузов 1,52 × 1,47 × 0,475 м — борта, вкладыш, фонари, откидной борт, задний бампер-ступень, дуга, подножки, брызговики, фаркоп.
Места — l2_ln.py и l2_bed_pt.py (снимок Б); неснятое помечено ОЦЕНКА."""
from l2_body import *
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
wb = lambda P: WB.uv(np.asarray(P, float)); ww_ = lambda P: WB(*wb(P).T)
FLR, XI, ZI0, ZI1 = .875, .735, -1.215, -2.722
YTZ = lambda z: np.interp(z, [-2.745, -2.722, -2.658, -2.56, -2.40, -1.25], [1.312, 1.318, 1.336, 1.346, 1.350, 1.350])
XE = tab([.60, .778, .844, .900, .976, 1.060, 1.131, 1.190, 1.225, 1.262, 1.290, 1.316, 1.34], [.700, .704, .706, .716, .731, .733, .728, .726, .734, .752, .764, .774, .780])      # шов откидного борта: х по высоте
ed = lambda y0, y1, n=20, d=0.: RB(-(XE(np.linspace(y0, y1, n)) - d), np.linspace(y0, y1, n))
def ring_(n=170):      # верх борта: от кабины за угол до откидного борта
    s0 = wb(SB(np.array([-float(ZG(1.34)) + .020]), np.array([1.340])))[0]; s1 = wb(ed(1.314, 1.315, 2))[0]; s = np.linspace(s0[0], s1[0], n); y = np.full(n, 1.345)
    for _ in range(4): y = YTZ(WB(s, y)[:, 2])
    return WB(s, y)
nd("bed_l"); tp = ring_(); LP = np.array(L["фонарь"])
lin_ = LP[14:26]; ltop = LP[1:7]; llow = LP[13:19][::1]      # передний край снизу вверх; верх к середине; низ к борту
lam = wb(ww_(smooth(np.concatenate([[LP[6]], ltop[::-1][1:], [LP[0]], LP[19:][::-1], LP[14:19][::-1], [LP[13]]]), 2, .007)))      # от внутреннего верхнего угла вокруг снаружи к внутреннему нижнему
low = wb(ww_(smooth(np.array([(.707, .778, -2.786), (.843, .776, -2.772), (.862, .764, -2.753), (.870, .700, -2.700), (.862, .610, -2.668), (.853, .545, -2.420), (.850, .512, -2.246), (.858, .492, -2.100), (.862, .486, -1.995)]), 2, .008)))
z, y = arc_(BO, ZR, 164., float(np.degrees(np.arctan2(.522 - RW, float(ZG(.522)) - .02 - ZR)))); ar = wb(SB(-z, y)); a1 = z[-1]
yy = np.linspace(.524, 1.335, 70); fe = wb(SB(-ZG(yy) + .020, yy))
o = cl(np.concatenate([wb(tp), wb(ed(1.314, 1.234, 14)), lam, wb(ed(.842, .780, 10)), low, ar, fe])); print("контур борта", len(o))
LC = np.array(L["лючок"]); fd = cl(wb(ww_(smooth(np.concatenate([LC, LC[:1]]), 2, .008))))
f2 = cl(np.array(rp(cl(wb(np.array([(.905, 1.166, -1.796), (.905, 1.181, -1.941), (.905, 1.050, -1.954), (.905, 1.036, -1.768)])), 1e-3), .022, .006)), 1.5e-3)      # второй лючок (жидкость для очистки выхлопа): снимок Б, лучи на борт
patch("body", shrink(o, G), [fd, f2], WB, st=.017, fl=.013, flh=[.010, .010]); [(patch("body", shrink(q, .0018), [], WB, st=.018, fl=.008), patch("black", q, [], lift(WB, -.010), st=.03, fl=0.)) for q in (fd, f2)]
# верх борта: скругление, полка, отгиб внутрь, чёрная накладка
P = tp; n = WB.n(wb(P)[:, 0], wb(P)[:, 1]) * [1, 0, 1]; n = unit(n); up = np.array([0, 1., 0]); C_ = [(0, 0)] + [(-.014 * (1 - np.cos(a)), .011 * np.sin(a)) for a in np.radians([15, 30, 45, 60, 75, 90])]
R = [P + n * a + up * b for a, b in C_]; Q = np.stack([np.minimum(P[:, 0] - .016, XI + .012), P[:, 1] + .0115, np.maximum(P[:, 2], ZI1 - .010)], 1); R += [Q, Q + [-.005, -.003, 0], Q + [-.008, -.040, 0]]; K.surf("body", np.stack(R, 1), out=(.77, 1.28, -2.0))
k = P[:, 2] > -2.60; c = np.stack([np.full(k.sum(), .765), P[k, 1] + .0118, P[k, 2]], 1); k2 = slice(4, -2); K.sweep("trim", dens(c[k2], .05, False), [(-.030, -.004), (.024, -.004), (.026, .001), (.022, .0045), (-.026, .0045), (-.030, .002)], (0, 1, 0), cr=60.)
yy = np.linspace(.780, 1.325, 40); r0 = RB(-XE(yy), yy); r1 = r0 * [1, 1, 0] + [0, 0, ZI1]; K.surf("body", np.stack([r0, r1], 1), N=np.broadcast_to([-1., 0, 0], (40, 2, 3))); r2 = r1.copy(); r2[:, 0] = np.maximum(XI, r1[:, 0]); r3 = r1.copy(); r3[:, 0] = np.minimum(XI, r1[:, 0]); K.surf("body", np.stack([r3, r2], 1), N=np.broadcast_to([0., 0, 1.], (40, 2, 3)))
yy = np.linspace(.522, 1.345, 80); E0 = SB(-ZG(yy) + .020, yy); R = [SB(-ZG(yy) + .0225, yy) - [.0003, 0, 0], E0]      # передняя кромка борта: скругление и отгиб к кабине
for a in np.radians([15, 30, 45, 60, 75, 90]): R.append(E0 + np.stack([-.014 * (1 - np.cos(a)) + 0 * yy, 0 * yy, .0165 * np.sin(a) + 0 * yy], 1))
R += [R[-1] - [.05, 0, 0], R[-1] - [.14, 0, 0]]; K.surf("body", np.stack(R, 1), out=(.7, .9, -1.7))
# вкладыш: борт с продольной ступенью и карманами, ниша колеса, крючки
def inw(g, ax, sgn):
    a = NODES[g]["liner"][-1]
    if a[1][:, ax].mean() * sgn < 0: NODES[g]["liner"][-1] = (a[0], -a[1], a[2][:, ::-1])
def wall(u, v): z_ = -u; r = .014 * step(1.02, .985, v) * step(FLR, FLR + .05, v) + .008 * step(.34, .44, np.abs(((z_ + 1.22) / .30) % 1 - .5)) * step(1.05, 1.08, v) * step(1.285, 1.255, v); return np.stack([XI - .002 - r, v, z_], -1)
u = np.arange(-ZI0, -ZI1 + .001, .006); v = np.r_[FLR, FLR + .02, FLR + .05, .95, .985, 1.0, 1.02, 1.05, 1.065, 1.08, np.linspace(1.12, 1.24, 4), 1.255, 1.27, 1.285, 1.318]; U_, V_ = np.meshgrid(u, v, indexing="ij"); K.surf("liner", wall(U_, V_), sgn=1); inw("bed_l", 0, -1)
hw = smooth(np.array([(ZR + .440, FLR), (ZR + .436, .920), (ZR + .395, 1.010), (ZR + .300, 1.075), (ZR + .18, 1.100), (ZR - .18, 1.100), (ZR - .300, 1.075), (ZR - .395, 1.010), (ZR - .436, .920), (ZR - .440, FLR)]), 3, .012); hw[:, 0] = np.minimum(hw[:, 0], ZI0 - .002); XW = .535      # ОЦЕНКА: 1,07 м между нишами
nn = unit(np.stack([-np.gradient(hw[:, 1]), np.gradient(hw[:, 0])], 1)); nn = nn * np.sign((nn * (hw - [ZR, FLR])).sum(1).mean()); R = []
for x, i_ in [(XI, 0), (XW + .045, 0)] + [(XW + .045 - .045 * np.sin(a), .045 * (1 - np.cos(a))) for a in np.radians([15, 30, 45, 60, 75, 90])]: R.append(np.stack([np.full(len(hw), x), np.maximum(hw[:, 1] - nn[:, 1] * i_, FLR), np.minimum(hw[:, 0] - nn[:, 0] * i_, ZI0 - .002)], 1))
R = np.stack(R, 1); K.surf("liner", R, out=(.70, FLR, ZR)); e = R[:, -1]; K.surf("liner", np.stack([e, e * [1, 0, 1] + [0, FLR, 0]], 1), N=np.broadcast_to([-1., 0, 0], (len(e), 2, 3)))
for z_ in (-1.30, -1.98, -2.60):      # крючки крепления груза на верхней кромке: пластина с тремя окнами
    p = np.array([XI - .004, 1.290, z_]); K.rbox("chassis", p, (.004, .040, .110), .0015); K.tube("chassis", bend([p + [-.001, .008, -.030], p + [-.026, .004, -.030], p + [-.026, .004, .030], p + [-.001, .008, .030]], .010, 5), .0042, 10); [K.bolt(p + [-.002, -.010, d], (-1, 0, 0), .005, hexa=True) for d in (-.044, .044)]
# ---------- фонарь: корпус, верх и низ красные, посередине две прозрачные секции, вдоль борта — красный световод
nd("tail_l"); lp = cl(np.concatenate([lam, wb(ed(.846, 1.232, 60))[1:-1]])); lp = shrink(lp, .0022)
def cut(P, a, b): return cl(clip(clip(P, lambda q: q[:, 1] - a), lambda q: b - q[:, 1])) if False else None
V0, V1 = .912, 1.108
def band_(lo, hi, n=26):      # часть рассеивателя между высотами: края по контуру фонаря
    ys = np.linspace(lo, hi, n); L_, R_ = [], []
    for v in ys:
        c = []
        for a, b in zip(lp, np.roll(lp, -1, 0)):
            if (a[1] - v) * (b[1] - v) <= 0 and a[1] != b[1]: c.append(a[0] + (b[0] - a[0]) * (v - a[1]) / (b[1] - a[1]))
        L_.append((min(c), v)); R_.append((max(c), v))
    return cl(dens(cl(np.concatenate([L_, R_[::-1]]), 1.5e-3), .006), 1.0e-3)
vl, vh = lp[:, 1].min() + .001, lp[:, 1].max() - .001; edge = lambda a, b: step(.0, .022, sdf(ab(a, b), lp)); ub = lambda y: wb(np.stack([XE(y) + .030, y, np.interp(y, [.85, 1.23], [-2.796, -2.775])], -1))
def off_(d, v):      # точка на высоте v в d метрах по поверхности от внутреннего края фонаря
    c = np.array(sorted(a[0] + (b[0] - a[0]) * (v - a[1]) / (b[1] - a[1]) for a, b in zip(lp, np.roll(lp, -1, 0)) if (a[1] - v) * (b[1] - v) <= 0 and a[1] != b[1])); i_ = np.argmin(np.abs(c - ub(np.array([v]))[0, 0])); return (c[i_] + d * (1 if i_ == 0 else -1), v)
BAR = np.array([off_(.030, v) for v in np.linspace(.866, 1.112, 24)]); BAR[:, 0] = smooth(BAR, 6)[:, 0] if len(smooth(BAR, 6)) == len(BAR) else BAR[:, 0]
BAR = np.concatenate([BAR, [off_(.036, 1.122), off_(.118, 1.142), off_(.122, 1.160), off_(.118, 1.216), off_(.026, 1.216)]]); BAR = dens(np.array(bend(np.c_[BAR, 0 * BAR[:, 0]], .010, 5))[:, :2], .004, False)      # световод: вдоль борта, излом наружу и скоба вокруг верхнего блока — снимок фонаря a19
def lens_(a, b): d = ldist(ab(a, b), BAR) if False else np.abs(ldist(ab(a, b), BAR)); return .0025 + .0095 * edge(a, b) + .0030 * step(.0135, .0095, d)
for m, lo, hi, w in (("red", V1, vh, .0055), ("red", vl, V0, .0055)): patch(m, band_(lo, hi), [], lift(WB, lambda a, b: lens_(a, b) + .0004 * np.cos(2 * np.pi * b / w)), st=.0048, fl=.008)
vs = np.linspace(V0, V1, 30); IN, OU = [], []
for v in vs:
    c = [a[0] + (b[0] - a[0]) * (v - a[1]) / (b[1] - a[1]) for a, b in zip(lp, np.roll(lp, -1, 0)) if (a[1] - v) * (b[1] - v) <= 0 and a[1] != b[1]]; e = off_(0., v)[0]; f_ = max(c, key=lambda q: abs(q - e)); IN.append((e, v)); OU.append((f_, v))
IN, OU = np.array(IN), np.array(OU); CT = IN + (OU - IN) * (.046 / np.abs(OU - IN)[:, :1]) * [1, 0]; patch("red", ccw(cl(dens(cl(np.concatenate([IN, CT[::-1]]), 1.5e-3), .006), 1e-3)), [], lift(WB, lens_), st=.0048, fl=.008); patch("lens", ccw(cl(dens(cl(np.concatenate([CT, OU[::-1]]), 1.5e-3), .006), 1e-3)), [], lift(WB, lens_), st=.006, fl=.008)      # красная полоса со световодом и прозрачное окно двух секций
patch("frit", lp, [], lift(WB, -.030), st=.02, fl=0.); p, n, mm, _ = frame(lp, WB); BL.band("black", p - n * .002, -mm, p - n * .031, -mm); sweep("seal", lp, [(-.001, -.006), (.0020, -.006), (.0020, .0012), (-.001, .0012)], WB)
sweep("redt", BAR, [(-.0095, -.004), (.0095, -.004), (.0095, .0010), (.0070, .0026), (-.0070, .0026), (-.0095, .0010)], lift(WB, lens_), closed=False)      # световод
def cell(P, m, back, fm_=.004):      # отражатель секции: гранёная чаша
    q = cl(np.array(rp(cl(wb(np.array(P, float)), 1e-3), .004, .005)), 1.5e-3); patch(m, q, [], lift(WB, lambda a, b: back + .004 * np.abs(((a * 62.) % 1.) - .5) + .004 * np.abs(((b * 62.) % 1.) - .5) + .012 * step(.012, 0, sdf(ab(a, b), q))), st=.004, fl=.014)
for y0, y1 in ((1.022, 1.096), (.926, .998)):
    ym = (y0 + y1) / 2; cell([(.774, y0, -2.79), (.838, y0 + .003, -2.775), (.858, y0 + .020, -2.765), (.858, y1 - .022, -2.765), (.846, y1 - .004, -2.772), (.774, y1, -2.79)], "refl", -.022)
    q = wb(np.array([(.872, ym + .008, -2.74), (.884, ym + .010, -2.66)])); sweep("refl", np.linspace(q[0], q[1], 14), [(-.0065, -.006), (.0065, -.006), (.0060, .001), (-.0060, .001)], lift(WB, -.012), closed=False)      # светлая полоска сбоку
for (x, yb), m in (((.806, 1.060), "amber"), ((.806, .962), "glass_bulb")): c = ww_(np.array([(x, yb, -2.785)]))[0] + [0, 0, .020]; K.lathe(m, [(.011, 0), (.012, .008), (.008, .016), (0, .018)], c, (0, 0, -1), 16)
for y in (1.158, 1.182, 1.206): q = wb(np.array([(.862, y - .002, -2.725), (.868 - .06 * (y - 1.142), y + .002, -2.625)])); sweep("red", np.linspace(q[0], q[1], 16), [(-.0022, -.002), (.0022, -.002), (.0022, .0012), (-.0022, .0012)], lift(WB, lens_), closed=False)      # три полосы габарита
rf = cl(np.array(rp(cl(wb(np.array([(.766, .862, -2.795), (.846, .862, -2.775), (.852, .902, -2.772), (.770, .900, -2.795)])), 1e-3), .004, .005)), 1.5e-3); patch("red", rf, [], lift(WB, lambda a, b: lens_(a, b) + .0012 + .0010 * np.abs(((a + b) * 90. % 1.) - .5) + .0010 * np.abs(((a - b) * 90. % 1.) - .5)), st=.0025, fl=.004)
# ---------- угол заднего бампера: чёрная основа, серебристая накладка, датчики
nd("rbump_l")
PB = cl(wb(ww_(smooth(np.array([(.852, .770, -2.772), (.700, .772, -2.786), (.655, .764, -2.788), (.625, .752, -2.789), (.600, .748, -2.79), (.262, .744, -2.800), (.246, .735, -2.801), (.244, .680, -2.801), (.252, .620, -2.800), (.262, .570, -2.799), (.285, .530, -2.798), (.330, .508, -2.797), (.456, .500, -2.793), (.620, .498, -2.786), (.755, .506, -2.775), (.835, .522, -2.720), (.853, .560, -2.672), (.862, .612, -2.664), (.871, .700, -2.698), (.864, .757, -2.748), (.852, .770, -2.772)]), 1, .006)))); PB = ccw(PB)
xw = lambda a, b: WB(a, b)[..., 0]
def bf(a, b): d = sdf(ab(a, b), PB); x = xw(a, b); f = step(.885, .800, x); return (.012 + .030 * f) * step(-.001, .026, d) ** .6 - .010 * step(.565, .515, b)
patch("trim", shrink(ccw(PB), .0015), [], lift(WB, bf), st=.011, fl=.10)
SV = cl(wb(ww_(smooth(np.array([(.846, .762, -2.774), (.700, .763, -2.786), (.660, .755, -2.788), (.637, .738, -2.789), (.624, .700, -2.789), (.580, .688, -2.790), (.286, .681, -2.800), (.266, .672, -2.801), (.268, .646, -2.800), (.290, .592, -2.799), (.336, .565, -2.797), (.456, .557, -2.793), (.604, .554, -2.787), (.745, .562, -2.779), (.838, .576, -2.715), (.848, .600, -2.690), (.855, .640, -2.690), (.861, .700, -2.715), (.857, .748, -2.755), (.846, .762, -2.774)]), 1, .006))))
SV = ccw(SV); patch("silver", SV, [], lift(WB, lambda a, b: bf(a, b) + .0085 * step(-.001, .010, sdf(ab(a, b), SV)) + .004 * step(.0, .06, sdf(ab(a, b), SV))), st=.0055, fl=.012)
for x, y in ((.569, .527), (.292, .540)): q = wb(np.array([(x, y, -2.79)])); c = WB(*q.T)[0]; n = WB.n(q[:, 0], q[:, 1])[0]; K.lathe("trim", [(.0115, -.002), (.0115, .0022), (.0092, .0034), (0, .0034)], c + n * float(bf(q[:, 0], q[:, 1])[0]), n, 28); K.lathe("black", [(.0145, -.001), (.0145, .0008), (.0118, .0008)], c + n * float(bf(q[:, 0], q[:, 1])[0]), n, 28)
x = np.linspace(.262, .628, 40); K.surf("trim", np.stack([np.stack([x, np.full(40, a), np.full(40, b) + .010 * step(.50, .63, x)], 1) for a, b in ((.7435, -2.838), (.7495, -2.834), (.7515, -2.826), (.7515, -2.700))], 1), out=(.45, .6, -2.8))      # верхняя площадка угла
for z_ in np.arange(-2.822, -2.740, .016): K.rbox("rubber", (.445, .7520, z_), (.31, .003, .006), .0012, st=.1)
yy = np.linspace(.500, .744, 14); xi = np.interp(yy, [.500, .530, .570, .620, .680, .744], [.330, .285, .262, .252, .244, .246]); K.surf("trim", np.stack([np.stack([xi, yy, np.full(14, z_)], 1) for z_ in (-2.842, -2.79, -2.74)], 1), N=np.broadcast_to([-1., 0, 0], (14, 3, 3)))      # щека к ступени
for a, b in (("bed_l", "bed_r"), ("tail_l", "tail_r"), ("rbump_l", "rbump_r")): (NODES.setdefault(b, {}), mirror(a, b))
nd("bed_r"); q_ = [cl(dens(shrink(q, -.007), .006) * [-1, 1]) for q in (fd, f2)]; [patch("body", ccw(q), [], lambda a, b: WB(-np.asarray(a), b) * [-1, 1, 1] + [-.0010, 0, 0], st=.012, fl=.0) for q in q_]      # лючки только слева: справа поле сплошное
# ---------- середина бампера: ступень, номер, нижняя серебристая кромка
nd("rbump_c"); xs = np.linspace(-.300, .300, 45); PR = dens(np.array([(.775, -2.742), (.572, -2.742), (.556, -2.750), (.553, -2.765), (.553, -2.846), (.549, -2.856), (.540, -2.860), (.528, -2.858)]), .012, False)
Q = np.stack([np.stack([xs, np.full(45, a), np.full(45, b)], -1) for a, b in PR], 1); K.surf("trim", Q, out=(0, .3, -2.5))
Q = np.stack([np.stack([xs * 1.05, np.full(45, a), np.full(45, b)], -1) for a, b in ((.531, -2.852), (.530, -2.862), (.524, -2.865), (.508, -2.860), (.500, -2.846), (.500, -2.70))], 1); K.surf("silver", Q, out=(0, .62, -2.70))
for z_ in np.arange(-2.838, -2.765, .014): K.rbox("rubber", (0, .5545, z_), (.46, .004, .006), .0014, st=.1)
tl_ = lambda q, h: np.stack([-q[:, 0], .676 + q[:, 1], -2.745 - h - 0 * q[:, 0]], 1); K.plate("trim", rp([(-.268, -.0655), (.268, -.0655), (.268, .0655), (-.268, .0655)], .008, .02), .010, fm=tl_); K.plate("plate_r", rp([(-.260, -.056), (.260, -.056), (.260, .056), (-.260, .056)], .008, .02), .002, fm=lambda q, h: tl_(q, h + .0095)); [K.bolt((x, .676, -2.7575), (0, 0, -1), .004, hexa=True) for x in (-.18, .18)]
for x in (-.13, .13): K.rbox("trim", (x, .764, -2.758), (.062, .020, .036), .006); K.rbox("clear", (x, .753, -2.762), (.044, .005, .020), .002)
# ---------- дно и передняя стенка
nd("bed"); x = np.linspace(-XI, XI, 281); hr = .009 * step(.20, .30, np.abs((x / .082) % 1 - .5)); zz = np.r_[ZI0, ZI0 - .03, np.linspace(ZI0 - .06, ZI1 + .06, 14), ZI1 + .03, ZI1]; X, Z = np.meshgrid(x, zz, indexing="ij"); H = FLR + hr[:, None] * step(0, .5, np.minimum((ZI0 - Z) / .06, (Z - ZI1) / .06)); K.surf("liner", np.stack([X, H, Z], -1), out=(0, 0, -2.))
xf = np.arange(-XI, XI + .001, .006); vv = np.r_[FLR, FLR + .03, FLR + .06, .95, .985, 1.0, 1.02, 1.05, 1.08, 1.15, 1.24, 1.27, 1.29, 1.318]; X, V = np.meshgrid(xf, vv, indexing="ij"); r = .014 * step(1.02, .985, V) * step(FLR, FLR + .05, V) + .008 * step(.34, .44, np.abs((X / .30) % 1 - .5)) * step(1.05, 1.08, V) * step(1.29, 1.27, V); K.surf("liner", np.stack([X, V, ZI0 - .002 - r], -1), N=None, sgn=1); inw("bed", 2, -1)
K.rbox("body", (0, 1.336, -1.206), (1.55, .036, .034), .009, st=.2); K.rbox("body", (0, 1.10, -1.193), (1.70, .48, .010), .003, st=.2); K.rbox("chassis", (0, FLR - .032, -1.97), (1.44, .046, 1.48), .006, st=.3)
rr_ = lambda w, h, r=.004: [(sx * (w - r) + r * np.cos(a), sy * (h - r) + r * np.sin(a)) for sx, sy, a0_ in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in np.radians([a0_, a0_ + 30, a0_ + 60, a0_ + 90])]
# ---------- откидной борт
nd("tailgate"); y0 = .786; yy = np.linspace(y0 + .010, 1.314, 60); eR = np.stack([-(XE(yy) - .0040), yy], 1); to = cl(np.concatenate([np.stack([np.linspace(-(XE(y0) - .014), XE(y0) - .014, 60), np.full(60, y0)], 1), (eR * [-1, 1]), eR[::-1]]), 2e-3); to = ccw(to)
sl = rr(-.132, 1.2585, .132, 1.2785, .008, .006); pk = cl(np.array(rp([(-.095, 1.108), (.095, 1.108), (.118, 1.150), (-.118, 1.150)], .010, .006))); pk = ccw(pk)
tf = lift(RB, lambda a, b: .0035 * step(.930, .905, b) * step(.62, .45, np.abs(a)) * 0 - .0040 * step(.822, .806, b) - .016 * step(-.004, .014, sdf(ab(a, b), pk)))
patch("body", to, [sl], tf, st=.012, fl=.040, flh=.016); patch("clear", shrink(sl, .0015), [], lift(RB, lambda a, b: .0025 + .0006 * np.cos(2 * np.pi * a / .0165)), st=.0035, fl=.012); patch("refl", sl, [], lift(RB, -.014), st=.02, fl=0.)
XT = float(XE(1.314)) - .004; q = RB(np.linspace(-XT, XT, 60), np.full(60, 1.3145)); K.surf("body", np.stack([q, q + [0, .0085, .004], q + [0, .0125, .014], q + [0, .0125, .032], q + [0, .006, .042], q + [0, -.010, .044]], 1), out=(0, 1.25, -2.70)); K.sweep("trim", dens(q + [0, .0128, .024], .05, False), [(-.022, -.004), (.022, -.004), (.024, .002), (.018, .006), (-.018, .006), (-.024, .002)], (0, 1, 0), cr=60.)      # чёрная накладка верха
XG = .700; xg = np.arange(-XG, XG + .001, .006); vv = np.r_[.800, .83, .86, np.linspace(.90, 1.20, 6), 1.235, 1.26, 1.306]; X, V = np.meshgrid(xg, vv, indexing="ij"); r = .007 * step(.28, .40, np.abs((X / .098) % 1 - .5)) * step(.83, .87, V) * step(1.26, 1.235, V); b0 = RB(-X.ravel(), V.ravel()).reshape(X.shape + (3,))[..., 2] + .046; K.surf("liner", np.stack([X, V, b0 + r], -1), sgn=1); inw("tailgate", 2, 1)
q2 = RB(np.linspace(-XG, XG, 60), np.full(60, y0)); K.surf("body", np.stack([q2, q2 + [0, -.003, .02], q2 + [0, .014, .046]], 1), out=(0, 1.2, -2.70))
# ручка: хромированная планка с клавишей, камера под ней; знак и надписи
HP = cl(np.array(rp([(-.252, 1.156), (.252, 1.156), (.252, 1.232), (-.252, 1.232)], .008, .006)), 2.5e-3); HP = ccw(HP); patch("chrome", HP, [], lift(RB, lambda a, b: .003 + .014 * step(.0, .010, sdf(ab(a, b), HP)) + .004 * step(1.196, 1.203, b) - .0022 * step(.0016, .0006, np.abs(b - 1.196)) - .0022 * step(.0016, .0006, np.abs(np.abs(a) - .118)) * step(1.196, 1.195, b)), st=.0035, fl=.010)
cm = RB(np.array([.135]), np.array([1.168]))[0] + [0, 0, -.018]; K.rbox("trim", cm + [0, 0, -.004], (.044, .030, .022), .006, st=.01); K.lathe("black", [(.0100, 0), (.0100, .003), (.0080, .004)], cm + [0, -.001, -.014], (0, -.35, -1), 24); K.lathe("glass_bulb", [(.0080, .002), (.0074, .0045), (.004, .006), (0, .0065)], cm + [0, -.001, -.014], (0, -.35, -1), 20)
s_ = .0385; e0 = np.array([0., 1.013]); h3 = np.sqrt(3) / 2
for V in ([(0, .0), (.5, h3), (0, 2 * h3), (-.5, h3)], [(0, 0), (.5, -h3), (1.5, -h3), (1., 0)], [(0, 0), (-1., 0), (-1.5, -h3), (-.5, -h3)]):
    V = ccw(np.array(V, float) * s_ + e0); c = V.mean(0); q = c + (V - c) * .95; EM = cl(dens(np.concatenate([q, q[:1]]), .004, False), 1e-3); patch("chrome", ccw(EM), [], lift(RB, lambda a, b, EM=EM: .0035 + .0045 * step(.0, .0055, sdf(ab(a, b), ccw(EM)))), st=.0028, fl=.006)
import txt3
txt3.word("chrome", "MITSUBISHI", "sans", .0215, .610, 1.1535, RB, .0045, .0035, .165, -1); txt3.word("chrome", "L200", "ext", .031, -.598, 1.1515, RB, .0045, .0035, .135, -1)
# ---------- фаркоп
nd("hitch"); K.rbox("chassis", (0, .500, -2.62), (1.10, .070, .070), .008, st=.2); K.rbox("chassis", (0, .462, -2.72), (.064, .064, .22), .006); K.tube("chassis", bend([(0, .462, -2.80), (0, .456, -2.90), (0, .425, -2.95), (0, .435, -2.99), (0, .460, -2.99)], .03, 6), .016, 16); K.lathe("chrome", [(.012, -.012), (.0165, 0), (.0215, .008), (.025, .025), (.0215, .042), (.012, .049), (0, .050)], (0, .472, -2.99), (0, 1, 0), 28)
for s in (1, -1): K.plate("chassis", dens(np.array([(-2.655, .470), (-2.655, .56), (-2.38, .63), (-2.38, .55), (-2.56, .470)]), .05), .008, o=(.50 * s + .004, 0, 0), u=(0, 0, 1), v=(0, 1, 0)); [K.bolt((.50 * s + s * .006, .585, z), (s, 0, 0), .008, hexa=True) for z in (-2.42, -2.48)]
# ---------- подножки: чёрная площадка, серебристая кромка и концы; брызговики
nd("steps")
for s in (1, -1):
    Z1, Z0 = 1.030, -1.040; z = np.linspace(Z1, Z0, 70); yt = np.interp(z, [Z0, Z1], [.362, .356]); e_ = np.clip(np.minimum(Z1 - z, z - Z0) / .10, 0, 1); f_ = np.sqrt(np.clip(1 - (1 - e_) ** 2, 0, 1))
    pr = [(.770, .000), (.800, .003), (.860, .003), (.918, .001)]; P = np.stack([np.stack([s * (.790 + (x - .790) * (.78 + .22 * f_)), yt + y, z], 1) for x, y in pr], 1); K.surf("trim", P, out=(.85 * s, .30, 0))
    pr = [(.918, .001), (.934, .000), (.950, -.006), (.959, -.017), (.958, -.030), (.945, -.044), (.910, -.052), (.850, -.052), (.770, -.040)]; P = np.stack([np.stack([s * (.790 + (x - .790) * (.78 + .22 * f_)), yt + y * (.75 + .25 * f_), z], 1) for x, y in pr], 1); K.surf("silver", P, out=(.86 * s, .335, 0))
    for i in (0, 1):      # серебристые концы: колпак во всю ширину
        zc_ = np.linspace(0, .135, 14); zz = (Z1 - zc_) if i == 0 else (Z0 + zc_); f2 = np.sqrt(np.clip(1 - (1 - np.clip(zc_ / .10, 0, 1)) ** 2, 0, 1)); pr = [(.768, .0035), (.860, .0065), (.922, .0050), (.940, .0020), (.955, -.006), (.9625, -.018)]; P = np.stack([np.stack([s * (.790 + (x - .790) * (.78 + .22 * f2)), .359 + y + 0 * zz, zz], 1) for x, y in pr], 1); K.surf("silver", P, out=(.86 * s, .30, zz.mean()))
        e = np.concatenate([np.stack([s * (.790 + (np.array([.770, .860, .918, .940, .958, .945, .900, .770]) - .790) * .78), .359 + np.array([.0035, .0065, .005, 0, -.018, -.040, -.050, -.040]), np.full(8, Z1 if i == 0 else Z0)], 1)]); n = np.array([0, 0, 1. if i == 0 else -1.]); f = tessellate_polygon([[Vector((s * p[0], p[1], 0)) for p in e]]); f = [q if (np.cross(e[q[1]] - e[q[0]], e[q[2]] - e[q[0]]) @ n) > 0 else (q[0], q[2], q[1]) for q in f]; K.put("silver", e, np.repeat(n[None], len(e), 0), f)
    zz = np.linspace(.88, -.90, 40)
    for x in (.812, .828, .844, .860, .876, .892, .908): K.sweep("rubber", np.stack([np.full(40, x * s), np.full(40, .3625), zz], 1), [(-.0045, -.002), (.0045, -.002), (.0036, .0030), (-.0036, .0030)], (0, 1, 0))
    for z_ in (.72, .02, -.74): K.sweep("chassis", np.array(bend([(.52 * s, .44, z_), (.66 * s, .40, z_), (.88 * s, .318, z_)], .04, 5), float), rr_(.022, .005, .002), (0, 1, 0), cr=60.)
    for z_, y0_, y1_, x0, x1, lean in ((1.050, .265, .500, .740, .935, .010), (-1.955, .225, .600, .665, .905, -.035)):
        u, v = np.meshgrid(np.linspace(x0, x1, 9), np.linspace(y0_, y1_, 12), indexing="ij"); bz = lean * ((y1_ - v) / (y1_ - y0_)); P = np.stack([u * s, v, z_ + bz], -1); K.surf("rubber", P, N=np.broadcast_to([0, 0, 1.], P.shape)); K.surf("rubber", P - [0, 0, .006], N=np.broadcast_to([0, 0, -1.], P.shape))
        ed_ = np.concatenate([P[:, 0], P[-1, 1:], P[::-1][1:, -1], P[0, ::-1][1:]]); K.surf("rubber", np.stack([ed_, ed_ - [0, 0, .006]], 1), out=(np.mean([x0, x1]) * s, (y0_ + y1_) / 2, z_)); K.rbox("chassis", (s * (x0 + x1) / 2, y1_ - .02, z_ + .004), (x1 - x0 - .02, .030, .005), .0015); [K.bolt((s * x, y1_ - .02, z_ + .0065), (0, 0, 1), .005, hexa=True) for x in (x0 + .03, (x0 + x1) / 2, x1 - .03)]
