"""Опоры двигателя SAA12V140E-3 (HD785-7) — каталог A2250-001001 «Front Support and Bracket» (рис. 58).

Спереди: опора 6215-21-3710 — кольцо на цапфе передней крышки с двумя стойками и лапами; под лапами балка-кронштейн 561-01-81211,
2 болта 01010-62085 (M20×85) с шайбами 01643-32060. Кольцо на цапфе удерживает крышка 6219-21-3510 (hd785_geartrain).
Сзади: 2 кронштейна 561-01-61121 на боковых площадках картера маховика, по 2 штифта 04020-01434 и 4 болта 01010-62050 (M20×50)
с шайбами 01643-32060.
22.12.2026 балка и опора перестроены по рис. 58 и 174 — рисунки изометрические, масштаб 3,215 мм/пкс по шагу крышек головок (190 мм =
59,1 пкс), docs/measure/engine_mounts_B0100.md. Было: отверстия под подушки поперёк двигателя (z 0,31 / 0,41), концы балки на y −0,245.
Стало: на каждом конце лапа с двумя отверстиями ВДОЛЬ двигателя, z ±0,551, верх лапы y −0,366.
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
Y_FT0, Y_FT1 = -0.229, -0.181                         # лапы опоры: низ и верх (рис. 58: 0,181 от оси кольца, толщина 48)
Z_FT = 0.202
XB = (SX0 + SX1) / 2                                  # середина опоры и балки вдоль оси двигателя
FX0, FX1 = XB - 0.028, XB + 0.028                     # стенка балки и лапы опоры — 56 мм
PLT, SHELF = 0.022, 0.110                             # задний кронштейн: толщина плиты и вылет полки
Y_LB, T_LB = -0.366, 0.024                            # верх и толщина нижней плиты балки 561-01-81211
Z_LH, DX_LH, R_LB = 0.551, 0.0605, 0.054              # отверстия лап: поперёк, полушаг вдоль двигателя, радиус углов лапы
FRONT_HOLES = [(XB - DX_LH, Z_LH), (XB + DX_LH, Z_LH)]   # (x, z) отверстий на одну сторону
SH_X0, SH_X1, REAR_HOLES = 0.625, 0.800, (0.6605, 0.7645)   # полка заднего кронштейна вдоль оси и отверстия под 2 подушки 287-01-18340 (шаг 0,104 — рис. 174)
REAR_HOLE_OUT = PLT + 0.065                           # отверстия полки от плиты кронштейна наружу


def _arc(r, a0, a1, n):
    return [(r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def _ell(c, a, b, t0, t1, n=10):
    return [(c[0] + a * math.cos(math.radians(t0 + (t1 - t0) * k / n)), c[1] + b * math.sin(math.radians(t0 + (t1 - t0) * k / n))) for k in range(n + 1)]


def lobe_outline():
    """Контур нижней плиты балки (z, x): узкая полка ±34 мм, у концов плавно переходит в лапы под две подушки (рис. 58)."""
    w = 0.034; xl = DX_LH + R_LB; q = []
    q += [(0.0, -w), (0.430, -w)]
    q += _ell((0.430, -w - 0.030), 0.030, 0.030, 90, 25, 5)[1:]                       # вогнутый переход
    q += _ell((0.4990, -DX_LH - 0.006), 0.030, xl - DX_LH - 0.006, 200, 270, 6)
    q += _ell((Z_LH, -DX_LH), R_LB, R_LB, 270, 360, 8)
    return [(z, XB + x) for z, x in q] + [(z, XB - x) for z, x in q[::-1]]


def web_outline():
    """Контур стенки балки (z, y от верха нижней плиты): седло 67 мм, подушки 137 мм под лапы опоры, скос к концам."""
    h, hs, ho = Y_FT0 - Y_LB, 0.067, 0.071
    q = [(0.0, hs)] + _ell((0.068, h), 0.062, h - hs, 270, 360, 9) + _ell((0.291, h), 0.062, h - ho, 180, 270, 9) + [(0.352, ho), (0.582, 0.022), (0.5825, 0.0)]
    r = [(z, Y_LB + y) for z, y in q]
    return r + [(-z, y + 0.0001) for z, y in r[::-1][:-1]]


def _rod(bm, p, a, r, L, n=24, ch=0.0):
    """Сплошной цилиндр (без оси-иглы): от точки p вдоль a."""
    import hd785_ext_lib as XL
    a = Vector(a).normalized(); u = Vector((a.y, a.z, a.x)); u = (u - a * u.dot(a)).normalized()
    XL.plate(bm, p, u, a.cross(u), a, XL.circ(0.0, 0.0, r, n), L, r=ch)


def beam(new):
    """Балка 561-01-81211 — сварная: нижняя плита с лапами, стенка 56 мм, бобышки и планки под хомуты, швы по периметру (рис. 58)."""
    import hd785_ext_lib as XL
    from hd785_sdf import bead
    bm = bmesh.new(); L = lobe_outline(); R = [(-z, x) for z, x in L]
    XL.plate(bm, (0, Y_LB - T_LB, 0), Z, X, Y, XL.clean(L + R[::-1]), T_LB, [XL.circ(s * z, x, 0.0100, 24) for x, z in FRONT_HOLES for s in (1, -1)], r=0.002)
    wb = bmesh.new(); XL.plate(wb, (FX0, 0, 0), Z, Y, X, XL.clean([(z, y - 0.0010 if abs(y - Y_LB) < 2e-4 else y) for z, y in web_outline()], 0.001), FX1 - FX0, r=0.0015)
    XL.boolean(bm, wb, 'UNION')
    for z, y in ((-0.336, 0.0235), (0.069, 0.027), (0.335, 0.027)):                    # бобышки Ø40 с резьбой М12 спереди
        b = bmesh.new(); _rod(b, (FX0 + 0.006, Y_LB + y, z), -X, 0.0175, 0.034, 28, 0.0015); XL.boolean(bm, b, 'UNION')
    for z, y, dz, dy in ((-0.2035, 0.055, 0.015, 0.035), (-0.284, 0.0885, 0.030, 0.018), (0.316, 0.0885, 0.030, 0.018)):   # планки с 2 отверстиями
        b = bmesh.new(); up = y > 0.08
        XL.plate(b, (FX0 - (0.0 if up else 0.016), Y_LB + y, z), Z, Y, X, XL.rpoly(XL.rect(-dz, -dy, dz, dy), 0.004, 3), 0.018, r=0.0012); XL.boolean(bm, b, 'UNION')
    c = bmesh.new()
    for s in (1, -1):
        _rod(c, (XB, Y_FT0 + 0.003, s * Z_FT), -Y, 0.0089, 0.048)          # М20 под болты лап
    for z, y in ((-0.336, 0.0235), (0.069, 0.027), (0.335, 0.027)):
        _rod(c, (FX0 - 0.034, Y_LB + y, z), X, 0.0052, 0.030, 20)
    for z, y in ((-0.2035, 0.040), (-0.2035, 0.070), (-0.299, 0.0885), (-0.269, 0.0885), (0.301, 0.0885), (0.331, 0.0885)):
        _rod(c, (FX0 - 0.020, Y_LB + y, z), X, 0.0034, 0.0365 if y > 0.08 else 0.030, 16)
    XL.boolean(bm, c)
    z1 = 0.5825
    ring = [(FX0, -z1), (FX0, z1), (FX1, z1), (FX1, -z1), (FX0, -z1)]
    bead(bm, [HF._bl((x, Y_LB, z)) for x, z in ring], 0.009)
    return new("front_support_bracket", bm)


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
    wr = [(0.018, -0.200), (0.119, -0.2003), (0.0845, -0.0860), (0.058, -0.1040), (0.0183, -0.1185)]           # два окна и средняя стойка (рис. 58)
    wins = [wr, [(-z, y + 0.0002) for z, y in wr[::-1]]]
    bm = bmesh.new(); HF._prism_zy(bm, HF._ccw(outl), SX0, SX1, [circ((0, 0), R_IN, 48)] + [HF._ccw(w)[::-1] for w in wins])
    sup = new("front_support", bm)
    add(sup, lambda b: [HF._box(b, FX0, FX1, Y_FT0 + 0.0004, Y_FT1 - 0.0004, min(s * (Z_FT - 0.0346), s * (Z_FT + 0.0349)), max(s * (Z_FT - 0.0346), s * (Z_FT + 0.0349))) for s in (1, -1)])
    HF._drill(sup, [(Vector((XB, Y_FT1, s * Z_FT)), -Y, 0.0105, 0.050) for s in (1, -1)])
    if os.environ.get("GT_DBG"): print("SUP", len(sup.data.vertices), HB._vol(sup))
    ob("front_support", "6215-21-3710", sup)
    xb = XB                                             # болты лап — по середине стенки балки
    ob("front_support_bracket", "561-01-81211", beam(new))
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
