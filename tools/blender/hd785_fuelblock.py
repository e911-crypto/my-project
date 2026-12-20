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
# наружная грань, ряд спереди назад по рис. 90 (увеличение): 25 (0031D), 4, 4 (00420), 2 (00516) — было наоборот и 0031D на заднем торце
R_UNIONS = [("02781-0031D", -52.5, -140.0, 7.0), ("02781-00420", -17.5, -140.0, 8.0), ("02781-00420", 17.5, -140.0, 8.0),
            ("02781-00516", 52.5, -140.0, 9.0)]
# штуцер 27 шланга 29: на рис. 90 — сверху у заднего края; сверху над блоком перепускная труба 18 водяного насоса (y −0,078), шлангу
# некуда подняться — ставится на задний торец рядом (ОЦЕНКА; было: наружная грань спереди x −0,060)
R_UNION_END = ("02781-00422", -140.0, 330.0, 8.0)    # торец +x (y, |z|) — штуцер 27
UNION_OR = {"02781-00516": "07002-62034", "02781-00420": "07002-61823", "02781-0031D": "07002-61423", "02781-00422": "07002-62034"}
R_BANJO = [(-10.0, 330.0), (40.0, 330.0)]          # порты болтов-штуцеров на верхней грани (x, |z|): спереди трубка 14, сзади 10 (рис. 90)
R_BANJO_END = (-140.0, 330.0)                        # порт трубки 15 на торце −x (y, |z|) — ОЦЕНКА
# ---------------- L.H. (s = +1) ----------------
L_TRAY = ((-555.0, -430.0), (-105.0, -97.0), (285.0, 430.0))    # поддон кронштейна 6219-71-5520 (толщина 8)
L_TFL = ((-555.0, -430.0), (-105.0, -40.0), (277.0, 285.0))     # вертикальный фланец кронштейна на стенке (8)
L_SPACER = 12.0                                     # проставки 6151-51-8490 между фланцем и стенкой (болт 40 = 12 + 8 + 20)
L_BOLTS = [(-540.0, -58.0), (-492.0, -58.0), (-445.0, -58.0)]  # болты 01010-81040 фланца (x, y); проставки — на крайних
L_BODY = ((-540.0, -445.0), (-97.0, -50.0), (300.0, 395.0))    # корпус 6219-71-5510 на поддоне
L_TBOLTS = [(-525.0, 345.0), (-460.0, 345.0), (-492.0, 380.0)]  # болты 01010-81025 снизу через поддон в корпус (x, |z|)
# наружная грань по рис. 93 (увеличение): штуцеры 3 ×2 сверху ближе к заднему краю, штуцер 25 (0031D) снизу у переднего края
# (было: 0031D на заднем торце, соединитель 2 6219-71-8160 сверху на блоке — по рис. 93 он на насосе, переходник под гайку трубки 16)
L_UNIONS = [("02781-00420", -500.0, -64.0, 8.0), ("02781-00420", -466.0, -64.0, 8.0), ("02781-0031D", -525.0, -82.0, 7.0)]   # (x, y)
L_BANJO = [(-512.0, 318.0), (-478.0, 318.0)]        # верх (x, |z|): спереди трубка 15, сзади 11 (рис. 93: отверстия на ≈ 0,3 / 0,65 длины)
L_BANJO_END = (-74.0, 347.0)                        # передний торец (y, |z|): трубка 16, болт 22 вдоль оси двигателя (рис. 93)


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
        d = np.minimum(d, _cyl(P, (R_BODY[0][1], y, s * z), (1, 0, 0), 11.0, 0.0, 34.0))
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
        for x, z in L_BANJO:
            d = np.minimum(d, _cyl(P, (x, L_BODY[1][1], s * z), (0, 1, 0), 12.0, 0.0, 26.0))
        y, z = L_BANJO_END
        d = np.minimum(d, _cyl(P, (L_BODY[0][0], y, s * z), (-1, 0, 0), 12.0, 0.0, 32.0))
    return d


def draw_spec(side=-1):
    s = -1 if side < 0 else 1
    if s < 0:
        zone = ((-480.0, 120.0), (-200.0, 440.0), (-580.0, -230.0))
        xs = -308.0
    else:
        zone = ((-640.0, -320.0), (-200.0, 200.0), (230.0, 500.0))
        xs = -492.0
    caps, cyls = _tube_caps(s), _tube_cyls(s)

    def env(P):                                     # минимум накапливается по одному телу (список всех полей сразу — 14 ГБ на листе т8)
        d = env_m(P, s)
        for a, b, r in caps:
            d = np.minimum(d, SD.capsule(P, a, b, r))
        for c, a, r, t0, t1 in cyls:
            d = np.minimum(d, _cyl(P, c, a, r, t0, t1))
        return d
    return {"title": "Топливный блок %s %s (%s) — %s борт" % ("6219-71-5580" if s < 0 else "6219-71-5510",
                                                             "на втулках" if s < 0 else "на кронштейне 6219-71-5520", FIG[s],
                                                             "ПРАВЫЙ" if s < 0 else "ЛЕВЫЙ"),
            "zone": zone, "env": env, "x_sec": xs, "front_right": s < 0, "self_lines": tube_lines(s),
            "self": ("fb_",), "contacts": {"cylinder_block": "втулки / фланец на стенке", "fuel_pump_screw_banjo": "ухо на винте-банджо",
                                           "fuel_pump_washer_screw": "ухо между шайбами", "fuel_pump_housing": "бобышка порта под шайбой",
                                           "fuel_pump_feed_housing": "грань порта клапана перелива под шайбой",
                                           "fuel_pump_washer_overflow": "ухо между шайбами клапана 27",
                                           "fuel_pump_overflow_valve": "ухо на клапане 27", "fuel_pump_feed_washer": "ухо между шайбами",
                                           "fuel_pump_feed_overflow_valve": "ухо на клапане перелива"},
            "moving": ({"wp_bracket11": "кронштейны 11 / 20 водяного насоса сдвигаются на 30 мм (лист по сборке после установки)",
                        "wp_bracket20": "кронштейны 11 / 20 водяного насоса сдвигаются на 30 мм (лист по сборке после установки)",
                        "wp_bracket_bolt": "болты, скобы, сёдла кронштейнов — вместе с кронштейнами",
                        "wp_clip": "болты, скобы, сёдла кронштейнов — вместе с кронштейнами",
                        "fuel_pump_washer_overflow": "банджо насоса: шайбы и клапаны переставлены под ухо трубки (hd785_fuelpump_in)",
                        "fuel_pump_overflow_valve": "банджо насоса: шайбы и клапаны переставлены под ухо трубки (hd785_fuelpump_in)",
                        "fuel_pump_feed_washer": "банджо насоса: шайбы и клапаны переставлены под ухо трубки (hd785_fuelpump_in)",
                        "fuel_pump_feed_overflow_valve": "банджо насоса: шайбы и клапаны переставлены под ухо трубки (hd785_fuelpump_in)"}
                       if s < 0 else
                       {k: "банджо насоса: шайбы и клапаны переставлены под ухо трубки (hd785_fuelpump_in)" for k in
                        ("fuel_pump_washer_overflow", "fuel_pump_overflow_valve", "fuel_pump_feed_washer", "fuel_pump_feed_overflow_valve")})}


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
        banjo = [((bx, B[1][1], s * bz), np.array([0, -1.0, 0])) for bx, bz in R_BANJO]
        py, pz = R_BANJO_END; banjo.append(((B[0][0], py, s * pz), np.array([1.0, 0, 0])))
        gy, gz = -140.0, 330.0
    else:
        B, cut = L_BODY, []
        d = _bz(P, s, *L_BODY, 3.0)
        for bx, bz in L_TBOLTS:
            cut.append(_cyl(P, (bx, B[1][0] - 1.0, s * bz), (0, 1, 0), 4.25, 0.0, 18.0))
        ports = [((px, py, s * B[2][1]), -out, pn) for pn, px, py, r in L_UNIONS]
        banjo = [((bx, B[1][1], s * bz), np.array([0, -1.0, 0])) for bx, bz in L_BANJO]
        py, pz = L_BANJO_END; banjo.append(((B[0][0], py, s * pz), np.array([1.0, 0, 0])))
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
                union(pn, UNION_OR[pn], (px, py, s * R_BODY[2][1]), out)
            pn, py, pz, r = R_UNION_END; union(pn, UNION_OR[pn], (R_BODY[0][1], py, s * pz), (1, 0, 0))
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
                union(pn, UNION_OR[pn], (px, py, L_BODY[2][1]), out)
    if os.environ.get("FB_TUBES", "1") == "1":
        build_tubes(coll, M)
    return coll


build_fuelblock = build


# ---------------- сетки трубок, ушей, болтов-штуцеров, шланга 29, соединителя 2 (после чистых листов т8 / L) ----------------
SEAL_W = (7.2, 11.0, 1.5)                           # шайба-уплотнение 07005-01412: R внутр., R наруж., толщина (шаг уха на листах) — ОЦЕНКА
EYE_RI_BLK = 7.25                                   # отверстие уха под болт-штуцер 07206-31014 (M14)
EYE_GROOVE = (8.75, 3.0)                            # кольцевая канавка уха: R, полуширина — ОЦЕНКА
BANJO_L = 28.0                                      # 07206-31014: шайба 1,5 + ухо 13 + шайба 1,5 + резьба 12 — ОЦЕНКА
HOSE_FER = (7.8, 10.5)                              # обжимная муфта шланга 29: R внутр. (обжата на 0,2), R наруж. — ОЦЕНКА
J2_R = {"neck": 7.5, "hex": 22.0, "thr": 7.0, "bore": 4.0}   # соединитель 2: шейка, шестигранник S, резьба M14, канал — ОЦЕНКА
NUT16 = (19.0, 7.1)                                 # гайка трубки 16 на соединителе 2: S 19, отверстие — ОЦЕНКА


def build_tubes(coll, M):
    import bmesh
    from mathutils import Vector
    import hd785_fastener as FST
    import hd785_frame as HF
    import hd785_wheel as HW
    import hd785_fuelpump as HFP
    import hd785_fuelpump_in as HPI
    import hd785_turbo_oil as HTO
    V = lambda p: Vector(tuple(float(c) / 1e3 for c in p))
    B = lambda p: HF._bl(V(p))
    D = lambda a: HF._bl(Vector(tuple(float(c) for c in a))).normalized()
    nrm = lambda v: np.asarray(v, float) / np.linalg.norm(np.asarray(v, float))

    def perp(a):
        q = np.array([1.0, 0, 0]) if abs(a[0]) < 0.9 else np.array([0, 1.0, 0])
        return nrm(np.cross(a, q))

    def ob(tag, pn, bm, mat="steel", rho=RHO_ST):
        return HPI._obj(coll, M, "fb_" + tag, pn, bm, mat, rho)

    def rev(bm, c, a, prof, seg=32, closed=True):
        HPI._rev(bm, B(c), D(a), prof, seg, closed)

    def remass(o, rho):
        o["mass"] = float(HF._volume_of(o) * rho)

    def eye(tag, pn, c, a, ri, dr):
        """Ухо банджо, припаянное к трубке: кольцо R 11 × 13, кольцевая канавка внутри, радиальное сверление из трубки в канавку."""
        c, a = np.asarray(c, float), nrm(a)
        g, w = EYE_GROOVE
        bm = bmesh.new()
        rev(bm, c - a * EYE_T / 2, a, [(ri, 0.0), (EYE_RO, 0.0), (EYE_RO, EYE_T), (ri, EYE_T), (ri, EYE_T / 2 + w), (g, EYE_T / 2 + w),
                                       (g, EYE_T / 2 - w), (ri, EYE_T / 2 - w)], 40)
        o = ob(tag, pn, bm)
        HF._drill(o, [(V(c + dr * (EYE_RO + 0.5)), Vector(tuple(-dr)), TUBE_RI / 1e3, (EYE_RO + 1.0 - g) / 1e3)])
        remass(o, RHO_ST)

    def banjo_block(c, a):
        """Болт-штуцер 07206-31014 с шайбами 07005-01412 ×2 на порту блока: осевой канал R 3,5 и поперечный R 2,5 через канавку уха."""
        c, a = np.asarray(c, float), nrm(a)
        ri, ro, tw = SEAL_W
        for z0 in (-(EYE_T / 2 + tw), EYE_T / 2):
            bm = bmesh.new(); FST.ring_washer(bm, V(c + a * z0), Vector(tuple(a)), ri / 1e3, ro / 1e3, tw / 1e3, conv=HF._bl)
            ob("seal_washer", "07005-01412", bm, "zinc")
        base = c + a * (EYE_T / 2 + tw)
        bm = bmesh.new(); FST.bolt(bm, V(base), Vector(tuple(a)), 0.014, BANJO_L / 1e3, conv=HF._bl)
        o = ob("banjo_bolt", "07206-31014", bm, "zinc")
        q = perp(a)
        HF._drill(o, [(V(base - a * BANJO_L), Vector(tuple(a)), 0.0035, (BANJO_L - EYE_T / 2 - tw + 2.0) / 1e3),
                      (V(c + q * 8.0), Vector(tuple(-q)), 0.0025, 0.016)])
        remass(o, RHO_ST)

    for s in (-1, 1):
        HW._fig(FIG[s])
        e = HFP.pump_eyes("fh" if s < 0 else "fl")
        r_eye = {"valve27": e["valve27"][2], "feed_valve": e["feed_valve"][2], "screw29": e["screw29"][2], "screw31": e["screw31"][2]}
        for k, pn, r, ri, pts, ea, eb in tube_specs(s):
            hose = s < 0 and k == "29"
            R = HTO._round([V(p) for p in pts], 0.020, 6)
            # конец A — у насоса (ухо на клапане / винте насоса или гайка на соединителе 2), конец B — у блока (ухо на болте-штуцере или гайка)
            kind, c, a = ea
            dA = nrm(np.asarray(pts[0], float) - np.asarray(c, float))
            if kind == "eye":
                src = min(r_eye, key=lambda n: np.linalg.norm(np.array([e[n][0].x, e[n][0].z, -e[n][0].y]) * 1e3 - c))
                eye("hose29_eye" if hose else "tube%s_eye" % k, pn, c, a, r_eye[src] + 0.2, dA)
            kind, c, a = eb
            dB = nrm(np.asarray(pts[-1], float) - np.asarray(c, float))
            if kind == "eye":
                eye("tube%s_eye" % k, pn, c, a, EYE_RI_BLK, dB)
                banjo_block(c, a)
            if hose:
                # рукав: резина с оплёткой; у насоса — ухо с ниппелем и муфтой, у блока — ниппель с кольцом 02896-61012, накидная гайка, муфта
                pA = np.asarray(pts[0], float); cN, aN = np.asarray(eb[1], float), nrm(eb[2])
                R[0] = V(pA + dA * 1.0); R[-1] = V(cN + aN * 22.0)
                bm = bmesh.new(); HTO._pipe(bm, R, HOSE_R / 1e3, HOSE_RI / 1e3, 20); ob("hose29", pn, bm, "rubber", 1500.0)
                bm = bmesh.new(); rev(bm, pA - dA * 2.0, dA, [(3.0, 0.0), (4.4, 0.0), (4.4, 18.0), (3.0, 18.0)], 24)          # ниппель уха в рукаве
                rev(bm, pA, dA, [(HOSE_FER[0], 0.0), (HOSE_FER[1], 0.0), (HOSE_FER[1], 14.0), (HOSE_FER[0] + 1.0, 15.0), (HOSE_FER[0], 15.0)], 32)
                ob("hose29_ferrule", pn, bm, "zinc")
                bm = bmesh.new(); FST.hex_body(bm, V(cN - aN * 10.0), Vector(tuple(aN)), HOSE_NUT[0] / 1.5e3, 0.020, bore=HOSE_NUT[1] / 1e3, conv=HF._bl)
                ob("hose29_nut", pn, bm, "zinc")
                bm = bmesh.new(); rev(bm, cN - aN * 6.0, aN, [(3.0, 0.0), (6.0, 0.0), (6.0, 4.0), (9.3, 4.0), (9.3, 8.0), (4.4, 8.0), (4.4, 34.0),
                                                              (3.0, 34.0)], 32)
                ob("hose29_nipple", pn, bm, "zinc")
                bm = bmesh.new(); HPI._torus(bm, B(cN - aN * 5.0), D(aN), 0.0047, 0.0009, 40, 8); ob("oring", "02896-61012", bm, "rubber", RHO_RB)
                bm = bmesh.new(); rev(bm, cN + aN * 22.0, aN, [(HOSE_FER[0], 0.0), (HOSE_FER[1], 0.0), (HOSE_FER[1], 24.0), (HOSE_FER[0] + 1.0, 25.0),
                                                                (HOSE_FER[0], 25.0)], 32)
                ob("hose29_ferrule", pn, bm, "zinc")
                continue
            if eb[0] == "nut" or ea[0] == "nut":
                kind, cN, aN = ea
                cN, aN = np.asarray(cN, float), nrm(aN)
                R[0] = V(cN + aN * 7.0)                                                             # трубка внутри втулки за торцом соединителя 2
                bm = bmesh.new(); FST.hex_body(bm, V(cN - aN * 12.0), Vector(tuple(aN)), NUT16[0] / 1.5e3, 0.020, bore=NUT16[1] / 1e3, conv=HF._bl)
                ob("tube%s_nut" % k, pn, bm, "zinc")
                bm = bmesh.new(); rev(bm, cN + aN * 3.0, aN, [(TUBE_RI, 0.0), (6.8, 0.0), (6.8, 8.0), (TUBE_R, 10.0), (TUBE_RI, 10.0)], 32)  # втулка: от торца 46 мм
                ob("tube%s_sleeve" % k, pn, bm, "steel")
            bm = bmesh.new(); HTO._pipe(bm, R, r / 1e3, ri / 1e3, 16); ob("tube%s" % k, pn, bm, "steel")
        if s > 0:
            j = joint2_place()
            c, a = j["eye"]; d = j["dir"]
            HW._fig(FIG[s])
            g, w = EYE_GROOVE
            bm = bmesh.new()
            rev(bm, c - a * EYE_T / 2, a, [(e["screw31"][2] + 0.2, 0.0), (EYE_RO, 0.0), (EYE_RO, EYE_T), (e["screw31"][2] + 0.2, EYE_T),
                                          (e["screw31"][2] + 0.2, EYE_T / 2 + w), (g, EYE_T / 2 + w), (g, EYE_T / 2 - w),
                                          (e["screw31"][2] + 0.2, EYE_T / 2 - w)], 40)
            rev(bm, c, d, [(J2_R["bore"], J2_LEN[0]), (J2_R["neck"], J2_LEN[0]), (J2_R["neck"], J2_LEN[1]), (J2_R["bore"], J2_LEN[1])], 32)
            rev(bm, c, d, [(J2_R["bore"], J2_LEN[2]), (J2_R["thr"], J2_LEN[2]), (J2_R["thr"], J2_LEN[3] - 2.0), (J2_R["thr"] - 1.5, J2_LEN[3]),
                           (J2_R["bore"], J2_LEN[3])], 32)
            FST.hex_body(bm, V(c + d * J2_LEN[1]), Vector(tuple(d)), J2_R["hex"] / 1.5e3, (J2_LEN[2] - J2_LEN[1]) / 1e3, bore=J2_R["bore"] / 1e3,
                         conv=HF._bl)
            o = ob("joint2", "6219-71-8160", bm, "steel")
            HF._drill(o, [(V(c + d * (J2_LEN[0] + 4.0)), Vector(tuple(-d)), J2_R["bore"] / 1e3, (J2_LEN[0] + 4.0 - g + 0.5) / 1e3)])   # в канавку уха
            remass(o, RHO_ST)
            c, a = j["spacer"]
            bm = bmesh.new(); rev(bm, c - a * EYE_T / 2, a, [(5.25, 0.0), (9.0, 0.0), (9.0, EYE_T), (5.25, EYE_T)], 40)
            ob("spacer24", "6151-51-8490", bm, "steel")
    return coll


# ---------------- трубки ТНВД ↔ блок (A4110-007001 поз. 10, 14, 15, шланг 29) — ОЦЕНКА трасс ----------------
TUBE_R, TUBE_RI = 5.0, 3.5                          # трубка Ø10 × 1,5 — ОЦЕНКА
HOSE_R, HOSE_RI = 8.0, 4.5                          # шланг 6219-71-5561 Ø16 — ОЦЕНКА
EYE_RO, EYE_T = 11.0, 13.0                          # ухо банджо (hd785_fuelpump.EYE_T)
HOSE_NUT = (24.0, 9.6)                              # накидная гайка шланга 29: S 24, резьба под штуцер 02781-00422 (R 9,5) — ОЦЕНКА
R_LANE_Y = -125.0                                   # пучок под маслоохладителем: ниже хомутов трубы 18 водяного насоса (низ ≈ −0,105)
# (x спуска, z спуска и пучка, y подхода, радиальный выход из уха): спуски снаружи перепускной трубы 5 водяного насоса (x −0,31…−0,1,
# z −0,43…−0,50 — лист т1: −8,0 мм) и за патронами фильтра масла; трубки винтов 29 / 31 — вверх-наружу в обход подкачивающего насоса
# спуск 15 — над косым участком трубок насос → рейка (y 0,272 / 0,286, (x −0,290; z −0,566) → (−0,260; −0,430)): лист т4 −5,0 мм на x −0,272
# пучок изнутри наружу в порядке портов вдоль блока (15 — передний торец, 14 / 10 — верх спереди / сзади, 29 — задний торец): трубка
# сворачивает к порту, не пересекая полос остальных
R_LANES = {"15": (-262.0, -522.0, 310.0, "W"), "14": (-240.0, -542.0, 398.0, "W"), "10": (-218.0, -562.0, 414.0, "U"), "29": (-196.0, -582.0, 335.0, "W")}
R_RAD = {"14": 30.0, "29": 30.0}                    # шланг 29: прямой участок 30 мм за ухом под ниппель и обжимную муфту                                # трубка 14 выходит из уха дальше вверх-наружу: над пробкой подкачивающего насоса
                                                    # (лист т5: −1,8 мм пробка, −4,8 мм грань корпуса у (−349; 382; −483))
R_OUT15 = -560.0                                    # трубка 15 — ниже держателей нагнетательных клапанов (низ y 0,339) и снаружи начала шланга 29
                                                    # (листы т2: −12,1 мм со шлангом, т3: −4,6 мм с держателями)


def _m(b):
    """Blender → машинные мм."""
    return np.array([b.x, b.z, -b.y]) * 1000.0


def tube_specs(s):
    """Трубки стороны s: [(тег, номер, радиус, внутр. радиус, точки (машинные мм), конец A, конец B)]; конец — ('eye', центр, ось) или
    ('nut', точка, ось)."""
    import hd785_fuelpump as HFP
    out = []
    if s < 0:
        e = HFP.pump_eyes("fh")
        top = R_BODY[1][1] + 1.5 + EYE_T / 2                                        # центр уха на верхнем порту блока
        za = -(R_BODY[2][0] + R_BODY[2][1]) / 2                                     # ось портов по |z|
        ports = {"14": ("eye", np.array([R_BANJO[0][0], top, -R_BANJO[0][1]]), np.array([0.0, 1.0, 0.0])),
                 "10": ("eye", np.array([R_BANJO[1][0], top, -R_BANJO[1][1]]), np.array([0.0, 1.0, 0.0])),
                 "15": ("eye", np.array([R_BODY[0][0] - 1.5 - EYE_T / 2, R_BANJO_END[0], -R_BANJO_END[1]]), np.array([-1.0, 0.0, 0.0])),
                 "29": ("nut", np.array([R_BODY[0][1] + 32.0, R_UNION_END[1], -R_UNION_END[2]]), np.array([1.0, 0.0, 0.0]))}
        # гайка шланга на резьбе штуцера 27 (торец + 23…36 мм, конус до 38): гайка 22…42 мм, ниппель упирается в конус
        src = {"10": "valve27", "14": "feed_valve", "15": "screw29", "29": "screw31"}
        pn = {"10": "6219-71-5620", "14": "6219-71-5590", "15": "6219-71-5610", "29": "6219-71-5561"}
        Wm = np.array([e["W"].x, e["W"].z, -e["W"].y])
        for k in ("15", "29", "10", "14"):
            xd, zc, ya, rad = R_LANES[k]
            c, a = _m(e[src[k]][0]), np.array([e[src[k]][1].x, e[src[k]][1].z, -e[src[k]][1].y])
            r = HOSE_R if k == "29" else TUBE_R
            dr = Wm if rad == "W" else np.array([1.0, 0.0, 0.0])                         # радиально из уха: вверх-наружу или назад (+x)
            p0 = c + dr * (EYE_RO - 1.5)
            p1 = p0 + dr * R_RAD.get(k, 14.0)
            mid = [np.array([p1[0] + 25.0, ya, min(p1[2], zc) - (0.0 if rad == "U" else 6.0)])]
            if k == "15":
                mid = [np.array([p1[0] + 27.0, ya, R_OUT15]), np.array([-310.0, ya, R_OUT15])]
            elif k == "10":                                      # сначала вверх над коленом трубки 14 (лист т6: 0,0 мм у (−352; 391; −483))
                mid = [np.array([p1[0] + 6.0, ya, p1[2] - 6.0]), np.array([p1[0] + 25.0, ya, zc])]
            pts = [p0, p1] + mid + [np.array([xd - 20.0, ya, zc]),
                   np.array([xd, ya - 20.0, zc]), np.array([xd, R_LANE_Y + 20.0, zc]), np.array([xd + 20.0, R_LANE_Y, zc])]
            kind, pc, pa = ports[k]
            if k == "15":
                pts += [np.array([pc[0] - 45.0, R_LANE_Y, zc]), np.array([pc[0] - 10.0, pc[1], zc + 25.0]),
                        np.array([pc[0], pc[1], -352.0]), np.array([pc[0], pc[1], pc[2] - EYE_RO + 1.5])]
            elif k == "29":                                      # за задним торцом внутрь, затем вперёд в гайку на штуцере 27
                pts += [np.array([pc[0] + 15.0, R_LANE_Y, zc]), np.array([pc[0] + 45.0, pc[1], zc + 30.0]),
                        np.array([pc[0] + 45.0, pc[1], pc[2] - 45.0]), np.array([pc[0] + 45.0, pc[1], pc[2]]), np.array([pc[0] + 12.0, pc[1], pc[2]])]
            else:
                pts += [np.array([pc[0] - 30.0, R_LANE_Y, zc]), np.array([pc[0], pc[1], zc + 30.0]),
                        np.array([pc[0], pc[1], -352.0]), np.array([pc[0], pc[1], pc[2] - EYE_RO + 1.5])]
            out.append((k, pn[k], r, HOSE_RI if k == "29" else TUBE_RI, pts, ("eye", c, a), ports[k]))
    else:
        e = HFP.pump_eyes("fl")
        mm = lambda v: np.array([v.x, v.z, -v.y]) * 1000.0
        ax = lambda v: np.array([v.x, v.z, -v.y])
        top = L_BODY[1][1] + 1.5 + EYE_T / 2
        Pf = np.array([L_BANJO[0][0], top, L_BANJO[0][1]]); Pr = np.array([L_BANJO[1][0], top, L_BANJO[1][1]])
        Pe = np.array([L_BODY[0][0] - 1.5 - EYE_T / 2, L_BANJO_END[0], L_BANJO_END[1]])
        c27, cfv = mm(e["valve27"][0]), mm(e["feed_valve"][0])
        j2 = joint2_place()
        X = np.array([1.0, 0, 0]); ly = top                                         # полоса под насосом на высоте уха верхних портов
        A = L_LANES
        pts11 = [c27 + X * 9.5, c27 + X * 23.5, np.array([A["11"][0] - 17.0, c27[1], A["11"][1]]),
                 np.array([A["11"][0], c27[1] - 17.0, A["11"][1]]), np.array([A["11"][0], ly + 20.0, A["11"][1]]),
                 np.array([A["11"][0] - 20.0, ly, A["11"][1] - 7.0]), np.array([Pr[0] + 38.0, ly, Pr[2]]), np.array([Pr[0] + EYE_RO - 1.5, ly, Pr[2]])]
        pts15 = [cfv + X * 9.5, cfv + X * 19.5, np.array([A["15"][0], cfv[1] - 16.0, A["15"][1]]),
                 np.array([A["15"][0], ly + 20.0, A["15"][1]]), np.array([A["15"][0] - 20.0, ly, A["15"][1]]),
                 np.array([Pf[0] + 20.0, ly, A["15"][1]]), np.array([Pf[0], ly, A["15"][1] - 20.0]), np.array([Pf[0], ly, Pf[2] + EYE_RO - 1.5])]
        n16 = j2["nut"][0]; d16 = j2["nut"][1]
        s16 = n16 + d16 * 12.0
        pts16 = [s16, s16 + d16 * 6.0, np.array([s16[0], s16[1] - 30.0, A["16"][1]]),
                 np.array([s16[0], A["16"][0] + 20.0, A["16"][1]]), np.array([s16[0] - 20.0, A["16"][0], A["16"][1]]),
                 np.array([Pe[0] + 20.0, A["16"][0], A["16"][1]]), np.array([Pe[0], Pe[1], A["16"][1] - 20.0]), np.array([Pe[0], Pe[1], Pe[2] + EYE_RO - 1.5])]
        out += [("11", "6219-71-5550", TUBE_R, TUBE_RI, pts11, ("eye", c27, ax(e["valve27"][1])), ("eye", Pr, np.array([0.0, 1.0, 0.0]))),
                ("15", "6219-71-5530", TUBE_R, TUBE_RI, pts15, ("eye", cfv, ax(e["feed_valve"][1])), ("eye", Pf, np.array([0.0, 1.0, 0.0]))),
                ("16", "6219-71-5540", TUBE_R, TUBE_RI, pts16, ("nut", n16, d16), ("eye", Pe, np.array([-1.0, 0.0, 0.0])))]
    return out


# ---------------- левая сторона: трассы (машинные мм) — ОЦЕНКА по рис. 93 и месту портов насоса ----------------
# 11 (клапан 27, ухо к стенке) — назад над ухом клапана перелива, вниз за подкачивающим насосом, вперёд под насосом к заднему верхнему порту;
# 15 (клапан перелива, ухо к стенке) — назад, вниз снаружи трубки 11, вперёд под насосом к переднему верхнему порту;
# 16 (гайка на соединителе 2 на винте 31) — вниз по наружной грани, вперёд под штуцерами блока к порту на переднем торце.
# лист L1: спуск 15 на x −0,384 — 2,0 мм до болтов крышки подкачивающего насоса (x −0,391); спуск 16 на z 0,444–0,450 — в корпусе насоса
# на 4,5 мм у y 0,035 → спуски 15 / 11 назад, 16 — наружу S-изгибом за гайкой
L_LANES = {"11": (-358.0, 352.0), "15": (-376.0, 372.0), "16": (-74.0, 462.0)}     # 11 / 15: (x спуска, z); 16: (y полосы, z)
J2_LEN = (8.0, 20.0, 30.0, 46.0)                    # соединитель 2: шейка R 7,5 от уха, шестигранник S 22, резьба M14 до торца — ОЦЕНКА по рис. 93
                                                    # (лист L2: цилиндр R 11 от уха — −3,0 мм с бобышкой винта 31; шестигранник опущен на 4 мм)


def joint2_place():
    """Соединитель 2 6219-71-8160 на винте-банджо 31 левого насоса (ухо вместо уха трубки) и проставка 24 6151-51-8490 на винте 29
    (свободный порт): машинные мм. Соединитель смотрит вниз, гайка трубки 16 — на его резьбе."""
    import hd785_fuelpump as HFP
    e = HFP.pump_eyes("fl")
    mm = lambda v: np.array([v.x, v.z, -v.y]) * 1000.0
    ax = lambda v: np.array([v.x, v.z, -v.y])
    c31, a31 = mm(e["screw31"][0]), ax(e["screw31"][1])
    c29, a29 = mm(e["screw29"][0]), ax(e["screw29"][1])
    d = np.array([0.0, -1.0, 0.0])
    return {"eye": (c31, a31), "dir": d, "nut": (c31 + d * (J2_LEN[2] + 13.0), d), "spacer": (c29, a29)}   # гайка 31…51 мм на резьбе


def _tube_caps(s):
    from mathutils import Vector
    import hd785_turbo_oil as HTO
    caps = []
    for k, pn, r, ri, pts, ea, eb in tube_specs(s):
        R = [np.array(v) * 1000.0 for v in HTO._round([Vector(p) / 1000.0 for p in pts], 0.020, 6)]
        caps += [(a, b, r) for a, b in zip(R[:-1], R[1:])]
    return caps


def _tube_cyls(s):
    """Плоские цилиндры концов (не капсулы: капсула R 11 выходила на 11 мм за шайбу в корпус насоса — ложные −6,7 / −5,8 на листе т4)."""
    out = []
    for k, pn, r, ri, pts, ea, eb in tube_specs(s):
        for kind, c, ax in (ea, eb):
            if kind == "eye":
                out.append((c, ax, EYE_RO, -(EYE_T / 2 + 1.5), EYE_T / 2 + 1.5 + 10.0))      # ухо, шайбы, головка болта
            elif k == "29":
                out.append((c, ax, HOSE_NUT[0] / np.sqrt(3.0), -10.0, 10.0))                    # накидная гайка шланга S 24
            else:
                out.append((c, ax, 11.0, -12.0, 8.0))                                           # гайка трубки 16 S 19 на соединителе 2
    if s > 0:
        j = joint2_place()
        c, a = j["eye"]; out.append((c, a, EYE_RO, -(EYE_T / 2 + 1.5), EYE_T / 2 + 1.5 + 10.0))       # ухо соединителя 2
        out.append((c, j["dir"], J2_R["neck"], 0.0, J2_LEN[1]))                                        # шейка
        out.append((c, j["dir"], J2_R["hex"] / np.sqrt(3.0), J2_LEN[1], J2_LEN[2]))                    # шестигранник S 22 (по углам)
        out.append((c, j["dir"], J2_R["thr"], J2_LEN[2], J2_LEN[3]))                                   # резьба
        c, a = j["spacer"]; out.append((c, a, 9.0, -EYE_T / 2, EYE_T / 2))                             # проставка 24
    return out


def tube_lines(s):
    from mathutils import Vector
    import hd785_turbo_oil as HTO
    return [("трубка %s" % k, [tuple(np.array(v) * 1000.0) for v in HTO._round([Vector(p) / 1000.0 for p in pts], 0.020, 6)], r)
            for k, pn, r, ri, pts, ea, eb in tube_specs(s)]
