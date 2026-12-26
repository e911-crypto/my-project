"""УАЗ Пикап: бампер, решётка, фары, противотуманки, знак. Места — с фото (uaz_ln.py, from_px)."""
from uaz_body import *
from pcam import load
A_ = load("uaz", "A"); WF = wrap(FA, 1.0, R=1.1, Rm=2.3)
def sym(P): P = np.asarray(P, float); return np.concatenate([P, (P * [-1, 1, 1])[::-1]])      # левая половина от середины наружу → весь контур
def fpx(*q): return from_px(FA, A_, np.array(q, float))
def crop(*q): return fpx(*[(280 + x / 1.5, 380 + y / 1.5) for x, y in q])      # точки увеличенного снимка передка
def on(fm, q): q = np.asarray(q, float); return fm(q[:, 0], q[:, 1])
nd("bumper")
gn = L["реш низ"]; g_ = np.array([[0, .927, 2.176], [.10, .926, 2.171], [.20, .924, 2.162], [.282, .921, 2.148], [.373, .960, 2.118], [.440, .990, 2.090]])      # низ решётки
ar = SD(-(OF[:, 2] - np.linspace(.004, .030, 50)), OF[:, 1]); bt = L["бампер низ"]; xb = np.r_[0, bt[::-1, 0]]; yb = np.r_[.583, bt[::-1, 1]]
WB_ = wrap(FA, 1.0, R=1.1, Rm=2.3); lowb = np.stack([np.linspace(.60, 0, 60), np.interp(np.linspace(.60, 0, 60), xb, yb), 0 * np.linspace(0, 1, 60)], 1); lowb[:, 2] = FR_(lowb[:, 0], lowb[:, 1])[:, 2]
top_ = np.concatenate([crv(g_, .012), LB[::-1][2:], LO[::-1][:int(np.linalg.norm(LO[::-1] - SEAM[0], axis=1).argmin())], SEAM]); half = np.concatenate([WF.uv(top_), WF.uv(ar), WF.uv(lowb)])
k = np.linalg.norm(half - np.roll(half, 1, 0), axis=1) > 2e-3; half = half[k]; out = np.concatenate([half[half[:, 0] > 1e-3], (half[half[:, 0] > 1e-3] * [-1, 1])[::-1]]); out = out if np.sum(out[:, 0] * np.roll(out[:, 1], -1) - np.roll(out[:, 0], -1) * out[:, 1]) > 0 else out[::-1]
def uvx(P): P = np.asarray(P, float); Q = FR_(P[:, 0], P[:, 1]); return WF.uv(Q)      # точки (x, y) вида спереди → развёртка
nic = rp([(-.352, .806), (-.52, .612), (.52, .612), (.352, .806)], [.03, .035, .035, .03], .010); nic = uvx(nic)
fg = rp([(.448, .738), (.505, .752), (.654, .757), (.790, .752), (.826, .738), (.872, .668), (.850, .640), (.640, .606), (.575, .606), (.548, .622)][::-1], [.012] * 10, .010)
def fogc(): L_ = L["туманка"]; return L_
fo = WF.uv(smooth(np.concatenate([L["туманка"], L["туманка"][:1]]), 2, .008)); a = np.sum(fo[:, 0] * np.roll(fo[:, 1], -1) - np.roll(fo[:, 0], -1) * fo[:, 1]); fo = (fo if a > 0 else fo[::-1]); fo = fo[np.linalg.norm(fo - np.roll(fo, 1, 0), axis=1) > 2e-3]; fo2 = (fo * [-1, 1])[::-1]
SKN = Proj_ = None
crest = tab([0, .25, .5, .8, 1.0, 1.3], [.846, .842, .833, .826, .826, .83])      # ребро бампера: выше — «полка», ниже — утоплено на 10 мм
bump = lift(WF, lambda a, b: -.012 * step(.004, -.020, b - crest(np.abs(a))) * step(.60, .66, b)); patch("body", shrink(out, G), [nic, fo, fo2], bump, st=.013, fl=.016, flh=.030)
# ниша номера: чёрная, глубже на 30 мм; нижнее окно с решёткой
nd("front_trim")
back = lift(WF, -.040); wn = uvx(rp([(-.43, .668), (-.47, .618), (.47, .618), (.43, .668)], .008, .012)); patch("trim", shrink(nic, -.004), [wn], back, st=.016, fl=.010, flh=.05)
patch("black", shrink(nic, -.004), [], lift(WF, -.100), st=.03, fl=0.)
for x in (-.30, .30):      # буксирные петли в окне
    c = FR_(np.array([x]), np.array([.640]))[0]; P = np.array([[x - .018, .640, c[2] - .16], [x - .018, .640, c[2] - .055], [x + .018, .640, c[2] - .055], [x + .018, .640, c[2] - .16]]); K.tube("chassis", bend(P, .017, 8), .0065, 12)
for yy in (.630, .646): sweep("trim", np.stack([np.linspace(-.46, .46, 60), np.full(60, yy)], 1), box(.005, .010, .001), lift(FR_, -.052), closed=False)
# рамка номера и номер
zp = float(FR_(np.array([0.]), np.array([.71]))[0, 2]) - .022; kp = lambda q, h: np.stack([q[:, 0], .710 + q[:, 1], zp + h + 0 * q[:, 0]], 1)
fr_ = rp([(-.268, -.064), (.268, -.064), (.268, .064), (-.268, .064)], .008, .02); K.plate("trim", fr_, .012, fm=kp); K.plate("plate_f", rp([(-.260, -.056), (.260, -.056), (.260, .056), (-.260, .056)], .008, .02), .002, fm=lambda q, h: kp(q, h + .0025)); K.rbox("trim", (0, .710, zp - .022), (.40, .07, .030), .006)
# противотуманки
for s in (1, -1):
    nd("fog_l" if s > 0 else "fog_r"); q = fo if s > 0 else fo2; bk_ = lift(WF, -.034); c0 = np.array(WF.uv(from_px(lambda P: FA(P) + .034, A_, np.array([(280 + 690 / 1.5, 380 + 768 / 1.5)])))[0]); c = np.array([[c0[0] * s, c0[1]]]); p0 = on(bk_, c)[0]; n0 = unit(np.array([.42 * s, 0, 1.]))
    t_ = np.arange(48) * 2 * np.pi / 48; patch("trim", shrink(q, -.003), [np.stack([c[0, 0] + .0565 * np.cos(t_), c[0, 1] + .0565 * np.sin(t_)], 1)], bk_, st=.014, fl=0.)      # проём под фару: сплошная накладка закрывала отражатель
    p0 = p0 + n0 * .004; K.lathe("trim", [(.076, -.010), (.074, .010), (.070, .015), (.064, .016), (.059, .010), (.057, -.002), (.057, -.012)], p0, n0, 48); K.lathe("chrome", [(.057, .000), (.055, .006), (.0525, .006), (.0520, -.002)], p0, n0, 48)
    K.lathe("refl", [(.052, .001), (.047, -.012), (.036, -.026), (.020, -.036), (0, -.038)], p0, n0, 40); K.lathe("glass_bulb", [(.0085, -.034), (.0085, -.012), (.006, -.006), (0, -.004)], p0, n0, 14); K.lathe("lens", [(.053, .003), (.046, .0075), (.026, .0105), (0, .0115)], p0, n0, 40)
    lo, hi = q.min(0), q.max(0)
    for yy in np.linspace(.640, .735, 5):      # поперечные рёбра накладки с внутренней стороны от фары
        a = np.linspace(lo[0], hi[0], 90); k = inside(np.stack([a, 0 * a + yy], 1), shrink(q, .006)) & (np.hypot(a - c[0, 0], yy - c[0, 1]) > .088) & (np.abs(a) < abs(c[0, 0]))
        if k.sum() > 4: sweep("trim", np.stack([a[k], 0 * a[k] + yy], 1), [(-.0035, 0), (.0035, 0), (.0022, .012), (-.0022, .012)], bk_, closed=False)
# ---------- решётка радиатора
nd("grille"); gt = np.array([[0, 1.150], [.10, 1.151], [.24, 1.151], [.33, 1.150], [.416, 1.146]]); gs = np.array([[.404, 1.118], [.396, 1.092], [.401, 1.066], [.418, 1.032], [.440, .998]]); gb = g_[::-1, :2] + [0, .004]
hh = dens(np.concatenate([gt, gs, gb]), .012, False); gr = np.concatenate([hh[hh[:, 0] > 1e-3], (hh[hh[:, 0] > 1e-3] * [-1, 1])[::-1]]); gr = gr if np.sum(gr[:, 0] * np.roll(gr[:, 1], -1) - np.roll(gr[:, 0], -1) * gr[:, 1]) > 0 else gr[::-1]
def clip(P, C):      # отсечение выпуклым контуром против часовой
    for i in range(len(C)):
        a, b = C[i], C[(i + 1) % len(C)]; d = (b[0] - a[0]) * (P[:, 1] - a[1]) - (b[1] - a[1]) * (P[:, 0] - a[0]); o = []
        for j in range(len(P)):
            k = (j + 1) % len(P)
            if d[j] >= 0: o.append(P[j])
            if d[j] * d[k] < 0: o.append(P[j] + (P[k] - P[j]) * d[j] / (d[j] - d[k]))
        P = np.array(o)
        if len(P) < 3: return P
    return P
CV = [(-.440, .998), (-.284, .926), (.284, .926), (.440, .998), (.398, 1.080), (.414, 1.148), (-.414, 1.148), (-.398, 1.080)]; CV = [np.array(c) for c in CV]; CC = [CV[i] for i in (0, 1, 2, 3)] + [np.array((.398, 1.142)), np.array((-.398, 1.142))]
hx = []; a_, b_, h_ = .036, .018, .0335
for i in range(-9, 10):
    for j in range(-1, 9):
        c = np.array([i * (a_ + b_), .930 + j * h_ + (i % 2) * h_ / 2]); H = c + np.array([(a_ / 2 + b_, 0), (a_ / 2, h_ / 2), (-a_ / 2, h_ / 2), (-a_ / 2 - b_, 0), (-a_ / 2, -h_ / 2), (a_ / 2, -h_ / 2)]); H = clip(H, CC)
        if len(H) < 3: continue
        ar_ = .5 * abs(np.sum(H[:, 0] * np.roll(H[:, 1], -1) - np.roll(H[:, 0], -1) * H[:, 1]))
        if ar_ < 2.0e-4: continue
        q = H.mean(0) + (H - H.mean(0)) * np.clip(1 - .0034 / np.maximum(np.abs(H - H.mean(0)).max(0), 1e-3), .3, 1); q = q[np.linalg.norm(q - np.roll(q, 1, 0), axis=1) > 1e-3]
        if len(q) > 2: hx.append(dens(bend_loop(list(q), .0035, 3), .012))
GR = lift(FR_, -.012); patch("trim", gr, hx, GR, st=.05, fl=.020, flh=.016); patch("black", gr * [1.04, 1] + [0, 0], [], lift(FR_, -.055), st=.04, fl=0.); P = np.stack([np.linspace(-.425, .425, 40)] * 2, 0); Y = np.array([[1.150], [1.02]]); Z = np.array([[-.030], [-.065]]) + FR_(P, 0 * P + Y)[..., 2]; K.surf("black", np.stack([P, 0 * P + Y - [[.0], [0.]], Z], -1), sgn=1); K.surf("black", np.stack([P, 0 * P + Y, Z], -1), sgn=-1)
half_t = lambda P: np.concatenate([(P[1:] * [-1, 1])[::-1], P])
sweep("chrome", dens(half_t(gt + [0, .001]), .012, False), [(-.0065, -.010), (.0065, -.010), (.0065, .0015), (.0035, .0040), (-.0035, .0040), (-.0065, .0015)], FR_, closed=False); bl = half_t(gb[::-1] + [0, .004]); sweep("chrome", dens(np.array(bl), .010, False), [(-.0095, -.010), (.0095, -.010), (.0095, .003), (.006, .0065), (-.006, .0065), (-.0095, .003)], FR_, closed=False)
# знак: кольцо и птица
c = FR_(np.array([0.]), np.array([1.048]))[0] + [0, 0, .012]; w = np.linspace(0, 2 * np.pi, 64, endpoint=False); tl = -.10; Q = lambda x, y, h=0.: c + np.stack([x, y, tl * y * -1 * -1 + h + 0 * x], -1)
K.sweep("chrome", Q(.0430 * np.cos(w), .0430 * np.sin(w)), [(-.0036, -.004), (.0036, -.004), (.0036, .002), (.0018, .0036), (-.0018, .0036), (-.0036, .002)], np.stack([0 * w, 0 * w, 0 * w + 1], 1), closed=True)
for s in (1, -1):      # крыло: гранёная лопасть от середины вверх наружу
    lo_, hi_ = np.array([(0, -.019), (.030, -.006), (.066, .013), (.108, .034)]), np.array([(0, -.003), (.030, .010), (.066, .024), (.109, .0385)]); md = (lo_ + hi_) / 2; t = lambda P, h: Q(P[:, 0] * s, P[:, 1], h)
    e = np.array([.004, .004, .0035, .002]); r_ = t(md, .0075 + e); lA, hA = t(lo_, .004), t(hi_, .004); lB, hB = t(lo_, -.002), t(hi_, -.002)
    for a, b in ((lB, lA), (lA, r_), (r_, hA), (hA, hB)): n = np.cross(b - a, np.gradient(a, axis=0)); n = unit(n) * s; K.surf("chrome", np.stack([a, b], 1), N=np.stack([n, n], 1) * np.sign((n * ((a + b) / 2 - (c + (md * [s, 1]) @ np.array([[1., 0, 0], [0, 1, 0]])))).sum() or 1))
K.lathe("chrome", [(.0, .0), (.010, .0), (.007, .010), (0, .013)], Q(np.array(0.), np.array(-.013), .004), (0, -.25, 1), 6)
# ---------- фары
def lampset(s):
    nd("head_l" if s > 0 else "head_r"); q = WF.uv(LAMP) * [s, 1]; q = q if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]) > 0 else q[::-1]; q = q[np.linalg.norm(q - np.roll(q, 1, 0), axis=1) > 2e-3]; q = shrink(q, .0028)
    patch("lens", q, [], lift(WF, -.0005), st=.012, fl=.004); D = .060
    p, n, mm, _ = frame(q, WF); BL.band("black", p - n * .004, -mm, p - n * D, -mm); HL = []      # задняя стенка — с проёмами под отражатели: сплошная закрывала чаши, и от фар оставались «серпы» (кадр 163)
    BL.band("seal", p + mm * .0026 - n * .003, n, p - n * .0015, n)
    M = lambda P: np.asarray(P) * [s, 1, 1]; dz = unit(np.array([.10 * s, -.01, 1.]))
    for (cx, cy, top_px, bot_px), r0 in (((583, 335, (583, 270), (583, 402)), .066), ((706, 335, (706, 281), (706, 391)), .056)):
        pt, pb, pc = crop(top_px)[0], crop(bot_px)[0], crop((cx, cy))[0]; r = min(max(np.linalg.norm((pt - pb)[:2]) / 2, .045), .070); o = M(pc) - dz * (.026 + .10 * r); o[1] = (pt[1] + pb[1]) / 2
        t_ = np.arange(48) * 2 * np.pi / 48; HL.append(np.stack([o[0] + r * .97 * np.cos(t_), o[1] + r * .97 * np.sin(t_)], 1)); K.lathe("lamp_in", [(r * .995, -.030), (r * .995, -.085)][::-1], o, dz, 56)
        K.lathe("chrome", [(r * .985, -.030), (r, -.004), (r * .985, .004), (r * .93, .006), (r * .885, .001), (r * .87, -.006)], o, dz, 56); R_ = r * .87
        for i in range(12): a0, a1 = 2 * np.pi * i / 12, 2 * np.pi * (i + 1) / 12; u = unit(np.cross(dz, [0, 1, 0])); v = np.cross(u, dz); rr_ = np.linspace(R_, .012, 9); aa = np.linspace(a0, a1, 5); Rg = rr_[:, None] * (1 - .035 * np.sin((aa - a0) / (a1 - a0) * np.pi)); P = o + (Rg * np.cos(aa))[..., None] * u + (Rg * np.sin(aa))[..., None] * v - dz * (.006 + .052 * (1 - (rr_ / R_) ** 2))[:, None, None]; K.surf("refl", P, out=o - dz * .3, sgn=1) if False else K.surf("refl", P, N=unit(o + dz * .03 - P))
        K.lathe("glass_bulb", [(.0075, -.056), (.0075, -.022), (.005, -.014), (0, -.012)], o, dz, 16); K.lathe("chrome", [(.012, -.060), (.012, -.050), (.009, -.046), (0.0075, -.046)], o, dz, 16)
    patch("lamp_in", q, HL, lift(WF, -D), st=.02, fl=0.)
    a, b = M(crop((636, 335))[0]), M(crop((668, 335))[0]); K.rbox("chrome", (a + b) / 2 - dz * .034, (np.linalg.norm(a - b) + .014, .034, .012), .004)
    am = WF.uv(crop((776, 278), (893, 263), (934, 300), (786, 333))) * [s, 1]; am = am if np.sum(am[:, 0] * np.roll(am[:, 1], -1) - np.roll(am[:, 0], -1) * am[:, 1]) > 0 else am[::-1]; am = dens(bend_loop(list(am), .006, 4), .008)
    patch("amber", am, [], lift(WF, lambda x, y: -.024 + .0012 * np.sin(x * 2 * np.pi / .0075)), st=.0032, fl=.020); K_ = np.concatenate([am, am[:1]]); sweep("chrome", K_, box(.006, .004, .001), lift(WF, -.025), closed=False)
    led = WF.uv(crop((449, 330), (446, 355), (456, 400), (468, 428), (560, 432), (650, 431), (715, 426), (752, 408), (790, 372), (830, 348), (930, 318))) * [s, 1]; led = dens(np.array(bend(np.c_[led, 0 * led[:, 0]], .012, 5))[:, :2], .008, False)
    sweep("refl", led if s > 0 else led[::-1], [(-.011, -.012), (.011, -.012), (.011, -.004), (.008, -.003), (-.008, -.003), (-.011, -.004)], lift(WF, -.006), closed=False); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(led, axis=0), axis=1))]
    for t in np.arange(.010, d[-1] * .80, .0165): u = np.array([[np.interp(t, d, led[:, 0]), np.interp(t, d, led[:, 1])]]); pp, nn = on(lift(WF, -.009), u)[0], WF.n(u[:, 0], u[:, 1])[0]; K.lathe("led", [(.0052, 0), (.0048, .0022), (.0028, .0036), (0, .004)], pp, nn, 12)
lampset(1); lampset(-1)
