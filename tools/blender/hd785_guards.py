"""Komatsu HD785-7 — щитки, крылья и капот (22.12.2026): крылья M3210-016001/002, лампы весоизмерения E0820-004001/002, рубильник массы
W3132-009001/004, капот M3141-005001, боковины моторного отсека M3142-003001/002, ступени на рычагах подвески J3220-101004/101013,
защита поддона M3810-001001.

Замеры — docs/measure/exterior_guards.md: боковые фото IMG_1619 (R.H.) и IMG_1621 (L.H.) камерами c19 / c21 (ошибка 5…7 пкс ≈ 0,05 м),
IMG_1591, IMG_1612; размеры панелей — изометрия рис. 663 (219 пкс/м), 664, 665 (262 пкс/м), 675, 677 (284 пкс/м).
Оси машины: x — влево (+), y — вверх, z — вперёд.
"""
import math
import os
import sys

import bmesh
from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_ext_lib as X  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_frame as F  # noqa: E402
from hd785_ext_lib import EX, EY, EZ, circ, path2, perf, rect, rpoly  # noqa: E402
from hd785_frame import _bl  # noqa: E402

GFL, GFR, GPR, GPL = "M3210-016001", "M3210-016002", "E0820-004001", "E0820-004002"
GSW, GSG, GHD = "W3132-009001", "W3132-009004", "M3141-005001"
GCR, GCL, GSL, GSR, GUG = "M3142-003001", "M3142-003002", "J3220-101004", "J3220-101013", "M3810-001001"


def face(bm, pts, t, side, holes=(), rc=0.006, r=0.001):
    """Плоский лист по контуру pts (точки машины, лежат в одной плоскости), толщина t в сторону side, отверстия holes [(точка, радиус)]."""
    p = [V(q) for q in pts]; o = p[0]; eu = (p[1] - p[0]).normalized(); n = V((0, 0, 0))
    for i in range(1, len(p) - 1):
        n += (p[i] - o).cross(p[i + 1] - o)
    n.normalize()
    if n.dot(V(side)) < 0:
        n = -n
    ev = n.cross(eu); uv = [((q - o).dot(eu), (q - o).dot(ev)) for q in p]
    if X.area(uv) < 0:
        uv = uv[::-1]; rcl = rc[::-1] if isinstance(rc, (list, tuple)) else rc
    else:
        rcl = rc
    hs = []
    for q, ra in holes:
        d = V(q) - o; hs.append(circ(d.dot(eu), d.dot(ev), ra, 14))
    X.plate(bm, o, eu, ev, n, rpoly(uv, rcl, 4), t, hs, r=r); return n


def hexb(coll, M, fig, L, p, a, d=0.012, w="01643-31232"):
    return X.bolt(coll, M, fig, "01010-81%d%02d" % (2 if d > 0.011 else 0, round(L * 1000)), w if d > 0.011 else "01643-31032", d, L, p, a)


def sheet(coll, M, tag, pn, fig, prof, x0, x1, t=0.0032, mat="ext_black", holes=(), rad=0.008, rc=0.004):
    """Лист, гнутый по линии prof [(z, y)], шириной x0…x1; holes — [(s, x, r)] по развёртке."""
    bm = bmesh.new(); Q = path2(prof, rad, 4); S = Q[-1][0]
    X.bent(bm, rpoly(rect(0, x0, S, x1), rc, 3), [circ(s, x, ra, 12) for s, x, ra in holes], t, Q, lambda a, b, v: V((v, b, a)), r=0.0008)
    return X.obj(coll, M, tag, pn, fig, bm, mat), S


# ================================================================ крылья за передними колёсами M3210
FX0, FXT, FX1 = 1.150, 1.360, 2.630                                   # внутренний край полки низа и верха, наружный край (рис. 675: 1,48 и 1,27 м)
FTF, FTR, FLO = (1.800, 3.040), (1.600, 3.040), (1.030, 2.075)        # верх спереди, верх сзади, низ (z, y) — среднее по двум фото
FLAP = (0.945, 0.985)                                                 # низ резины y, z (IMG_1619: 0,92…0,99; IMG_1621: 0,90…0,97)


def fender(coll, M, s):
    fig = GFL if s > 0 else GFR; out = []; sx = lambda x: s * x; t = 0.0045; dn = 0.052
    a = V((0, FLO[1] - FTR[1], FLO[0] - FTR[0])); L = a.length; a.normalize(); nb = V((0, a.z, -a.y))       # вдоль ската вниз, нормаль ската
    if nb.z < 0:
        nb = -nb                                                      # к колесу (вперёд-вниз)
    bm = bmesh.new()
    # верхняя полка, скат, нижняя полка с болтами
    zr, yr = FTR; zf, yf = FTF; zl, yl = FLO
    face(bm, [(sx(FXT), yf, zf), (sx(FX1), yf, zf), (sx(FX1), yr, zr), (sx(FXT), yr, zr)], t, (0, -1, 0), [((sx(x), yf, zf - 0.075), 0.007) for x in (1.45, 1.75, 2.30, 2.55)])
    face(bm, [(sx(FXT), yr, zr), (sx(FX1), yr, zr), (sx(FX1), yl, zl), (sx(FX0), yl, zl), (sx(FX0), yl + 0.045, zl + 0.045 * (zr - zl) / (yr - yl))], t, nb, [((sx(2.22), 2.62, zl + (2.62 - yl) * (zr - zl) / (yr - yl)), 0.026)])
    xb = [FX0 + 0.035 + k * (FX1 - FX0 - 0.07) / 8 for k in range(9)]
    face(bm, [(sx(FX0), yl, zl), (sx(FX1), yl, zl), (sx(FX1), yl - dn, zl), (sx(FX0), yl - dn, zl)], t, (0, 0, 1), [((sx(x), yl - 0.028, zl), 0.007) for x in xb])
    # передняя кромка полки и рёбра: наружное, среднее, внутреннее
    face(bm, [(sx(FXT), yf, zf), (sx(FX1), yf, zf), (sx(FX1), yf - 0.045, zf), (sx(FXT), yf - 0.045, zf)], t, (0, 0, -1))
    rib = [(yf - t, zf - t), (yr - t, zr + 0.002), (yl + 0.004, zl + t + 0.003), (yl - 0.012, zl + 0.012), (2.900, 1.760), (2.925, zf - t)]
    for x, d in ((FX1, -1), (1.950, -1), (FXT, 1)):
        face(bm, [(sx(x), y, z) for y, z in rib], t, (s * d, 0, 0), rc=[0.0, 0.0, 0.004, 0.01, 0.12, 0.006])
    out.append(X.obj(coll, M, "fender", "561-54-8A511" if s > 0 else "561-54-8A171", fig, bm, "ext_black"))
    # резина 561-54-87410 / 87420, планка 561-54-61541, 9 болтов М12×30 с гайками, приваренными к полке
    bm = bmesh.new(); Q = path2([(zl - 0.0002, yl - 0.004), (zl - 0.002, yl - 0.30), (FLAP[1], FLAP[0])], [0.8], 8); S = Q[-1][0]; tr = 0.008
    X.bent(bm, rpoly(rect(0, FX0 + 0.004, S, FX1 - 0.004), 0.012, 4), [circ(0.024, x, 0.007, 12) for x in xb], tr, Q, lambda p, q, v: V((sx(v), q, p - tr if False else p)), r=0.002)
    fl = X.obj(coll, M, "fender_flap", "561-54-87410" if s > 0 else "561-54-87420", fig, bm, "ext_rubber", 1200.0); out.append(fl)
    zs = [(-v.co.y, v.co.x) for v in fl.data.vertices if v.co.z > yl - 0.06]; zb = min(z for z, _ in zs)     # тыльная плоскость резины у планки
    bm = bmesh.new(); face(bm, [(sx(FX0 + 0.006), yl - 0.006, zb), (sx(FX1 - 0.006), yl - 0.006, zb), (sx(FX1 - 0.006), yl - 0.048, zb), (sx(FX0 + 0.006), yl - 0.048, zb)], 0.0045, (0, 0, -1), [((sx(x), yl - 0.028, zb), 0.007) for x in xb], rc=0.004)
    out.append(X.obj(coll, M, "fender_strip", "561-54-61541", fig, bm, "ext_black"))
    bm = bmesh.new()
    for x in xb:
        out += X.bolt(coll, M, fig, "01010-81230", "01643-31232", 0.012, 0.030, (sx(x), yl - 0.028, zb - 0.0045), -EZ); FST.nut(bm, V((sx(x), yl - 0.028, zl + t)), EZ, 0.012, 0.010, conv=_bl)
    out.append(X.obj(coll, M, "fender_weld_nuts", "561-54-8A511" if s > 0 else "561-54-8A171", fig, bm, "ext_black"))
    # кожух фары 561-86-8A990 (клин у наружного нижнего угла) и фара 562-06-3A330
    lp = lambda d, h: V((0, yl, zl)) - a * d - nb * h                 # d — вверх по скату от низа, h — от ската назад
    x0, x1 = 2.375, FX1 - 0.004; bm = bmesh.new(); ap, tp, lo = lp(0.115, 0.205), lp(0.315, 0.0004), lp(0.045, 0.0004); tk = 0.003
    P = lambda x, q: V((sx(x), q.y, q.z))
    for x, d in ((x0, 1), (x1, -1)):
        face(bm, [P(x, lo), P(x, tp), P(x, ap)], tk, (s * d, 0, 0), [(P(x, (lo + tp + ap * 1.2) / 3.2), 0.0125)], rc=0.006)
    dd = 0.001; face(bm, [P(x0 + tk, tp), P(x1 - tk, tp), P(x1 - tk, ap), P(x0 + tk, ap)], tk, lo - tp, rc=0.001)
    for u0, u1 in ((x0 - 0.028, x0), (x0 + tk, x1 - tk)):             # отбортовки к скату
        q0, q1 = (lp(0.075, dd), lp(0.285, dd)) if u0 < x0 else (lp(0.258, dd), lp(0.285, dd)); face(bm, [P(u0, q0), P(u1, q0), P(u1, q1), P(u0, q1)], tk, -nb, rc=0.002)
    cv = X.obj(coll, M, "fender_lamp_cover", "561-86-8A990", fig, bm, "ext_black"); out.append(cv)
    bm = bmesh.new()
    for x in (x0 + 0.035, x1 - 0.035):
        X.rev(bm, P(x, lp(0.180, 0.0)) + V((0, 0, 0)), V((s * (1 if x < 2.5 else -1), 0, 0)), [(0.0001, 0.0), (0.0135, 0.0), (0.0135, 0.002), (0.0001, 0.002)], 16)
    bm.free()
    c = P((x0 + x1) / 2, lp(0.150, 0.062)); f = (-nb * 0.95 + a * 0.25 - V((0, 0.35, 0))).normalized(); ex = EX * s; uu = f.cross(ex).normalized()
    bm = bmesh.new(); hw = 0.056
    X.plate(bm, c - f * 0.030, ex, uu, f, rpoly(rect(-hw, -hw, hw, hw), 0.010, 4), 0.046, r=0.004)
    for k in range(6):
        X.plate(bm, c - f * 0.056 + ex * (-0.045 + k * 0.018 - 0.0015), uu, f, ex, rpoly(rect(-0.048, 0.0, 0.048, 0.027), 0.006, 3), 0.003, r=0.0008)
    X.rev(bm, c - uu * (hw - 0.001), -uu, [(0.0001, 0.0), (0.012, 0.0), (0.012, 0.016), (0.005, 0.018), (0.005, 0.040), (0.0001, 0.040)], 16)
    out.append(X.obj(coll, M, "side_lamp", "562-06-3A330", fig, bm, "ext_black", 2700.0))
    bm = bmesh.new()
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            X.rev(bm, c + f * 0.0165 + ex * (i * 0.032) + uu * (j * 0.032), f, [(0.0001, 0.0), (0.0145, 0.0), (0.0140, 0.0035), (0.006, 0.0050), (0.0001, 0.0050)], 18)
    out.append(X.obj(coll, M, "side_lamp_lens", "562-06-3A330", fig, bm, "ext_led", 1200.0))
    for x in (x0 - 0.014,):
        for d_ in (0.115, 0.245):
            out += X.bolt(coll, M, fig, "01010-81220", "01643-31232", 0.012, 0.020, P(x, lp(d_, dd + tk)), -nb)
    # кожух жгута 561-85-81150 / 81160 — по скату снизу
    bm = bmesh.new(); q0, q1 = lp(0.30, -0.0052), lp(L - 0.16, -0.0052); w = 0.030; xx = 2.455
    for dx, h in ((-w, 0.0), (w, 0.0)):
        pass
    X.bar(bm, P(xx, (q0 + nb * 0.014)), P(xx, (q1 + nb * 0.014)), EX, 0.055, 0.026, 0.006)
    out.append(X.obj(coll, M, "fender_harness_cover", "561-85-81150" if s > 0 else "561-85-81160", fig, bm, "ext_black", 1500.0))
    for x in (1.45, 1.75, 2.30, 2.55):                                 # к скобам опоры — болты М12×30 снизу
        out += X.bolt(coll, M, fig, "01010-81230", "01643-31232", 0.012, 0.030, (sx(x), yf + 0.0002, zf - 0.075), EY)
    return out


# ================================================================ лампы весоизмерения E0820
def lamps3(coll, M, fig, c, ea, eb, en, pns, pitch):
    """Три фонаря (зелёный, жёлтый, красный) в ряд вдоль ea; en — наружу."""
    out = []; c, ea, eb, en = V(c), V(ea), V(eb), V(en)
    for k, (mt, pn) in enumerate(zip(("ext_lgreen", "ext_amber", "ext_red"), pns)):
        p = c + ea * ((k - 1) * pitch); bm = bmesh.new()
        X.plate(bm, p, ea, eb, en, rpoly(rect(-0.029, -0.024, 0.029, 0.024), 0.012, 5), 0.010, r=0.003); out.append(X.obj(coll, M, "pay_lamp_base", pn, fig, bm, "ext_rubber", 1200.0)); bm = bmesh.new()
        X.plate(bm, p + en * 0.0101, ea, eb, en, rpoly(rect(-0.026, -0.021, 0.026, 0.021), 0.0115, 6), 0.030, r=0.012, nr=5)
        o = X.obj(coll, M, "pay_lamp", pn, fig, bm, mt, 1200.0); o["lamp"] = ("green", "amber", "red")[k]; out.append(o)
    return out


def payload_lamps(coll, M):
    """R.H. — низкий ящик на палубе у наружного борта (IMG_1619: x −2,62, z 3,22…3,52); L.H. — стоячий ящик за кабиной (IMG_1621: z 2,04…2,29, y 3,30…3,57)."""
    out = []; X.COL.setdefault("ext_lgreen", ((0.02, 0.30, 0.06), 0.25, 0.0)); X.mats(M)
    z0, z1, xo, y0 = 3.195, 3.495, -2.625, 3.1004; h = 0.088; bm = bmesh.new(); t = 0.003
    pr = rpoly([(0.0, 0.0), (0.0, h - 0.004), (0.022, h), (0.150, h), (0.150, 0.0), (0.150 - t, 0.0), (0.150 - t, h - t), (0.022, h - t), (0.040, 0.0)], 0.0, 2)
    E = V((1, 0, 0)); O = V((xo, y0, 0))                                # u — от борта внутрь
    face(bm, [(xo + 0.020, y0 + h, z0), (xo + 0.150, y0 + h, z0), (xo + 0.150, y0 + h, z1), (xo + 0.020, y0 + h, z1)], t, (0, -1, 0))                    # крыша
    face(bm, [(xo + 0.150, y0, z0), (xo + 0.150, y0 + h, z0), (xo + 0.150, y0 + h, z1), (xo + 0.150, y0, z1)], t, (-1, 0, 0))                            # тыл
    face(bm, [(xo + 0.048, y0 + h - t, z0 + t), (xo + 0.048, y0 + h - t, z1 - t), (xo + 0.048, y0 + 0.002, z1 - t), (xo + 0.048, y0 + 0.002, z0 + t)], t, (1, 0, 0))  # лицо под фонари
    for z, d in ((z0, 1), (z1, -1)):
        face(bm, [(xo + 0.012, y0, z), (xo + 0.020, y0 + h, z), (xo + 0.150, y0 + h, z), (xo + 0.150, y0, z)], t, (0, 0, d), [((xo + 0.115, y0 + 0.035, z), 0.0125)] if d < 0 else ())
    for z in (z0 + 0.03, z1 - 0.03):                                     # лапы внутри
        face(bm, [(xo + 0.055, y0, z - 0.02), (xo + 0.146, y0, z - 0.02), (xo + 0.146, y0, z + 0.02), (xo + 0.055, y0, z + 0.02)], t, (0, 1, 0), [((xo + 0.075, y0, z), 0.007), ((xo + 0.128, y0, z), 0.007)])
    out.append(X.obj(coll, M, "pay_box", "561-86-8A320", GPR, bm, "ext_black"))
    out += lamps3(coll, M, GPR, (xo + 0.0478, y0 + 0.041, (z0 + z1) / 2), -EZ, EY, -EX, ("561-86-87410", "561-86-87420", "561-86-87430"), 0.075)
    for z in (z0 + 0.05, z1 - 0.05):
        out += X.bolt(coll, M, GPR, "01010-81020", "01643-31032", 0.010, 0.020, (xo + 0.100, y0 + h + 0.0002, z), EY)
    # L.H.: наклонён по стойке кабины назад (верх z 2,30, низ z 2,10)
    x = 2.500; e = V((0, 3.560 - 3.305, 2.240 - 2.125)); H = e.length; e.normalize(); f = e.cross(EX).normalized()
    if f.z < 0:
        f = -f                                                          # вдоль машины вперёд
    o = V((x, 3.300, 2.130)); W = 0.118; D = 0.150; bm = bmesh.new(); T = lambda u, v, w: o + f * u + e * v - EX * w
    face(bm, [T(-W / 2, 0, D), T(W / 2, 0, D), T(W / 2, H, D), T(-W / 2, H, D)], t, EX)
    for u, d in ((-W / 2, 1), (W / 2, -1)):
        face(bm, [T(u, 0.0, 0.0), T(u, H, 0.0), T(u, H, D), T(u, 0, D)], t, f * d)
    for v, d in ((0.0, 1), (H, -1)):
        face(bm, [T(-W / 2, v, 0), T(W / 2, v, 0), T(W / 2, v, D), T(-W / 2, v, D)], t, e * d)
    face(bm, [T(-W / 2 + t, t, 0.040), T(W / 2 - t, t, 0.040), T(W / 2 - t, H - t, 0.040), T(-W / 2 + t, H - t, 0.040)], t, -EX)
    out.append(X.obj(coll, M, "pay_box", "561-86-8A330", GPL, bm, "ext_black"))
    out += lamps3(coll, M, GPL, T(0, H / 2, 0.0398), e, f, EX, ("561-86-87410", "561-86-87420", "561-86-87430"), 0.075)
    bm = bmesh.new()                                                    # кронштейн 569-86-87321: стойка к боковине опоры кабины
    face(bm, [T(-W / 2 + 0.01, -0.12, D + 0.0002), T(W / 2 - 0.01, -0.12, D + 0.0002), T(W / 2 - 0.01, H - 0.02, D + 0.0002), T(-W / 2 + 0.01, H - 0.02, D + 0.0002)], 0.0045, -EX, [(T(u, v, D + 0.0002), 0.007) for u in (-0.03, 0.03) for v in (0.05, H - 0.06)])
    out.append(X.obj(coll, M, "pay_bracket", "569-86-87321", GPL, bm, "ext_black"))
    return out


# ================================================================ рубильник массы W3132 и правый щиток
SBX = (-1.622, -1.816)                                                 # внутренняя и наружная стенки кожуха рубильника в осях узла (ширина 0,194)
SB_SHIFT = (-0.072, 0.041)                                             # узел на машине: x −1,694…−1,888, лицо z 4,860 — триангуляция IMG_1612 × IMG_1591 (невязка 1…6 мм).
# Было: −1,622…−1,830, z 4,819 (по боковому кадру IMG_1619) — дверца упиралась в край крышки стойки 561-54-86625 (x −1,673); теперь просвет 21 мм


SW_HINGE = (1.2360, 4.6740)                                            # ось петель дверцы (y, z) — низ шва между частями кожуха


SWCAP = ((1.480, 4.700), (1.420, 4.700), (1.360, 4.735), (1.545, 4.574))      # технологические отверстия боковины под заглушки 09415-03614 (y, z) — ОЦЕНКА


def switch_box(coll, M):
    """Рубильник массы W3132-009001 (рис. 751): кожух 561-06-85121 из двух частей — задняя неподвижна, передняя (дверца с ручкой) откидывается вперёд-вниз
    на петлях 416-09-12210 у низа; защёлка 421-09-12322 на крыше перекрывает шов; рубильник 198-06-73171 и разъём запуска смотрят вперёд.
    Вершины наружной стенки — триангуляция IMG_1591 × IMG_1619 (невязка 1…10 мм), шов и защёлка — IMG_1591.
    Было (22.12, утро и день): кожух одной деталью без дверцы, рубильник повёрнут к наружной стенке (заказчик, IMG_2658: «как откроется?»)."""
    out = []; t = 0.003; xi, xo = SBX; g = 0.0012; n0 = len(coll.objects); dx, dzz = SB_SHIFT
    q = {"rt": (1.650, 4.537), "st": (1.6475, 4.645), "ft": (1.6455, 4.761), "fm": (1.365, 4.819), "fb": (1.219, 4.815), "sb": (1.233, 4.672), "rb": (1.241, 4.535)}
    O = {k: V((xo, y, z)) for k, (y, z) in q.items()}; I = {k: V((xi, y, z)) for k, (y, z) in q.items()}; dz = lambda P, d: P + V((0, 0, d))
    # --- задняя часть кожуха: наружная полоса, тыл, крыша, дно; полки под болты 32 к основанию
    bm = bmesh.new()
    face(bm, [O["rt"], dz(O["st"], -g), dz(O["sb"], -g), O["rb"]], t, EX, rc=0.002)
    face(bm, [O["rt"], V((xi - 0.0052, 1.650, 4.537)), V((xi - 0.0052, 1.241, 4.535)), O["rb"]], t, EZ, rc=0.002)
    face(bm, [V((x, 1.6470, z)) for x, z in ((xo + 0.0005, 4.5375), (xo + 0.0005, 4.645 - g), (xi - 0.0052, 4.645 - g), (xi - 0.0052, 4.5375))], t, -EY, [((x, 1.6470, 4.560), 0.0068) for x in (-1.650, -1.790)], rc=0.004)
    face(bm, [V((x, y, z)) for x, y, z in ((xo + 0.0005, 1.2410, 4.5355), (xo + 0.0005, 1.2335, 4.6700), (xi - 0.0052, 1.2335, 4.6700), (xi - 0.0052, 1.2410, 4.5355))], t, EY, rc=0.004)
    out.append(X.obj(coll, M, "switch_cover", "561-06-85121", GSW, bm, "ext_black"))
    # --- дверца: наружная полоса, два передних листа, крыша, кромка внизу; отгиб 12 мм под уплотнение у шва
    bm = bmesh.new(); D = []
    face(bm, [dz(O["st"], g), O["ft"], O["fm"], O["fb"], dz(O["sb"], g)], t, EX, rc=0.002)
    xe = xi - 0.0052                                                     # дверца прилегает к кромке боковины основания
    E_ = lambda k: V((xe, O[k].y, O[k].z))
    face(bm, [O["ft"], E_("ft"), E_("fm"), O["fm"]], t, -EZ, rc=0.002); face(bm, [O["fm"], E_("fm"), E_("fb"), O["fb"]], t, -EZ, rc=0.002)
    face(bm, [V((xo + 0.0005, 1.6468, 4.645 + g)), V((xo + 0.0005, 1.6448, 4.7605)), V((xe, 1.6448, 4.7605)), V((xe, 1.6468, 4.645 + g))], t, -EY, [((x, 1.6458, 4.735), 0.0048) for x in (-1.690, -1.775)], rc=0.003)
    face(bm, [V((xo + 0.0005, 1.2335, 4.6790)), V((xo + 0.0005, 1.2195, 4.8140)), V((xe, 1.2195, 4.8140)), V((xe, 1.2335, 4.6790))], t, EY, rc=0.003)
    D.append(X.obj(coll, M, "switch_door", "561-06-85121", GSW, bm, "ext_black")); bm = bmesh.new()
    X.tube(bm, [(-1.690, 1.6390, 4.735), (-1.690, 1.712, 4.735), (-1.775, 1.712, 4.735), (-1.775, 1.6390, 4.735)], 0.0046, 0.014, 12); D.append(X.obj(coll, M, "switch_door_grip", "561-06-85121", GSW, bm, "ext_grey")); bm = bmesh.new()
    face(bm, [V((x, 1.6436, z)) for x, z in ((xo + 0.004, 4.6340), (xo + 0.004, 4.6500), (xe - 0.004, 4.6500), (xe - 0.004, 4.6340))], 0.004, -EY, rc=0.002); D.append(X.obj(coll, M, "switch_seal", "561-06-85140", GSW, bm, "ext_rubber", 1150.0)); bm = bmesh.new()
    face(bm, [V((x, 1.2150, z)) for x, z in ((xo + 0.004, 4.782), (xo + 0.004, 4.812), (xe - 0.004, 4.812), (xe - 0.004, 4.782))], 0.003, -EY, rc=0.002); D.append(X.obj(coll, M, "switch_sheet", "561-06-85130", GSW, bm, "ext_rubber", 1150.0))
    # --- петли 416-09-12210: ось Ø6 вдоль машины поперёк (x), карты на дне и на кромке дверцы
    hy, hz = SW_HINGE; bf, bd = bmesh.new(), bmesh.new()
    for xc in (-1.670, -1.768):
        yk = hy - 0.0085
        for a, b_, m in ((-0.030, -0.0104, bf), (-0.0100, 0.0100, bd), (0.0104, 0.030, bf)):
            X.rev(m, V((xc + a, yk, hz)), EX, [(0.0032, 0.0), (0.0062, 0.0), (0.0062, b_ - a), (0.0032, b_ - a)], 16)
        X.rev(bf, V((xc - 0.031, yk, hz)), EX, [(0.0, 0.0), (0.0030, 0.0), (0.0030, 0.062), (0.0, 0.062)], 12)
        for a, b_ in ((-0.030, -0.0104), (0.0104, 0.030)):
            X.boxv(bf, V((xc + a, 1.2302, hz - 0.030)), EX, EY, EZ, b_ - a, 0.0030, 0.026)
        X.boxv(bd, V((xc - 0.0100, 1.2262, hz + 0.0052)), EX, EY, EZ, 0.020, 0.0030, 0.026)
    out.append(X.obj(coll, M, "switch_hinge", "416-09-12210", GSW, bf, "ext_black")); D.append(X.obj(coll, M, "switch_hinge_leaf", "416-09-12210", GSW, bd, "ext_black"))
    # --- защёлка 421-09-12322: основание с рычагом — на задней части, скоба под замок и зацеп — на дверце; перекрывает шов z 4,645
    bm = bmesh.new(); xl = -1.788
    X.plate(bm, (0, 1.6476, 0), EX, EZ, EY, rpoly(rect(xl - 0.020, 4.566, xl + 0.020, 4.636), 0.006, 4), 0.0030, r=0.001)
    for z in (4.576, 4.626):
        for d in (-0.013, 0.013):
            FST.bolt(bm, V((xl + d, 1.6507, z)), EY, 0.004, 0.010, conv=_bl)
    out.append(X.obj(coll, M, "switch_latch_base", "421-09-12322", GSW, bm, "ext_zinc")); bm = bmesh.new()
    X.plate(bm, (0, 1.6540, 0), EX, EZ, EY, rpoly([(xl - 0.014, 4.590), (xl + 0.014, 4.590), (xl + 0.010, 4.690), (xl - 0.010, 4.690)], 0.005, 4), 0.0040, r=0.0012)
    X.tube(bm, [V((xl - 0.009, 1.6560, 4.600)), V((xl - 0.009, 1.6700, 4.600)), V((xl + 0.009, 1.6700, 4.600)), V((xl + 0.009, 1.6560, 4.600))], 0.0020, 0.005, 10)
    lat = X.obj(coll, M, "switch_latch", "421-09-12322", GSW, bm, "ext_zinc"); out.append(lat); bm = bmesh.new()
    X.plate(bm, (0, 1.6474, 0), EX, EZ, EY, rpoly(rect(xl - 0.014, 4.664, xl + 0.014, 4.696), 0.004, 3), 0.0030, r=0.001); X.boxv(bm, V((xl - 0.010, 1.6500, 4.6915)), EX, EY, EZ, 0.020, 0.0100, 0.0035)
    D.append(X.obj(coll, M, "switch_keeper", "421-09-12322", GSW, bm, "ext_zinc"))
    # --- основание 561-06-85210: боковина у стойки рамы (внутренняя стенка ящика, отверстия кабелей) и поперечная панель приборов лицом вперёд
    bm = bmesh.new(); zp = 4.6080; ys = 1.450
    face(bm, [V((xi - 0.0002, y, z)) for y, z in ((1.6430, 4.5405), (1.6430, 4.7560), (1.3650, 4.8130), (1.2260, 4.8090), (1.2440, 4.5405))], 0.0045, -EX,
         [((xi, 1.300, 4.574), 0.0125), ((xi, 1.420, 4.574), 0.0125)] + [((xi, y, z), 0.0110) for y, z in SWCAP] + [((xi, y, z), 0.0068) for y, z in ((1.570, 4.630), (1.570, 4.660), (1.300, 4.670), (1.300, 4.700))], rc=0.003)
    face(bm, [V((x, y, zp)) for x, y in ((xi - 0.0048, 1.2380), (xi - 0.0048, 1.6430), (xo + 0.0050, 1.6430), (xo + 0.0050, 1.2380))], 0.0045, -EZ,
         [((-1.755, ys, zp), 0.0240)] + [((-1.755 + a, ys + b, zp), 0.0034) for a, b in ((-0.030, -0.030), (0.030, 0.030))] + [((-1.690, 1.330, zp), 0.0160), ((-1.750, 1.330, zp), 0.0160)] + [((x, y, zp), 0.0046) for x in (-1.665, -1.775) for y in (1.306, 1.354)] + [((-1.730, 1.575 + b, zp), 0.0026) for b in (-0.026, 0.026)], rc=0.004)
    face(bm, [V((x, 1.6428, z)) for x, z in ((xi - 0.0048, 4.5420), (xi - 0.0048, 4.6030), (xo + 0.0050, 4.6030), (xo + 0.0050, 4.5420))], 0.0045, -EY, [((x, 1.6428, 4.560), 0.0055) for x in (-1.650, -1.790)], rc=0.004)
    for x in (-1.650, -1.790):
        FST.nut(bm, V((x, 1.6385, 4.560)), -EY, 0.012, 0.010, conv=_bl)
    out.append(X.obj(coll, M, "switch_base", "561-06-85210", GSW, bm, "ext_black"))
    for x in (-1.650, -1.790):
        out += X.bolt(coll, M, GSW, "01010-81225", "01643-31232", 0.012, 0.025, (x, 1.6472, 4.560), EY)
    # рубильник: корпус с фланцем перед панелью, клеммы за панелью, поворотная ручка (ключ) спереди
    c = V((-1.755, ys, zp + 0.0002)); bm = bmesh.new()
    X.plate(bm, c, EX, EY, EZ, rpoly([(-0.042, -0.030), (-0.030, -0.042), (0.030, -0.012) if False else (0.012, -0.042), (0.042, -0.012), (0.042, 0.030), (0.030, 0.042), (-0.012, 0.042), (-0.042, 0.012)], 0.006, 3), 0.0060, [circ(a, b, 0.0034, 10) for a, b in ((-0.030, -0.030), (0.030, 0.030))], r=0.0015)
    X.rev(bm, c + EZ * 0.0055, EZ, [(0.0, 0.0), (0.0290, 0.0), (0.0290, 0.0180), (0.0260, 0.0230), (0.0140, 0.0250), (0.0140, 0.0310), (0.0, 0.0310)], 32)
    X.rev(bm, c - EZ * 0.0500, EZ, [(0.0, 0.0), (0.0225, 0.0), (0.0225, 0.0505), (0.0, 0.0505)], 28)
    out.append(X.obj(coll, M, "isolator", "198-06-73171", GSW, bm, "ext_black", 1500.0)); bm = bmesh.new()
    for a in (-0.011, 0.011):
        FST.stud(bm, c + V((a, 0, -0.0502)), -EZ, 0.010, 0.0100, conv=_bl)
    out.append(X.obj(coll, M, "isolator_stud", "198-06-73171", GSW, bm, "ext_zinc")); bm = bmesh.new()
    X.plate(bm, c + EZ * 0.0368, EX, EY, EZ, rpoly(rect(-0.0065, -0.034, 0.0065, 0.034), 0.006, 4), 0.026, r=0.002, nr=3); X.rev(bm, c + EZ * 0.0366, EZ, [(0.0, 0.0), (0.0125, 0.0), (0.0125, 0.012), (0.0, 0.012)], 24)
    key = X.obj(coll, M, "isolator_key", "198-06-73171", GSW, bm, "ext_red", 1500.0); out.append(key)
    for a, b in ((-0.030, -0.030), (0.030, 0.030)):
        out += X.bolt(coll, M, GSW, "01010-80625", "01643-30623", 0.006, 0.025, c + V((a, b, 0.0062)), EZ, 0.0012)
        out += X.nut_w(coll, M, GSW, "01580-10605", "01643-30623", 0.006, c + V((a, b, -0.0049)), -EZ, 0.005, 0.0012)
    # разъём внешнего запуска 561-06-8A310: два гнезда с крышками 195-06-48340 на скобах 195-06-48320
    bm = bmesh.new(); X.plate(bm, V((-1.720, 1.330, zp + 0.0002)), EX, EY, EZ, rpoly(rect(-0.062, -0.034, 0.062, 0.034), 0.006, 4), 0.0030, [circ(a, b, 0.0046, 12) for a in (-0.055, 0.055) for b in (-0.024, 0.024)] + [circ(a, 0.0, 0.0160, 20) for a in (0.030, -0.030)], r=0.001)
    out.append(X.obj(coll, M, "jump_bracket", "195-06-48320", GSW, bm, "ext_black")); bm = bmesh.new(); bc = bmesh.new()
    for a, col in ((0.030, 0), (-0.030, 1)):
        p = V((-1.720 + a, 1.330, zp)); X.rev(bm, p - EZ * 0.030, EZ, [(0.0, 0.0), (0.0145, 0.0), (0.0145, 0.0560), (0.0105, 0.0560), (0.0105, 0.0420), (0.0, 0.0420)], 24)
        X.rev(bc, p + EZ * 0.0263, EZ, [(0.0, 0.0), (0.0185, 0.0), (0.0195, 0.003), (0.0195, 0.010), (0.0165, 0.013), (0.0, 0.013)], 24)
    out.append(X.obj(coll, M, "jump_socket", "561-06-8A310", GSW, bm, "ext_steel")); out.append(X.obj(coll, M, "jump_cap", "195-06-48340", GSW, bc, "ext_red", 1100.0))
    for a in (-0.055, 0.055):
        for b in (-0.024, 0.024):
            out += X.bolt(coll, M, GSW, "01010-80825", "01643-30823", 0.008, 0.025, (-1.720 + a, 1.330 + b, zp + 0.0034), EZ, 0.0016)
    # кабели 561-06-8A310 от разъёма и 561-06-8A330 с диодом 22T-05-15631 от рубильника — сквозь боковину; скоба 9, заглушки 21, колпачок 20, табличка 12
    bm = bmesh.new()
    for a, w_ in ((0.030, 0.0), (-0.030, 0.012)):
        X.tube(bm, [V((-1.720 + a, 1.330, zp - 0.0300)), V((-1.720 + a, 1.330, zp - 0.0480)), V((-1.660, 1.305 + w_ * 0.6, 4.572 - w_ * 0.4)), V((xi - 0.004 + 0.050, 1.300 + w_ * 0.5 - 0.003, 4.574 - w_ * 0.4))], 0.0052, 0.018, 12)
    out.append(X.obj(coll, M, "jump_cable", "561-06-8A310", GSW, bm, "ext_rubber", 3500.0)); bm = bmesh.new()
    X.tube(bm, [c + V((0.011, 0, -0.0610)), c + V((0.030, -0.006, -0.0600)), V((-1.690, 1.425, 4.572)), V((xi + 0.045, 1.422, 4.574))], 0.0042, 0.015, 12); X.tube(bm, [c + V((-0.011, 0, -0.0610)), c + V((-0.002, -0.030, -0.0600)), V((-1.690, 1.414, 4.578)), V((xi + 0.045, 1.415, 4.576))], 0.0042, 0.015, 12)
    out.append(X.obj(coll, M, "switch_cable", "561-06-8A330", GSW, bm, "ext_rubber", 3500.0)); bm = bmesh.new()
    X.rev(bm, V((-1.725, 1.4215, 4.5720)), EX, [(0.0044, 0.0), (0.0075, 0.0), (0.0075, 0.024), (0.0044, 0.024)], 18); out.append(X.obj(coll, M, "diode", "22T-05-15631", GSW, bm, "ext_black", 2200.0)); bm = bmesh.new()
    X.rev(bm, c + V((0.011, 0, -0.0505)), -EZ, [(0.0056, 0.0), (0.0095, 0.0), (0.0095, 0.013), (0.0056, 0.013)], 18); out.append(X.obj(coll, M, "terminal_cap", "08038-00035", GSW, bm, "ext_red", 1150.0))
    for y, z in SWCAP:
        bm = bmesh.new(); X.rev(bm, V((xi - 0.0002 + 0.0026, y, z)), -EX, [(0.0, 0.0), (0.0150, 0.0), (0.0150, 0.0024), (0.0106, 0.0024), (0.0106, 0.0075), (0.0125, 0.0085), (0.0, 0.0095)], 20); out.append(X.obj(coll, M, "cap", "09415-03614", GSW, bm, "ext_rubber", 1150.0))
    bm = bmesh.new(); X.plate(bm, V((-1.730, 1.575, zp + 0.0002)), EX, EY, EZ, rpoly(rect(-0.022, -0.036, 0.022, 0.036), 0.004, 3), 0.0023, [circ(0.0, b, 0.0034, 10) for b in (-0.026, 0.026)], r=0.0006); out.append(X.obj(coll, M, "switch_plate", "561-06-84160", GSW, bm, "ext_label"))
    for b in (-0.026, 0.026):
        out += X.bolt(coll, M, GSW, "01010-80620", "01643-30623", 0.006, 0.020, V((-1.730, 1.575 + b, zp + 0.0027)), EZ, 0.0012)
    # скобы 85310 и 85321 — к полке правой стойки рамы (x −1,45)
    for y, zc, pn in ((1.570, 4.620, "561-06-85310"), (1.300, 4.660, "561-06-85321")):
        Q = path2([(-1.4502 - dx, zc - 0.055), (-1.4502 - dx, zc + 0.045), (xi + 0.0002, zc + 0.045), (xi + 0.0002, zc - 0.015)], [0.006, 0.006], 4); S = Q[-1][0]; bm = bmesh.new()
        X.bent(bm, rpoly(rect(0, y - 0.030, S, y + 0.030), 0.008, 3), [circ(0.030, y, 0.0068, 12), circ(S - (0.025), y, 0.0068, 12)], 0.0045, Q, lambda a, b, v: V((a, v, b)), r=0.001)
        out.append(X.obj(coll, M, "switch_bracket", pn, GSW, bm, "ext_black"))
        out += X.bolt(coll, M, GSW, "01010-81225", "01643-31232", 0.012, 0.025, (-1.4550 - dx - 0.0002, y, zc - 0.025), -EX)
    from mathutils import Matrix
    T = Matrix.Translation(_bl(V((dx, 0, dzz)))); w = V((dx, 0, dzz))
    for o in list(coll.objects)[n0:]:
        o.data.transform(T)
    # --- подвижность: дверца на петлях, защёлка поднимается, ручка рубильника (0 = ВКЛ, 90 = ВЫКЛ)
    pv = V((0, hy - 0.0085, hz + dzz))
    for o in D:
        X.joint(o, "switch_door", "rot", pv, EX, 0.0, 105.0, "дверца рубильника массы: откинуть вперёд-вниз")
    X.joint(lat, "switch_latch", "rot", V((xl, 1.6560, 4.592)) + w, -EX, 0.0, 80.0, "защёлка дверцы рубильника: поднять, чтобы открыть")
    X.joint(key, "battery_switch", "rot", c + w, EZ, 0.0, 90.0, "рубильник массы: 0 — включено, 90 — масса отключена")
    return out + D


def face4(bm, P, t, side):
    """Почти плоский многоугольник: привести точки к средней плоскости и построить лист."""
    c = sum(P, V((0, 0, 0))) / len(P); n = V((0, 0, 0))
    for i in range(len(P)):
        n += (P[i] - c).cross(P[(i + 1) % len(P)] - c)
    n.normalize(); face(bm, [p - n * (p - c).dot(n) for p in P], t, side, rc=0.002)


def rh_mudguard(coll, M):
    """Щиток 561-06-85260 с планками 85280, 85290, 85240 ×2, 85250 ×2, 85270 (рис. 754; ряд болтов y 1,797, x −1,482 / −1,652 / −1,817 — IMG_1591)."""
    out = []; tr = 0.008; xa, xb = -1.872, -1.462; Q = path2([(4.402, 2.320), (4.452, 1.980), (4.492, 1.800), (4.492, 1.300), (4.478, 0.930)], [0.2, 0.2, 0.6, 0.6], 6); S = Q[-1][0]
    zat = lambda y: next(p[1] + (q[1] - p[1]) * (p[2] - y) / (p[2] - q[2]) for p, q in zip(Q, Q[1:]) if p[2] >= y >= q[2])
    sat = lambda y: next(p[0] + (q[0] - p[0]) * (p[2] - y) / (p[2] - q[2]) for p, q in zip(Q, Q[1:]) if p[2] >= y >= q[2])
    Xb = (-1.482, -1.652, -1.817); Xt = (-1.520, -1.660, -1.800)
    bm = bmesh.new(); hs = [circ(sat(1.797), x, 0.007, 12) for x in Xb] + [circ(sat(2.255), x, 0.007, 12) for x in Xt] + [circ(sat(1.206), x, 0.007, 12) for x in (-1.500, -1.831)]
    X.bent(bm, rpoly([(0, xa + 0.05), (sat(1.88), xa), (S - 0.012, xa), (S, -1.560), (S - 0.055, xb - 0.03), (S - 0.16, xb), (0, xb)], [0.01, 0.02, 0.012, 0.06, 0.05, 0.03, 0.01], 4), hs, tr, Q, lambda a, b, v: V((v, b, a)), r=0.002)
    g = X.obj(coll, M, "mudguard", "561-06-85260", GSG, bm, "ext_rubber", 1200.0); out.append(g)
    front = lambda y: max(-v.co.y for v in g.data.vertices if abs(v.co.z - y) < 0.05); back = lambda y: min(-v.co.y for v in g.data.vertices if abs(v.co.z - y) < 0.05)
    def strip(pn, tag, y, xs, h, fr, grip):
        """Планка перед резиной (fr) с болтами и планка за резиной с приваренными гайками."""
        za, zb = front(y) + 0.0004, back(y) - 0.0004; bm = bmesh.new()
        face(bm, [(xa + 0.012, y - h[0], za), (xb - 0.010, y - h[0], za), (xb - 0.010, y + h[1], za), (xa + 0.012, y + h[1], za)], 0.0045, EZ, [((x, y, za), 0.007) for x in xs], rc=0.008); o1 = X.obj(coll, M, tag, pn, GSG, bm, "ext_black"); bm = bmesh.new()
        face(bm, [(xa + 0.012, y - 0.022, zb), (xb - 0.010, y - 0.022, zb), (xb - 0.010, y + 0.022, zb), (xa + 0.012, y + 0.022, zb)], 0.0045, -EZ, [((x, y, zb), 0.007) for x in xs], rc=0.006)
        for x in xs:
            FST.nut(bm, V((x, y, zb - 0.0045)), -EZ, 0.012, 0.010, conv=_bl)
        r = [o1, X.obj(coll, M, "mudguard_back", "561-06-85240", GSG, bm, "ext_black")]
        for x in xs:
            r += X.bolt(coll, M, GSG, "01010-81230", "01643-31232", 0.012, 0.030, (x, y, za + 0.0045), EZ)
        return r
    out += strip("561-06-85290", "mudguard_plate", 1.797, Xb, (0.030, 0.085), 1, 0.03); out += strip("561-06-85280", "mudguard_plate_top", 2.255, Xt, (0.035, 0.045), 1, 0.03); out += strip("561-06-85270", "mudguard_strip_low", 1.206, (-1.500, -1.831), (0.020, 0.020), 1, 0.03)
    return out


# ================================================================ капот M3141
HX0, HXS, HX1, HZF, HZS0, HZS1, HZR, HY = -1.140, -0.905, 0.975, 4.300, 3.480, 3.300, 2.950, 3.411   # длина 1,35: рис. 663 (борт 299…315 пкс × 4,47 мм; масштаб — балка 1,91 м = 427 пкс); верх 3,411: облицовка 3,395 ([С]) … 3,406 ([М82]), задний капот E0100 3,411 (GEN00119 стр. 68), трубы радиатора (верх 3,248) идут под балкой 12 (фото CPH13045); задний край 2,950 — перед капотом АКБ. Было 3,300 и 2,790 — оценка без источника, балка резала трубы на 43 мм (22.12.2026); уступ — по внутренней кромке платформы 8A140 (x −1,15 → −0,95 у z 3,78)


def hood(coll, M):
    """Капот 561-54-8A680: лист с отбортовкой 0,09 спереди и 0,19 по борту R.H., остальные борта 45 мм, проём 0,88 × 0,96 под крышку 561-54-8A221 с перфорацией; поле перфорации R.H. спереди."""
    out = []; X0 = HX0; op = (X0 + 0.619, HZF - 0.310, X0 + 1.500, HZF - 1.270)
    ring = [(X0, HZF), (HX1, HZF), (HX1, HZR), (HXS, HZR), (HXS, HZS1), (X0, HZS0)]; rr = [0.012, 0.012, 0.012, 0.02, 0.10, 0.10]
    out_c = rpoly(ring, rr, 5); bm = bmesh.new()
    field = [(X0 + 0.070, HZF - 0.040), (X0 + 0.070, HZF - 0.640), (X0 + 0.530, HZF - 0.640), (X0 + 0.530, HZF - 0.040)]
    ho = perf([(a, b) for a, b in field], 0.0075, 0.030, 0.026, 0.004, seg=6)
    caps = [(X0 + 0.42, HZF - 0.30), (X0 + 1.18, HZF - 0.10), (X0 + 1.88, HZF - 0.10), (X0 + 1.94, HZF - 0.74), (X0 + 0.51, HZF - 1.21)]
    ho = [h for h in ho if all(math.hypot(sum(p[0] for p in h) / len(h) - c[0], sum(p[1] for p in h) / len(h) - c[1]) > 0.040 for c in caps[:1])]
    X.pan(bm, [(a, b) for a, b in out_c], HY - 0.045, HY, 0.0032, ho + [rpoly(rect(op[0], op[3], op[2], op[1]), 0.02, 4)[::1]] + [circ(a, b, 0.018, 16) for a, b in caps], R=0.010, rc=0.0125) if False else None
    # лист с проёмом, перфорацией и отверстиями; борта — отдельными полками (сварены с листом)
    import hd785_reservoir as RS                                       # бачок L3200 на капоте: 4 болта, 2 втулки, болт кронштейна 26, бобышка клипсы на борту
    ho = [h for h in ho if math.hypot(sum(p[0] for p in h) / len(h) - RS.BR26[0], sum(p[1] for p in h) / len(h) - RS.BR26[1]) > 0.030]
    t = 0.0032; hl = ho + [rpoly(rect(op[0], op[3], op[2], op[1]), 0.02, 4)] + [circ(a, b, 0.018, 16) for a, b in caps] + [circ(x, z, 0.0070, 16) for x, z in RS.TANK_BOLTS + [RS.BR26]] + [circ(g[0], g[1], g[2], 32) for g in RS.GROM]
    for x, z in RS.TANK_BOLTS:
        FST.nut(bm, V((x, HY - t - 0.0001, z)), -EY, 0.012, 0.010, conv=_bl)
    FST.nut(bm, V((RS.BR26[0], HY + 0.0001, RS.BR26[1])), EY, 0.012, 0.010, conv=_bl)      # гайка сверху: болт заходит снизу (CWH13064)
    RS.weld_boss(bm, V((RS.X_IN, RS.C1.y + 0.030, RS.C1.z)), EX, RS.BOSS_H)
    X.plate(bm, (0, HY - t, 0), EX, EZ, EY, out_c, t, hl, r=0.0008)
    pts = [V((a, 0, b)) for a, b in out_c]; m = len(pts)
    for i in range(m):
        p, q = pts[i], pts[(i + 1) % m]; d = q - p
        if d.length < 0.03:
            continue
        front = abs(p.z - HZF) < 1e-4 and abs(q.z - HZF) < 1e-4; h = 0.090 if front else 0.240 if abs(p.x - X0) < 1e-4 and abs(q.x - X0) < 1e-4 else 0.045   # рис. 663: передний отгиб ≈ 90 мм (трубы и рукава проходят под ним), глубокий борт R.H. 0,24 — мануал стр. 1674, C4H14493 / CWH13064 (было 0,19)
        nin = V((-d.z, 0, d.x)).normalized(); mid = (p + q) / 2
        if (V((HXS + 0.6, 0, 3.4)) - mid).dot(nin) < 0:
            nin = -nin
        face(bm, [p + EY * (HY - 0.001), q + EY * (HY - 0.001), q + EY * (HY - h), p + EY * (HY - h)], t, nin, rc=0.003)
    for z0, z1, x0, x1 in ((op[1], op[1], op[0], op[2]), (op[3], op[3], op[0], op[2])):   # желоб вокруг проёма
        s = 1 if z0 == op[1] else -1; face(bm, [(x0, HY - 0.0010, z0 + s * 0.001), (x1, HY - 0.0010, z0 + s * 0.001), (x1, HY - 0.030, z0 + s * 0.001), (x0, HY - 0.030, z0 + s * 0.001)], t, (0, 0, s), rc=0.002)
    for x0 in (op[0], op[2]):
        s = -1 if x0 == op[0] else 1; face(bm, [(x0 + s * 0.001, HY - 0.001, op[1]), (x0 + s * 0.001, HY - 0.001, op[3]), (x0 + s * 0.001, HY - 0.030, op[3]), (x0 + s * 0.001, HY - 0.030, op[1])], t, (s, 0, 0), rc=0.002)
    out.append(X.obj(coll, M, "engine_hood", "561-54-8A680", GHD, bm, "ext_yellow"))
    # крышка проёма с перфорацией, ручкой-окном, 2 петли (спереди) и 2 резиновых упора
    lx0, lx1, lz0, lz1, ly = op[0] - 0.018, op[2] + 0.018, op[3] - 0.030, op[1] + 0.018, HY + 0.0012; bm = bmesh.new()
    pf = perf([(lx0 + 0.13, lz0 + 0.17), (lx1 - 0.13, lz0 + 0.17), (lx1 - 0.13, lz1 - 0.12), (lx0 + 0.13, lz1 - 0.12)], 0.0075, 0.030, 0.026, 0.004, seg=6)
    X.plate(bm, (0, ly, 0), EX, EZ, EY, rpoly(rect(lx0, lz0, lx1, lz1), 0.02, 4), t, pf + [X.stadium(lx1 - 0.20, lz0 + 0.085, 0.120, 0.045)], r=0.0008)
    lid = X.obj(coll, M, "hood_lid", "561-54-8A221", GHD, bm, "ext_yellow"); piv = (0, ly, lz1 + 0.012)
    X.joint(lid, "hood_lid", "rot", (0, ly + 0.004, lz1 + 0.012), (1, 0, 0), 0.0, 75.0, "крышка капота: доступ к двигателю"); out.append(lid)
    bm = bmesh.new()
    for x in (lx0 + 0.17, lx1 - 0.17):
        for z, w in ((lz1 - 0.028, 0.050), (lz1 + 0.030, 0.034)):
            X.plate(bm, (0, HY + (0.0046 if z < lz1 else 0.0004), 0), EX, EZ, EY, rpoly(rect(x - 0.045, z - w / 2, x + 0.045, z + w / 2), 0.005, 3), 0.004, r=0.001)
        X.rev(bm, V((x - 0.045, HY + 0.0100, lz1 + 0.006)), EX, [(0.0001, 0.0), (0.0075, 0.0), (0.0075, 0.090), (0.0001, 0.090)], 14)
    out.append(X.obj(coll, M, "hood_hinge", "561-54-8A120", GHD, bm, "ext_yellow")); bm = bmesh.new()
    for x in (lx0 + 0.18, lx1 - 0.18):
        X.plate(bm, (0, ly + t + 0.0002, 0), EX, EZ, EY, rpoly(rect(x - 0.030, lz0 - 0.004, x + 0.030, lz0 + 0.030), 0.006, 3), 0.006, r=0.002)
    out.append(X.obj(coll, M, "hood_cushion", "561-54-8A221", GHD, bm, "ext_rubber", 1200.0))
    bm = bmesh.new()
    for a, b in caps:
        X.rev(bm, V((a, HY - 0.0042, b)), EY, [(0.0001, 0.0), (0.0195, 0.0), (0.0172, 0.0008), (0.0172, 0.0044), (0.022, 0.0046), (0.020, 0.0075), (0.0001, 0.0085)], 20)
    out.append(X.obj(coll, M, "hood_caps", "09415-03614", GHD, bm, "ext_rubber", 1200.0))
    # стойка-портал 561-46-81681: балка 0,12 × 0,11, нога L.H. на верх стойки, рука R.H. — к внутренней полке правой стойки
    # балка 12 над трубами 3 / 4 сразу за их кронштейнами (фото CPH13045 поз. 20): z 4,19 — рис. 663, смещение балки от лап стоек: L.H. 0,13, R.H. 0,22 м
    bm = bmesh.new(); yb, zb = HY - 0.0032 - 0.0085 - 0.046, 4.215; XB0, XB1 = -0.945, 0.965
    X.bar(bm, (XB0, yb, zb), (XB1, yb, zb), EZ, 0.110, 0.092, 0.014)
    for x in (XB0 + 0.23, 0.0, XB1 - 0.18):
        for s in (-1, 1):
            X.plate(bm, (0, HY - 0.0032 - 0.0085, 0), EX, EZ, EY, rpoly(rect(x - 0.030, min(zb + s * 0.050, zb + s * 0.120), x + 0.030, max(zb + s * 0.050, zb + s * 0.120)), 0.010, 3), 0.008, [circ(x, zb + s * 0.090, 0.0065, 12)], r=0.001)
    import hd785_reservoir as RS                                       # ушко с гайкой M10 под тройник 81340 (рис. 663: ушко на руке R.H.) — место ОЦЕНКА
    yl = RS.lug_y() - 0.0002; X.plate(bm, (0, yl - 0.006, 0), EX, EZ, EY, rpoly(rect(RS.LUG21[0] - 0.018, RS.LUG21[1] - 0.052, RS.LUG21[0] + 0.035, RS.LUG21[1] + 0.018), 0.006, 3), 0.006, [circ(RS.LUG21[0], RS.LUG21[1], 0.0056, 16)], r=0.001)
    FST.nut(bm, V((RS.LUG21[0], yl - 0.0061, RS.LUG21[1])), -EY, 0.010, 0.0084, conv=_bl)
    # L.H.: лапа 0,135 × 0,20 на верху стойки ВНУТРИ от вязкой опоры кабины (рис. 663: круг опоры на 0,18 м наружу от середины лапы); R.H.: плита на внутренней грани
    # стойки x −1,10 выше трубы наддува (верх трубы 2,763)
    X.bar(bm, (XB1 - 0.045, yb - 0.036, zb), (1.172, 3.0445, 4.435), EY, 0.085, 0.110, 0.012, n0=(-1, 0, 0), n1=(0, 1, 0))
    HL_ = [(x, z) for x in (1.124, 1.220) for z in (4.358, 4.435, 4.512)]; HR_ = [(z, y) for z in (4.290, 4.390) for y in (2.812, 2.900, 2.988)]
    X.plate(bm, (0, 3.0204, 0), EX, EZ, EY, rpoly(rect(1.103, 4.335, 1.241, 4.535), 0.012, 3), 0.024, [circ(x, z, 0.0085, 14) for x, z in HL_], r=0.003)
    X.bar(bm, (XB0 + 0.050, yb - 0.030, zb), (-1.084, 2.905, 4.340), EX, 0.090, 0.110, 0.012, n0=(0, 1, 0), n1=(1, 0, 0))
    X.plate(bm, (-1.0995, 0, 0), EZ, EY, EX, rpoly(rect(4.268, 2.785, 4.412, 3.015), 0.012, 3), 0.018, [circ(z, y, 0.0085, 14) for z, y in HR_], r=0.003)
    out.append(X.obj(coll, M, "hood_stay", "561-46-81681", GHD, bm, "ext_black"))
    for x, z in HL_:
        out += X.bolt(coll, M, GHD, "01010-81650", "01643-31645", 0.016, 0.050, (x, 3.0446, z), EY)
    for z, y in HR_:
        out += X.bolt(coll, M, GHD, "01010-81650", "01643-31645", 0.016, 0.050, (-1.0813, y, z), EX)
    bm = bmesh.new()                                                     # уплотнения 19, 20 вдоль борта L.H. и сзади
    X.bar(bm, (HX1 + 0.012, HY - 0.022, HZF - 0.02), (HX1 + 0.012, HY - 0.022, HZR + 0.02), EX, 0.022, 0.040, 0.006); out.append(X.obj(coll, M, "hood_seal", "561-54-81270", GHD, bm, "ext_rubber", 600.0))
    return out


# ================================================================ боковины моторного отсека M3142
def side_covers(coll, M, s):
    """Панели между стойкой площадки и порталом: 7 / 4 — от стойки внутрь под 45°, 21 / 8 — плоская, 17 — рама с дверью (3 петли / замок), 24 / 21 — короб с поручнем,
    30 / 27 — короб вверху, 1 — потолок под трубой-раскосом, 11 — косой верх у стойки. Плоскость x 0,906 — по наружному краю лонжерона и портала: ушки рис. 664 на
    наружной кромке полки, потолок 1 сужается к трубе-раскосу у портала (труба x 0,85), трубы наддува и перепуска проходят внутри. Было 0,66 (внутренний край) —
    трубы шли сквозь листы (найдено 22.12.2026)."""
    R = s < 0; fig = GCR if R else GCL; out = []; t = 0.0032; xp = 0.906; P = lambda x, y, z: V((s * x, y, z)); sd = V((s, 0, 0))
    N = {"low": "561-89-84420" if R else "561-89-83632", "flat": "561-89-85190" if R else "561-89-85132", "door": "561-84-82900" if R else "561-84-83100", "box": "561-84-83140" if R else "561-84-83240",
         "top": "561-89-85520" if R else "561-89-85510", "ubox": "561-84-83160" if R else "561-84-83170", "slant": "561-89-85141" if R else "561-89-85132"}
    zp = lambda y: 4.530 - (y - 1.345) * 0.2009 - 0.018                  # задняя кромка полки стойки (x 1,00)
    yr = lambda z: max(F.RAIL_TOP(z), F.RAIL_TOP(z - 0.03)) + 0.012; zc, zq, zf, zk = 4.180, 3.880, 3.480, 2.400
    # низ: от стойки (x 0,985) внутрь
    y0, y1 = 1.360, 2.150; bm = bmesh.new(); xo = 1.0965                       # у внутренней грани стойки (x 1,10); было 0,985 — труба наддува (наружу до 1,0925) шла сквозь лист
   
    face(bm, [P(xo, y0, zp(y0)), P(xo, y0 + 0.02, zc + 0.02), P(xo, y1, zc + 0.02), P(xo, y1, zp(y1))], t, sd, [(P(xo, y, zp(y) - 0.03), 0.007) for y in (1.45, 1.76, 2.08)])
    face(bm, [P(xo, y0 + 0.02, zc + 0.02), P(xp, yr(zq), zq), P(xp, y1, zq), P(xo, y1, zc + 0.02)], t, V((s, 0, 1)))
    out.append(X.obj(coll, M, "side_cover_low", N["low"], fig, bm, "ext_black"))
    for y in (1.45, 1.76, 2.08):
        out += hexb(coll, M, fig, 0.025, P(xo + t + 0.0002, y, zp(y) - 0.03), sd)
    bm = bmesh.new(); yt = 2.600                                         # плоская панель 21 / 8 и косой верх 11
    face(bm, [P(xp - 0.0036, yr(zq), zq), P(xp - 0.0036, yr(zf), zf), P(xp - 0.0036, yt, zf), P(xp - 0.0036, y1 - 0.10, zq)], t, -sd, [(P(xp - 0.0036, y, zf + 0.018), 0.007) for y in (1.62, 1.92, 2.22)] + [(P(xp - 0.0036, y, zq - 0.018), 0.007) for y in (1.50, 1.74, 1.98)])
    out.append(X.obj(coll, M, "side_cover_flat", N["flat"], fig, bm, "ext_black"))
    bm = bmesh.new()
    face(bm, [P(xo, y1 + 0.004, zp(y1)), P(xo, y1 + 0.004, zc + 0.02), P(xo, yt, zc - 0.06), P(xo, yt, zp(yt))], t, sd)
    face(bm, [P(xo, y1 + 0.004, zc + 0.020), P(xp, y1 + 0.004, zq), P(xp, yt, zf), P(xo, yt, zc - 0.06)][:3], t, V((s, 0.2, 1))); face(bm, [P(xo, y1 + 0.004, zc + 0.02), P(xp, yt, zf), P(xo, yt, zc - 0.06)], t, V((s, 0.2, 1)))
    out.append(X.obj(coll, M, "side_cover_slant", N["slant"], fig, bm, "ext_black"))
    # рама 17: лист с проёмом двери, отбортовки; дверь 0,66 × 0,60
    bm = bmesh.new(); D0, D1, Y0, Y1 = 3.395, 2.780, 1.760, 2.340
    opn = [P(xp, Y0, D0), P(xp, Y0, D1), P(xp, Y1, D1), P(xp, Y1, D0 - 0.09), P(xp, Y1 - 0.13, D0)]
    outl = [P(xp, yr(zf), zf), P(xp, yr(3.10), 3.10), P(xp, 1.70, 2.98), P(xp, 1.72, 2.92), P(xp, 1.66, 2.72), P(xp, 1.92, zk), P(xp, 2.10, zk), P(xp, 2.06, 2.62), P(xp, 2.44, 2.66), P(xp, 2.50, zk), P(xp, yt, zk), P(xp, yt, zf - 0.286), P(xp, yt - 0.25, zf - 0.286), P(xp, yt - 0.41, zf)]
    o0 = V((s * xp, 0, 0)); toU = lambda ps: [(p.z, p.y) for p in ps]
    X.plate(bm, o0 - sd * 0.0, EZ, EY, sd, rpoly(toU(outl), 0.008, 3), t, [rpoly(toU(opn), 0.03, 4)], r=0.0008)
    face(bm, [P(xp + t, yr(zf), zf), P(xp + 0.040, yr(zf), zf), P(xp + 0.040, yt - 0.41, zf), P(xp + t, yt - 0.41, zf)], t, -EZ); face(bm, [P(xp + t, yt, zf - 0.29), P(xp + 0.035, yt, zf - 0.29), P(xp + 0.035, yt, zk), P(xp + t, yt, zk)], t, -EY)
    out.append(X.obj(coll, M, "side_frame", N["door"], fig, bm, "ext_black")); bm = bmesh.new(); g = 0.018; xd = xp + t + 0.0006
    dp = [(D0 + g, Y0 - g), (D1 - g, Y0 - g), (D1 - g, Y1 + g), (D0 - 0.09 + g * 0.5, Y1 + g), (D0 + g, Y1 - 0.13 + g * 0.5)]
    X.plate(bm, V((s * xd, 0, 0)), EZ, EY, sd, rpoly(dp, 0.012, 4), t, [rpoly(rect(2.955, 1.825, 3.035, 1.945), 0.008, 3)], r=0.0008)
    door = X.obj(coll, M, "side_door", N["door"], fig, bm, "ext_black"); X.joint(door, "engine_door_%s" % ("rh" if R else "lh"), "rot", (s * (xd + 0.012), Y1 + g + 0.004, 3.05), (0, 0, s), 0.0, 100.0, "дверь моторного отсека"); out.append(door); bm = bmesh.new()
    X.plate(bm, V((s * (xd + t + 0.0002), 0, 0)), EZ, EY, sd, rpoly(rect(2.945, 1.815, 3.045, 1.955), 0.008, 3), 0.004, [rpoly(rect(2.962, 1.832, 3.028, 1.938), 0.006, 3)], r=0.001); X.plate(bm, V((s * (xd - 0.022), 0, 0)), EZ, EY, sd, rpoly(rect(2.956, 1.826, 3.034, 1.944), 0.006, 3), 0.003, r=0.001)
    X.rev(bm, V((s * (xd - 0.0188), 1.862, 2.995)), sd, [(0.0001, 0.0), (0.014, 0.0), (0.014, 0.014), (0.012, 0.016), (0.0001, 0.016)], 20); out.append(X.obj(coll, M, "side_lock", N["door"], fig, bm, "ext_steel")); bm = bmesh.new()
    for z in (3.215, 2.900):                                              # петли сверху
        for y, h in ((Y1 + g - 0.030, 0.050), (Y1 + g + 0.034, 0.050)):
            X.plate(bm, V((s * (xd + t + 0.0004 if y < Y1 + g else xp + t + 0.0004), 0, 0)), EZ, EY, sd, rpoly(rect(z - 0.045, y - h / 2, z + 0.045, y + h / 2), 0.004, 3), 0.004, r=0.001)
        X.rev(bm, V((s * (xd + 0.012), Y1 + g + 0.004, z - 0.045)), EZ, [(0.0001, 0.0), (0.0070, 0.0), (0.0070, 0.090), (0.0001, 0.090)], 14)
    out.append(X.obj(coll, M, "side_hinge", N["door"], fig, bm, "ext_black"))
    for z, y in ((zf - 0.02, 1.62), (zf - 0.02, 1.92), (zf - 0.02, 2.10), (2.62, 1.98), (2.47, 2.55), (3.00, 2.55)):
        out += hexb(coll, M, fig, 0.025, P(xp + t + 0.0002, y, z), sd)
    # короб 24 / 21 с поручнем 561-84-82950
    bx, zb0, zb1, yb0, yb1 = xp + 0.285, 3.500, 2.960, 1.500, 1.735; bm = bmesh.new()
    x0 = xp + t + 0.0075
    face(bm, [P(x0, yb1, zb0 + 0.10), P(bx - 0.05, yb1, zb0 + 0.10), P(bx, yb1, zb0), P(bx, yb1, zb1), P(x0, yb1, zb1)], t, -EY); face(bm, [P(bx, yb1, zb0), P(bx, yb1, zb1), P(bx, yb0 + 0.06, zb1), P(bx, yb0 - 0.02, zb0)], t, -sd)
    face(bm, [P(bx, yb1, zb0), P(bx - 0.05, yb1, zb0 + 0.10), P(bx - 0.05, yb0 - 0.02, zb0 + 0.10), P(bx, yb0 - 0.02, zb0)], t, -sd); face(bm, [P(x0, yb1, zb0 + 0.10), P(bx - 0.05, yb1, zb0 + 0.10), P(bx - 0.05, yb0 - 0.02, zb0 + 0.10), P(x0, yb0 - 0.02, zb0 + 0.10)], t, -EZ)
    face(bm, [P(x0, yb1, zb1), P(bx, yb1, zb1), P(bx, yb0 + 0.06, zb1), P(x0, yb0 + 0.06, zb1)], t, EZ); out.append(X.obj(coll, M, "side_box", N["box"], fig, bm, "ext_black")); bm = bmesh.new()
    gz = zb0 + 0.035; X.tube(bm, [P(bx - 0.10, yb1 + 0.012, gz), P(bx + 0.055, yb1 + 0.012, gz), P(bx + 0.055, yb1 - 0.235, gz), P(bx + 0.003, yb1 - 0.235, gz)], 0.011, 0.030, 14)
    X.plate(bm, V((0, yb1 + 0.0004, 0)), EX, EZ, EY, rpoly(rect(*sorted((s * (bx - 0.135), s * (bx - 0.085)))[:1], gz - 0.020, sorted((s * (bx - 0.135), s * (bx - 0.085)))[1], gz + 0.020), 0.006, 3), 0.006, r=0.001)
    out.append(X.obj(coll, M, "side_grip", "561-84-82950", fig, bm, "ext_yellow"))
    # верхний короб 30 / 27 у портала и потолок 1 под трубой
    bm = bmesh.new(); u0, u1, w0, w1, v0, v1 = xp + t + 0.0004, xp + 0.150, 2.790, 2.995, 2.375, 2.585
    X.plate(bm, V((s * u1, 0, 0)), EZ, EY, sd, rpoly([(w0, v0 + 0.05), (w0 + 0.05, v0), (w1, v0), (w1, v1), (w0, v1)], 0.006, 3), t, r=0.0008)
    face(bm, [P(u0, v1, w0), P(u1, v1, w0), P(u1, v1, w1), P(u0, v1, w1)], t, -EY); face(bm, [P(u0, v0, w1), P(u1, v0, w1), P(u1, v1, w1), P(u0, v1, w1)], t, -EZ); out.append(X.obj(coll, M, "side_ubox", N["ubox"], fig, bm, "ext_black")); bm = bmesh.new()
    xt = lambda z: 0.78 + (z - 2.8667) * (1.32 - 0.78) / (4.284 - 2.8667); yb = 2.606; za, zb = 4.100, 2.930   # ось трубы
    face(bm, [P(xt(za) + 0.045, yb, za), P(max(xt(zb) + 0.045, xp + 0.060), yb, zb), P(xp + 0.004, yb, zb), P(xp + 0.004, yb, 3.48), P(xt(za) - 0.17, yb, za)], t, EY, [(P(xt(z), yb, z), 0.007) for z in (3.95, 3.60, 3.25)])
    out.append(X.obj(coll, M, "side_top", N["top"], fig, bm, "ext_black"))
    for z in (3.95, 3.60, 3.25):
        out += hexb(coll, M, fig, 0.025, P(xt(z), yb - 0.0002, z), -EY)
    return out


# ================================================================ ступени на рычагах передней подвески
def arm_steps(coll, M, s):
    """Подвесная ступень на А-рычаге — рис. 454 / 473 (J3220-101004 / 101013), поз. 5…15: кронштейны 88411 / 88421 на двух площадках наружной грани ветви C (hd785_susp_front.arm_pads),
    резины 8A350 с втулками 8A590, планки 88340 / 428-T86-1650, ступень 569-54-8A550, болты М10 × 40 ×8 и М12 × 25 ×4. 22.12.2026: ступень вдоль ветви рычага (IMG_1612: дальняя
    резина на 15 пкс выше ближней = 0,25 м дальше); было поперёк машины, кронштейны входили в рычаг снизу на 20 мм. НЕ ПОСТРОЕНО: настил 8A240 / 8A250 с кронштейном (поз. 1…4), поручни (16…18)."""
    import hd785_susp_front as HSF
    fig = GSL if s > 0 else GSR; out = []; pn = ("561-54-88411", "561-54-88421") if s > 0 else ("561-54-88311", "561-54-88321"); pads = HSF.arm_pads('L' if s > 0 else 'R')
    d, n = pads[0][1], pads[0][2]; t = V((-d.x, 0, -d.z)).normalized(); n = V((n.x, 0, n.z)).normalized()      # t — вдоль ветви от опоры C к шкворню, n — наружу
    M0 = V((s * 1.165, 0, 3.500)); M0 -= n * ((M0 - pads[0][0]).dot(n) + 0.045)                                 # середина ступени: резины целиком под рычагом
    yt, yb, L2, th = 0.862, 0.555, 0.168, 0.006; y1, y2 = yt - 0.030, yb + 0.032; hx = (-0.028, 0.028)          # верх и низ резины (IMG_1612; низ рычага 0,89), полушаг резин
    lv = lambda p, y: V((p.x, y, p.z))
    def put(tag, num, bm, m, rho=7850.0): out.append(X.obj(coll, M, tag, num, fig, bm, m, rho))
    for (Pf, d_, n_, v_), e, num in zip(pads, (-1, 1), pn):
        R = M0 + t * (e * L2); f0 = (Pf - R).dot(n) + 0.0004; al = (Pf - R).dot(t)                              # f0 — плоскость площадки от середины резины, al — центр площадки вдоль ветви
        bm = bmesh.new(); X.plate(bm, R - t * 0.005, n, EY, t, rpoly([(-0.050, yb), (0.050, yb), (0.055, yb + 0.09), (0.050, yt), (-0.050, yt), (-0.055, yb + 0.09)], 0.010, 3), 0.010,
                                  [circ(q, y, 0.0081, 18) for q in hx for y in (y1, y2)], r=0.002); put("arm_step_rubber", "561-54-8A350", bm, "ext_rubber", 1200.0)
        # кронштейн: лист на площадке рычага и лапа под резину, согнутая внутрь под рычаг (стык — в углу)
        lo = 0.0112; U = [(lo, y1 - 0.024), (lo + 0.050, y1 - 0.024), (al + 0.060, Pf.y - 0.030), (al + 0.060, Pf.y + 0.028), (al - 0.060, Pf.y + 0.028), (al - 0.060, Pf.y - 0.030), (lo, yt + 0.010)]
        bm = bmesh.new(); X.plate(bm, R + n * f0, t, EY, n, U, th, [circ(al + q * 0.0235, Pf.y, 0.0066, 18) for q in (-1, 1)], r=0.0008)
        X.plate(bm, R + t * lo, n, EY, t, [(-0.050, y1 - 0.024), (f0 + th, y1 - 0.024), (f0 + th, yt + 0.004), (-0.050, yt + 0.004)], th, [circ(q, y1, 0.0056, 18) for q in hx], r=0.0008)
        put("arm_step_bracket", num, bm, "ext_black")
        for q in (-1, 1): out += X.bolt(coll, M, fig, "01010-81225", "01643-31232", 0.012, 0.025, lv(R + n * (f0 + th) + t * (al + q * 0.0235), Pf.y), n)
        # верх резины: планка 88340 с другой стороны от лапы; низ: планка T86 снаружи, болты — в торец ступени
        for y, num2, sd in ((y1, "561-54-88340", -1), (y2, "428-T86-1650", e)):
            bm = bmesh.new(); X.plate(bm, lv(R + t * (sd * 0.0112), y), n, EY, t * sd, rpoly(rect(-0.045, -0.016, 0.045, 0.016), 0.004, 3), 0.005, [circ(q, 0, 0.0056, 18) for q in hx], r=0.0006)
            put("arm_step_plate", num2, bm, "ext_black")
            for q in hx:
                P = lv(R + n * q, y); bm = bmesh.new(); X.rev(bm, P - t * 0.0110, t, [(0.0054, 0.0), (0.0079, 0.0), (0.0079, 0.0220), (0.0054, 0.0220)], 20); put("arm_step_spacer", "569-54-8A590", bm, "ext_zinc")
                out += X.bolt(coll, M, fig, "01010-81040", "01643-31032", 0.010, 0.040, P + t * (sd * 0.0162), t * sd)
    a0 = L2 - 0.0112; bm = bmesh.new(); X.grating(bm, lv(M0 - t * a0 - n * 0.060, y2 + 0.0225), t, n, 2 * a0, 0.120, 0.045, 4, 2); put("arm_step", "569-54-8A550", bm, "ext_black")
    return out


def under_guard(coll, M):
    """Защита под поддоном 561-54-86111: передняя полка к бампера снизу (3 болта М20×40), корыто назад к двум ушам рамы (рис. 679: корыто 0,78 × 1,5 м). Высота — ОЦЕНКА по IMG_1612 (низ y 0,97 у бампера)."""
    out = []; t = 0.006; Q = path2([(4.985, 1.0436), (4.800, 1.0436), (4.720, 0.965), (3.520, 0.930)], [0.02, 0.02], 4); S = Q[-1][0]; bm = bmesh.new()
    X.bent(bm, rpoly([(0, -0.37), (0.19, -0.37), (0.30, -0.33), (S, -0.33), (S, 0.33), (0.30, 0.33), (0.19, 0.44), (0, 0.44)], 0.012, 3), [circ(0.070, x, 0.0105, 14) for x in (-0.300, 0.040, 0.370)] + [X.stadium(S - 0.45, 0.10, 0.24, 0.15)], t, Q, lambda a, b, v: V((v, b, a)), r=0.0015)
    for x in (-0.33, 0.33):
        face(bm, [(x, 0.966, 4.700), (x, 0.932, 3.522), (x, 1.030, 3.522), (x, 1.030, 4.640)], t, (-x, 0, 0), rc=0.01)
    out.append(X.obj(coll, M, "under_guard", "561-54-86111", GUG, bm, "ext_black"))
    for x in (-0.300, 0.040, 0.370):
        out += X.bolt(coll, M, GUG, "01010-82040", "01643-32060", 0.020, 0.040, (x, 1.0372, 4.915), -EY)
    return out


def build_guards(coll, M):
    X.mats(M); n0 = len(coll.objects)
    for s in (1, -1):
        fender(coll, M, s); side_covers(coll, M, s); arm_steps(coll, M, s)
    payload_lamps(coll, M); switch_box(coll, M); rh_mudguard(coll, M); hood(coll, M); under_guard(coll, M)
    return list(coll.objects)[n0:]
