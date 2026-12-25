"""Супермаркет «Шаңырақ маркет» (20 × 14 м): торговый зал, кассы, холодильники, прилавок, овощи, хлеб, подсобка. Оси: вход со стороны −z, x — восток.
Собирается rm_bake.py / rm_pack.py. Товар — rm_market_goods.py, таблички — rm_signs_market.py, оборудование — rm_market_kit.py."""
import os, math, random, pickle, json
import numpy as np
from rlib import *
import rm_lib as L, rm_mats, rm_market_goods as G
from rm_market_kit import *
import rm_market_kit as Q
from rm_canteen import retouch
F = 0.36; C = 3.46; X0, X1, Z0, Z1 = -9.8, 9.8, -6.8, 6.8; PX, PZ = 2.4, 3.66      # подсобка: x > PX, z > PZ
VF = (-9.5, 3.7, F + 0.12, 3.10); DF = (4.4, 6.4, F, F + 2.30); TF = (4.4, 6.4, F + 2.42, 3.10); DB = (5.2, 6.8, F, F + 2.15); DI = (8.45, 9.35, F, F + 2.06)
GX = (-6.9, -4.6, -2.3, 0.0); GZ = (-0.7, 4.3); LAMPS = []
def wallz(sg): return 0.0
def shell(R):
    m = 0.045
    R.item("пол зала", "arch"); R.e("floor_hall", X0 - m, X1 + m, F - 0.03, F, Z0 - m, PZ - 0.05, 0); R.e("floor_hall", X0 - m, PX - 0.05, F - 0.03, F, PZ - 0.05, Z1 + m, 0); R.item("пол подсобки", "arch"); R.e("floor_kit", PX - 0.05, X1 + m, F - 0.03, F, PZ - 0.05, Z1 + m, 0)
    R.item("стены", "arch"); R.wall("paint_white", 'x', Z0 - m, Z0, X0 - m, X1 + m, F, C, [VF, DF, TF]); R.wall("paint_white", 'x', Z1, Z1 + m, X0 - m, PX, F, C); R.wall("paint_kit", 'x', Z1, Z1 + m, PX, X1 + m, F, C, [DB]); R.wall("paint_white", 'z', X0 - m, X0, Z0, Z1, F, C); R.wall("paint_white", 'z', X1, X1 + m, Z0, PZ, F, C); R.wall("paint_kit", 'z', X1, X1 + m, PZ, Z1, F, C)
    L.part(R, 'x', PZ - 0.06, PZ + 0.06, PX - 0.06, X1, F, C, "paint_white", "paint_kit", [DI]); L.part(R, 'z', PX - 0.06, PX + 0.06, PZ + 0.06, Z1, F, C, "paint_white", "paint_kit")
    R.item("плинтус", "wall"); 
    for a in (('x', Z0, 1, X0, X1, [DF[:2], VF[:2]]), ('x', Z1, -1, X0, PX - 0.06, []), ('z', X0, 1, Z0, Z1, []), ('z', X1, -1, Z0, PZ - 0.06, []), ('x', PZ - 0.06, -1, PX, X1, [(DI[0] - 0.06, DI[1] + 0.06)]), ('z', PX - 0.06, -1, PZ, Z1, [])): L.skirt(R, "alu", a[0], a[1], a[2], a[3], a[4], F, a[5], 0.07, 0.009)
    R.item("откосы витража", "wall")
    for (u0, u1, v0, v1) in (VF, TF, DF):
        for q in ((u0, u0 + 0.004, v0, v1), (u1 - 0.004, u1, v0, v1), (u0, u1, v1 - 0.004, v1)) + (((u0, u1, v0, v0 + 0.004),) if v0 > F + 0.01 else ()): R.e("alu_dark", *q, Z0 - 0.05, Z0 + 0.004, 0)
    R.e("alu_dark", VF[0] - 0.03, VF[1] + 0.03, VF[2] - 0.03, VF[2], Z0 - 0.02, Z0 + 0.10, 0.002)
    for (u0, u1, v0, v1), z, sg in ((DF, Z0, 1), (DB, Z1, -1)): R.item("наличники входа %.0f" % z, "wall"); [R.e("alu_dark", a, b, c, d, *sorted((z, z + sg * 0.012)), 0.002) for a, b, c, d in ((u0 - 0.05, u0, v0, v1), (u1, u1 + 0.05, v0, v1), (u0 - 0.05, u1 + 0.05, v1, v1 + 0.05))]
    L.casing(R, 'x', [(PZ - 0.06, -1), (PZ + 0.06, 1)], *DI[:2], F, DI[3], "powder_grey", 0.055)
    R.item("дверная коробка подсобки", "wall"); [R.e("powder_grey", a, b, c, d, PZ - 0.06, PZ + 0.06, 0.001) for a, b, c, d in ((DI[0], DI[0] + 0.03, F, DI[3]), (DI[1] - 0.03, DI[1], F, DI[3]), (DI[0], DI[1], DI[3] - 0.03, DI[3]))]
    # потолки: зал — Г-образный, плиты 600 с щелями под линии света
    L.grid_ceil(R, X0, X1, Z0, PZ - 0.06, C, X0 + 0.2, Z0 + 0.1, "зала"); L.grid_ceil(R, X0, PX - 0.06, PZ - 0.06, Z1, C, X0 + 0.2, Z0 + 0.1, "зала дальнего"); R.item("потолок подсобки", "arch"); R.e("paint_ceil", PX, X1, C, C + 0.02, PZ, Z1, 0)
    # фриз над холодильниками и прилавком
    R.item("фриз зала", "wall", False); R.e("hpl_mk", X0, PX - 0.06, F + 2.18, F + 2.72, Z1 - 0.10, Z1 - 0.0005, 0.003); R.e("hpl_mk", PX + 0.3, 8.2, F + 2.18, F + 2.72, PZ - 0.14, PZ - 0.0605, 0.003); R.e("hpl_mk", X1 - 0.08, X1 - 0.0005, F + 2.18, F + 2.72, -2.1, 1.3, 0.003); R.e("hpl_mk", X0 + 0.0005, X0 + 0.08, F + 2.18, F + 2.72, -5.9, 4.7, 0.003)
    for p, k, ry in (((-7.2, F + 2.45, Z1 - 0.10), "d_milk", math.pi), ((-2.2, F + 2.45, Z1 - 0.10), "d_cold", math.pi), ((5.4, F + 2.45, PZ - 0.14), "d_meat", math.pi), ((X1 - 0.08, F + 2.45, -0.4), "d_bread", -math.pi / 2), ((X0 + 0.08, F + 2.45, -4.0), "d_veg", math.pi / 2)): L.sign(R, k, p, ry, None)
def lights(R):
    def bar(x, z, ax, le=1.2, m="lamp_mk"):
        R.item("светильник линейный %.2f %.2f" % (x, z), "ceil", False); w = (le / 2, 0.075) if ax == 'x' else (0.075, le / 2); y = C - 0.0045; R.e("powder_white", x - w[0], x + w[0], y - 0.042, y, z - w[1], z + w[1], 0.003); q = [v - 0.007 for v in w]; R.e(m, x - q[0], x + q[0], y - 0.0445, y - 0.0425, z - q[1], z + q[1], 0)
    n = 0
    for x in (-8.15, -5.75, -3.45, -1.15, 1.25):
        for k in range(5): bar(x, -0.55 + k * 1.24, 'z'); n += 1; (LAMPS.append((x, C - 0.05, -0.55 + k * 1.24)) if k % 2 == 0 else None)
    for z in (-6.0, -3.4):
        for k in range(14): x = -8.7 + k * 1.24; bar(x, z, 'x'); (LAMPS.append((x, C - 0.05, z)) if k % 4 == 1 else None)
    for x in (4.2, 6.7, 8.9):
        for k in range(3): bar(x, -1.75 + k * 1.24, 'z'); (LAMPS.append((x, C - 0.05, -0.5)) if k == 1 else None)
    for x in (4.0, 8.2): L.lamp600(R, x, 5.2, C, LAMPS)
    for x, z in ((-7.6, -4.7), (0.9, -4.7), (-6.9, 5.75), (5.5, -0.4)): L.cassette(R, X0 + 0.5 + 0.6 * round((x - X0 - 0.5) / 0.6), Z0 + 0.4 + 0.6 * round((z - Z0 - 0.4) / 0.6), C)
    for x, z in ((-8.7, -1.9), (-3.3, -1.9), (3.3, -1.9), (7.5, -4.6), (-1.5, 5.8)): L.diffuser(R, X0 + 0.5 + 0.6 * round((x - X0 - 0.5) / 0.6), Z0 + 0.4 + 0.6 * round((z - Z0 - 0.4) / 0.6), C)
    for x, z in ((-7.0, -1.9), (-2.6, -4.6), (3.0, 0.7), (6.0, 5.2)): L.detector(R, x, z, C - 0.0035)
    for x, z in ((-4.4, -4.6), (5.3, -2.4)): L.speaker(R, x, z, C - 0.0035)
    for x, z in ((-9.2, -6.2), (-9.2, 5.6), (1.9, 3.2), (3.4, -5.3), (9.3, -2.8)): L.dome(R, x, z, C)
def build(ph, sg):
    S = pickle.load(open(os.path.dirname(os.path.abspath(ph)) + "/work/scans.pkl", "rb")); G.load(os.path.dirname(os.path.abspath(ph)) + "/goods/goods.json"); L.FL = F; L.SG = sg; L.SM = "signmk"; Q.F = F; Q.C = C; Q.S = S; R = Room(); rnd = random.Random(11); PI = math.pi
    shell(R); lights(R)
    # --- стеллажи зала
    T = {"std": (.16, .50, .82, 1.13, 1.44), "tall": (.16, .55, .94, 1.33), "can": (.16, .45, .73, 1.00, 1.26, 1.50), "snack": (.16, .50, .83, 1.17, 1.48)}
    A = {(0, -1): ("home", "std"), (0, 1): ("tea", "std"), (1, -1): ("sweet", "snack"), (1, 1): ("grain", "std"), (2, -1): ("pasta", "snack"), (2, 1): ("can", "can"), (3, -1): ("oil", "std"), (3, 1): ("drink", "tall")}
    K = {g: [k for k, s in G.K.S.items() if s["gr"] == g] for g in ("home", "tea", "sweet", "grain", "pasta", "can", "oil", "drink", "water", "milk", "froz", "gum")}; K["pasta"] = K["pasta"] + ["semol", "oats", "flour2"]; K["oil"] = K["oil"] + ["jam", "honey", "pickle", "tomj", "sugar", "salt"]; K["drink"] = [k for k in K["drink"] if G.K.S[k]["t"] in ("pet", "tetra", "slim")] + K["water"]; K["tea"] = K["tea"] + ["choc1", "choc2", "choc3", "cook2", "candy"]
    ENDS = (("powder", "bleach", "tp"), ("chips1", "chips2", "chips3"), ("pasta1", "tomp", "pasta3"), ("cola", "kvas", "lemo"))
    for i, x in enumerate(GX):
        gondola(R, "стеллаж %d" % (i + 1), x, *GZ, {s: T[A[(i, s)][1]] for s in (-1, 1)})
        for s in (-1, 1):
            g, t = A[(i, s)]; ks = K[g][:]; rnd.shuffle(ks)
            for m in range(5): goods(R, "товар ряд %d%s %d" % (i + 1, "ЛП"[s > 0], m + 1), (x + s * .02, F, GZ[0] + .5 + m), s * PI / 2, .965, T[t], .40, .355, ks[m * 5:] + ks[:m * 5], rnd, 1.80)
        endcap(R, "стеллаж торцевой %d" % (i + 1), (x, F, GZ[0] - .01), PI, ENDS[i], rnd)
        hang(R, ("d_tea", "d_grain", "d_can", "d_drink")[i], x + 1.15 if i < 3 else 1.25, -0.95)
    hang(R, "d_home", -8.15, -0.95)
    wallrack(R, "стеллаж настенный", (X0, F, 1.6), PI / 2, 6, (.16, .52, .86, 1.18, 1.48, 1.78)); ks = K["home"][:]
    for m in range(6): rnd.shuffle(ks); goods(R, "товар у стены %d" % m, (X0 + .03, F, 1.6 + (2.5 - m)), PI / 2, .965, (.16, .52, .86, 1.18, 1.48, 1.78), .46, .40, ks, rnd, 2.12)
    # --- холодильники
    M1 = [k for k in K["milk"] if G.K.S[k]["t"] in ("gable", "pet", "cup")]; M2 = [k for k in K["milk"] if k not in M1] + ["yog1", "yog2", "yog3", "sourc"]; DR = ["cola05", "water05", "energy", "energy2", "cola", "oran", "lemo", "kvas", "water15", "juice1", "juice2", "juice3"]
    for i, ks in enumerate((M1, M2, DR, DR[::-1])): cooler(R, "холодильник %d" % (i + 1), (-8.4 + i * 2.55, F, Z1 - 0.03), PI, 2.5, ks, rnd, C)
    # --- прилавок, лари, хлеб, овощи, кассы
    meat(R, 5.6, 1.55, 4.0, rnd, PZ - 0.06); freezer(R, "ларь морозильный 1", (2.0, F, -0.05), 0.0, ("pelm", "mant", "vegf"), rnd); freezer(R, "ларь морозильный 2", (2.0, F, 1.55), 0.0, ("icecr", "vegf", "pelm"), rnd)
    bread(R, (X1, F, -0.4), -PI / 2, 3.0, rnd); vegwall(R, (X0, F, -4.0), PI / 2, 3.6, rnd); vegisle(R, (-6.4, F, -4.15), rnd); scales(R, (-4.75, F, -5.9), rnd)
    for i, x in enumerate((-0.6, 1.9)): checkout(R, "касса %d" % (i + 1), (x, F, -3.9), i, rnd, K["gum"], C)
    water(R, (-3.15, F, -4.5), rnd); water2(R, (1.35, F, 6.25), rnd)
    carts(R, (X1 - 0.36, F, -3.15), 5); baskets(R, (3.95, F, -6.25), rnd)
    # --- вход и стены
    curtain(R, (5.4, F + 2.52, Z0), C); R.item("решётка грязезащитная", "arch"); L.sheet(R, "alu", 4.45, 6.35, Z0 + 0.12, Z0 + 1.42, F, F + 0.006, [(4.48, 6.32, Z0 + 0.15, Z0 + 1.39)], 0); R.e("carpet", 4.48, 6.32, F, F + 0.004, Z0 + 0.15, Z0 + 1.39, 0); [R.e("alu", 4.48, 6.32, F + 0.003, F + 0.0062, Z0 + 0.17 + i * 0.05, Z0 + 0.182 + i * 0.05, 0) for i in range(25)]
    W = lambda k, p, ry, fr="alu", **q: (R.item("табличка " + k + " %.1f" % p[0], "wall", False), L.sign(R, k, p, ry, fr, **q))
    W("exit", (5.4, F + 2.93, Z0), 0, "plastic_white", lit=True); W("camera", (7.0, F + 1.62, Z0), 0, None); W("rules", (7.65, F + 1.55, Z0), 0); W("po_tea", (8.75, F + 1.62, Z0 + 0.0), 0); W("evac", (X1, F + 1.6, 1.62), -PI / 2); W("po_sale", (X1, F + 1.55, -3.6), -PI / 2); W("po_fruit", (X1, F + 1.55, -2.65), -PI / 2); W("f04", (7.95, F + 1.75, PZ - 0.06), PI, None); W("staff", (8.9, F + 2.16, PZ - 0.06), PI, None); W("exit", (6.0, F + 2.35, Z1), PI, "plastic_white", lit=True); W("po_water", (-8.8, F + 1.72, Z0 + 0.0), 0) if 0 else None
    L.ext(R, 7.95, PZ - 0.2, PI)
    R.item("розетки под банкоматы", "wall", False); [L.socket(R, (X1, F + 0.32, z), -PI / 2, 2) for z in (-6.0, -5.4, -4.8)]; R.e("plastic_white", X1 - 0.022, X1, F + 0.38, C, -5.42, -5.38, 0.002)
    R.item("выключатели", "wall", False); L.socket(R, (8.25, F + 1.05, PZ - 0.06), PI, 2, True); L.socket(R, (8.25, F + 1.05, PZ + 0.06), 0, 1, True); L.socket(R, (6.75, F + 1.5, Z0), 0, 1, True)
    store(R, PX, PZ + 0.06, X1, Z1, rnd, G, S); return R.done(), Room().done(), LAMPS
def blockers():
    B = Room(); B.item("козырёк и двери", "arch"); B.e("powder_grey", -10, 10, 3.30, 3.50, -8.4, -7.0, 0); B.e("powder_grey", DB[0], DB[1], F, DB[3], Z1 + 0.05, Z1 + 0.10, 0); [B.e("alu_dark", x - 0.03, x + 0.03, VF[2], VF[3], -6.95, -6.87, 0) for x in np.linspace(VF[0], VF[1], 7)]; return B.done()
_p = lambda o: (((o[0] + o[1]) / 2, (o[2] + o[3]) / 2, Z0 - 0.045), (0, 0, 1), o[1] - o[0], o[3] - o[2])
PORTALS = [_p(VF), _p(DF), _p(TF)]
def inside(p): return X0 - 0.044 < p[0] < X1 + 0.044 and F - 0.002 < p[1] < C + 0.002 and Z0 - 0.052 < p[2] < Z1 + 0.044
def zone(p): return (2 if p[0] > PX else 1) if p[2] > PZ else 0
def zonev(p): return np.where(p[:, 2] > PZ, np.where(p[:, 0] > PX, 2, 1), 0)
ZONES = [dict(name="зал", box=[X0, F, Z0, X1, C, PZ]), dict(name="зал дальний", box=[X0, F, PZ, PX, C, Z1]), dict(name="подсобка", closed=True, box=[PX, F, PZ, X1, C, Z1])]
COLBOX = ("стеллаж", "холодильник", "прилавок", "ларь", "касса", "овощи", "хлеб", "поддон", "тележк", "корзины", "рохля", "полка", "весы")
LEVELS = [("магазин", F, (X0, X1, Z0, Z1), {"вход": (5.4, -6.0), "касса 1": (-1.5, -3.6), "касса 2": (1.05, -3.6), "овощи": (-8.2, -4.0), "ряд 1": (-8.1, 2), "ряд 2": (-5.75, 2), "ряд 3": (-3.45, 2), "ряд 4": (-1.15, 2), "ряд 5": (1.0, 2), "молоко": (-8, 5.4), "напитки": (-1, 5.4), "прилавок": (5.6, 1.0), "хлеб": (8.6, -0.5), "дверь подсобки": (8.9, 3.0), "подсобка": (8.9, 4.4), "банкоматы": (8.2, -5.4)}, [])]
