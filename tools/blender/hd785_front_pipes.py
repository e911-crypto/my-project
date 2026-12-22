"""HD785-7 — трубки переднего тормоза и его охлаждения на стойке подвески (каталог LinkOne):
  F4400-029011 (R) / 029024 (L)   — Front Axle (Brake Piping): трубки 9, 14 от регулятора зазора к шлангам 1 на раму;
  F4400-029012A (R) / 029025A (L) — Front Axle (Brake Cooler Piping): трубки 1, 8 от портов цилиндра тормоза вверх по стойке;
  F4400-029013 (R) / 029026 (L)   — Front Axle (Transport): заглушки-головки 3 на верхних фланцах трубок охлаждения;
  F4400-029004 / 029017 (лист 3/3, поз. 26–30) — трубка сапуна бачка 07822-00608 с кронштейном и хомутом.

Строится ПОСЛЕ подвески (hd785_susp_front.build_front) и тормозов (hd785_front_brakes.build_all), в координатах машины.
То, что стоит на самом тормозе (регулятор зазора, колена, болты и кольца портов, разъёмные фланцы), строит
hd785_front_brakes.build_ports; приливы корпуса цилиндра 561-50-8A110 под кронштейны — hd785_susp_front.fig_cyl.

Система стойки: to — наружу от оси стойки, h — вдоль оси (высота в системе стойки), tf — вперёд.

ОЦЕНКА (в каталоге только рисунки без размеров, в мануале трассы нет): вся трасса, диаметры трубок (тормоз Ø10,
охлаждение Ø38), места хомутов и кронштейнов, форма кронштейнов, пластины, рукоятки, точки шлангов на раме.
НЕ ПОСТРОЕНО: 029013/026 поз. 1, 2 — пробки 07376-70422 ×2 с кольцами 02896-61012 ×2: это транспортные заглушки
тех же торцов трубок 9, 14, на которых в рабочем состоянии стоят шланги 1 (одновременно стоять не могут).
"""
import math
import bpy, bmesh
from mathutils import Vector
import mlib
from mlib import tube as _mtube, cut
import hd785_susp_front as HSF
import hd785_front_brakes as HFB
from hd785_front_brakes import cones, torus, annular_prism, prism, obox, join, put, bolt_w, clean, Cuts, RUBBER

FX, R_HUB, Z_HUB = 4.325 / 2, 1.345, 2.85
FIG_TR = {+1: "F4400-029026", -1: "F4400-029013"}
PN = {
    -1: dict(t9="561-43-84822", t14="561-43-84832", spiral="08210-02905", plate="561-44-84660",
             c1="561-61-8A740", c8="561-61-8A730", brk="561-61-8A780", ub="07283-34346", ubtag="скоба"),
    +1: dict(t9="561-43-84843", t14="561-43-84852", spiral="08210-02903", plate="561-44-84670",
             c1="561-61-8A720", c8="561-61-8A710", brk="561-61-8A770", ub="07283-34949", ubtag="хомут"),
}
TF_B, TO_B = 0.215, (0.062, 0.118)      # вертикальные участки трубок тормоза: перед стойкой, рядом с трубкой клапана
TO_BOLT = 0.085                       # болт пары хомутов — между трубками
TF_PAD = 0.230                        # плоскость пластин под хомуты (пластина 3, кронштейн 25, полка кронштейна L)
H_A, H_BR, H_TOP, H_END = HSF.H_PAD_A, 1.83, 2.17, 2.02   # хомуты A (пластина 3), B у R (кронштейн 25), верх дуги трубок, торцы трубок (вниз); 22.12.2026: на 0,13 м ниже — кожух стойки доходит до 2,26
TO_A = (HSF.TO_PAD_A + 0.028, HSF.TO_PAD_A - 0.028)                 # нисходящие концы трубок тормоза (хомуты A) — по другую сторону от трубки клапана
TF_C, TO_C = 0.2846, (0.26, 0.185)    # вертикальные участки трубок охлаждения (1, 8)
H_CB, H_CTOP = 1.93, 2.00             # кронштейн трубок охлаждения и их верхние фланцы


def tube(coll, pts, r, mat, seg=12):
    o = _mtube(coll, "tmp", [tuple(p) for p in pts], r, mat, seg)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data); bm.free()
    return o


def bend(pts, rho, n=6):
    """Скругление углов ломаной радиусом rho (гнутая трубка)."""
    pts = [Vector(p) for p in pts]; out = [pts[0]]
    for a, b, c in zip(pts[:-2], pts[1:-1], pts[2:]):
        u, v = (a - b).normalized(), (c - b).normalized()
        ang = u.angle(v)
        if ang > math.pi - 1e-3:
            out.append(b); continue
        t = min(rho / math.tan(ang / 2), 0.45 * (a - b).length, 0.45 * (c - b).length)
        r = t * math.tan(ang / 2)
        cen = b + (u + v).normalized() * (r / math.sin(ang / 2))
        p0, p1 = b + u * t, b + v * t
        for k in range(n + 1):
            w = (p0 - cen).lerp(p1 - cen, k / n).normalized() * r
            out.append(cen + w)
    out.append(pts[-1])
    return out


def spiral(coll, pts, R, wire, pitch, mat):
    """Спиральная защита вокруг шланга: винтовая линия вдоль ломаной pts."""
    pts = [Vector(p) for p in pts]
    seg = [(b - a).length for a, b in zip(pts[:-1], pts[1:])]
    L = sum(seg); N = int(L / pitch * 10)
    t0 = (pts[1] - pts[0]).normalized()
    nrm = t0.orthogonal().normalized()
    out = []; i = 0; acc = 0.0
    for k in range(N + 1):
        sdist = L * k / N
        while i < len(seg) - 1 and acc + seg[i] < sdist:
            acc += seg[i]; i += 1
        tg = (pts[i + 1] - pts[i]).normalized()
        nrm = (nrm - tg * nrm.dot(tg)).normalized()
        bn = tg.cross(nrm)
        p = pts[i] + tg * (sdist - acc)
        th = 2 * math.pi * sdist / pitch
        out.append(p + (nrm * math.cos(th) + bn * math.sin(th)) * R)
    return tube(coll, out, wire, mat, seg=6)


def tower_out(y, z, right):
    """|x| наружной стенки башни рамы v3 на высоте y у станции z — по полю отливки hd785_frame_v3."""
    import numpy as np
    import hd785_frame_v3 as F3
    xs = np.arange(1.20, 0.70, -0.0005); f = F3.tower_solid(np.c_[xs, np.full(len(xs), y), np.full(len(xs), z)], right); i = np.nonzero(f <= 0)[0]
    assert len(i), (y, z); return float(xs[i[0]])


def ubolt(coll, C, w, dleg, Ru, Lleg, mat, rod=0.005):
    """U-образная скоба вокруг трубы: центр C, ноги на ±w·Ru, уходят вдоль dleg на Lleg."""
    C, w, dleg = Vector(C), Vector(w), Vector(dleg)
    pts = [C + w * Ru + dleg * Lleg]
    for k in range(13):
        a = math.pi * k / 12
        pts.append(C + w * (Ru * math.cos(a)) - dleg * (Ru * math.sin(a)))
    pts.append(C - w * Ru + dleg * Lleg)
    return tube(coll, pts, rod, mat, seg=10)


def build_side(coll, M, side):
    st, rb = M["steel"], M["rubber"]
    sx = HSF.SIDE[side]['sx']; s = sx
    pn = PN[s]; fp, fc, ft = HFB.FIG_PIPE[s], HFB.FIG_COOL[s], FIG_TR[s]
    f3 = HFB.FIG_BRK[s][2]
    P = lambda to, h, tf: Vector(HSF.S2W(side, (sx * (HSF.RX + to), h, HSF.FZ + tf)))
    o0 = P(0, 2.0, 0)
    eo, eh, ef = (P(1, 2.0, 0) - o0).normalized(), (P(0, 3.0, 0) - o0).normalized(), (P(0, 2.0, 1) - o0).normalized()
    S = lambda w: (round((Vector(w) - o0).dot(eo), 5), round((Vector(w) - o0).dot(eh) + 2.0, 5), round((Vector(w) - o0).dot(ef), 5))
    hub = Vector((s * FX, R_HUB, Z_HUB))
    pp = HFB.port_points(s)
    dv = Vector((-s, 0.0, 0.0))
    CT = Cuts(coll, st); O = {}
    pr = lambda poly, h0, h1: prism(coll, [P(a, h0, b) for a, b in poly], eh * (h1 - h0), st)

    # ================= рис. 029011 / 029024 — трубки тормоза
    # По рисунку каталога: трубки 9, 14 поднимаются по стойке (хомуты B), наверху переходят на другую сторону и
    # ЗАГИБАЮТСЯ ВНИЗ (хомуты A на пластине 3); шланги 1 подходят к ним СНИЗУ и висят U-образной петлёй, спираль 2 — внизу петли.
    # пластина 3 на приливе корпуса цилиндра: 2 болта 4 с шайбами 5
    # 3 пластина: плоское основание на приливе корпуса цилиндра (2 болта 4 с шайбами 5) и круглая стойка под хомуты (рис., вид A)
    tmA = (TO_A[0] + TO_A[1]) / 2
    foot = obox(coll, P(tmA, H_A, 0.174), eo, eh, ef, 0.080, 0.100, 0.008, st)
    O["pl3"] = clean(HFB.union(foot, cones(coll, [{"r": 0.011, "L": 0.0335, "seg": 32, "c": tuple(P(tmA, H_A, 0.19475)), "d": tuple(ef)}], st)))
    for dh in (-0.032, 0.032):
        bolt_w(coll, fp, "01010-81230", "01643-31232", P(tmA, H_A + dh, 0.178), ef, 0.012, 0.030, st, CT, ("pl3",))
    pads = [("pl3", H_A, "01010-81260", 0.060, (TO_A[1], TO_A[0]), 1)]
    if s < 0:                                           # 25 кронштейн на трубке клапана 561-50-83310: скоба 26, гайки 27, шайбы 28
        O["b25"] = pr([(-0.04, TF_PAD), (0.135, TF_PAD), (0.135, TF_PAD + 0.008), (-0.04, TF_PAD + 0.008)], H_BR - 0.02, H_BR + 0.02)
        put(ubolt(coll, P(0.0, H_BR, 0.26), eo, -ef, 0.025, 0.05, st), "скоба", "07283-34346", fp)
        for sg in (-1, 1):
            CT.hole("b25", P(sg * 0.025, H_BR, TF_PAD), ef, 0.0055, -0.01, 0.02, 12)
            put(annular_prism(coll, "tmp", P(sg * 0.025, H_BR, TF_PAD), -ef, 0.0105, 0.0055, 0.002, 36, st), "шайба", "01643-31032", fp)
            put(annular_prism(coll, "tmp", P(sg * 0.025, H_BR, TF_PAD - 0.002), -ef, 0.0098, 0.0052, 0.008, 6, st), "гайка", "01597-01009", fp)
        pads.append(("b25", H_BR, "01010-81270", 0.070, TO_B, -1))
    else:                                               # у L кронштейна 25 нет: вторая пара хомутов — на полке кронштейна 13
        pads.append(("cbr", H_CB, "01010-81270", 0.070, TO_B, -1))
    # хомуты 19 с подушками 20 и болтом 21 / 23 с шайбой 22 / 24
    zn = M.get("zinc", st)
    R1, R2 = 0.012, 0.015
    def saddle(ta, tb, sg):
        """Хомут 19 — седловидная пластина: две дуги вокруг подушек и плоская перемычка с отверстием под болт."""
        G, W = 0.0005, 0.0035                                  # зазор между половинами и верх перемычки
        a0, g2, g1 = math.asin(W / R2), math.asin(G / R2), math.asin(G / R1); poly = []; N = 24
        for i in range(N + 1):                                 # наружная дуга вокруг ta
            a = (math.pi - g2) - (math.pi - g2 - a0) * i / N
            poly.append((ta + R2 * math.cos(a), TF_B + sg * R2 * math.sin(a)))
        for i in range(N + 1):                                 # наружная дуга вокруг tb
            a = (math.pi - a0) - (math.pi - a0 - g2) * i / N
            poly.append((tb + R2 * math.cos(a), TF_B + sg * R2 * math.sin(a)))
        for i in range(N + 1):                                 # внутренняя дуга вокруг tb (обратно)
            a = g1 + (math.pi - 2 * g1) * i / N
            poly.append((tb + R1 * math.cos(a), TF_B + sg * R1 * math.sin(a)))
        for i in range(N + 1):
            a = g1 + (math.pi - 2 * g1) * i / N
            poly.append((ta + R1 * math.cos(a), TF_B + sg * R1 * math.sin(a)))
        return poly
    for host, hc, pnb, Lb, (ta, tb), side_b in pads:
        tm = (ta + tb) / 2
        for to in (ta, tb):                                    # 20 подушки — круглые резиновые втулки на трубках
            put(annular_prism(coll, "tmp", P(to, hc - 0.013, TF_B), eh, 0.01194, 0.0052, 0.026, 36, rb, 16), "подушка", "07095-10421", fp, RUBBER)
        for sg in (-1, 1):                                     # 19 хомуты — две седловидные пластины с обеих сторон
            cl = pr(saddle(ta, tb, sg), hc - 0.013, hc + 0.013)
            cut(cl, cones(coll, [{"r": 0.0066, "L": 0.02, "seg": 16, "c": tuple(P(tm, hc, TF_B)), "d": tuple(ef)}], st))
            cl.data.materials.clear(); cl.data.materials.append(zn)
            put(clean(cl), "хомут", "07094-30417", fp)
        bolt_w(coll, fp, pnb, "01643-31232", P(tm, hc, TF_B + side_b * 0.0035), ef * side_b, 0.012, Lb, st, CT, (host,))
    dn = -eh
    for k, key in enumerate(("t9", "t14")):
        E = hub + pp["el"][k] + Vector((0, 0.002, 0))
        to_e, h_e, tf_e = S(E)
        hx, ht = 1.72 + 0.04 * k, H_TOP + 0.04 * k
        D = P(TO_A[k], H_END, TF_B)                                     # торец трубки — вниз
        pts = bend([E, P(to_e, hx, tf_e), P(to_e, hx, TF_B), P(TO_B[k], hx, TF_B), P(TO_B[k], ht, TF_B), P(TO_A[k], ht, TF_B), D], 0.025)
        up = Vector((0, 1, 0))
        parts = [tube(coll, pts, 0.005, zn),
                 annular_prism(coll, "tmp", E - up * 0.010, up, 0.011, 0.0083, 0.010, 6, st),
                 cones(coll, [{"r": 0.011, "L": 0.006, "seg": 6, "c": tuple(E + up * 0.003), "d": tuple(up)}], st),
                 cones(coll, [{"r": 0.008, "L": 0.012, "seg": 16, "c": tuple(D - dn * 0.006), "d": tuple(dn)}], st)]
        put(join(parts), "трубка", pn[key], fp)
        put(torus(coll, tuple(D + dn * 0.001), tuple(dn), 0.0045, 0.001, rb), "кольцо уплотнительное", "02896-61012", fp, RUBBER)
        # шланг 1 — резиновый рукав высокого давления: гибкий, висит свободной U-образной петлёй (кривая Безье, без изломов);
        # запас длины — на ход подвески и поворот колеса; наименьший радиус изгиба в петле ≈ 0,15 м
        # второй конец — на стенке лонжерона рамы (угловой штуцер вниз): ОЦЕНКА, НЕТ ДАННЫХ (трубопровод рамы — другой рисунок)
        zb_ = D.z + (-0.035 if k == 0 else 0.035); Fb = Vector((s * (tower_out(1.80, zb_, s < 0) + 0.0151), 1.80, zb_))          # угольник — на наружной стенке башни рамы v3 (было x 0,905)
        A0, A3 = D + dn * 0.014, Fb + Vector((0, -0.031, 0))
        sag = 0.42 - 0.10 * k
        A1, A2 = A0 + dn * sag, A3 + Vector((0, -sag, 0))
        hp = [D + dn * 0.002] + [A0 * (1 - u) ** 3 + A1 * (3 * u * (1 - u) ** 2) + A2 * (3 * u * u * (1 - u)) + A3 * u ** 3
                                 for u in [i / 56 for i in range(57)]] + [Fb + Vector((0, -0.019, 0))]
        hose = [tube(coll, hp, 0.0085, rb),
                annular_prism(coll, "tmp", D - dn * 0.008, dn, 0.011, 0.0083, 0.010, 6, st),
                cones(coll, [{"r": 0.011, "L": 0.012, "seg": 6, "c": tuple(D + dn * 0.008), "d": tuple(dn)}], st),
                cones(coll, [{"r": 0.011, "L": 0.012, "seg": 6, "c": tuple(Fb + Vector((0, -0.025, 0))), "d": (0, 1, 0)},
                             {"r": 0.007, "L": 0.010, "seg": 16, "c": tuple(Fb + Vector((0, -0.014, 0))), "d": (0, 1, 0)},
                             {"r": 0.007, "L": 0.002, "seg": 16, "c": tuple(Fb + Vector((-s * 0.010, 0, 0))), "d": (1, 0, 0)},
                             {"r": 0.013, "L": 0.004, "seg": 6, "c": tuple(Fb + Vector((-s * 0.013, 0, 0))), "d": (1, 0, 0)}], st),
                obox(coll, Fb, Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0)), 0.018, 0.018, 0.018, st)]
        put(join(hose), "шланг", "02765-00412", fp, 1400.0)                # резина — рукав, сталь — концевые штуцеры
        put(spiral(coll, hp[18:41], 0.0085 + 0.0012, 0.0015, 0.012, M.get("plastic", rb)), "спираль защитная", pn["spiral"], fp, 950.0)

    # ================= рис. 029012A / 029025A — трубки охлаждения тормоза
    poly = [(0.135, 0.055), (0.147, 0.055), (0.147, TF_C - 0.031), (0.30, TF_C - 0.031), (0.30, TF_C - 0.019), (0.135, TF_C - 0.019)]
    if s > 0:
        poly += [(0.135, TF_PAD + 0.008), (0.035, TF_PAD + 0.008), (0.035, TF_PAD), (0.135, TF_PAD)]
    O["cbr"] = pr(poly, H_CB - 0.03, H_CB + 0.03)
    for dh in (-0.018, 0.018):
        bolt_w(coll, fc, "01010-81235", "01643-31232", P(0.147, H_CB + dh, 0.075), eo, 0.012, 0.035, st, CT, ("cbr",))
    for k, key in enumerate(("c1", "c8")):
        b, rr, tt = pp["cool"][k]; b = hub + b
        q = b + dv * ((S(b)[0] - TO_C[k]) / dv.dot(-eo))                     # от фланца — строго по оси порта
        parts = [tube(coll, bend([b, q, P(TO_C[k], H_CTOP - 0.024, TF_C)], 0.045, 8), 0.019, st, seg=24)]
        if s < 0:
            parts.append(annular_prism(coll, "tmp", b, dv, 0.0245, 0.019, 0.006, 36, st, 32))
        else:
            fl = obox(coll, b + dv * (HFB.CP_T / 2), rr, tt, dv, 0.072, 0.072, HFB.CP_T, st)
            cut(fl, cones(coll, [{"r": 0.019, "L": 0.05, "seg": 24, "c": tuple(b), "d": tuple(dv)}] +
                         [{"r": 0.0066, "L": 0.05, "seg": 12, "c": tuple(b + rr * (0.025 * i) + tt * (0.025 * j)), "d": tuple(dv)}
                          for i in (-1, 1) for j in (-1, 1)], st))
            parts.append(clean(fl))
        Ct = P(TO_C[k], H_CTOP, TF_C)
        blk = obox(coll, Ct - eh * 0.012, eo, ef, eh, 0.064, 0.064, 0.024, st)
        cut(blk, cones(coll, [{"r": 0.0215, "L": 0.008, "seg": 32, "c": tuple(Ct), "d": tuple(eh)}] +
                      [{"r": 0.0055, "L": 0.044, "seg": 12, "c": tuple(Ct + eo * (0.022 * i) + ef * (0.022 * j)), "d": tuple(eh)}
                       for i in (-1, 1) for j in (-1, 1)] +
                      [{"r": 0.0052, "L": 0.022, "seg": 12, "c": tuple(Ct - eh * 0.012 + ef * 0.032), "d": tuple(ef)}], st))
        parts.append(clean(blk))
        put(join(parts), "трубка", pn[key], fc)
        pb = Ct - eh * 0.012 + ef * 0.032                                     # 3 пробка контрольная с кольцом 2 — на верхнем фланце
        put(cones(coll, [{"r": 0.005, "L": 0.010, "seg": 12, "c": tuple(pb - ef * 0.005), "d": tuple(ef)},
                         {"r": 0.009, "L": 0.007, "seg": 6, "c": tuple(pb + ef * 0.0055), "d": tuple(ef)}], st), "пробка", "07040-11007", fc)
        put(torus(coll, tuple(pb + ef * 0.001), tuple(ef), 0.0062, 0.001, rb), "кольцо уплотнительное", "07002-61023", fc, RUBBER)
        # скоба 18 (L — хомут 16) вокруг трубки на полке кронштейна, шайбы 19 и гайки 20
        Cu = P(TO_C[k], H_CB, TF_C); tb = TF_C - 0.031
        put(ubolt(coll, Cu, eo, -ef, 0.024, 0.05, st), pn["ubtag"], pn["ub"], fc)
        for sg in (-1, 1):
            q = P(TO_C[k] + sg * 0.024, H_CB, tb)
            CT.hole("cbr", q, ef, 0.0055, -0.01, 0.02, 12)
            put(annular_prism(coll, "tmp", q, -ef, 0.0105, 0.0055, 0.002, 36, st), "шайба", "01643-31032", fc)
            put(annular_prism(coll, "tmp", q - ef * 0.002, -ef, 0.0098, 0.0052, 0.008, 6, st), "гайка", "01597-01009", fc)
        # ---- рис. 029013 / 029026: головка 3 на верхнем фланце, 2 полуфланца 4, 4 болта 5 с шайбами 6, кольцо 7
        put(cones(coll, [{"r": 0.0245, "L": 0.006, "seg": 32, "c": tuple(Ct + eh * 0.003), "d": tuple(eh)},
                         {"r": 0.019, "L": 0.014, "seg": 32, "c": tuple(Ct + eh * 0.013), "d": tuple(eh)}], st), "головка", "07378-11200", ft)
        put(torus(coll, tuple(Ct - eh * 0.0015), tuple(eh), 0.0195, 0.0014, rb), "кольцо уплотнительное", "07000-B3038", ft, RUBBER)
        for i in (-1, 1):
            h = obox(coll, Ct + eh * 0.007 + ef * (0.0165 * i), eo, ef, eh, 0.064, 0.031, 0.014, st)
            cut(h, cones(coll, [{"r": 0.0195, "L": 0.05, "seg": 32, "c": tuple(Ct), "d": tuple(eh)}] +
                         [{"r": 0.0056, "L": 0.05, "seg": 12, "c": tuple(Ct + eo * (0.022 * j) + ef * (0.022 * i)), "d": tuple(eh)} for j in (-1, 1)], st))
            cut(h, cones(coll, [{"r": 0.0250, "L": 0.014, "seg": 32, "c": tuple(Ct), "d": tuple(eh)}], st))
            put(clean(h), "полуфланец", "07371-31255", ft)
            for j in (-1, 1):
                bolt_w(coll, ft, "07372-21035", "01643-51032", Ct + eh * 0.014 + eo * (0.022 * j) + ef * (0.022 * i), eh, 0.010, 0.035, st)
    # 21 / 19 рукоятка на стенке кронштейна: 4 болта 22 / 20 с шайбами
    gp = []
    for tf in (0.12, 0.185):
        ft_ = obox(coll, P(0.150, H_CB, tf), ef, eh, eo, 0.030, 0.062, 0.006, st)
        cut(ft_, cones(coll, [{"r": 0.0056, "L": 0.02, "seg": 12, "c": tuple(P(0.150, H_CB + dh, tf)), "d": tuple(eo)} for dh in (-0.02, 0.02)], st))
        gp.append(clean(ft_))
        for dh in (-0.02, 0.02):
            bolt_w(coll, fc, "01010-81030", "01643-31032", P(0.153, H_CB + dh, tf), eo, 0.010, 0.030, st, CT, ("cbr",))
    gp.append(tube(coll, bend([P(0.153, H_CB, 0.12), P(0.205, H_CB, 0.12), P(0.205, H_CB, 0.185), P(0.153, H_CB, 0.185)], 0.018), 0.008, st))
    put(join(gp), "рукоятка", "561-54-8A830", fc)

    # ================= рис. 029004 / 029017 (3/3), поз. 26–30 — трубка сапуна бачка
    a = math.radians(330.0)
    rr, tt = Vector(HFB.rad_dir(a)), Vector(HFB.tang(a))
    V0 = hub + HFB.vent_start(s)
    bb = hub + Vector(HFB.pos(s, HFB.FACE_U, 0.462, a))                       # болт 30 в приливе обода цилиндра 1
    q2 = bb - tt * 0.020 + dv * 0.010; q1 = q2 - tt * 0.05
    X = lambda u, y, z: Vector((s * (FX + u), y, z))
    rear = Vector((0.0, 0.0, -1.0))                                           # отвод назад под плитой рычага, подъём за её кромкой
    pts = bend([V0, V0 + rear * 0.012, X(-0.347, V0.y, V0.z - 0.035), X(-0.347, V0.y, 2.47), X(-0.347, q1.y - 0.06, 2.47), q1,
                q2 + tt * 0.004], 0.012)
    put(tube(coll, pts, 0.003, st, seg=12), "трубка", "07822-00608", f3)
    br = obox(coll, bb + dv * 0.002 - tt * 0.008, rr, tt, dv, 0.030, 0.046, 0.004, st)
    cut(br, cones(coll, [{"r": 0.0066, "L": 0.02, "seg": 12, "c": tuple(bb), "d": tuple(dv)}], st))
    put(clean(br), "кронштейн", "195-49-37150", f3)
    cl = prism(coll, [bb + dv * w + tt * t - rr * 0.008 for t, w in ((0.012, 0.004), (0.012, 0.006), (-0.0165, 0.006), (-0.0165, 0.0135),
                                                                 (-0.0235, 0.0135), (-0.0235, 0.004))], rr * 0.016, st)
    cut(cl, cones(coll, [{"r": 0.0068, "L": 0.02, "seg": 16, "c": tuple(bb), "d": tuple(dv)}], st))
    cut(cl, cones(coll, [{"r": 0.00302, "L": 0.03, "seg": 12, "c": tuple(q2), "d": tuple(tt)}], st))
    put(clean(cl), "хомут", "04434-51012", f3)
    bolt_w(coll, f3, "01010-81225", "01643-31232", bb + dv * 0.006, dv, 0.012, 0.025, st)

    CT.apply(O)
    put(O["pl3"], "пластина", pn["plate"], fp)
    if "b25" in O:
        put(O["b25"], "кронштейн", "561-43-84810", fp)
    put(O["cbr"], "кронштейн", pn["brk"], fc)


def build_pipes(coll, M):
    for side in ("R", "L"):
        before = set(coll.objects)
        tmp = mlib.collection("pipes_tmp_" + side)
        build_side(tmp, M, side)
        for o in list(tmp.objects):
            coll.objects.link(o); tmp.objects.unlink(o)
    return coll
