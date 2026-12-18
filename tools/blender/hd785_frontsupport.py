"""Опоры двигателя SAA12V140E-3 (HD785-7) — каталог A2250-001001 «Front Support and Bracket» (рис. 58).

Спереди: опора 6215-21-3710 — кольцо на цапфе передней крышки с двумя стойками и лапами; под лапами балка-кронштейн 561-01-81211,
2 болта 01010-62085 (M20×85) с шайбами 01643-32060. Кольцо на цапфе удерживает крышка 6219-21-3510 (hd785_geartrain).
Сзади: 2 кронштейна 561-01-61121 на боковых площадках картера маховика, по 2 штифта 04020-01434 и 4 болта 01010-62050 (M20×50)
с шайбами 01643-32060.
Размеры — ОЦЕНКА по рисунку.
"""
import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_frame as HF  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_block as HB  # noqa: E402
import hd785_geartrain as HG  # noqa: E402
import hd785_housing as HHS  # noqa: E402

FIG = "A2250-001001"
RHO = 7850.0
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
SX1, SX0 = HG.X_CV1 - 0.0095, HG.X_TR + 0.0005        # опора вдоль оси: задняя и передняя плоскости
R_IN, R_OUT = HG.R_TR + 0.0002, 0.112
Y_FT0, Y_FT1 = -0.215, -0.185                         # лапы
Z_FT = 0.200
FX0, FX1 = -0.830, -0.732                             # лапы и балка вдоль оси
PLT, SHELF = 0.022, 0.110                             # задний кронштейн: толщина плиты и вылет полки
BEAM_END, FRONT_HOLES = 0.462, (0.310, 0.410)        # балка 561-01-81211: конец и отверстия под 2 подушки на сторону (ОЦЕНКА)
SH_X0, SH_X1, REAR_HOLES = 0.630, 0.795, (0.668, 0.757)   # полка заднего кронштейна вдоль оси и отверстия под 2 подушки 287-01-18340 (ОЦЕНКА)
REAR_HOLE_OUT = PLT + 0.065                           # отверстия полки от плиты кронштейна наружу


def _arc(r, a0, a1, n):
    return [(r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def build_front_support(coll, M):
    HW._fig(FIG)
    new = lambda tag, bm, mat="steel", smooth=False: HF._obj(coll, M, tag, bm, mat, RHO, smooth)
    ob = lambda tag, pn, o, m=None: HW._mark(o, tag, pn, HB._vol(o) * RHO if m is None else m)
    cut = lambda o, fn: (lambda b: (fn(b), HB._boolean(o, b)))(bmesh.new())
    add = lambda o, fn: (lambda b: (fn(b), HB._boolean(o, b, "UNION")))(bmesh.new())
    circ = lambda c, r, n=32: [(c[0] + r * math.cos(2 * math.pi * k / n), c[1] - r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    # ---- опора 6215-21-3710: контур (z, y) — дуга кольца, стойки к лапам, нижняя связь
    top = _arc(R_OUT, -22, 202, 40)                    # от правой стойки через верх к левой
    outl = [(Z_FT + 0.035, Y_FT0), (Z_FT + 0.0353, Y_FT1), (Z_FT - 0.035, Y_FT1 + 0.0003)] + top + [(-Z_FT + 0.035, Y_FT1), (-Z_FT - 0.035, Y_FT1 + 0.0003), (-Z_FT - 0.0353, Y_FT0 + 0.0003)]
    wins = [[(0.048, -0.178), (0.150, -0.1783), (0.118, -0.108)], [(-0.150, -0.178), (-0.048, -0.1783), (-0.118, -0.108)], [(-0.030, -0.1786), (0.030, -0.1789), (0.0, -0.136)]]
    bm = bmesh.new(); HF._prism_zy(bm, HF._ccw(outl), SX0, SX1, [circ((0, 0), R_IN, 48)] + [HF._ccw(w)[::-1] for w in wins])
    sup = new("front_support", bm)
    add(sup, lambda b: [HF._box(b, FX0, FX1, Y_FT0 + 0.0004, Y_FT1 - 0.0004, min(s * (Z_FT - 0.0346), s * (Z_FT + 0.0349)), max(s * (Z_FT - 0.0346), s * (Z_FT + 0.0349))) for s in (1, -1)])
    HF._drill(sup, [(Vector(((FX0 + SX0) / 2 - 0.004, Y_FT1, s * Z_FT)), -Y, 0.0105, 0.031) for s in (1, -1)])
    if os.environ.get("GT_DBG"): print("SUP", len(sup.data.vertices), HB._vol(sup))
    ob("front_support", "6215-21-3710", sup)
    xb = (FX0 + SX0) / 2 - 0.004                        # болты лап — перед стойками
    # ---- балка-кронштейн 561-01-81211 под лапами
    # концы балки — площадки под две подушки 569-01-81130 на каждую сторону (B0100-001001: 4 подушки, 4 болта, пластина с 2 отверстиями);
    # было: площадка 0,30…0,40 с одним отверстием 0,36 (ОЦЕНКА) — две подушки Ø90 на неё не помещались
    half = [(0.0, -0.265), (BEAM_END, -0.2653), (BEAM_END + 0.0003, -0.245), (0.262, -0.2453), (0.245, Y_FT0), (0.150, Y_FT0 - 0.0003), (0.125, -0.235), (0.0, -0.2353)]
    prof = half + [(-z, y + 0.0002) for z, y in half[::-1][1:-1]]
    bm = bmesh.new(); HF._prism_zy(bm, HF._ccw(prof), FX0, FX1)
    beam = new("front_support_bracket", bm)
    HF._drill(beam, [(Vector((xb, Y_FT0, s * Z_FT)), -Y, 0.0102, 0.052) for s in (1, -1)] + [(Vector(((FX0 + FX1) / 2, -0.245, s * zh)), -Y, 0.0100, 0.022) for s in (1, -1) for zh in FRONT_HOLES])
    if os.environ.get("GT_DBG"): print("BEAM", len(beam.data.vertices), HB._vol(beam))
    ob("front_support_bracket", "561-01-81211", beam)
    for s in (1, -1):
        bm = bmesh.new(); HF._tube(bm, (xb, Y_FT1, s * Z_FT), Y, 0.0105, 0.0185, 0.004, 20)
        ob("front_support_washer", "01643-32060", new("front_support_washer", bm, "steel", True))
        bm = bmesh.new(); HF._bolt(bm, (xb, Y_FT1 + 0.004, s * Z_FT), Y, 0.020, 0.085)
        ob("front_support_bolt", "01010-62085", new("front_support_bolt", bm, "steel", True))
    # ---- задние кронштейны 561-01-61121 на площадках картера маховика
    zp = HHS.PAD_Z[1]
    x0, x1 = 0.655, 0.770
    for s in (1, -1):
        zz = lambda d: s * (zp + d)
        zb = lambda a, b_: (min(zz(a), zz(b_)), max(zz(a), zz(b_)))
        bm = bmesh.new(); HF._prism_uv(bm, (0, 0, zz(0.0)), X, Y, Z * s, HF._ccw([(x0, -0.085), (x1, -0.0853), (x1 + 0.0003, 0.085), (x0, 0.0853)]), PLT,
                                       [circ(p, 0.0108, 20) if s > 0 else circ(p, 0.0108, 20) for p in HHS.MNT_B])
        br = new("rear_support_bracket", bm)
        add(br, lambda b: HF._box(b, SH_X0, SH_X1, -0.085, -0.063, *zb(PLT - 0.002, PLT + SHELF)))
        def shelf(b):
            for xa, xc in ((SH_X0, SH_X0 + 0.012), (SH_X1 - 0.012, SH_X1)):   # рёбра — по краям полки: при x0/x1 пластины задевали болты подушек (BVH: 120 пар)
                HF._prism_uv(b, (xa, 0, 0), Z * s, Y, X, HF._ccw([(zp + PLT - 0.002, -0.065), (zp + PLT + SHELF, -0.0653), (zp + PLT - 0.0017, 0.060)]), xc - xa)
        add(br, shelf)
        HF._drill(br, [(Vector((x, y, zz(0.0))), Z * s, 0.0071, 0.0205) for x, y in HHS.MNT_D] + [(Vector((xh, -0.063, zz(REAR_HOLE_OUT))), -Y, 0.0100, 0.024) for xh in REAR_HOLES])
        if os.environ.get("GT_DBG"): print("RBR", len(br.data.vertices), HB._vol(br))
        ob("rear_support_bracket", "561-01-61121", br)
        for x, y in HHS.MNT_D:
            bm = bmesh.new(); HF._cyl(bm, (x, y, zz(-0.014)), Z * s, 0.0070, 0.034, 16)
            ob("rear_support_dowel", "04020-01434", new("rear_support_dowel", bm, "steel", True))
        for x, y in HHS.MNT_B:
            bm = bmesh.new(); HF._tube(bm, (x, y, zz(PLT)), Z * s, 0.0105, 0.0185, 0.004, 20)
            ob("rear_support_washer", "01643-32060", new("rear_support_washer", bm, "steel", True))
            bm = bmesh.new(); HF._bolt(bm, (x, y, zz(PLT + 0.004)), Z * s, 0.020, 0.050)
            ob("rear_support_bolt", "01010-62050", new("rear_support_bolt", bm, "steel", True))
    return coll
