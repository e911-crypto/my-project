"""Магазин: торговое оборудование (стеллажи, холодильники, прилавок, лари, хлеб, овощи, кассы, тележки, подсобка) и свои материалы."""
import math, random
import numpy as np
from rlib import *
import rlib, rm_lib as L, rm_mats, rm_market_goods as G
PI = math.pi; F = 0.36; C = 3.46; S = {}
T = rm_mats.T; X = rm_mats.X; M = rm_mats.M; PL = rm_mats.PL; FD = rm_mats.F
rm_mats.MATS.update({
    "goods1": M((1, 1, 1), 0.5, 1.0, uv=1, scan=1, d=T + "market_g1_d.png", n=T + "market_g1_n.png", q=T + "market_g1_q.png"), "goods2": M((1, 1, 1), 0.5, 1.0, uv=1, scan=1, d=T + "market_g2_d.png", n=T + "market_g2_n.png", q=T + "market_g2_q.png"),
    "signmk": M((1, 1, 1), 0.42, uv=1, d=T + "signs_market.png"), "signmk_lit": M((1, 1, 1), 0.3, uv=1, d=T + "signs_market.png", el=0.045), "signmk_tv": M((1, 1, 1), 0.12, uv=1, d=T + "signs_market.png", el=0.05, dk=0.06),
    "lamp_mk": M((1.0, 0.985, 0.95), 0.5, e=1.25), "lamp_cool": M((0.93, 0.97, 1.0), 0.5, e=0.55), "hpl_mk": M((0.115, 0.30, 0.16), 0.40, **PL), "hpl_amber": M((0.93, 0.66, 0.14), 0.4, **PL),
    "pine_x": M((1.0, 0.96, 0.80), 0.62, d=X + "oak_veneer_01/diff.jpg", n=X + "oak_veneer_01/nor.jpg", s=0.9, nk=0.7, g=0), "pine_z": M((1.0, 0.96, 0.80), 0.62, d=X + "oak_veneer_01/diff.jpg", n=X + "oak_veneer_01/nor.jpg", s=0.9, nk=0.7, g=2), "belt_mk": M((0.05, 0.052, 0.055), 0.7, n=T + "roller_n.png", s=0.03, nk=0.8),
    "food_beef": M((1, 1, 1), 0.30, d=T + "market_meat.png", n=T + "roller_n.png", s=0.16, nk=0.5), "food_lambm": M((1.0, 0.86, 0.80), 0.32, d=T + "market_meat.png", n=T + "roller_n.png", s=0.11, nk=0.5), "food_mince": FD((0.70, 0.27, 0.22), 0.36, nk=2.2, pv=0.35), "food_fat": FD((0.92, 0.84, 0.74), 0.4, nk=0.4), "food_saus": FD((0.74, 0.36, 0.28), 0.30, nk=0.15, pv=0.04), "food_sausd": FD((0.33, 0.10, 0.065), 0.34, nk=0.8, pv=0.12), "food_sausc": FD((0.86, 0.55, 0.47), 0.42, nk=0.3), "food_kazy": FD((0.42, 0.19, 0.12), 0.26, nk=0.6), "food_cheese": FD((0.94, 0.74, 0.32), 0.42, nk=0.25, pv=0.04), "food_wax": FD((0.72, 0.09, 0.05), 0.3, nk=0.1, pv=0.02), "food_waxy": FD((0.90, 0.60, 0.12), 0.3, nk=0.1, pv=0.02), "food_kurt": FD((0.93, 0.91, 0.85), 0.8, nk=0.8),
    "food_loaf": FD((0.58, 0.30, 0.105), 0.55, nk=0.7, pv=0.16), "food_nan": FD((0.80, 0.52, 0.22), 0.5, nk=0.8, pv=0.16), "pal_wood": M((1.0, 0.90, 0.72), 0.85, d=X + "oak_veneer_01/diff.jpg", n=X + "oak_veneer_01/nor.jpg", s=0.7, nk=1.2, g=0, tv=0.08), "film": M((0.86, 0.90, 0.92), 0.08, glass=1)})
for i in (1, 2): rm_mats.AVG[T + "market_g%d_d.png" % i] = (0.36, 0.26, 0.17)
rm_mats.AVG[T + "signs_market.png"] = 0.40; rm_mats.AVG[T + "market_meat.png"] = (0.36, 0.07, 0.05)
f3 = lambda p, a, b, c: (p[0] + a, p[1] + b, p[2] + c)
def prism(R, mat, pts, y0, y1):
    """Призма с выпуклым основанием pts [(x, z)…]."""
    n = len(pts); c = np.mean(pts, 0); P = np.array(pts, float); a_, b_ = P[1] - P[0], P[2] - P[1]; s = np.sign(a_[0] * b_[1] - a_[1] * b_[0]); P = P if s < 0 else P[::-1]
    for i in range(n): a, b = P[i], P[(i + 1) % n]; R.quad(mat, (a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1]))
    for y, k in ((y0, -1), (y1, 1)): R.add(mat, np.column_stack([P[:, 0], np.full(n, y), P[:, 1]]), np.tile([[0, k, 0]], (n, 1)), [(0, i, i + 1) if k < 0 else (0, i + 1, i) for i in range(1, n - 1)])
_ic = {}
def lump(R, mat, pos, size, ry=0.0, seed=0, k=.16, sub=2, flat=.55):
    """Кусок неправильной формы, снизу плоский: низ на pos.y."""
    if (seed, sub, k) not in _ic:
        P, Fc = rlib.ico(sub)[:2]; P = np.asarray(P, float); P = P / np.linalg.norm(P, axis=1, keepdims=True); r = np.random.RandomState(seed); d = np.ones(len(P))
        for _ in range(7): v = r.randn(3); v /= np.linalg.norm(v); d += r.uniform(-k, k) * np.cos(P @ v * r.uniform(1.5, 4.5) + r.uniform(0, 6))
        _ic[(seed, sub, k)] = (P * d[:, None], np.asarray(Fc, int))
    P, Fc = _ic[(seed, sub, k)]; P = P.copy(); P[:, 1] = np.maximum(P[:, 1], -flat); P = P * np.array(size) / 2; P[:, 1] -= P[:, 1].min(); g = np.cross(P[Fc[:, 1]] - P[Fc[:, 0]], P[Fc[:, 2]] - P[Fc[:, 0]]); N = np.zeros_like(P); [np.add.at(N, Fc[:, q], g) for q in range(3)]
    if (N * (P - P.mean(0))).sum() < 0: N = -N; Fc = Fc[:, ::-1]
    A = rot(0, ry, 0); R.add(mat, P @ A.T + V(*pos), N @ A.T, Fc)
# ---- стеллажи
def goods(R, name, pos, ry, w, lev, d0, d1, ks, rnd, top, rows=2):
    """Товар и ценники одной секции: местная ось z — наружу от задней стенки."""
    R.item(name, "furn", False); B = {}; tg = []; n = len(lev); vol = sorted(ks, key=lambda k: -G.width(k) * G.height(k) * rnd.uniform(.55, 1.6))
    for i, y in enumerate(lev):
        hm = (lev[i + 1] if i + 1 < n else top + .12) - y - .045; d = d0 if i == 0 else d1; c = [k for k in vol if G.height(k) < hm - .012] or [min(ks, key=G.height)]; a = int(i * len(c) / n); q = (c[a:] + c[:a])[:rnd.randint(3, 5)]; t = []
        G.fill(B, q, -w / 2, w / 2, y, d, d - .02, hm, rnd, tags=t, rows=rows); tg += [(k, x, y, d) for k, x in t]
    with L.at(R, pos, ry): G.flush(R, B); [L.sign(R, "p_" + k, (max(-w / 2 + .034, min(w / 2 - .034, x)), y - .011, d + .0135), 0, None) for k, x, y, d in tg]
def bay(R, w, lev, d0, d1, x=0.0):
    for i, y in enumerate(lev):
        d = (d0 if i == 0 else d1) + .005; R.e("powder_white", x - w / 2 + .002, x + w / 2 - .002, y - .024, y - .0004, .0, d, .0015); R.e("plastic_white", x - w / 2 + .002, x + w / 2 - .002, y - .033, y + .010, d, d + .008, .0015)
        if i:
            for s in (-1, 1): R.box("powder_grey", (.003, .045, d * .8), (x + s * (w / 2 - .012), y - .046, d * .4), b=0.0004)
def gondola(R, name, x, z0, z1, lev, h=1.80):
    R.item(name); R.e("powder_grey", x - .405, x + .405, F, F + .134, z0, z1, .003); R.e("powder_white", x - .018, x + .018, F + .134, F + h, z0, z1, .001); R.e("powder_grey", x - .026, x + .026, F + h, F + h + .018, z0, z1, .003); n = round(z1 - z0)
    for i in range(n + 1): z = min(max(z0 + i, z0 + .0175), z1 - .0175); R.e("powder_grey", x - .032, x + .032, F + .134, F + h + .004, z - .0175, z + .0175, .002)
    for s in (-1, 1):
        with L.at(R, (x + s * .02, F, (z0 + z1) / 2), s * PI / 2): [bay(R, 1.0, lev[s], .40, .355, i - (n - 1) / 2) for i in range(n)]
def endcap(R, name, pos, ry, ks, rnd):
    lev = (.16, .55, .94, 1.33); R.item(name)
    with L.at(R, pos, ry): R.e("powder_grey", -.44, .44, 0, .134, .0, .37, .003); R.e("powder_white", -.45, .45, .134, 1.80, .0, .02, .001); [R.e("powder_grey", s * .45 - .0125, s * .45 + .0125, .0, 1.82, .0, .05, .002) for s in (-1, 1)]; bay(R, .86, lev, .37, .345); [R.tube("chrome", [(s * .10, 1.80, .012), (s * .10, 1.99, .012)], .003, 6) for s in (-1, 1)]; R.e("powder_white", -.125, .125, 1.985, 2.155, .008, .016, .001); L.sign(R, "promo", (0, 2.07, .0165), 0, None); L.sign(R, "promo", (0, 2.07, .0075), PI, None)
    R.item("товар на торце " + name[-1], "furn", False); B = {}; t = []
    for i, y in enumerate(lev): q = []; G.fill(B, [ks[i % len(ks)]], -.42, .42, y, .355 if i else .37, .33, .345, rnd, tags=q, grp=(3, 6)); t += [(k, x, y, .355 if i else .38) for k, x in q[:1]]
    with L.at(R, pos, ry): G.flush(R, B); [L.sign(R, "p_" + k, (0, y - .011, d + .0045), 0, None) for k, x, y, d in t]
def hang(R, key, x, z):
    y = F + 2.44; R.item("указатель " + key, "ceil", False); R.box("powder_white", (1.12, .32, .014), (x, y, z), b=.002); L.sign(R, key, (x, y, z - .0072), PI, None); L.sign(R, key, (x, y, z + .0072), 0, None); [R.tube("steel", [(x + s * .5, y + .158, z), (x + s * .5, C - .001, z)], .0012, 5) for s in (-1, 1)]
def wallrack(R, name, pos, ry, n, lev):
    R.item(name)
    with L.at(R, pos, ry): R.e("powder_grey", -n / 2, n / 2, 0, .134, .012, .46, .003); R.e("powder_white", -n / 2, n / 2, .134, 2.12, .0105, .026, .001); R.e("powder_grey", -n / 2, n / 2, 2.12, 2.138, .0105, .06, .002); [R.e("powder_grey", max(i - n / 2, -n / 2 + .0175) - .0175 if i < n else n / 2 - .035, max(i - n / 2, -n / 2 + .0175) + .0175 if i < n else n / 2, .134, 2.125, .026, .034, .001) for i in range(n + 1)]; [bay(R, 1.0, lev, .49, .43, i - (n - 1) / 2) for i in range(n)]
# ---- холодильный шкаф со стеклянными дверями
def cooler(R, name, pos, ry, w, ks, rnd, C):
    lev = (.225, .60, .97, 1.33, 1.67); h = 2.10; D = .70; n = 3; dw = (w - .05) / n; R.item(name)
    with L.at(R, pos, ry):
        R.e("powder_black", -w / 2 + .01, w / 2 - .01, 0, .16, .03, D - .05, .002); [R.e("plastic_grey", -w / 2 + .08, w / 2 - .08, .025 + i * .02, .033 + i * .02, D - .0505, D - .044, .0008) for i in range(6)]
        R.e("powder_white", -w / 2, w / 2, .16, h, 0, .04, .002); R.e("powder_white", -w / 2 + .03, w / 2 - .03, .16, .20, .04, D - .055, .001); R.e("powder_white", -w / 2 + .03, w / 2 - .03, 1.945, h - .001, .04, D - .055, .001); [R.e("powder_black", min(s * w / 2, s * (w / 2 - .03)), max(s * w / 2, s * (w / 2 - .03)), .16, h, .04, D - .05, .002) for s in (-1, 1)]
        R.e("powder_black", -w / 2, w / 2, 1.955, h, D - .055, D, .004); R.e("hpl_amber", -w / 2 + .004, w / 2 - .004, 1.962, 1.972, D, D + .002, .0004); R.e("powder_black", -w / 2, w / 2, .16, .205, D - .055, D, .003); L.sign(R, "tempd", (w / 2 - .16, 2.03, D), 0, "plastic_black", lit=True)
        for y in lev[1:]: R.e("powder_white", -w / 2 + .034, w / 2 - .034, y - .014, y - .0004, .06, .535, .001); R.e("plastic_white", -w / 2 + .034, w / 2 - .034, y - .033, y + .008, .535, .543, .001)
        R.e("plastic_white", -w / 2 + .034, w / 2 - .034, .20, .233, .56, .568, .001); R.e("powder_white", -w / 2 + .034, w / 2 - .034, .2005, .2246, .06, .56, .001)
        for i in range(n + 1):
            x = -w / 2 + .025 + i * dw; x_ = min(max(x, -w / 2 + .035), w / 2 - .035)
            R.e("alu", x - .0125 if i else x + .006, x + .0125 if i < n else x - .006, .205, 1.955, .585, .635, .002)
            for s in ((1,) if i == 0 else (-1,) if i == n else (-1, 1)): R.e("lamp_cool", *sorted((x_ + s * .013, x_ + s * .030)), .24, 1.93, .574, .584, 0)
        for i in range(n):          # двери: рамка, стеклопакет, ручка
            a, b = -w / 2 + .025 + i * dw + .004, -w / 2 + .025 + (i + 1) * dw - .004; z0, z1 = D - .058, D - .012 + .02; q = "alu_dark"
            for (u0, u1, v0, v1) in ((a, a + .028, .21, 1.95), (b - .028, b, .21, 1.95), (a + .028, b - .028, .21, .246), (a + .028, b - .028, 1.914, 1.95)): R.e(q, u0, u1, v0, v1, z0 + .003, z1, .002)
            R.e("glass_pane", a + .027, b - .027, .245, 1.915, z0 + .022, z0 + .030, 0); hx = b - .014 if i % 2 == 0 else a + .014; R.tube("alu", [(hx, .85, z1 - .002), (hx, .85, z1 + .035), (hx, 1.35, z1 + .035), (hx, 1.35, z1 - .002)], .008, 8, bend=.02)
        R.tube("plastic_black", [(w / 2 - .3, h - .002, .022), (w / 2 - .3, h + .083, .022)], .006, 6)
    R.item("товар " + name, "furn", False); B = {}; t = []; k = len(ks)
    for i in range(n):
        q0 = ks[(i * k // n):] + ks[:(i * k // n)]
        for j, y in enumerate(lev):
            hm = (lev[j + 1] if j < 4 else 1.94) - y - .04; c = [v for v in q0 if G.height(v) < hm - .006] or [min(ks, key=G.height)]; c = c[(j * 2) % len(c):] + c[:(j * 2) % len(c)]; tg = []; G.fill(B, c[:3], -w / 2 + .05 + i * dw, -w / 2 + .025 + (i + 1) * dw - .02, y, .53 if j else .55, .44, hm, rnd, tags=tg, grp=(2, 4)); t += [(v, x, y, .543 if j else .568) for v, x in tg]
    with L.at(R, pos, ry): G.flush(R, B); [L.sign(R, "p_" + v, (x, y - .012 if d < .56 else .2165, d), 0, None, w=.052) for v, x, y, d in t]
def tagv(R, key, p, ry, tilt=-.25):
    """Ценник на подставке: лист наклонён назад, ножка."""
    with L.at(R, p, ry):
        with L.at(R, (0, 0, 0), rot(tilt)): R.box("plastic_white", (.111, .078, .003), (0, .045, -.0017), b=.0008); L.sign(R, key, (0, .045, .0), 0, None)
# ---- мясной прилавок
def meat(R, cx, z0, w, rnd, zw):
    h = w / 2; R.item("прилавок мясной"); O = (cx, F, z0)
    with L.at(R, O, PI):
        R.e("powder_black", -h + .03, h - .03, 0, .11, -1.02, -.07, .002); R.e("hpl_mk", -h, h, .11, .80, -.06, -.02, .004); R.e("steel", -h, h, .11, .82, -1.05, -.06, .002); R.e("hpl_amber", -h, h, .66, .685, -.02, -.017, .0005); [R.tube("steel", [(-h + .05, y, -.004), (h - .05, y, -.004)], .013, 10) for y in (.30,)]; [R.cyl("steel", (x, .30, -.02), (x, .30, -.004), .008, 10) for x in np.linspace(-h + .2, h - .2, 5)]
        R.e("steel", -h, h, .80, .845, -.10, -.012, .006); R.e("steel", -h, h, .82, .93, -1.05, -.78, .003); R.e("steel", -h + .02, h - .02, .82, .845, -.78, -.10, .001)
        prof = [(-.045, .846), (-.05, 1.02), (-.075, 1.14), (-.12, 1.235), (-.19, 1.305), (-.28, 1.335)]
        for (a, ya), (b, yb) in zip(prof[:-1], prof[1:]):
            for q, sg in ((0, 1), (.005, -1)):
                n = V(0, b - a, -(yb - ya)); n = V(0, -(b - a), (yb - ya)); n /= np.linalg.norm(n); P = np.array([(-h + .012, ya, a), (h - .012, ya, a), (h - .012, yb, b), (-h + .012, yb, b)]) - n * q; R.add("glass_pane", P, np.tile(n * sg, (4, 1)), [(0, 1, 2), (0, 2, 3)] if sg > 0 else [(0, 2, 1), (0, 3, 2)])
        R.e("glass_pane", -h + .012, h - .012, 1.335, 1.341, -.62, -.28, 0); R.e("steel", -h + .012, h - .012, 1.318, 1.3345, -.30, -.268, .002); R.e("lamp_cool", -h + .06, h - .06, 1.313, 1.3175, -.296, -.272, 0); R.e("steel", -h + .012, h - .012, 1.318, 1.3345, -.64, -.61, .002)
        for x in np.linspace(-h + .02, h - .02, 4): R.tube("steel", [(x, .845, -.62), (x, 1.32, -.62)], .009, 10); R.box("steel", (.012, .012, .33), (x, 1.312 + .0, -.455), b=.002)
        for s in (-1, 1): prism_side(R, [(-.70, .85)] + prof + [(-.62, 1.335)], s * (h - .006))
        L.sign(R, "tempd", (h - .25, .735, -.0195), 0, "plastic_black", lit=True); R.tube("plastic_black", [(-h + .1, .05, -1.0), (-h + .1, .012, -1.12), (-h + .12, .008, -1.5), (-h + .12, .008, -(zw - z0) + .02), (-h + .12, .30, -(zw - z0) + .012)], .005, 7, bend=.03)
    R.item("розетка прилавка", "wall", False); L.socket(R, (cx + h - .12, F + .34, zw), PI, 2)
    R.item("выкладка прилавка", "furn", False)
    with L.at(R, O, PI):
        n = 9; tw = (w - .10) / n; ks = ["horse", "beef", "lamb", "mince", "kazy", "saus", "chees1", "chees2", "kurt"]
        for i, k in enumerate(ks):
            x = -h + .05 + (i + .5) * tw; a, b = x - tw / 2 + .008, x + tw / 2 - .008; y = .853; L.tub(R, "steel", a, b, .846, .876, -.74, -.14, .003); R.e("plastic_green", b + .001, b + .013, .846, .90, -.74, -.13, .003) if i < n - 1 else None; x_ = lambda q: a + .02 + (b - a - .04) * q
            if k in ("beef", "horse", "lamb"):
                for r in range(4):
                    for c in range(3): lump(R, "food_lambm" if k == "lamb" else "food_beef", (x_((c + .5) / 3) + rnd.uniform(-.01, .01), y + (.0 if r % 2 == 0 else .012), -.67 + r * .145), (rnd.uniform(.12, .15), rnd.uniform(.06, .085), rnd.uniform(.14, .18)), rnd.uniform(0, 3), rnd.randint(0, 5), .17)
                if k != "beef": [lump(R, "food_fat", (x_(rnd.uniform(.2, .8)), y + .062, -.62 + q * .13), (.07, .018, .10), rnd.uniform(0, 3), 7 + q % 3, .2, 1) for q in range(4)]
            elif k == "mince": lump(R, "food_mince", (x, y, -.44), (b - a - .03, .15, .55), 0, 3, .05, 3)
            elif k == "kazy":
                for r in range(6): z = -.68 + r * .09; q = [(x_(.12), y + .024, z), (x_(.16), y + .024, z + .05), (x_(.5), y + .026, z + .062), (x_(.84), y + .024, z + .05), (x_(.88), y + .024, z)]; R.tube("food_kazy", q, .023, 10, bend=.05); R.cyl("food_fat", (x_(.88), y + .024, z - .001), (x_(.88), y + .024, z - .012), .008, 8)
            elif k == "saus":
                for r in range(5): z = -.66 + r * .075; m = ("food_saus", "food_sausd")[r % 2]; R.cyl(m, (a + .02, y + .031, z), (b - .05, y + .031, z), .030, 18, b=.012); R.cyl("food_sausc", (b - .051, y + .031, z), (b - .0495, y + .031, z), .0285, 18, b=.0002)
                for r in range(2): R.cyl("food_sausd", (a + .03, y + .083, -.62 + r * .08), (b - .08, y + .083, -.62 + r * .08), .022, 16, b=.010)
                for q in range(9): R.cyl("food_sausc", (x_(.12 + q * .085), y + .004 + q * .0012, -.22), (x_(.12 + q * .085) + .004, y + .0075 + q * .0012, -.22), .0285, 18, b=.0004)
            elif k in ("chees1", "chees2"):
                w_ = "food_wax" if k == "chees1" else "food_waxy"
                for r in range(2): R.cyl(w_, (x, y, -.59 + r * .001), (x, y + .085, -.59 + r * .001), .125, 32, b=.012) if r == 0 else R.cyl(w_, (x + .01, y + .087, -.60), (x + .01, y + .165, -.60), .12, 32, b=.012)
                for q in range(4): c = x_(.18 + (q % 2) * .5); z = -.36 + (q // 2) * .11; pts = [(c - .02, z + .05), (c + .10, z + .035), (c + .10, z - .03)]; prism(R, "food_cheese", pts, y, y + .075); R.e(w_, c + .1005, c + .105, y, y + .075, z - .03, z + .035, .001)
            else:
                r_ = np.random.RandomState(4); P, Fc = rlib.ico(1)[:2]; P = np.asarray(P, float); P /= np.linalg.norm(P, axis=1, keepdims=True); N_ = 260; q = np.column_stack([r_.uniform(a + .03, b - .03, N_), np.zeros(N_), r_.uniform(-.71, -.18, N_)]); q[:, 1] = y + .013 + .055 * (1 - (np.abs(q[:, 0] - x) / (tw / 2)) ** 2) * r_.uniform(.0, 1, N_); R.soup("food_kurt", P, P, np.asarray(Fc, int), q, np.stack([rot(*r_.uniform(0, 6, 3)) for _ in range(N_)]), r_.uniform(.011, .015, (N_, 3)))
            tagv(R, "v_" + k, (x, .846, -.128), 0)
    # рабочий стол продавца
    R.item("прилавок задний"); a, b = cx - 1.75, cx + .95; L.legs(R, a, b, zw - .43, zw - .02, F, F + .86, .04); R.e("steel", a, b, F + .86, F + .90, zw - .45, zw - .012, .004); R.e("steel", a, b, F + .90, F + .97, zw - .024, zw - .012, .002); R.e("steel", a + .04, b - .04, F + .24, F + .265, zw - .42, zw - .03, .002)
    R.item("слайсер", "furn", False); x = a + .42; y = F + .90; z = zw - .24; [R.cyl("rubber", (x + i, y, z + j), (x + i, y + .02, z + j), .014, 12) for i in (-.16, .16) for j in (-.1, .1)]; R.box("alu", (.42, .07, .27), (x, y + .055, z), b=.018); R.cyl("chrome", (x - .02, y + .20, z + .03), (x - .02, y + .20, z + .045), .115, 36, b=.003); R.box("alu", (.10, .20, .06), (x - .02, y + .17, z + .09), b=.02); R.box("alu", (.22, .012, .17), (x + .02, y + .12, z - .05), (0.0, 0, 0), .004); R.cyl("plastic_black", (x + .15, y + .12, z - .08), (x + .15, y + .20, z - .08), .014, 14); R.tube("plastic_black", [(x - .2, y + .04, z + .1), (x - .3, y + .01, z + .16), (x - .3, y + .20, zw - .012)], .004, 6, bend=.03); L.socket(R, (x - .3, y + .24, zw), PI, 2)
    R.item("доска и ножи", "furn", False); x = a + 1.35; R.box("pine_x", (.46, .035, .30), (x, y + .0175, z), b=.006); lump(R, "food_beef", (x - .08, y + .035, z), (.2, .07, .15), .3, 2); R.box("steel", (.20, .0025, .035), (x + .12, y + .0365, z - .06), (0, .4, 0), .0006); R.box("plastic_black", (.11, .018, .024), (x - .02, y + .044, z - .115), (0, .4, 0), .005) if 0 else None; R.e("steel", x - .30, x + .30, y + .46, y + .495, zw - .014, zw - .0005, .002)
    for i in range(5): q = x - .22 + i * .11; hh = .16 + .03 * (i % 3); R.box("steel", (.032 + .012 * (i % 2), hh, .002), (q, y + .47 - hh / 2, zw - .0155), b=.0006); R.box("plastic_black", (.026, .11, .017), (q, y + .47 + .0 - hh - .05, zw - .0185), b=.005)
    R.item("весы прилавка", "furn", False); wscale(R, (cx - .55, F + .93, z0 + .91), 0)
def prism_side(R, prof, x):
    P = np.array([(x, y, z) for z, y in prof]); c = P.mean(0); n = len(P)
    for s in (-1, 1): R.add("glass_pane", np.vstack([P, c]) + (s * .003, 0, 0), np.tile([[s, 0, 0]], (n + 1, 1)), [(n, i, (i + 1) % n) if ((np.cross(P[i] - c, P[(i + 1) % n] - c)[0]) * s > 0) else (n, (i + 1) % n, i) for i in range(n)])
def wscale(R, p, ry):
    with L.at(R, p, ry):
        [R.cyl("rubber", (i, 0, j), (i, .015, j), .012, 10) for i in (-.12, .12) for j in (-.09, .09)]; R.box("plastic_white", (.32, .055, .29), (0, .0425, 0), b=.012); R.box("steel", (.30, .012, .23), (0, .078, -.015), b=.004); R.cyl("plastic_white", (0, .06, .128), (0, .42, .128), .014, 14)
        for s in (-1, 1): R.box("plastic_white", (.20, .085, .04), (0, .45, .128), b=.01); L.sign(R, "scale", (0, .455, .128 + s * .0205), 0 if s > 0 else PI, None, lit=True)
# ---- морозильный ларь
def freezer(R, name, p, ry, ks, rnd):
    w, d, h = .90, 1.50, .86; R.item(name)
    with L.at(R, p, ry):
        R.e("powder_black", -w / 2 + .04, w / 2 - .04, 0, .09, -d / 2 + .04, d / 2 - .04, .003); t = .065
        for a in ((-w / 2, -w / 2 + t, -d / 2, d / 2), (w / 2 - t, w / 2, -d / 2, d / 2), (-w / 2 + t, w / 2 - t, -d / 2, -d / 2 + t), (-w / 2 + t, w / 2 - t, d / 2 - t, d / 2)): R.e("powder_white", a[0], a[1], .09, h - .03, a[2], a[3], .004)
        R.e("powder_white", -w / 2 + t, w / 2 - t, .44, .47, -d / 2 + t, d / 2 - t, 0); L.sheet(R, "plastic_grey", -w / 2 - .008, w / 2 + .008, -d / 2 - .008, d / 2 + .008, h - .03, h, [(-w / 2 + .055, w / 2 - .055, -d / 2 + .055, d / 2 - .055)]); [R.e("plastic_blue", s * (w / 2 + .0002) - .001, s * (w / 2 + .0002) + .001, .60, .70, -d / 2 + .02, d / 2 - .02, .0004) for s in (-1, 1)]; R.e("powder_white", -.012, .012, .47, .74, -d / 2 + t, d / 2 - t, .001) if 0 else R.e("powder_white", -w / 2 + t, w / 2 - t, .47, .74, -.006, .006, .001)
        for i, (z0, z1, y) in enumerate(((-d / 2 + .05, .06, h - .012), (-.02, d / 2 - .05, h + .002))): R.e("glass_pane", -w / 2 + .05, w / 2 - .05, y, y + .005, z0, z1, 0); R.e("alu", -w / 2 + .05, w / 2 - .05, y - .003, y + .009, *((z1 - .02, z1) if i == 0 else (z0, z0 + .02)), .002); R.box("plastic_black", (.16, .014, .02), (0, y + .012, z1 - .035 if i == 0 else z0 + .035), b=.004)
        L.sign(R, "tempf", (.2, .20, -d / 2), PI, "plastic_black", lit=True); [R.e("plastic_grey", -.35, -.05, .13 + i * .022, .14 + i * .022, -d / 2 - .003, -d / 2 + .001, .001) for i in range(7)]
        R.tube("plastic_black", [(.40, .05, -.4 if p[2] < .5 else .4), (.47, .010, -.4 if p[2] < .5 else .4), (.62, .007, -.38 if p[2] < .5 else .3), (.70, .012, -.2 if p[2] < .5 else .1)], .005, 7, bend=.04); z = -.2 if p[2] < .5 else .1; R.box("steel", (.12, .012, .12), (.70, .006, z), b=.003); R.box("plastic_black", (.045, .02, .045), (.70, .021, z), b=.005)
    R.item("товар " + name, "furn", False); B = {}
    for sd in (0, 1):
        z0, z1 = ((-d / 2 + .08, -.02), (.02, d / 2 - .08))[sd]; k = ks[sd]; hh, ww, dd = G.height(k), G.width(k), G.depth(k)
        if G.K.S[k]["t"] == "cup":
            for l in range(2):
                for i in range(int(.74 / (ww + .005))):
                    for j in range(int((z1 - z0) / (ww + .005))):
                        if l == 0 or rnd.random() < .72: G.put(B, k, (-.37 + (i + .5) * (ww + .005), .47 + l * hh, z0 + (j + .5) * (ww + .005)), rnd.uniform(0, 6), 0 if l else 1)
        else:
            for l in range(4):
                for i in range(3):
                    for j in range(int((z1 - z0) / (hh + .01)) + 0):
                        if l == 3 and rnd.random() < .45: continue
                        A = rot(0, rnd.gauss(0, .10), 0) @ rot(-PI / 2 + rnd.uniform(-.05, .05), 0, 0); q = V(-.37 + (i + .5) * .247 + rnd.uniform(-.01, .01), .505 + l * dd * .72, z0 + (j + .5) * (hh + .012) + rnd.uniform(-.01, .01))
                        for m, (P, N, UV, Fc) in G.proto(k, 0 if l > 1 else 1, rnd.randint(0, 1)).items(): b = B.setdefault(m, [[], [], [], [], 0]); b[0].append((P - (0, hh / 2, 0)) @ A.T + q); b[1].append(N @ A.T); b[2].append(UV); b[3].append(Fc + b[4]); b[4] += len(P)
    with L.at(R, p, ry): G.flush(R, B); [L.sign(R, "p_" + ks[s], (w / 2 + .0012, .79, (s * 2 - 1) * .35), PI / 2, None, w=.075) for s in (0, 1)]
# ---- хлеб
_lf = {}
def loaf(R, mat, p, ry, w=.22, h=.115, d=.11, seed=0):
    """Формовой хлеб: низ плоский, верх выпуклый с «плечами»."""
    if (w, h, d, seed) not in _lf:
        r = np.random.RandomState(seed); nu, nv = 9, 14; u = np.linspace(-1, 1, nu); a = np.arange(nv) / nv * 2 * PI; P = []
        for x in u:
            e = (1 - abs(x) ** 6 * .5) ** .5; top = 1 + .10 * (1 - x * x); c, s = np.cos(a), np.sin(a); z = np.sign(c) * np.abs(c) ** .45 * d / 2 * e * (1 + .07 * np.clip(s, 0, 1)); y = np.where(s > 0, np.abs(s) ** .62 * h * .55 * top * (.8 + .2 * e), -np.abs(s) ** .35 * h * .45) + h * .45; P.append(np.stack([np.full(nv, x * w / 2), np.maximum(y, 0), z], 1) + r.uniform(-.0012, .0012, (nv, 3)))
        P = np.concatenate(P); Fc = []
        for i in range(nu - 1): k = np.arange(nv); j = (k + 1) % nv; Fc += [np.stack([i * nv + k, i * nv + j, (i + 1) * nv + k], 1), np.stack([i * nv + j, (i + 1) * nv + j, (i + 1) * nv + k], 1)]
        P = np.vstack([P, P[:nv].mean(0), P[-nv:].mean(0)]); k = np.arange(nv); j = (k + 1) % nv; Fc += [np.stack([k, j, np.full(nv, len(P) - 2)], 1)[:, ::-1], np.stack([(nu - 1) * nv + k, (nu - 1) * nv + j, np.full(nv, len(P) - 1)], 1)]; Fc = np.concatenate(Fc); g = np.cross(P[Fc[:, 1]] - P[Fc[:, 0]], P[Fc[:, 2]] - P[Fc[:, 0]]); c = P.mean(0); fl = (g * (P[Fc].mean(1) - c)).sum(1) < 0; Fc[fl] = Fc[fl][:, ::-1]; g[fl] *= -1; N = np.zeros_like(P); [np.add.at(N, Fc[:, q], g) for q in range(3)]; _lf[(w, h, d, seed)] = (P, N, Fc)
    P, N, Fc = _lf[(w, h, d, seed)]; A = rot(0, ry, 0); R.add(mat, P @ A.T + V(*p), N @ A.T, Fc)
def nan(R, p, r=.125): R.lathe("food_nan", [(0, .004), (r * .5, 0), (r * .9, .003), (r, .014), (r * .97, .028), (r * .82, .036), (r * .62, .026), (r * .52, .016), (0, .013)], p, 26); [R.cyl("food_loaf", (p[0] + q * r * .42 * math.cos(t), p[1] + .0125, p[2] + q * r * .42 * math.sin(t)), (p[0] + q * r * .42 * math.cos(t), p[1] + .0148, p[2] + q * r * .42 * math.sin(t)), .004, 5, b=.0003) for q in (.4, .75, 1) for t in np.arange(0, 6.28, 6.29 / (5 * q + 2))]
def bread(R, p, ry, w, rnd):
    R.item("хлеб стеллаж"); tl = .20; lev = (.40, .80, 1.18, 1.54); D = .50
    with L.at(R, p, ry):
        for i in range(4): x = -w / 2 + i * w / 3; x = min(max(x, -w / 2 + .011), w / 2 - .011); R.e("pine_x", x - .011, x + .011, 0, 1.98, .012, D, .002)
        R.e("pine_x", -w / 2, w / 2, 1.98, 2.004, .012, D + .02, .002); R.e("hpl_mk", -w / 2 + .012, w / 2 - .012, .10, 1.98, .012, .022, 0); R.e("pine_x", -w / 2 + .022, w / 2 - .022, .0, .10, .03, D - .04, .002); R.e("lamp_mk", -w / 2 + .1, w / 2 - .1, 1.972, 1.9795, D - .10, D - .07, 0)
        for y in lev:
            for i in range(3):
                x0 = -w / 2 + i * w / 3 + .0115; x1 = x0 + w / 3 - .023
                with L.at(R, (0, y, .03), rot(tl)): R.e("pine_x", x0, x1, -.018, 0, 0, .455, .002); R.e("pine_x", x0, x1, -.018, .045, .455, .470, .003)
    R.item("хлеб на полках", "furn", False); B = {}; H = {}
    with L.at(R, p, ry):
        kinds = [["loaf", "nan", "loafb"], ["crois", "bun", "loaf"], ["nan", "loafb", "crois"], ["lavash", "loaf", "bun"]]
        for l, y in enumerate(lev[::-1]):
            for i in range(3):
                k = kinds[l][i]; x0 = -w / 2 + i * w / 3 + .03; x1 = x0 + w / 3 - .06
                with L.at(R, (0, y, .03), rot(tl)):
                    if k == "loaf":
                        for a in range(7):
                            for b in range(2):
                                if rnd.random() < .86: loaf(R, "food_loaf", (x0 + .065 + a * .125, 0, .125 + b * .23), PI / 2 + rnd.uniform(-.05, .05), seed=rnd.randint(0, 3))
                    elif k == "nan":
                        for a in range(3):
                            for b in range(rnd.randint(3, 5)): nan(R, (x0 + .15 + a * .29 + rnd.uniform(-.01, .01), b * .030 + .001, .27 + rnd.uniform(-.02, .02)), rnd.uniform(.120, .132))
                    elif k == "crois":
                        for a in range(8):
                            for b in range(3):
                                if rnd.random() < .85: R.scan(S, "croissant", (x0 + .05 + a * .112, .001, .10 + b * .13), PI / 2 + rnd.uniform(-.25, .25), rnd.uniform(.85, .98))
                    elif k == "bun":
                        for a in range(8):
                            for b in range(3):
                                if rnd.random() < .88: loaf(R, "food_nan", (x0 + .055 + a * .108, 0, .09 + b * .125), rnd.uniform(0, 3), .098, .055, .098, seed=5)
                    else:
                        ww = G.width(k); n = int((x1 - x0) / (ww + .012))
                        B = {}; [G.put(B, k, (x0 + (a + .5) * (ww + .012), .001, .40 - b * .13), rnd.uniform(-.06, .06), 0, -.10, rnd.randint(0, 1)) for a in range(n) for b in range(2 if k == "loafb" else 3)]; G.flush(R, B)
                    key = {"loafb": "p_loafb", "lavash": "p_lavash"}.get(k, "v_" + k); L.sign(R, key, ((x0 + x1) / 2, .012 + (.02 if key[0] == "v" else 0), .4705), 0, None, w=.085)
# ---- овощи и фрукты
FR = dict(apple=("food_apple_01", .088, 1.0), lime=("food_lime_01", .066, 1.0), lemon=("lemon", .072, 1.0), pears=("food_pears_asian_01", .085, 1.0), pome=("food_pomegranate_01", .108, .95), kiwi=("food_kiwi_01", .070, 1.0), avoc=("food_avocado_01", .098, .95), onion=("yellow_onion", .076, 1.0), potato=("sweet_potato", .078, 1.0))
def pile(R, k, x0, x1, z0, z1, y, rnd, lay=2):
    """Горка плодов: нижний слой плотной сеткой, верхний — в промежутках."""
    n, st, sc = FR[k]; parts = S[n]; nodes = sorted({q[5] for q in parts}); tint = "@p" if k == "potato" else ""
    n0, m0 = int((x1 - x0) / st), int((z1 - z0) / st); hole = {(i, j) for i in range(n0) for j in range(m0) if rnd.random() < .16}
    for l in range(lay):
        nx, nz = n0 - l, m0 - l
        for i in range(nx):
            for j in range(nz):
                if l and (i, j) in hole: continue
                if l == 0 and lay > 1 and 0 < i < nx - 1 and 0 < j < nz - 1 and not hole & {(i, j), (i - 1, j), (i, j - 1), (i - 1, j - 1)}: continue
                nd = rnd.choice(nodes); q = [t for t in parts if t[5] == nd] if len(nodes) > 1 else parts; lo = np.min([t[1].min(0) for t in q], 0); hi = np.max([t[1].max(0) for t in q], 0); c = (lo + hi) / 2; A = rot(rnd.uniform(-.7, .7), rnd.uniform(0, 6.28), rnd.uniform(-.7, .7)); s_ = sc * rnd.uniform(.9, 1.06); pos = V(x0 + (i + .5 + l * .5 + .22 * (j % 2 - .5)) * (x1 - x0) / (nx + l) + rnd.uniform(-.006, .006), y + st * (.5 + .66 * l) + rnd.uniform(-.004, .006), z0 + (j + .5 + l * .5) * (z1 - z0) / (nz + l) + rnd.uniform(-.006, .006))
                for (mi, P, N, UV, Fc, _) in q: R.add("scan_%s_%d%s" % (n, mi, tint), (P - c) * s_ @ A.T + pos, N @ A.T, Fc, UV)
def crate(R, w, d, h, m="pine_x"):
    """Деревянный ящик открытым верхом: рейки с просветами, угловые бруски; низ на y = 0."""
    for i in range(5): R.box(m, (w, .008, d / 5 - .008), (0, .004, -d / 2 + (i + .5) * d / 5), b=.001)
    for y in (h * .27, h * .77):
        for s in (-1, 1): R.box(m, (w, h * .40, .009), (0, y + .004, s * (d / 2 - .0045)), b=.0015); R.box(m, (.009, h * .40, d - .018), (s * (w / 2 - .0045), y + .004, 0), b=.0015)
    for a in (-1, 1):
        for b in (-1, 1): R.box(m, (.022, h, .022), (a * (w / 2 - .021), h / 2 + .008, b * (d / 2 - .021)), b=.002)
def bin_(R, k, w, d, rnd, h=.15):
    crate(R, w, d, h); R.box("box_kraft", (w - .06, .002, d - .06), (0, .035, 0), b=.0)
    if k == "bana":
        q = [t for t in S["bananas"] if "bunch" in t[5]]; c = (np.min([t[1].min(0) for t in q], 0) + np.max([t[1].max(0) for t in q], 0)) / 2; hy = np.max([t[1].max(0) for t in q], 0)[1] - c[1]
        for i in range(5):
            A = rot(rnd.uniform(-.12, .12), rnd.uniform(-.35, .35) + (PI / 2 if i % 2 else -PI / 2) * .9, rnd.uniform(-.12, .12)); pos = V(-w / 2 + .10 + (i % 3) * (w - .2) / 2 + (.09 if i > 2 else 0), .040 + hy + (i // 3) * hy * 1.1, rnd.uniform(-.03, .03))
            for (mi, P, N, UV, Fc, _) in q: R.add("scan_bananas_%d" % mi, (P - c) * .92 @ A.T + pos, N @ A.T, Fc, UV)
    elif k == "ginger":
        for i in range(6): R.scan(S, "food_ginger_01", (-w / 2 + .10 + (i % 3) * (w - .2) / 2, .045 + (i // 3) * .04, -.06 + (i // 3) * .1), rnd.uniform(0, 6), .5, r=(PI / 2, 0, rnd.uniform(-.5, .5)))
    else: pile(R, k, -w / 2 + .014, w / 2 - .014, -d / 2 + .014, d / 2 - .014, .036, rnd)
def vegwall(R, p, ry, w, rnd):
    R.item("овощи стойка"); tl = .30
    with L.at(R, p, ry):
        R.e("hpl_mk", -w / 2, w / 2, 0, .50, .02, .74, .003); R.e("powder_black", -w / 2 + .02, w / 2 - .02, 0, .08, .74, .745, 0); R.e("pine_x", -w / 2, w / 2, .02, 1.62, .012, .03, .002); [R.e("pine_x", s * w / 2 - .012, s * w / 2 + .012, 0, 1.64, .012, .30, .003) for s in (-1, 1)]; R.e("hpl_mk", -w / 2 + .012, w / 2 - .012, .50, .92, .03, .36, .002); R.e("pine_x", -w / 2, w / 2, .16, .19, .7405, .752, .003); R.e("pine_x", -w / 2, w / 2, .34, .37, .7405, .752, .003)
        for y, z, d in ((.505, .385, .46), (.925, .045, .40)):
            with L.at(R, (0, y, z), rot(.0)): pass
            for i in range(7): x = min(max(-w / 2 + i * w / 6, -w / 2 + .02), w / 2 - .02); prism_z(R, "pine_x", x, .015, [(z, y), (z + d, y), (z + d, y + .012), (z, y + .012 + d * math.tan(tl))])
    R.item("овощи в ящиках", "furn", False); ks = ["apple", "pears", "lemon", "lime", "kiwi", "pome", "avoc", "bana", "onion", "potato", "ginger", "apple"]
    with L.at(R, p, ry):
        for r, (y, z, d) in enumerate(((.505, .385, .46), (.925, .045, .40))):
            for i in range(6):
                k = ks[r * 6 + i]; x = -w / 2 + (i + .5) * w / 6
                with L.at(R, (x, y + .0125 + d * math.tan(tl), z), rot(tl)):
                    with L.at(R, (0, 0, d / math.cos(tl) / 2), 0): bin_(R, k, w / 6 - .014, d / math.cos(tl) - .01, rnd); L.sign(R, "v_" + k, (0, .075, d / math.cos(tl) / 2 - .0045), 0, "plastic_white", w=.105)
def prism_z(R, mat, x, t, prof):
    P = np.array(prof, float); n = len(P)
    for s in (-1, 1): q = np.column_stack([np.full(n, x + s * t / 2), P[:, 1], P[:, 0]]); g = np.cross(q[1] - q[0], q[2] - q[0])[0] * s; R.add(mat, q, np.tile([[s, 0, 0]], (n, 1)), [(0, i, i + 1) if g > 0 else (0, i + 1, i) for i in range(1, n - 1)])
    c = P.mean(0)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]; e = b - a; m = np.array([e[1], -e[0]]); m = m if m @ ((a + b) / 2 - c) > 0 else -m; q = np.array([(x - t / 2, a[1], a[0]), (x + t / 2, a[1], a[0]), (x + t / 2, b[1], b[0]), (x - t / 2, b[1], b[0])]); g = np.cross(q[1] - q[0], q[2] - q[0]) @ V(0, m[1], m[0]); R.add(mat, q, np.tile([[0, m[1], m[0]]], (4, 1)), [(0, 1, 2), (0, 2, 3)] if g > 0 else [(0, 2, 1), (0, 3, 2)])
def vegisle(R, p, rnd):
    w, tl = 1.9, .22; R.item("овощи остров"); D = .56
    with L.at(R, p, 0):
        R.e("hpl_mk", -w / 2 + .02, w / 2 - .02, .0, .56, -.54, .54, .004); R.e("powder_black", -w / 2 + .04, w / 2 - .04, 0, .07, -.545, .545, 0)
        for s in (0, 1):
            with L.at(R, (0, 0, 0), s * PI):
                for y in (.18, .36): R.e("pine_x", -w / 2, w / 2, y, y + .09, .5405, .556, .003)
                for x in np.linspace(-w / 2 + .012, w / 2 - .012, 4): prism_z(R, "pine_x", x, .018, [(.0, .56), (D, .56), (D, .60), (0, .60 + D * math.tan(tl))])
        R.e("pine_x", -w / 2, w / 2, .56, .60 + D * math.tan(tl) + .10, -.008, .008, .002)
    R.item("овощи на острове", "furn", False); ks = [["potato", "onion", "bana"], ["apple", "bana", "pome"]]
    with L.at(R, p, 0):
        for s in (0, 1):
            with L.at(R, (0, 0, 0), s * PI):
                for i in range(3):
                    ww = w / 3 - .012; dd = (D - .02) / math.cos(tl)
                    with L.at(R, (-w / 2 + (i + .5) * w / 3, .6005 + D * math.tan(tl) - .010 * math.tan(tl), .010), rot(tl)):
                        with L.at(R, (0, 0, dd / 2), 0): bin_(R, ks[s][i], ww, dd, rnd, .15); L.sign(R, "v_" + ks[s][i], (0, .075, dd / 2 + .0005), 0, "plastic_white", w=.105)
def scales(R, p, rnd):
    R.item("весы на столе")
    with L.at(R, p, 0): L.legs(R, -.25, .25, -.22, .22, 0, .80, .03, "powder_grey"); R.box("hpl_white", (.54, .025, .48), (0, .8125, 0), b=.004); wscale(R, (0, .825, -.02), 0); R.tube("plastic_white", [(.12, .85, -.17), (.20, .83, -.25), (.20, .32, -.60), (.20, .32, -.885)], .004, 6, bend=.04)
    R.item("розетка весов", "wall", False); L.socket(R, (p[0] + .2, F + .32, p[2] - .9), 0, 1) if 0 else None; R.item("пакеты рулон", "furn", False); R.cyl("plastic_white", (p[0] - .20, F + 1.0, p[2] - .17), (p[0] - .20, F + 1.0, p[2] + .13), .045, 20) if 0 else R.lathe("plastic_white", [(.012, 0), (.055, 0), (.055, .26), (.012, .26)], (p[0] - .195, F + .8255, p[2] + .16), 22)
# ---- касса
def checkout(R, name, p, i, rnd, gum, C):
    R.item(name)
    with L.at(R, p, 0):
        R.e("powder_black", -.27, .22, 0, .10, -1.06, 1.06, .002); R.e("hpl_white", -.30, .25, .10, .84, .06, 1.10, .004); R.e("hpl_white", -.30, .25, .10, .72, -1.10, .06, .004); R.e("hpl_mk", -.304, -.30, .30, .62, -1.09, 1.09, .001); R.e("hpl_amber", -.306, -.304, .575, .59, -1.09, 1.09, .0004); R.e("rubber", -.318, -.300, .70, .76, -1.10, 1.10, .006)
        L.sheet(R, "steel", -.30, .25, .10, 1.10, .84, .895, [(-.235, .185, .16, 1.05)]); R.e("belt_mk", -.232, .182, .85, .897, .165, 1.045, .012); R.e("steel", -.30, .25, .84, .897, -.26, .10, .003); R.box("glass_dark", (.17, .003, .20), (-.02, .8985, -.08), b=.0008); R.e("glass_dark", .175, .245, .90, 1.06, -.19, .03, .006); R.e("led_red", .1735, .1755, .97, .974, -.13, -.03, 0); R.e("led_red", -.07, .03, .9001, .9004, -.082, -.079, 0)
        L.sheet(R, "steel", -.30, .25, -1.10, -.26, .72, .742, []); [R.e("steel", *a, .74, .86, *b, .002) for a, b in (((-.30, -.285), (-1.10, -.26)), ((.235, .25), (-1.10, -.26)), ((-.285, .235), (-1.10, -1.085)))]; R.e("hpl_dark", -.012, .006, .742, .80, -1.05, -.45, .003)
        R.e("hpl_white", .25, .62, .735, .76, -.42, .46, .003); R.e("hpl_white", .25, .61, 0, .735, .43, .46, .002); R.e("hpl_white", .25, .61, 0, .735, -.42, -.39, .002); R.e("powder_black", .27, .60, .62, .733, -.05, .38, .003); R.e("steel", .597, .602, .635, .72, -.04, .37, .001); R.cyl("chrome", (.602, .68, .165), (.606, .68, .165), .012, 16)
        R.box("steel", (.05, C - F, .05), (.585, (C - F) / 2, -.45), b=.004)
        # стойка с мелочью у начала ленты
        z0 = 1.115; R.e("powder_white", -.30, .25, 0, 1.36, z0, z0 + .012, .001); [R.e("powder_white", x - .008, x + .008, 0, 1.36, z0, z0 + .21, .002) for x in (-.292, .242)]; [R.e("powder_white", -.284, .234, y - .012, y, z0 + .012, z0 + .20 + .0, .001) for y in GL]; [R.e("plastic_white", -.284, .234, y - .026, y + .012, z0 + .20, z0 + .206, .001) for y in GL]
    R.item("товар у кассы %d" % (i + 1), "furn", False); B = {}; tg = []; ks = gum + ["choc1", "choc2", "spice", "energy", "choc3"]
    for j, y in enumerate(GL): t = []; hm = (GL[j + 1] if j + 1 < len(GL) else 1.50) - y - .03; c = [k for k in ks if G.height(k) < hm]; c = c[j * 2 % len(c):] + c[:j * 2 % len(c)]; G.fill(B, c[:4], -.28, .23, y, .20, .17, hm, rnd, tags=t, grp=(1, 3)); tg += [(k, x, y) for k, x in t]
    with L.at(R, f3(p, 0, 0, 1.127), 0): G.flush(R, B); [L.sign(R, "p_" + k, (min(max(x, -.25), .20), y - .007, .1942), 0, None, w=.05) for k, x, y in tg]
    if i == 0:
        R.item("покупки на ленте", "furn", False); B = {}; [G.put(B, k, f3(p, x, .8975, z), a, 0) for k, x, z, a in (("milk25", -.10, .32, .4), ("buck", .06, .42, -.3), ("tea1", -.08, .60, 1.2), ("stew", .08, .66, .2), ("chips2", -.05, .84, .1), ("water15", .10, .92, 0))]; G.flush(R, B)
    R.item("разделитель на ленте %d" % i, "furn", False); R.box("plastic_red", (.30, .04, .035), f3(p, -.02, .9175, .22 if i == 0 else .55), b=.006); L.sign(R, "belt", f3(p, -.02, .9175, .2375 if i == 0 else .5675), 0, None, w=.24)
    R.item("оборудование кассы %d" % (i + 1), "furn", False)
    with L.at(R, p, 0):
        with L.at(R, (.46, .76, -.27), -PI / 2 + PI + .35): R.box("powder_black", (.20, .012, .16), (0, .006, 0), b=.003); R.cyl("powder_black", (0, .01, -.02), (0, .30, -.02), .016, 14); R.box("plastic_black", (.36, .23, .022), (0, .36, .0), (-.12, 0, 0), .006); L.sign(R, "pos", (0, .361, .0125), 0, None) if 0 else scr_(R, "pos", (0, .36, 0), -.12, .0115)
        R.box("plastic_black", (.13, .018, .34), (.50, .769, .10), b=.004); [R.box("key", (.017, .008, .017), (.452 + a * .0215, .7815, -.045 + b * .0215), b=.002) for a in range(5) for b in range(14)]
        R.box("plastic_black", (.15, .12, .14), (.36, .82, .33), b=.012); R.box("paper", (.004, .07, .075), (.345, .905, .33), (0, 0, .18), 0); R.box("plastic_grey", (.10, .006, .10), (.365, .882, .33), b=.002)
        R.cyl("powder_black", (-.20, .895, -.215), (-.20, 1.10, -.215), .013, 14); R.cyl("powder_black", (-.20, .895, -.215), (-.20, .902, -.215), .045, 24)
        with L.at(R, (-.20, 1.13, -.215), -PI / 2 - .2): R.box("plastic_black", (.078, .19, .034), (0, .0, .0), (-.6, 0, 0), .009); scr_(R, "term", (0, 0, 0), -.6, .0172, .045); [kb_(R, a, b) for a in range(3) for b in range(4)]
        R.cyl("powder_black", (.21, .895, -.235), (.21, 1.42, -.235), .011, 12)
        with L.at(R, (.21, 1.46, -.235), -PI / 2): R.box("plastic_black", (.215, .13, .025), (0, 0, 0), b=.006); L.sign(R, "cust", (0, 0, .0122), 0, None, True) if 0 else scr_(R, "cust", (0, 0, 0), 0, .0125)
        for s in (0, 1):
            with L.at(R, (.585, F * 0 + 2.32, -.45 + (.034 if s else -.034)), 0 if s else PI): R.box("plastic_white", (.36, .22, .016), (0, 0, 0), b=.003); L.sign(R, "cash%d" % (i + 1), (0, 0, .0082), 0, None, True)
        R.tube("plastic_black", [(.46, .775, -.32), (.52, .772, -.38), (.575, .80, -.43)], .004, 6, bend=.02); R.tube("plastic_black", [(.36, .77, .40), (.56, .766, .415), (.59, .766, .1), (.59, .77, -.40)], .004, 6, bend=.03); R.tube("plastic_black", [(-.2, .899, -.235), (-.05, .8995, -.245), (.20, .8995, -.25), (.40, .764, -.36), (.56, .80, -.44)], .0035, 6, bend=.03)
        [R.box("film", (.17, .012, .30), (-.17, .75 + .0, -.85), b=.003)] if 0 else [R.box("plastic_white", (.17, .010 + .0, .30), (-.15, .749, -.88), b=.004), R.box("plastic_yellow", (.17, .008, .30), (.12, .748, -.88), b=.003)]
    R.item("стул кассира %d" % (i + 1), "furn")
    with L.at(R, f3(p, .93, 0, .06), -PI / 2 + .2):
        for a in range(5): c, s = math.cos(a * 2 * PI / 5), math.sin(a * 2 * PI / 5); R.tube("plastic_black", [(0, .085, 0), (c * .24, .062, s * .24)], .017, 8); R.cyl("plastic_black", (c * .24 - s * .012, .026, s * .24 + c * .012), (c * .24 + s * .012, .026, s * .24 - c * .012), .026, 14)
        R.cyl("steel", (0, .08, 0), (0, .46, 0), .022, 14); R.box("fabric_grey", (.44, .075, .42), (0, .50, 0), b=.03); R.tube("plastic_black", [(0, .47, -.10), (0, .47, -.25), (0, .75, -.26)], .016, 8, bend=.06); R.box("fabric_grey", (.40, .34, .05), (0, .85, -.235), (-.08, 0, 0), .022)
GL = (.30, .52, .74, .95, 1.15)
def scr_(R, key, p, tilt, dz, w=None):
    with L.at(R, p, rot(tilt)): L.SM = "signmk_tv"; L.sign(R, key, (0, 0 if key != "term" else .045, dz - .0005), 0, None, w=w); L.SM = "signmk"
def kb_(R, a, b):
    with L.at(R, (0, 0, 0), rot(-.6)): R.box("plastic_grey", (.014, .009, .004), ((a - 1) * .019, -.02 - b * .0145, .018), b=.001)
# ---- поддоны, вода, тележки, корзины
def pallet(R, p, ry=0.0):
    with L.at(R, p, ry):
        for z in (-.35, 0, .35):
            R.box("pal_wood", (1.2, .022, .10 if z else .145), (0, .011, z), b=.002); [R.box("pal_wood", (.145 if x == 0 else .10, .078, .10 if z else .145), (x, .061, z), b=.003) for x in (-.55, 0, .55)]
        for x in (-.5275, 0, .5275): R.box("pal_wood", (.145, .022, .80), (x, .111, 0), b=.002)
        for z, w in ((-.3275, .145), (-.19, .10), (0, .145), (.19, .10), (.3275, .145)): R.box("pal_wood", (1.2, .022, w), (0, .133, z), b=.002)
def stackw(R, p, ry, k, lay, rnd, vis):
    """Вода в упаковках по 6 на поддоне; vis — стороны, где бутылки подробные."""
    B = {}; r = G.width(k) / 2; h = G.height(k); nx, nz = 12, 8; sx, sz = 1.12 / nx, .76 / nz
    for l in range(lay):
        for i in range(nx):
            for j in range(nz):
                if l == lay - 1 and (i // 3 + j // 2 * 2) % 5 == 1: continue
                o = ("+z" in vis and j == nz - 1) or ("-z" in vis and j == 0) or ("+x" in vis and i == nx - 1) or ("-x" in vis and i == 0); top = l == lay - 1
                if not o and not top and l == 0: continue
                G.put(B, k, (-.56 + (i + .5) * sx, .1445 + l * (h + .004), -.38 + (j + .5) * sz), rnd.uniform(-.4, .4) + {"+z": 0, "-z": PI}.get(vis[0], 0), 0 if o else 1)
        if l: R.e("box_kraft", p[0] - .57, p[0] + .57, p[1] + .1445 + l * (h + .004) - .0035, p[1] + .1445 + l * (h + .004) - .0005, p[2] - .385, p[2] + .385, 0)
    with L.at(R, p, ry): G.flush(R, B)
def water(R, p, rnd):
    R.item("поддон вода"); pallet(R, p); R.item("вода на поддоне", "furn", False); stackw(R, p, 0, "water15", 3, rnd, ("-z", "+x")); R.item("ценник воды", "furn", False); x, y, z = p; [R.tube("steel", [(x + s * .27, y + .02, z + .432), (x + s * .27, y + 1.50, z + .432)], .008, 8) for s in (-1, 1)]; [R.box("steel", (.05, .012, .22), (x + s * .27, y + .006, z + .525), b=.003) for s in (-1, 1)]; R.box("powder_white", (.64, .88, .010), (x, y + 1.88, z + .432), b=.002); L.sign(R, "po_water", (x, y + 1.88, z + .4266), PI, None); L.sign(R, "po_sale", (x, y + 1.88, z + .4374), 0, None)
def water2(R, p, rnd):
    R.item("поддон напитки"); pallet(R, p); R.item("напитки на поддоне", "furn", False); stackw(R, p, 0, "water15g", 2, rnd, ("-z", "+x")); tagv(R, "p_water15g", (p[0], p[1] + .16, p[2] - .40), PI, 0) if 0 else L.sign(R, "p_water15g", (p[0], p[1] + .133, p[2] - .4005), PI, None, w=.10) if 0 else None
def cart(R, x, z, ry, first):
    """Тележка: клиновидная корзина из прутка, рама, четыре колеса, ручка."""
    with L.at(R, (x, F, z), ry):
        W = lambda m, a, b, r: R.tube(m, [a, b], r, 5 if r < .004 else 8); hz = lambda t: .28 - .055 * t; yb = lambda t: .47 + .10 * t; yt = lambda t: 1.0 - .10 * t; X_ = lambda t: -.42 + .86 * t        # t: 0 сзади, 1 спереди
        for s in (-1, 1):
            R.tube("chrome", [(X_(0), yt(0), s * hz(0)), (X_(1), yt(1), s * hz(1))], .0065, 8); R.tube("chrome", [(X_(0), yb(0), s * (hz(0) - .03)), (X_(1), yb(1), s * (hz(1) - .03))], .005, 8)
            for i in range(19): t = i / 18; W("chrome", (X_(t), yb(t), s * (hz(t) - .03)), (X_(t), yt(t), s * hz(t)), .0021)
            for v in (.2, .4, .6, .8): W("chrome", (X_(0), yb(0) + (yt(0) - yb(0)) * v, s * (hz(0) - .03 + .03 * v)), (X_(1), yb(1) + (yt(1) - yb(1)) * v, s * (hz(1) - .03 + .03 * v)), .0021)
            R.tube("chrome", [(X_(0) - .02, 1.02, s * .285), (X_(0) + .03, .42, s * .27), (X_(0) + .06, .17, s * .27), (.36, .135, s * .20)], .0125, 10, bend=.09); R.tube("chrome", [(X_(.12), .47, s * .24), (.12, .30, s * .235), (.33, .145, s * .205)], .010, 8, bend=.06)
            for wx, wz in ((-.33, .27), (.34, .20)): R.cyl("plastic_grey", (wx, .058, s * wz - .012), (wx, .058, s * wz + .012), .058, 20, b=.006); R.cyl("steel", (wx, .058, s * wz - .016), (wx, .058, s * wz + .016), .014, 12); R.box("galv", (.035, .085, .036), (wx + .004, .115, s * wz), b=.004)
        for i in range(9): q = -1 + 2 * i / 8; W("chrome", (X_(1), yb(1), q * (hz(1) - .03)), (X_(1), yt(1), q * hz(1)), .0021); W("chrome", (X_(0), yb(0), q * (hz(0) - .03)), (X_(1), yb(1), q * (hz(1) - .03)), .0021); W("chrome", (X_(.03), yb(0) + .05, q * (hz(0) - .03)), (X_(.03) + .0, yt(0) - .02, q * (hz(0) - .01)), .0021)
        for i in range(10): t = (i + .5) / 10; W("chrome", (X_(t), yb(t) - .003, -(hz(t) - .03)), (X_(t), yb(t) - .003, hz(t) - .03), .0021)
        for v in (0, .33, .66, 1): y = yb(1) + (yt(1) - yb(1)) * v; W("chrome", (X_(1), y, -(hz(1) - .03 + .03 * v)), (X_(1), y, hz(1) - .03 + .03 * v), .0021 if 0 < v < 1 else .0055)
        R.tube("plastic_green", [(X_(0) - .022, 1.022, -.292), (X_(0) - .022, 1.022, .292)], .0165, 14); R.tube("chrome", [(X_(0) + .01, .47, -.25), (X_(0) + .01, .47, .25)], .006, 8)
        R.box("plastic_green", (.012, .07, .16), (X_(1) + .008, .80, 0), b=.003); L.sign(R, "basket", (X_(1) + .0145, .80, 0), PI / 2, None, w=.13)
def carts(R, p, n):
    R.item("тележки ряд", "furn")
    for i in range(n): cart(R, p[0] + (0.0 if i else .0), p[2] - .62 + i * .235, PI / 2, i == n - 1)
    R.item("отбойник у тележек", "wall", False); [R.cyl("steel", (9.8, F + .25, z), (9.755, F + .25, z), .012, 10) for z in (p[2] - .9, p[2] + .0, p[2] + .9)]; R.tube("steel", [(9.755, F + .25, p[2] - 1.0), (9.755, F + .25, p[2] + 1.0)], .016, 10)
def baskets(R, p, rnd):
    R.item("корзины стопка")
    for i in range(9):
        with L.at(R, (p[0] + rnd.uniform(-.004, .004), p[1] + .02 + i * .062, p[2] + rnd.uniform(-.004, .004)), rnd.uniform(-.02, .02)):
            m = "plastic_green"; H = .225; hw = lambda y: .185 + .035 * y / H; hd = lambda y: .125 + .03 * y / H; R.box(m, (.37, .004, .25), (0, .002, 0), b=.001) if i == 0 or i == 8 else None
            for y in (.02, .075, .13, .18): [R.box(m, (hw(y) * 2, .016, .004), (0, y, s * hd(y)), b=.001) for s in (-1, 1)]; [R.box(m, (.004, .016, hd(y) * 2), (s * hw(y), y, 0), b=.001) for s in (-1, 1)]
            for s in (-1, 1):
                for q in np.linspace(-1, 1, 9): R.box(m, (.010, H, .004), (q * (hw(H / 2) - .006), H / 2, s * hd(H / 2)), (s * .132, 0, 0), .001)
                for q in np.linspace(-.8, .8, 5): R.box(m, (.004, H, .010), (s * hw(H / 2), H / 2, q * hd(H / 2)), (0, 0, -s * .154), .001)
                R.box(m, (hw(H) * 2 + .024, .014, .018), (0, H, s * (hd(H) + .004)), b=.005); R.box(m, (.018, .014, hd(H) * 2 + .008), (s * (hw(H) + .004), H, 0), b=.005)
            if i == 8: [R.tube("plastic_black", [(-.17, H + .004, s * .012), (-.14, H + .10, s * .10), (.14, H + .10, s * .10), (.17, H + .004, s * .012)], .006, 8, bend=.04) for s in (-1, 1)]
            else: [R.box("plastic_black", (.02, .012, .05), (s * (hw(H) + .002), H + .008, 0), b=.004) for s in (-1, 1)]
    with L.at(R, p, 0): R.box("steel", (.44, .02, .34), (0, .010, 0), b=.004)
def curtain(R, p, C):
    R.item("тепловая завеса", "wall", False); x, y, z = p; R.box("powder_white", (1.70, .19, .20), (x, y + .02, z + .115), b=.03); [R.box("plastic_grey", (1.5, .003, .014), (x, y - .0755, z + .06 + i * .024), b=.001) for i in range(5)]; [R.box("plastic_grey", (1.5, .006, .003), (x, y - .03 + i * .018, z + .2155), b=.001) for i in range(6)]; R.cyl("led_green", (x + .72, y - .055, z + .2145), (x + .72, y - .055, z + .2165), .004, 8); R.e("plastic_white", x + .80, x + .83, y + .115, C, z, z + .018, .002)
# ---- подсобка
def cbox(R, p, s, ry, lab=None, m="box_kraft"):
    """Короб гофрокартона: корпус, клапаны, лента, ярлык."""
    w, h, d = s
    with L.at(R, p, ry):
        R.box(m, (w, h, d), (0, h / 2, 0), b=.004); [R.box(m, (w - .004, .0022, d / 2 - .003), (0, h + .0009, q * d / 4), b=.0006) for q in (-1, 1)]; R.box("plastic_tray", (w + .001, .0008, .05), (0, h + .0022, 0), b=.0002); [R.box("plastic_tray", (.0008, .07, .05), (q * (w / 2 + .0002), h - .034, 0), b=.0002) for q in (-1, 1)]
        if lab: L.sign(R, lab, (-w * .18, h * .46, d / 2 + .0001), 0, None); L.sign(R, lab, (w * .18, h * .46, -d / 2 - .0001), PI, None)
def store(R, x0, z0, x1, z1, rnd, G_, S_):
    LB = ("lab1", "lab2", "lab3")
    def pal(nm, x, z, ry, s, nx, nz, ny, lab, miss=0):
        R.item("поддон " + nm); pallet(R, (x, F, z), ry); R.item("короба " + nm, "furn", False); k = 0
        for l in range(ny):
            for i in range(nx):
                for j in range(nz):
                    k += 1
                    if l == ny - 1 and k % 3 < miss: continue
                    A = rot(0, ry, 0) @ V(-nx * s[0] / 2 + (i + .5) * s[0], 0, -nz * s[2] / 2 + (j + .5) * s[2]); cbox(R, (x + A[0], F + .1443 + l * (s[1] + .003), z + A[2]), (s[0] - .008, s[1], s[2] - .008), ry + rnd.uniform(-.012, .012), lab)
    pal("крупа", 3.25, 6.25, 0, (.39, .26, .39), 3, 2, 4, "lab1", 1); pal("консервы", 4.45, 6.25 + .0, PI / 2, (.30, .20, .39), 4, 2, 5, "lab2", 2) if 0 else pal("консервы", 3.25, 5.15, 0, (.30, .20, .39), 4, 2, 4, "lab2", 2)
    # рохля с поддоном воды
    R.item("поддон у ворот"); pallet(R, (7.75, F + .075, 6.0), PI / 2); R.item("вода в подсобке", "furn", False); B = {}
    with L.at(R, (7.75, F + .075, 6.0), PI / 2):
        for i in range(4):
            for j in range(3): cbox(R, (-.45 + i * .30, .1443, -.26 + j * .26), (.29, .33, .25), 0, None)
    R.item("рохля")
    with L.at(R, (7.75, F, 6.0), PI / 2):         # вилы вдоль местной x, рукоять со стороны +x
        for s in (-1, 1): R.box("paint_red", (1.15, .050, .16), (-.02, .053, s * .195), b=.012); R.cyl("plastic_black", (-.50, .030, s * .195 - .05), (-.50, .030, s * .195 + .05), .030, 16)
        R.box("paint_red", (.10, .10, .56), (.665, .115, 0), b=.015); R.box("paint_red", (.16, .32, .20), (.70, .26, 0), b=.03); R.cyl("steel", (.74, .30, 0), (.74, .46, 0), .028, 18); [R.cyl("plastic_black", (.76, .09, s * .075 - .025), (.76, .09, s * .075 + .025), .09, 24, b=.008) for s in (-1, 1)]; R.box("steel", (.05, .06, .22), (.76, .12, 0), b=.004)
        R.tube("paint_red", [(.76, .20, 0), (.80, .42, 0), (.97, 1.10, 0)], .019, 12, bend=.06); R.tube("plastic_black", [(.97, 1.10, 0), (.955, 1.12, -.12), (.98, 1.24, -.15), (.99, 1.26, 0), (.98, 1.24, .15), (.955, 1.12, .12), (.97, 1.10, 0)], .014, 10, bend=.05); R.box("steel", (.012, .09, .012), (.985, 1.18, .035), b=.002)
    # полка с коробами вдоль перегородки
    R.item("полка складская"); a, b, z = 4.55, 7.95, z0 + .02; [R.e("powder_grey", x - .02, x + .02, F, F + 2.05, q, q + .04, .002) for x in (a + .02, (a + b) / 2, b - .02) for q in (z, z + .41)]
    for y in (.12, .62, 1.12, 1.62, 2.02): R.e("powder_grey", a, b, F + y - .03, F + y, z, z + .45, .002)
    R.item("короба на полке", "furn", False)
    for y, hm in ((.12, .44), (.62, .44), (1.12, .44), (1.62, .34), (2.02, .5)):
        x = a + .05
        while x < b - .36:
            w = rnd.uniform(.28, .44); h = min(rnd.uniform(.18, .40), hm); d = rnd.uniform(.30, .40)
            if x < (a + b) / 2 < x + w + .02 and 0: x += .05
            if rnd.random() < .84: cbox(R, (x + w / 2, F + y + .0005, z + .22), (w, h, d), rnd.uniform(-.04, .04), rnd.choice(LB))
            x += w + rnd.uniform(.02, .10)
        L.sign(R, "rack", (a + .5, F + y - .015, z + .4502), 0, None, w=.05)
    R.item("щит электрический", "wall"); xx = x1; R.box("powder_grey", (.14, .62, .46), (xx - .0705, F + 1.5, 5.6), b=.006); R.box("powder_grey", (.004, .57, .41), (xx - .1425, F + 1.5, 5.6), b=.002); R.cyl("chrome", (xx - .1445, F + 1.5, 5.44), (xx - .152, F + 1.5, 5.44), .012, 16); L.sign(R, "volt", (xx - .1447, F + 1.62, 5.6), -PI / 2, None, w=.11); [R.e("plastic_white", xx - .03, xx - .0005, F + 1.811, C, 5.5 + i * .05, 5.53 + i * .05, .002) for i in range(3)]
    R.item("инвентарь уборочный", "furn", False); xw = x1 - .10
    for i, m in enumerate(("plastic_blue", "plastic_green")): zz = 4.55 + i * .18; R.tube(m, [(xw - .12, F + .07, zz), (xw + .085, F + 1.42, zz)], .0125, 10); R.box("brush", (.09, .05, .28 if i else .24), (xw - .125, F + .026, zz), b=.006)
    R.lathe("plastic_blue", [(0, .004), (.125, 0), (.13, .006), (.155, .27), (.163, .275), (.160, .28), (.15, .275), (.125, .01), (0, .01)], (xw - .15, F, 4.98), 30); R.tube("steel", [(xw - .15, F + .27, 4.825), (xw - .21, F + .34, 4.84), (xw - .25, F + .30, 4.98), (xw - .21, F + .34, 5.12), (xw - .15, F + .27, 5.135)], .0025, 6, bend=.05)
    R.item("огнетушитель подсобки", "furn", False); L.ext(R, 5.0 - .12, 6.6, PI, "огнетушитель ОП-5 подсобка"); R.item("лоток кабельный", "wall", False); L.tub(R, "galv", x0 + .1, x1 - .05, C - .32, C - .27, z1 - .14, z1 - .0005, .002); [R.box("galv", (.03, .005, .15), (q, C - .3228, z1 - .0755), b=.001) for q in np.linspace(x0 + .4, x1 - .4, 7)]; [R.tube(m, [(x0 + .12, C - .309, z1 - .115 + i * .022), (x1 - .07, C - .309, z1 - .115 + i * .022)], .007, 6) for i, m in enumerate(("plastic_black", "plastic_grey", "plastic_black", "plastic_orange"))]
    R.item("табличка пожарная подсобки", "wall", False); L.sign(R, "f04", (4.88, F + 1.6, z1), PI, None)
