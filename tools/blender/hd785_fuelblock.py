"""Топливные блоки SAA12V140E-3 (HD785-7) на стенках блока цилиндров: R.H. — A4110-007001 (рис. 90), L.H. — A4110-007002 (рис. 93).
Блок (joint) собирает топливо подкачивающего насоса ТНВД и подаёт его к шлангам машины (фильтры J3310 / B9999 на раме).

Источники и оценки: docs/measure/fuel_block_A4110.md. Порядок работы — CLAUDE.md «Порядок работы по узлу ДВС»: параметры и поле
формы (env_m) для монтажного листа qa/install_drawing_m.py, сетки — build() после чистого листа.
Оси: машинные мм (x вдоль коленвала, перёд = −x; y вверх от оси коленвала; z вбок, правый ряд −z).

R.H. (рис. 90 + фото saa12v140e3_side_pump.jpg): блок 6219-71-5580 стоит на фланце с 3 болтами M10 (01011-81070 ×1, 01011-81065 ×2)
через втулки 178-03-11610 к стенке под маслоохладителем, между кронштейнами 11 (x −0,158…−0,090) и 20 (x 0,093…0,161, оба сдвинуты на 30 мм, hd785_waterpump.BRK) перепускной трубы
водяного насоса (рис. 107:
точка «a» кронштейна 20 ≈ x 0,1) — ОЦЕНКА места x −0,075…0,075, y −0,16…−0,076 (рис. 90 ≈ 0,08 ± 0,1; фото −0,11…0,14).
L.H. (рис. 93): кронштейн-поддон 6219-71-5520 с вертикальным фланцем на 3 болтах 01010-81040 (2 — через проставки 6151-51-8490) к стенке
под левым ТНВД, блок 6219-71-5510 на поддоне на 3 болтах 01010-81025 снизу — ОЦЕНКА места x −0,55…−0,43, y −0,12…−0,06 (лист 1:
штуцеры сверху в корпусе ТНВД −6,6 мм при y −0,095…−0,035).
Не построено (следующий шаг): трубки от ТНВД 6219-71-5590 / 5610 / 5620, шланг 6219-71-5561 (R.H.), 6219-71-5550 / 5530 / 5540 (L.H.),
хомуты и кронштейны трубок; их порты в блоках — под болты-штуцеры 07206-31014.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_sdf as SD  # noqa: E402

FIG = {-1: "A4110-007001", 1: "A4110-007002"}
Z_WALL = 265.0                                      # стенка блока цилиндров |z| (hd785_block.Z_WALL)

# ---------------- R.H. (s = −1) ----------------
R_BODY = ((-75.0, 75.0), (-160.0, -120.0), (310.0, 350.0))      # корпус: x, y, |z| (наружу) — ОЦЕНКА по рис. 90 (≈ 3 : 1 : 1)
R_FL = ((-75.0, 75.0), (-160.0, -76.0), (298.0, 310.0))        # фланец 12 мм за корпусом, выше корпуса на 18 — отверстия болтов
R_BOLTS = [(-62.0, -90.0, 70.0), (-30.0, -90.0, 65.0), (60.0, -90.0, 65.0)]   # лист 4: x −0,025 — втулка в боковине ребра (−1,0 мм)    # мимо ребра x 0,0005; выше фланца картера; под ушком
                                                    # болта 7 маслоохладителя (x 0, y −0,055)   # (x, y, длина) — 01011-81070, 01011-81065 ×2
COLLAR = (11.0, 5.5, 33.0)                          # втулка 178-03-11610: R 11, отверстие R 5,5, длина 33 — ОЦЕНКА (болт 65 = 12 + 33 + 20)
R_UNIONS = [("02781-00516", -45.0, -140.0, 9.0), ("02781-00420", -5.0, -140.0, 8.0), ("02781-00420", 35.0, -140.0, 8.0)]   # на наружной грани
R_UNION_END = ("02781-0031D", -140.0, 330.0, 7.0)    # торец +x (y, |z|)
R_UNION_TOP = ("02781-00422", -55.0, 330.0, 8.0)     # верх (x, |z|)
R_BANJO = [(-10.0, 330.0), (40.0, 330.0)]          # порты болтов-штуцеров на верхней грани (x, |z|) — трубки 10, 14 (не построены)
R_BANJO_END = (-140.0, 330.0)                        # порт трубки 15 на торце −x (y, |z|) — ОЦЕНКА
# ---------------- L.H. (s = +1) ----------------
L_TRAY = ((-555.0, -430.0), (-105.0, -97.0), (285.0, 430.0))    # поддон кронштейна 6219-71-5520 (толщина 8)
L_TFL = ((-555.0, -430.0), (-105.0, -40.0), (277.0, 285.0))     # вертикальный фланец кронштейна на стенке (8)
L_SPACER = 12.0                                     # проставки 6151-51-8490 между фланцем и стенкой (болт 40 = 12 + 8 + 20)
L_BOLTS = [(-540.0, -58.0), (-492.0, -58.0), (-445.0, -58.0)]  # болты 01010-81040 фланца (x, y); проставки — на крайних
L_BODY = ((-540.0, -445.0), (-97.0, -50.0), (300.0, 395.0))    # корпус 6219-71-5510 на поддоне
L_TBOLTS = [(-525.0, 345.0), (-460.0, 345.0), (-492.0, 380.0)]  # болты 01010-81025 снизу через поддон в корпус (x, |z|)
L_UNIONS = [("02781-00420", -520.0, -74.0, 8.0), ("02781-00420", -480.0, -74.0, 8.0)]   # наружная грань (x, y)
L_UNION_END = ("02781-0031D", -74.0, 350.0, 7.0)    # торец +x
L_JOINT2 = ("6219-71-8160", -460.0, 318.0, 9.0)     # штуцер 2 сверху (x, |z|)
L_BANJO = [(-530.0, 318.0), (-495.0, 318.0)]        # у стенки: снаружи — корпус ТНВД (низ y −0,026 на z ≈ 0,35)        # порты трубок 11, 15 / 16 сверху (не построены)


def _box(P, lo, hi, r=2.0):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    return SD.box(P, (lo + hi) / 2, (hi - lo) / 2, r)


def _bz(P, s, xs, ys, zs, r=2.0):
    """Короб по x, y и |z| для стороны s (|z| наружу)."""
    z0, z1 = sorted((s * zs[0], s * zs[1]))
    return _box(P, (xs[0], ys[0], z0), (xs[1], ys[1], z1), r)


def _cyl(P, c, a, r, t0, t1):
    """Цилиндр радиуса r вдоль оси a (единичный вектор) от c + a·t0 до c + a·t1."""
    c, a = np.asarray(c, float), np.asarray(a, float)
    d = P - c
    t = d @ a
    rad = np.linalg.norm(d - np.outer(t, a), axis=1)
    return np.maximum(rad - r, np.maximum(t0 - t, t - t1))


def env_m(P, s):
    out = np.array([0.0, 0.0, s])                      # наружу
    if s < 0:
        d = _bz(P, s, *R_BODY, 3.0)
        d = np.minimum(d, _bz(P, s, *R_FL, 2.0))
        for x, y, L in R_BOLTS:
            d = np.minimum(d, _cyl(P, (x, y, s * Z_WALL), out, COLLAR[0], 0.0, R_FL[2][1] - Z_WALL))      # втулки
            d = np.minimum(d, _cyl(P, (x, y, s * R_FL[2][1]), out, 9.3, 0.0, 7.0))                     # головки болтов
        for pn, x, y, r in R_UNIONS:
            d = np.minimum(d, _cyl(P, (x, y, s * R_BODY[2][1]), out, 11.0, 0.0, 34.0))
        pn, y, z, r = R_UNION_END
        d = np.minimum(d, _cyl(P, (R_BODY[0][1], y, s * z), (1, 0, 0), 10.0, 0.0, 30.0))
        pn, x, z, r = R_UNION_TOP
        d = np.minimum(d, _cyl(P, (x, R_BODY[1][1], s * z), (0, 1, 0), 11.0, 0.0, 34.0))
        for x, z in R_BANJO:                            # места банджо-штуцеров трубок (болт + шайбы + ухо трубки)
            d = np.minimum(d, _cyl(P, (x, R_BODY[1][1], s * z), (0, 1, 0), 12.0, 0.0, 32.0))
        y, z = R_BANJO_END
        d = np.minimum(d, _cyl(P, (R_BODY[0][0], y, s * z), (-1, 0, 0), 12.0, 0.0, 32.0))
    else:
        d = _bz(P, s, *L_TRAY, 1.5)
        d = np.minimum(d, _bz(P, s, *L_TFL, 1.5))
        d = np.minimum(d, _bz(P, s, *L_BODY, 3.0))
        for k, (x, y) in enumerate(L_BOLTS):
            if k != 1:
                d = np.minimum(d, _cyl(P, (x, y, s * Z_WALL), out, 9.0, 0.0, L_SPACER))                # проставки
            d = np.minimum(d, _cyl(P, (x, y, s * (Z_WALL + L_SPACER + 8.0)), out, 9.3, 0.0, 7.0))     # головки
        for x, z in L_TBOLTS:
            d = np.minimum(d, _cyl(P, (x, L_TRAY[1][0], s * z), (0, -1, 0), 9.3, 0.0, 7.0))
        for pn, x, y, r in L_UNIONS:
            d = np.minimum(d, _cyl(P, (x, y, s * L_BODY[2][1]), out, 11.0, 0.0, 34.0))
        pn, y, z, r = L_UNION_END
        d = np.minimum(d, _cyl(P, (L_BODY[0][1], y, s * z), (1, 0, 0), 10.0, 0.0, 30.0))
        pn, x, z, r = L_JOINT2
        d = np.minimum(d, _cyl(P, (x, L_BODY[1][1], s * z), (0, 1, 0), 11.0, 0.0, 30.0))
        for x, z in L_BANJO:
            d = np.minimum(d, _cyl(P, (x, L_BODY[1][1], s * z), (0, 1, 0), 12.0, 0.0, 26.0))
    return d


def draw_spec(side=-1):
    s = -1 if side < 0 else 1
    if s < 0:
        zone = ((-120.0, 300.0), (-200.0, 80.0), (-480.0, -230.0))
        xs = 95.0
    else:
        zone = ((-660.0, -320.0), (-200.0, 60.0), (230.0, 480.0))
        xs = -492.0
    return {"title": "Топливный блок %s %s (%s) — %s борт" % ("6219-71-5580" if s < 0 else "6219-71-5510",
                                                             "на втулках" if s < 0 else "на кронштейне 6219-71-5520", FIG[s],
                                                             "ПРАВЫЙ" if s < 0 else "ЛЕВЫЙ"),
            "zone": zone, "env": lambda P: env_m(P, s), "x_sec": xs, "front_right": s < 0,
            "self": ("fb_",), "contacts": {"cylinder_block": "втулки / фланец на стенке"},
            "moving": ({"wp_bracket11": "кронштейны 11 / 20 водяного насоса сдвигаются на 30 мм (лист по сборке после установки)",
                        "wp_bracket20": "кронштейны 11 / 20 водяного насоса сдвигаются на 30 мм (лист по сборке после установки)",
                        "wp_bracket_bolt": "болты, скобы, сёдла кронштейнов — вместе с кронштейнами",
                        "wp_clip": "болты, скобы, сёдла кронштейнов — вместе с кронштейнами"} if s < 0 else {})}


# =====================================================================================================================
#  Сетки деталей (после чистого листа). Размеры — машинные мм; FST получает машинные точки (conv=HF._bl).
# =====================================================================================================================
RHO_ST, RHO_CI, RHO_RB = 7850.0, 7200.0, 1200.0
GAL_R = 5.0                                         # продольный канал блока R 5 — ОЦЕНКА
PORT_R = {"02781-00516": (11.0, 8.0), "02781-00420": (10.0, 7.0), "02781-0031D": (8.5, 6.0), "02781-00422": (10.0, 7.0),
          "6219-71-8160": (11.0, 8.0)}             # (R резьбы порта, R канала) по размеру штуцера — ОЦЕНКА
BANJO_R = (7.0, 4.0)                                # порт болта-штуцера 07206-31014 (M14): резьба R 7, канал R 4


def block_holes():
    """Резьба M10 под болты топливных блоков в стенках блока цилиндров: (точка, ось внутрь, r, глубина) в машинных м."""
    from mathutils import Vector
    out = [(Vector((x / 1e3, y / 1e3, -Z_WALL / 1e3)), Vector((0, 0, 1)), 0.00425, (L - 45.0) / 1e3 + 0.003) for x, y, L in R_BOLTS]
    out += [(Vector((x / 1e3, y / 1e3, Z_WALL / 1e3)), Vector((0, 0, -1)), 0.00425, 0.023) for x, y in L_BOLTS]
    return out


def body_f(P, s):
    """Корпус блока: короб со скруглениями (R.H. — заодно с фланцем), продольный канал, порты штуцеров с выточкой под кольцо, порты
    болтов-штуцеров, отверстия болтов."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    out = np.array([0.0, 0.0, s])
    if s < 0:
        B, cut = R_BODY, []
        d = SD.smin(_bz(P, s, *R_BODY, 3.0), _bz(P, s, *R_FL, 2.0), 4.0)
        for bx, by, L in R_BOLTS:
            cut.append(_cyl(P, (bx, by, s * (R_FL[2][0] - 1.0)), out, 5.6, 0.0, R_FL[2][1] - R_FL[2][0] + 2.0))
        ports = [((px, py, s * B[2][1]), -out, pn) for pn, px, py, r in R_UNIONS]
        pn, py, pz, r = R_UNION_END; ports.append(((B[0][1], py, s * pz), np.array([-1.0, 0, 0]), pn))
        pn, px, pz, r = R_UNION_TOP; ports.append(((px, B[1][1], s * pz), np.array([0, -1.0, 0]), pn))
        banjo = [((bx, B[1][1], s * bz), np.array([0, -1.0, 0])) for bx, bz in R_BANJO]
        py, pz = R_BANJO_END; banjo.append(((B[0][0], py, s * pz), np.array([1.0, 0, 0])))
        gy, gz = -140.0, 330.0
    else:
        B, cut = L_BODY, []
        d = _bz(P, s, *L_BODY, 3.0)
        for bx, bz in L_TBOLTS:
            cut.append(_cyl(P, (bx, B[1][0] - 1.0, s * bz), (0, 1, 0), 4.25, 0.0, 18.0))
        ports = [((px, py, s * B[2][1]), -out, pn) for pn, px, py, r in L_UNIONS]
        pn, py, pz, r = L_UNION_END; ports.append(((B[0][1], py, s * pz), np.array([-1.0, 0, 0]), pn))
        pn, px, pz, r = L_JOINT2; ports.append(((px, B[1][1], s * pz), np.array([0, -1.0, 0]), pn))
        banjo = [((bx, B[1][1], s * bz), np.array([0, -1.0, 0])) for bx, bz in L_BANJO]
        gy, gz = -74.0, 340.0
    cut.append(np.maximum(np.hypot(y - gy, z - s * gz) - GAL_R, np.maximum(B[0][0] + 8.0 - x, x - B[0][1] + 8.0)))   # продольный канал
    for c, a, pn in ports:
        rt, rc = PORT_R[pn]; c = np.asarray(c, float); a = np.asarray(a, float)
        cut += [_cyl(P, c - a * 1.0, a, rt, 0.0, 15.0), _cyl(P, c, a, rt + 2.6, 0.0, 2.2)]                  # резьба и выточка кольца
        depth = abs(np.dot(c - np.array([c[0], gy, s * gz]) if a[0] == 0 else c - np.array([c[0], gy, s * gz]), a)) + GAL_R
        cut.append(_cyl(P, c, a, rc, 0.0, max(depth, 16.0)))                                                     # канал к продольному
    for c, a in banjo:
        c = np.asarray(c, float); a = np.asarray(a, float)
        cut += [_cyl(P, c - a * 1.0, a, BANJO_R[0], 0.0, 17.0), _cyl(P, c, a, BANJO_R[1], 0.0, 30.0)]
    return np.maximum(d, -np.min(cut, 0))


def build(coll, M):
    import bmesh
    from mathutils import Vector
    import hd785_fastener as FST
    import hd785_wheel as HW
    import hd785_frame as HF
    import hd785_fuelpump_in as HPI
    B = lambda x, y, z: HF._bl(Vector((x / 1e3, y / 1e3, z / 1e3)))
    D = lambda x, y, z: HF._bl(Vector((x, y, z))).normalized()
    E = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float).T
    V3 = lambda x, y, z: Vector((x / 1e3, y / 1e3, z / 1e3))

    def ob(tag, pn, bm, mat="steel", rho=RHO_ST):
        return HPI._obj(coll, M, "fb_" + tag, pn, bm, mat, rho)

    def sdf(lo, hi, step, fn):
        G = SD.Grid((0.0, 0.0, 0.0), E, (np.array(lo, float) - 0.0371) / 1e3, np.array(hi, float) / 1e3, step / 1e3)
        return G.mesh(fn(G.P * 1e3) / 1e3)

    def rev(bm, c, a, prof, seg=32, closed=True):
        HPI._rev(bm, B(*c), D(*a), prof, seg, closed)

    def bolt(tag, pn, p, a, d, L):
        bm = bmesh.new(); FST.bolt(bm, V3(*p), Vector(a), d, L, conv=HF._bl); ob(tag, pn, bm, "zinc")

    def washer(pn, p, a, ri, ro, t):
        bm = bmesh.new(); FST.ring_washer(bm, V3(*p), Vector(a), ri, ro, t, conv=HF._bl); ob("washer", pn, bm, "zinc")

    def oring(pn, c, a, R, r):
        bm = bmesh.new(); HPI._torus(bm, B(*c), D(*a), R / 1e3, r / 1e3, 48, 10); ob("oring", pn, bm, "rubber", RHO_RB)

    def union(pn, opn, c, a):
        """Штуцер ORFS / JIC: резьбовой хвостовик в порт с кольцом, шестигранник, наружный конус под гайку шланга."""
        rt, rc = PORT_R[pn]; c = np.asarray(c, float); a = np.asarray(a, float)
        S_hex = 2.0 * rt + 6.0
        bm = bmesh.new()
        rev(bm, tuple(c - a * 14.0), tuple(a), [(rc - 2.5, 0.0), (rt - 0.3, 0.0), (rt - 0.3, 13.5), (S_hex / 2, 13.5), (S_hex / 2, 23.0),
                                                  (rt - 0.5, 23.0), (rt - 0.5, 36.0), (rt - 2.5, 38.0), (rc - 2.5, 38.0)], 24)
        ob("union", pn, bm, "zinc")
        oring(opn, tuple(c - a * 1.1), tuple(a), rt + 1.3, 1.0)

    for s in (-1, 1):
        HW._fig(FIG[s]); out = (0, 0, s)
        if s < 0:
            B_ = R_BODY
            ob("joint1", "6219-71-5580", sdf((B_[0][0] - 4, B_[1][0] - 4, -R_BODY[2][1] - 4), (B_[0][1] + 4, R_FL[1][1] + 4, -R_FL[2][0] + 4), 1.0,
                                                 lambda P: body_f(P, -1)), "steel", RHO_CI)
            for k, (bx, by, L) in enumerate(R_BOLTS):
                rev(bm := bmesh.new(), (bx, by, s * Z_WALL), out, [(COLLAR[1], 0.0), (COLLAR[0], 0.0), (COLLAR[0], COLLAR[2]), (COLLAR[1], COLLAR[2])], 32)
                ob("collar6", "178-03-11610", bm)
                washer("01643-31032", (bx, by, s * R_FL[2][1]), out, 0.0055, 0.010, 0.002)
                bolt("bolt7" if k == 0 else "bolt8", "01011-81070" if k == 0 else "01011-81065", (bx, by, s * (R_FL[2][1] + 2.0)), out, 0.010, L / 1e3)
            for pn, px, py, r in R_UNIONS:
                union(pn, "07002-62034" if pn == "02781-00516" else "07002-61823", (px, py, s * R_BODY[2][1]), out)
            pn, py, pz, r = R_UNION_END; union(pn, "07002-61423", (R_BODY[0][1], py, s * pz), (1, 0, 0))
            pn, px, pz, r = R_UNION_TOP; union(pn, "07002-62034", (px, R_BODY[1][1], s * pz), (0, 1, 0))
        else:
            bm = bmesh.new()
            HPI._plate(bm, lambda t, a, b: B(a, b, t), L_TFL[2][0], L_TFL[2][1], [(L_TFL[0][0], L_TFL[1][0]), (L_TFL[0][1], L_TFL[1][0]), (L_TFL[0][1], L_TFL[1][1]),
                                                                              (L_TFL[0][0], L_TFL[1][1])], [((bx, by), 5.6) for bx, by in L_BOLTS])
            HPI._plate(bm, lambda t, a, b: B(a, t, b), L_TRAY[1][0], L_TRAY[1][1], [(L_TRAY[0][0], L_TRAY[2][0]), (L_TRAY[0][1], L_TRAY[2][0]),
                                                                                  (L_TRAY[0][1], L_TRAY[2][1] - 12.0), (L_TRAY[0][1] - 12.0, L_TRAY[2][1]),
                                                                                  (L_TRAY[0][0] + 12.0, L_TRAY[2][1]), (L_TRAY[0][0], L_TRAY[2][1] - 12.0)],
                       [((bx, bz), 5.6) for bx, bz in L_TBOLTS])
            bx, by = L_BOLTS[1]                                                              # средний болт без проставки: выдавка-бобышка
            rev(bm, (bx, by, Z_WALL), out, [(5.6, 0.0), (9.0, 0.0), (9.0, L_SPACER + 0.5), (5.6, L_SPACER + 0.5)], 32)   # кронштейна 12 мм — ОЦЕНКА
            ob("bracket5", "6219-71-5520", bm)
            for k, (bx, by) in enumerate(L_BOLTS):
                if k != 1:
                    bm = bmesh.new(); rev(bm, (bx, by, Z_WALL), out, [(5.6, 0.0), (9.0, 0.0), (9.0, L_SPACER), (5.6, L_SPACER)], 32); ob("spacer6", "6151-51-8490", bm)
                zw = L_TFL[2][1] if k != 1 else L_TFL[2][1]
                washer("01643-31032", (bx, by, zw), out, 0.0055, 0.010, 0.002)
                bolt("bolt7", "01010-81040", (bx, by, zw + 2.0), out, 0.010, 0.040)
            ob("joint1", "6219-71-5510", sdf((L_BODY[0][0] - 4, L_BODY[1][0] - 4, L_BODY[2][0] - 4), (L_BODY[0][1] + 4, L_BODY[1][1] + 4, L_BODY[2][1] + 4), 1.0,
                                                 lambda P: body_f(P, 1)), "steel", RHO_CI)
            for bx, bz in L_TBOLTS:
                washer("01643-31032", (bx, L_TRAY[1][0], bz), (0, -1, 0), 0.0055, 0.010, 0.002)
                bolt("bolt9", "01010-81025", (bx, L_TRAY[1][0] - 2.0, bz), (0, -1, 0), 0.010, 0.025)
            for pn, px, py, r in L_UNIONS:
                union(pn, "07002-61823", (px, py, L_BODY[2][1]), out)
            pn, py, pz, r = L_UNION_END; union(pn, "07002-61423", (L_BODY[0][1], py, pz), (1, 0, 0))
            pn, px, pz, r = L_JOINT2; union(pn, "07002-62034", (px, L_BODY[1][1], pz), (0, 1, 0))
    return coll


build_fuelblock = build
