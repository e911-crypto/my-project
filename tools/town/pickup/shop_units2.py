from mathutils.bvhtree import BVHTree
def bvh(nd): L = [q for v in K.N[nd].values() for q in v]; V, F, b = [], [], 0; [(V.append(v), F.append(f + sum(len(x) for x in V[:-1]))) for v, n, f in L]; return BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist())
def under(t, x, z): h = t.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0))); return h[0].y if h[0] else None
def rest(nd, xs, L=.5, w=.10, m="wood", W0=0.):      # ложемент по истинному низу узла: верх бруска повторяет профиль (зазор 0)
    t = bvh(nd); K.node(nd)
    for x in xs:
        zs = np.linspace(-L / 2, L / 2, 41); y = np.array([min((q for q in (under(t, x + d, z) for d in (-w / 2, 0, w / 2)) if q is not None), default=9.) for z in zs]); lo = y.min(); top = lo + .055; Y = np.minimum(y - .0008, top); K.plate(m, np.array([(-L / 2, 0), (L / 2, 0)] + [(z, q) for z, q in zip(zs[::-1], Y[::-1])]), w, (x + w / 2, 0, 0), (0, 0, 1), (0, 1, 0), ch=.0015); print("  ложемент", nd, x, "низ узла %.3f" % lo)
rest("hoist", (-.42, .40)); rest("strut", (-.10, .58), .42, .09)
# ================================================================= детали двигателя для стеллажа
TL = rot((1, 0, 0), 5.07); P = {n: ((v[0][0] @ TL.T, v[0][1] @ TL.T, v[0][2], v[0][3]), v[1], v[2]) for n, v in load("un_eng.blend").items()}      # наклон двигателя в машине снят
G_ = lambda u: {n: v for n, v in P.items() if v[1] == u}; ST = 15
def near(D, side, k, pad=.0):      # детали одного цилиндра: сторона по знаку x, k-й по счёту вдоль двигателя
    bod = sorted((cen(v[0])[2], n) for n, v in D.items() if (cen(v[0])[0] > 0) == (side > 0) and v[2] > .12 and re.match(r"head_body|piston@|head_cover", n)); z = bod[k][0]; return {n: v for n, v in D.items() if (cen(v[0])[0] > 0) == (side > 0) and abs(cen(v[0])[2] - z) < .0995}
def nearp(D, i):      # поршень с шатуном: у каждого своё место вдоль коленвала
    b = sorted((cen(v[0])[2], n) for n, v in D.items() if n.startswith("piston@")); z = b[i][0]; c0 = cen(D[b[i][1]][0]); return {n: v for n, v in D.items() if abs(cen(v[0])[2] - z) < .021 and (not n.startswith(("snap_ring", "piston_pin", "ring_")) or np.hypot(*(cen(v[0]) - c0)[:2]) < .10)}, (1 if cen(D[b[i][1]][0])[0] > 0 else -1)
def upright(D, side): return rot((0, 0, 1), side * 30.) @ np.eye(3)
def tiltx(D): return np.eye(3)
def setdown(nd, D, R, x, y, z, **k): lo, hi = lohi(D, R); add(D, R, (x - (lo[0] + hi[0]) / 2, y - lo[1], z - (lo[2] + hi[2]) / 2), **k); return hi - lo
X_ = next(v[0][0] for n, v in P.items() if n.startswith('head_body') and cen(v[0])[0] > 0); BK = min(np.arange(18, 40, .25), key=lambda b: np.ptp((X_ @ rot((0, 0, 1), b).T)[:, 1])); print('развал рядов, угол ряда', BK)
K.node("rack"); LZ, DP, HT = 1.90, .52, 1.80; SH_ = (.14, .62, 1.10, 1.58)      # стеллаж вдоль z, лицом к −x
def holes(h): return [[(-.004 + a * .0045, y + b * .009) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for y in np.arange(.06, h - .04, .05)]
for sx in (-1, 1):
    for sz in (-1, 0, 1):      # стойка — перфорированный уголок 40 × 40
        x, z = sx * (DP / 2 - .001), sz * (LZ / 2 - .001); e = -1 if sz > 0 else 1; K.at()
        K.plate("bluep", np.array([(-.020, 0), (.020, 0), (.020, HT), (-.020, HT)]), .0022, (x, 0, z + e * .020), (0, 0, 1), (0, 1, 0), holes=holes(HT), ch=.0003); K.plate("bluep", np.array([(-.020, 0), (.020, 0), (.020, HT), (-.020, HT)]), .0022, (x - sx * .020, 0, z), (1, 0, 0), (0, 1, 0), holes=holes(HT), ch=.0003); K.rbox("black", (x - sx * .018, .004, z + e * .018), (.052, .008, .052), .002, 3)
        for y in SH_:
            for d in (-.012, .012): K.bolt((x + sx * .0015, y - .016 + d, z + e * .020), (sx, 0, 0), .0046, "zinc", True)
for y in SH_:      # полка: лист с отбортовкой вниз
    K.rbox("grey", (0, y - .0010, 0), (DP - .006, .0016, LZ - .006), .0006, 2); [K.rbox("grey", (s * (DP / 2 - .0045), y - .018, 0), (.0016, .035, LZ - .008), .0006, 2) for s in (-1, 1)]; [K.rbox("grey", (0, y - .018, s * (LZ / 2 - .0045)), (DP - .010, .035, .0016), .0006, 2) for s in (-1, 1)]
    K.rbox("grey", (0, y - .012, 0), (DP - .02, .022, .040), .003, 2)
RX_ = rot((0, 1, 0), 90)
HD = G_("head"); PS = G_("pist"); CV = G_("cover"); TB = G_("turbo"); sz = []
for i, (sd, z) in enumerate(((1, -.62), (1, -.24), (-1, .16))): D = near(HD, sd, i); D = {n: v for n, v in D.items() if not re.match(r"head_bolt|head_washer", n)}; R_ = rot((0, 1, 0), 90 + 4 * i) @ rot((0, 0, 1), sd * BK) @ tiltx(D); K.at(); sz.append(setdown("rack", D, R_, .01, SH_[0], z).round(2).tolist()); K.at(); [K.rbox("wood", (dx, SH_[0] + .001, z), (.03, .002, .24), .0005, 1) for dx in ()]
D = TB; sz.append(setdown("rack", D, rot((0, 1, 0), 60) @ tiltx(D), .0, SH_[0], .64).round(2).tolist())
for i, z in enumerate((-.74, -.50, -.26, -.02, .22, .46)):      # поршни с шатунами: днищем вниз на картоне
    D, sd = nearp(PS, (0, 2, 3, 5, 8, 9)[i]); R_ = rot((0, 1, 0), 90 + 7 * (i % 3 - 1)) @ rot((1, 0, 0), 180) @ rot((0, 0, 1), sd * BK) @ tiltx(D); sz.append(setdown("rack", D, R_, .0, SH_[1] + .003, z).round(2).tolist()); K.at(); K.rbox("card", (0, SH_[1] + .0012, z), (.21, .0026, .205), .001, 2, Ry(5 * (i % 3 - 1)))
print("габариты деталей на стеллаже", sz)
def binb(x, y, z, n, m="bin"):      # лоток с низким бортом, наполненный гайками или болтами
    K.at((x, y, z), Ry(-90)); W, L, H = .15, .24, .125; th = .0024; K.rbox(m, (0, th / 2, 0), (W - .012, th, L - .012), .001, 2)
    for s in (-1, 1): K.plate(m, np.array([(-L / 2, .002), (L / 2 - .02, .002), (L / 2, .060), (L / 2 - .045, H), (-L / 2, H)]), th, (s * W / 2 + (th if s < 0 else 0), 0, 0), (0, 0, 1), (0, 1, 0), ch=.0006); K.tube(m, np.array([(s * (W / 2 + .001), H, -L / 2), (s * (W / 2 + .001), H, L / 2 - .045)]), .0034, 10)
    K.rbox(m, (0, H / 2, -L / 2 + .001), (W, H, th), .0008, 2); K.rbox(m, (0, .031, L / 2 - .012), (W, .060, th), .0008, 2, rot((1, 0, 0), 18)); K.rbox("label", (0, .034, L / 2 - .0095), (.09, .030, .0008), .0003, 1, rot((1, 0, 0), 18)); T0, R0 = K.T, K.R
    for i in range(n):
        q = np.array([rng.uniform(-.058, .058), .006 + .030 * rng.random(), rng.uniform(-.10, .085)]); RR = rot(rng.normal(size=3), rng.uniform(0, 360))
        if i % 2: K.at(T0 + R0 @ q, R0 @ RR); A = np.array([(np.cos(a) * .0104, np.sin(a) * .0104) for a in np.arange(6) * PI / 3]); K.plate("zinc", A, .008, (0, .004, 0), (1, 0, 0), (0, 0, -1), ch=.0008, holes=[[(np.cos(a) * .0052, np.sin(a) * .0052) for a in np.linspace(0, 2 * PI, 14, endpoint=False)]])
        else: K.at(T0 + R0 @ (q + [0, .006, 0]), R0 @ rot((0, 1, 0), rng.uniform(0, 360)) @ rot((1, 0, 0), 90 + rng.uniform(-14, 14))); K.cyl("zinc", (0, -.022, 0), (0, .022, 0), .005, 12, ch=.0008); K.cyl("zinc", (0, .022, 0), (0, .0285, 0), .0098, 6, ch=.0008)
    K.at()
for i, (sd, z) in enumerate(((1, -.66), (1, -.30))): D = near(CV, sd, i + 1); D = {n: v for n, v in D.items() if n.startswith("head_cover")}; setdown("rack", D, rot((0, 1, 0), 90 + 5 * i) @ rot((0, 0, 1), sd * BK) @ tiltx(D), 0, SH_[2], z)
for i, z in enumerate((.02, .19, .36)): binb(.0, SH_[2], z + .02, (46, 34, 26)[i], ("bin", "bin", "red")[i])
def carton(x, y, z, w, h, d, a):
    K.at((x, y, z), Ry(a)); K.rbox("card", (0, h / 2, 0), (w, h, d), .003, 3); K.rbox("label", (0, h + .0003, 0), (w * 1.001, .0008, .048), .0002, 1); [K.rbox("label", (s * (w / 2 + .0003), h - .035, 0), (.0008, .070, .048), .0002, 1) for s in (-1, 1)]; K.rbox("white", (-w / 2 - .0005, h * .42, d * .16), (.0008, .07, .11), .0002, 1); K.at()
carton(.0, SH_[2], .72, .33, .20, .26, 3); carton(.01, SH_[3], -.60, .40, .22, .52, -2); carton(.02, SH_[3], .02, .36, .16, .40, 4); carton(.0, SH_[3], .58, .38, .25, .46, 1)
# ================================================================= тележка с ящиками: ширина .70, глубина .47
def trolley(nd, m, kind):
    K.node(nd); W, D_, y0, y1 = .70, .47, .165, .905; K.rbox(m, (0, (y0 + y1) / 2, -.006), (W, y1 - y0, D_ - .012), .010, 5); dr = (.075, .075, .075, .075, .075, .150, .150); y = y1 - .022
    for i, h in enumerate(dr):
        c = y - h / 2; K.rbox(m, (0, c, D_ / 2 - .004), (W - .056, h - .005, .020), .0035, 4); K.sweep("alu", np.array([(-W / 2 + .034, y - .0125, D_ / 2 + .0065), (W / 2 - .034, y - .0125, D_ / 2 + .0065)]), [(-.001, -.0085), (.011, -.0085), (.0135, -.005), (.0135, .0045), (.0115, .0065), (.0095, .0045), (.0095, -.004), (-.001, -.004)], (0, 1, 0)); y -= h
        K.rbox("black", (-W / 2 + .058, c - .012, D_ / 2 + .0065), (.030, .012, .0012), .0005, 2)
    K.lathe("chrome", [(0, .0045), (.0085, .0045), (.0100, .003), (.0100, 0)], (W / 2 - .058, y1 - .011 - .001, D_ / 2 - .0008), (0, 0, 1), 28); K.rbox("black", (W / 2 - .058, y1 - .012, D_ / 2 + .004), (.0022, .008, .001), .0004, 1); K.rbox("label", (-.18, y0 + .030, D_ / 2 + .0066), (.13, .026, .0010), .0004, 1)
    for sx in (-1, 1):
        for sz in (-1, 1): K.rbox("black", (sx * (W / 2 - .008), y0 + .024, sz * (D_ / 2 - .010) - .004), (.044, .070, .044), .010, 4); K.rbox("black", (sx * (W / 2 - .008), y1 - .010, sz * (D_ / 2 - .010) - .004), (.040, .050, .040), .010, 4)
        for i in range(9):
            for j in range(4): K.lathe("black", [(0, .0004), (.0060, .0004), (.0064, 0)], (sx * (W / 2 + .0001), y0 + .20 + i * .055, -.12 + j * .08), (sx, 0, 0), 12) if sx < 0 else None
    K.tube("chrome", bend(np.array([(W / 2 - .002, y1 - .055, -.16), (W / 2 + .058, y1 - .055, -.16), (W / 2 + .058, y1 - .055, .16), (W / 2 - .002, y1 - .055, .16)]), .026), .0115, 20); [K.lathe("black", [(.011, 0), (.021, 0), (.021, .004), (.0135, .010), (.0115, .010)], (W / 2, y1 - .055, s * .16), (1, 0, 0), 26) for s in (-1, 1)]
    K.rbox("poly", (0, y1 + .010, -.002), (W + .012, .022, D_ + .010), .009, 5); tY = y1 + .0212
    for a, b, w_, d_ in ((0, D_ / 2 - .010, W + .006, .016), (0, -D_ / 2 + .006, W + .006, .016), (-W / 2 + .004, -.002, .016, D_), (W / 2 - .004, -.002, .016, D_)): K.rbox("poly", (a, tY + .008, b), (w_, .022, d_), .006, 4)
    K.rbox("rubber", (0, tY + .0008, -.002), (W - .024, .0030, D_ - .034), .0010, 2); [castor(sx * (W / 2 - .06), sz * (D_ / 2 - .065), .160, .058, sz > 0 and sx > 0, 14 * sx + (0 if sz > 0 else 62)) for sx in (-1, 1) for sz in (-1, 1)]; y = tY + .0026
    if kind == 0:
        for i, (d, L) in enumerate(((.036, .400), (.032, .345), (.030, .330), (.027, .300), (.024, .275))): wrench(d, L, (-.250 + i * .062, y, -.010 + .008 * (i % 2)), 90 + (-3, 2, -1, 3, 0)[i])
        for i, (r, h) in enumerate(((.0250, .056), (.0230, .054), (.0210, .050), (.0185, .046), (.0165, .044), (.0145, .042))): K.lathe("chrome", [(r * .55, h * .45), (r * .72, h * .46), (r * .72, h - .001), (r * .80, h), (r * .97, h), (r, h - .001), (r, h * .52), (r * .93, h * .48), (r * .93, .001), (r * .90, 0), (.0095, 0), (.0095, h * .45)], (.085 + (i % 3) * .062, y, -.150 + (i // 3) * .062), (0, 1, 0), 40)
        K.at((.180, y + .013, .090), Ry(8)); K.tube("chrome", np.array([(-.200, 0, 0), (.160, 0, 0)]), .0085, 20); K.tube("rubber", np.array([(-.215, 0, 0), (-.075, 0, 0)]), .0125, 22); K.lathe("chrome", [(0, -.013), (.024, -.012), (.026, -.008), (.026, .008), (.024, .012), (0, .013)], (.172, 0, 0), (0, 1, 0), 36); K.at()
    else:      # динамометрический ключ в кейсе, штангенциркуль, головки, баллон очистителя, ветошь
        K.at((-.12, y, -.10), Ry(3)); K.rbox("red", (0, .016, 0), (.42, .032, .11), .006, 4); K.rbox("black", (0, .0325, 0), (.40, .003, .092), .001, 2); K.tube("chrome", np.array([(-.17, .041, 0), (.14, .041, 0)]), .0085, 20); K.tube("black", np.array([(-.188, .041, 0), (-.080, .041, 0)]), .0120, 22); K.lathe("chrome", [(0, -.014), (.021, -.013), (.023, -.009), (.023, .009), (.021, .013), (0, .014)], (.158, .041, 0), (0, 1, 0), 34); K.at()
        for i, (r, h) in enumerate(((.0290, .064), (.0265, .060), (.0240, .056), (.0215, .052))): K.lathe("blackg", [(r * .55, h * .45), (r * .72, h * .46), (r * .72, h - .001), (r * .80, h), (r * .97, h), (r, h - .001), (r, .002), (r * .95, 0), (.0127, 0), (.0127, h * .45)], (-.25 + i * .068, y, .115), (0, 1, 0), 40)
        K.lathe("white", [(0, 0), (.0305, 0), (.0325, .003), (.0325, .178), (.0290, .190), (.0170, .199), (.0170, .203), (0, .203)], (.215, y, -.12), (0, 1, 0), 40); K.lathe("red", [(.0330, 0), (.0330, .07), (.0326, .0705)], (.215, y + .05, -.12), (0, 1, 0), 40); K.lathe("red", [(0, .040), (.0235, .040), (.0255, .036), (.0270, 0), (0, 0)], (.215, y + .200, -.12), (0, 1, 0), 36)
        K.at((.155, y + .0042, .095), Ry(-16)); K.rbox("steel", (0, 0, 0), (.225, .0045, .016), .0008, 2); K.rbox("steel", (.03, .001, 0), (.052, .0075, .030), .0015, 3); K.rbox("blackg", (.030, .0052, .002), (.036, .0012, .014), .0004, 1); K.plate("steel", np.array([(.100, -.006), (.112, -.006), (.106, -.046), (.100, -.048)]), .0040, (0, .002, 0), (1, 0, 0), (0, 0, -1), ch=.0006); K.at()
trolley("trolr", "red", 0); trolley("trolb", "bluep", 1)
