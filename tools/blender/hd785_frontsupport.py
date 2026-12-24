"""Опоры двигателя SAA12V140E-3 (HD785-7) — каталог A2250-001001 «Front Support and Bracket» (рис. 58).

Спереди: опора 6215-21-3710 — кольцо на цапфе передней крышки с двумя стойками и лапами; под лапами балка-кронштейн 561-01-81211,
2 болта 01010-62085 (M20×85) с шайбами 01643-32060. Кольцо на цапфе удерживает крышка 6219-21-3510 (hd785_geartrain).
Сзади: 2 кронштейна 561-01-61121 на боковых площадках картера маховика, по 2 штифта 04020-01434 и 4 болта 01010-62050 (M20×50)
с шайбами 01643-32060.
22.12.2026 балка и опора перестроены по рис. 58 и 174 — рисунки изометрические, масштаб 3,367 мм/пкс по шагу крышек головок (199 мм =
59,1 пкс; до вечера 22.12.2026 шаг 190 и 3,215 — всё было на 4,7 % меньше), docs/measure/engine_mounts_B0100.md. Было: отверстия под подушки поперёк двигателя (z 0,31 / 0,41), концы балки на y −0,245.
Стало: на каждом конце лапа с двумя отверстиями ВДОЛЬ двигателя, z ±0,577, верх лапы y −0,383 (рис. 174, 441).
Задний кронштейн: полка выше болтов нижнего ряда, y +0,063, над ней три косынки, лист уходит ниже полки (рис. 58, 174); было: полка y −0,063 у низа листа.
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
Y_FT0, Y_FT1 = -0.240, -0.190                         # лапы опоры: низ и верх (рис. 58: 0,190 от оси кольца, толщина 50)
Z_FT = 0.2116
XB = (SX0 + SX1) / 2                                  # середина опоры и балки вдоль оси двигателя
FX0, FX1 = XB - 0.028, XB + 0.028                     # стенка балки и лапы опоры — 56 мм
Y_LB, T_LB = -0.383, 0.024                            # верх и толщина нижней плиты балки 561-01-81211
Z_LH, DX_LH, R_LB = 0.577, 0.0634, 0.0565              # отверстия лап: поперёк, полушаг вдоль двигателя, радиус углов лапы
FRONT_HOLES = [(XB - DX_LH, Z_LH), (XB + DX_LH, Z_LH)]   # (x, z) отверстий на одну сторону
# ---- задняя опора 561-01-61121: мануал стр. 328 (виды слева, справа, сзади; 0,908 пкс/мм), рис. 58 и 174; docs/measure/eng_rear_support_61121.md
# Деталь симметрична относительно середины MNT_X, на обоих бортах ОДНА (развёрнута на 180° вокруг вертикали): гайки М10 — на косынке R.H. спереди, L.H. сзади.
# 23.12.2026: было — лист и полка 22 мм, длина 188, косынки 12 мм, без гаек, бобышек и узкого языка.
PLT = 0.016                                           # лист: |z| 400…416 (вид сзади), язык рис. 58 — 16,5
Y_SH, T_SH, Z_SH = 0.055, 0.015, 0.142                # верх полки (82 мм ниже верхнего ряда болтов), толщина, вылет от площадки картера (|z| 542)
E_G, T_G, E_SH, E_TG = 0.1165, 0.0145, 0.106, 0.077   # от середины вдоль оси: наружная грань крайних косынок, их толщина, край полки, край языка под полкой
REAR_HOLES = (HHS.MNT_X - 0.052, HHS.MNT_X + 0.052)   # подушки 287-01-18340 (гайки и концы болтов на листе ±52)
REAR_HOLE_OUT = 0.092                                 # от площадки: |z| 0,492 (вид сзади, оба борта); рис. 442 — 0,490
NUT32 = [(0.125, 0.058), (0.082, 0.103)]              # приварные гайки М10 крайней косынки (y, вылет от площадки): виды сзади и сбоку — болты 32 кронштейна 27 трубы 18
BOSS10 = dict(x=HHS.MNT_X - E_G - 0.014, y=0.122, z=(HHS.PAD_Z[1] + 0.0145, HHS.PAD_Z[1] + 0.0415))     # овальная бобышка с двумя М10 (левый борт: торец вперёд) под кронштейн разъёмов стартеров 6215-81-6310: шаг 27 — фото кронштейна (рис. 134 даёт 32, рис. 58 — 20), середина 28 от площадки — рис. 58 / 174, y — стр. 328


def _arc(r, a0, a1, n):
    return [(r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def _ell(c, a, b, t0, t1, n=10):
    return [(c[0] + a * math.cos(math.radians(t0 + (t1 - t0) * k / n)), c[1] + b * math.sin(math.radians(t0 + (t1 - t0) * k / n))) for k in range(n + 1)]


def lobe_outline():
    """Контур нижней плиты балки (z, x): узкая полка ±34 мм, у концов плавно переходит в лапы под две подушки (рис. 58)."""
    w = 0.0355; xl = DX_LH + R_LB; q = []
    q += [(0.0, -w), (0.450, -w)]
    q += _ell((0.450, -w - 0.030), 0.030, 0.030, 90, 25, 5)[1:]                       # вогнутый переход
    q += _ell((0.5225, -DX_LH - 0.006), 0.031, xl - DX_LH - 0.006, 200, 270, 6)
    q += _ell((Z_LH, -DX_LH), R_LB, R_LB, 270, 360, 8)
    return [(z, XB + x) for z, x in q] + [(z, XB - x) for z, x in q[::-1]]


def web_outline():
    """Контур стенки балки (z, y от верха нижней плиты): седло 67 мм, подушки 137 мм под лапы опоры, скос к концам."""
    h, hs, ho = Y_FT0 - Y_LB, 0.070, 0.074
    q = [(0.0, hs)] + _ell((0.071, h), 0.065, h - hs, 270, 360, 9) + _ell((0.305, h), 0.065, h - ho, 180, 270, 9) + [(0.369, ho), (0.6095, 0.023), (0.610, 0.0)]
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
    for z, y in ((-0.352, 0.0246), (0.072, 0.0283), (0.351, 0.0283)):                    # бобышки Ø40 с резьбой М12 спереди
        b = bmesh.new(); _rod(b, (FX0 + 0.006, Y_LB + y, z), -X, 0.0175, 0.034, 28, 0.0015); XL.boolean(bm, b, 'UNION')
    for z, y, dz, dy in ((-0.213, 0.0576, 0.015, 0.035), (-0.2975, 0.0927, 0.030, 0.018), (0.331, 0.0927, 0.030, 0.018)):   # планки с 2 отверстиями
        b = bmesh.new(); up = y > 0.08
        XL.plate(b, (FX0 - (0.0 if up else 0.016), Y_LB + y, z), Z, Y, X, XL.rpoly(XL.rect(-dz, -dy, dz, dy), 0.004, 3), 0.018, r=0.0012); XL.boolean(bm, b, 'UNION')
    c = bmesh.new()
    for s in (1, -1):
        _rod(c, (XB, Y_FT0 + 0.003, s * Z_FT), -Y, 0.0089, 0.048)          # М20 под болты лап
    for z, y in ((-0.352, 0.0246), (0.072, 0.0283), (0.351, 0.0283)):
        _rod(c, (FX0 - 0.034, Y_LB + y, z), X, 0.0052, 0.030, 20)
    for z, y in ((-0.213, 0.0426), (-0.213, 0.0726), (-0.3125, 0.0927), (-0.2825, 0.0927), (0.316, 0.0927), (0.346, 0.0927)):
        _rod(c, (FX0 - 0.020, Y_LB + y, z), X, 0.0034, 0.0365 if y > 0.08 else 0.030, 16)
    XL.boolean(bm, c)
    z1 = 0.610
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
    wr = [(0.018, -0.210), (0.124, -0.2103), (0.0845, -0.0860), (0.058, -0.1040), (0.0183, -0.1185)]           # два окна и средняя стойка (рис. 58)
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
    zp, yu, yl = HHS.PAD_Z[1], HHS.MNT_B[0][1], HHS.MNT_B[1][1]
    for s in (1, -1):
        zz = lambda d: s * (zp + d)
        P = lambda e, y, d: Vector((HHS.MNT_X + s * e, y, s * (zp + d)))                       # e — вдоль оси (+ сторона гаек), d — от площадки наружу

        def pr(b, pts, vec):
            A = [b.verts.new(HF._bl(p)) for p in pts]; B = [b.verts.new(HF._bl(p + vec)) for p in pts]; n = len(A)
            fs = [b.faces.new(A), b.faces.new(B[::-1])] + [b.faces.new((A[(k + 1) % n], A[k], B[k], B[(k + 1) % n])) for k in range(n)]; bmesh.ops.recalc_face_normals(b, faces=fs)
        ez = lambda t: P(t, 0, 0) - P(0, 0, 0)
        dz = lambda t: P(0, 0, t) - P(0, 0, 0)
        arc = lambda c, r, a0, n=5: [(c[0] + r * math.cos(math.radians(a0 + 90 * k / n)), c[1] + r * math.sin(math.radians(a0 + 90 * k / n))) for k in range(n + 1)]
        eg = E_G - 0.0002; yb = yl - 0.030; r = 0.008
        out = [(-eg, Y_SH - 0.003), (-E_TG - 0.010, Y_SH - T_SH), (-E_TG, Y_SH - T_SH - 0.010)] + arc((-E_TG + r, yb + r), r, 180) + arc((E_TG - r, yb + r), r, 270) + [(E_TG, Y_SH - T_SH - 0.0102), (E_TG + 0.010, Y_SH - T_SH - 0.0002), (eg, Y_SH - 0.0032)] \
            + arc((eg - 0.006, yu + 0.0255 - 0.006), 0.006, 0) + arc((-eg + 0.006, yu + 0.0257 - 0.006), 0.006, 90)
        bm = bmesh.new(); pr(bm, [P(e, y, 0) for e, y in out], dz(PLT)); br = new("rear_support_bracket", bm)
        rc = 0.011; sh = [(-E_SH, PLT - 0.002), (E_SH, PLT - 0.0022)] + arc((E_SH - rc, Z_SH - rc), rc, 0) + arc((-E_SH + rc, Z_SH - rc - 0.0001), rc, 90)
        add(br, lambda b: pr(b, [P(e, Y_SH, d) for e, d in sh], Vector((0, -T_SH, 0))))
        yt = yu + 0.026
        ge = [(0.0004, Y_SH - 0.0025), (0.135, Y_SH - 0.0022), (0.135, 0.0750), (0.0335, yt - 0.0003), (0.0006, yt)]                                      # крайняя косынка: вид сзади
        gc = [(PLT - 0.002, Y_SH - 0.0020), (0.1385, Y_SH - 0.0018), (0.1385, 0.0740), (0.0255, yu + 0.0166), (PLT - 0.0021, yu + 0.0170)]               # средняя: верх на 17 мм выше болтов, низ на 19 мм над полкой
        for e0, t, g in ((E_G - T_G, T_G, ge), (-E_G, T_G + 0.0001, ge), (-0.0079, 0.0160, gc)):
            add(br, lambda b: pr(b, [P(e0, y, d) for d, y in g], ez(t)))
        # угловые швы: полка — лист (сверху и снизу), косынки — лист и полка изнутри
        ei = E_G - T_G; k = 0.007
        for a, c in ((-ei - 0.001, -0.0075), (0.0077, ei + 0.001)):
            add(br, lambda b: pr(b, [P(a, y, d) for d, y in ((PLT - 0.0015, Y_SH - 0.0015), (PLT + k, Y_SH - 0.0014), (PLT + k, Y_SH + 0.0003), (PLT + 0.0004, Y_SH + k), (PLT - 0.0014, Y_SH + k))], ez(c - a)))
        add(br, lambda b: pr(b, [P(-E_TG + 0.004, y, d) for d, y in ((PLT - 0.0016, Y_SH - T_SH + 0.0016), (PLT + k, Y_SH - T_SH + 0.0015), (PLT + k, Y_SH - T_SH - 0.0004), (PLT + 0.0003, Y_SH - T_SH - k), (PLT - 0.0013, Y_SH - T_SH - k))], ez(2 * E_TG - 0.008)))
        for ge_, sg, tp in ((ei, -1, yt - 0.004), (-ei, 1, yt - 0.0042), (-0.0079, -1, yu + 0.0125), (0.0081, 1, yu + 0.0123)):                                 # косынки: швы к листу и к полке
            add(br, lambda b: pr(b, [P(ge_ + sg * e, Y_SH + 0.0021, PLT + d) for e, d in ((-0.0015, -0.0016), (k, -0.0015), (k, 0.0003), (0.0004, k), (-0.0014, k))], Vector((0, tp - Y_SH - 0.0021, 0))))
            add(br, lambda b: pr(b, [P(ge_ + sg * e, Y_SH + y, PLT + 0.0022) for e, y in ((-0.0016, -0.0016), (k, -0.0015), (k, 0.0004), (0.0003, k), (-0.0015, k))], dz(0.111)))
        # гайки М10 (под ключ 17), бобышка с двумя М10 на другой крайней косынке, вертикальная бобышка у верхнего угла
        hexa = lambda y, d, r_: [P(E_G - T_G + 0.0005, y + r_ * math.sin(math.radians(60 * q + 13)), d + r_ * math.cos(math.radians(60 * q + 13))) for q in range(6)]
        for y, d in NUT32: add(br, lambda b: pr(b, hexa(y, d, 0.0098), ez(-0.0125)))
        yb2, (d0, d1) = BOSS10['y'], [z - HHS.PAD_Z[1] for z in BOSS10['z']]
        ov = [(d1 + 0.013 * math.cos(math.radians(a)), yb2 + 0.013 * math.sin(math.radians(a))) for a in range(-90, 91, 12)] + [(d0 + 0.013 * math.cos(math.radians(a)), yb2 + 0.0131 * math.sin(math.radians(a))) for a in range(90, 271, 12)]
        add(br, lambda b: pr(b, [P(-E_G + 0.0006, y, d) for d, y in ov], ez(-0.0146)))
        add(br, lambda b: pr(b, [P(0.1075 + 0.011 * math.cos(math.radians(a)), yt - 0.004, 0.0165 + 0.011 * math.sin(math.radians(a))) for a in range(0, 360, 15)], Vector((0, 0.019, 0))))
        v0 = HB._vol(br)
        HF._drill(br, [(Vector((x, y, zz(0.0))), Z * s, 0.0108, 0.0180) for x, y in HHS.MNT_B] + [(Vector((x, y, zz(0.0))), Z * s, 0.0071, 0.0166) for x, y in HHS.MNT_D]
                  + [(Vector((xh, Y_SH, zz(REAR_HOLE_OUT))), -Y, 0.0100, 0.024) for xh in REAR_HOLES] + [(P(E_G, y, d), X * -s, 0.00425, 0.0290) for y, d in NUT32]
                  + [(P(-E_G - 0.014, yb2, d), X * s, 0.00425, 0.0180) for d in (d0, d1)] + [(P(0.1075, yt + 0.015, 0.0165), -Y, 0.00425, 0.0220)])
        assert 0.90 * v0 < HB._vol(br) < v0, "опора 561-01-61121: объём %.6f → %.6f" % (v0, HB._vol(br))
        if os.environ.get("GT_DBG"): print("RBR", len(br.data.vertices), HB._vol(br))
        ob("rear_support_bracket", "561-01-61121", br)
        for x, y in HHS.MNT_D:
            bm = bmesh.new(); HF._cyl(bm, (x, y, zz(-0.018)), Z * s, 0.0070, 0.034, 16)
            ob("rear_support_dowel", "04020-01434", new("rear_support_dowel", bm, "steel", True))
        for x, y in HHS.MNT_B:
            bm = bmesh.new(); HF._tube(bm, (x, y, zz(PLT)), Z * s, 0.0105, 0.0185, 0.004, 20)
            ob("rear_support_washer", "01643-32060", new("rear_support_washer", bm, "steel", True))
            bm = bmesh.new(); HF._bolt(bm, (x, y, zz(PLT + 0.004)), Z * s, 0.020, 0.050)
            ob("rear_support_bolt", "01010-62050", new("rear_support_bolt", bm, "steel", True))
    return coll
