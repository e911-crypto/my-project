"""Маслоохладители SAA12V140E-3 (HD785-7), каталог A3310-002001 (рис. 71, исполнение с подогревом): крышки 6215-61-2113 (передняя) и 6215-61-2712 (задняя) на ПРАВОЙ стенке.

Источники и числа: docs/measure/oil_cooler_filter_A3310_A3110.md (рис. 70, 71, 107, 18 — вид Z; вид справа C4H15020). Переделано 23.12.2026: было — вторая
крышка на левой стенке, крышка 590 × 195 × 101 с «корытом», элемент 540 × 125 × 80, пробка 14 на верху головки.

Исполнение рис. 71 отличается от рис. 70 задней крышкой 6 6215-61-2712: внизу — горловина, в ней нагреватель 22 600-815-9650 с кольцом 23 6150-21-1190, на проводе стяжка 21
08034-20536; петля нагревателя повёрнута вдоль крышки назад и лежит в полости воды. Остальные детали те же (номера позиций ниже — рис. 70).

Состав (рис. 70), на крышку: 1 6215-61-2113, 2 600-651-1610, 3 6210-61-2520 ×2, 4 07000-A2016 ×4, 5 6215-61-2580 ×4, 6 6215-61-2810, 7 01010-81030 ×12,
8 01010-81065, 9 01010-81075 ×2. Один раз, на площадке головки ПЕРЕДНЕЙ крышки: 10 6215-61-2171, 11 07000-73040, 12 01010-81085 ×2, 13 01010-81030, в центре
плиты 10 — пробка 14 07040-11409 с кольцом 15 07002-21423. На площадку задней крышки ставится соединитель 8 фильтра (рис. 68, hd785_oilfilter);
приливы болтов правой рейки 6217-71-5251 — на соединителе 8, а не на крышках (рис. 68 / 70; было на крышках).

Система крышки, мм: u — вперёд (−x) от нижнего заднего болта, v — вверх от него, w — наружу (−z) от плоскости блока; прокладка w 0…1.
Плоскость блока — HB.Z_RH. Рис. 70 и 18 — изометрии: точка известна с точностью до одновременного сдвига по x, y и |z|. Числа таблицы сняты для плоскости 247 (вид
справа, длины болтов); для другой плоскости начало отсчёта сдвигается вдоль взгляда на DP = Z_RH − 247 по x и по y — тогда узел садится на отверстия блока.

Масло: окно Ø36 внизу сзади (36, −1) ↔ канал в заднем приливе ↔ задний порт элемента; передний порт элемента ↔ канал в приливе ↔ окно Ø36 и порт площадки головки
(486, 139). Вода омывает пакет в нише блока и в полости крышки. Разводка каналов внутри отливки — ОЦЕНКА по местам окон прокладки.
"""
import math
import os
import sys

import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_sdf as SD  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_fuelpump_in as HPI  # noqa: E402
import hd785_block as HB  # noqa: E402

FIG = "A3310-002001"
RHO_ST, RHO_CI, RHO_RB = 7850.0, 7200.0, 1200.0
Z_FACE = HB.Z_RH                                                    # обработанная плоскость под прокладки 6
DP = Z_FACE * 1e3 - 247.0                                           # сдвиг вдоль взгляда изометрии (см. выше): 232 → −15
X0 = (-6.0 + DP, 591.0 + DP)                                        # нижний задний болт передней и задней крышки; сдвиг 597 = 3 × 199
Y0 = 0.0 + DP
# --- крепёж (u, v): рис. 70, прокладка 6
BOLT7 = [(0.0, -3.0), (73.0, 0.0), (138.0, 5.0), (204.0, 8.0), (279.0, 8.0), (368.0, 20.0), (447.0, 20.0),
         (59.0, 180.0), (141.0, 178.0), (212.0, 179.0), (289.0, 180.0), (381.0, 181.0)]
BOLT8 = [(480.0, 105.0)]
BOLT9 = [(-1.0, 128.0), (3.0, 91.0)]
BOLT12 = [(457.0, 178.0), (509.0, 161.0)]                           # сквозные площадки головки (второе по рисунку 506/157 ± 8: отодвинуто от канавки кольца 11)
BOLT13 = (450.0, 143.0)                                             # M10×30 плиты 10 — в резьбу площадки, ± 6
LUG_W = {7: 15.0, 8: 42.0, 9: 60.0}
OIL = [(36.0, -1.0), (486.0, 139.0)]; R_WIN = 18.0                  # окна масла блока и прокладки
W_PAD, R_PORT = 42.0, 16.0                                          # площадка головки
T10 = 18.0                                                          # плита 10: M10×85 = 18 + 42 + 25 в блоке; M10×30 = 18 + 12 в площадке
# --- элемент 600-651-1610: 454 × 100 × 83, порты через 372, шпильки ±42 по высоте. Торцевая плита — внутри крышки на w ≈ 12…13 (совмещение разнесённого и собранного видов рис. 70:
# от бобышки гайки 5 до плиты 28 ± 4 мм), было −2: элемент стоял на 15 мм глубже и противовесы коленвала задевали его на 8,8 мм (испытание движением 23.12.2026)
W_PORT = 13.95                                                       # стык горловин элемента с приливами крышки
EL_U, EL_V, EL_R, W_EL = (15.0, 469.0), (41.0, 141.0), 28.0, -68.0
PORTS = [(56.0, 93.5), (428.0, 93.5)]
STUDS = [(u, v + s * 42.0) for u, v in PORTS for s in (-1, 1)]
W_NUT = 38.0                                                        # торцы бобышек гаек 5
N_PAIR, T_PAIR, P_PAIR, W_PAIR0 = 11, 4.0, 7.1, -64.5
CAV_U, CAV_V, W_CAV = (17.0, 468.0), (36.0, 146.0), 19.0            # проём прокладки и полость крышки
W_FL, W_BODY = 15.0, 26.0
HEAT, W_HEAT = (245.0, 42.0), 33.0                                  # горловина нагревателя 22 на крышке 6 (рис. 71; ± 10 мм) и посадочная плоскость его фланца — ОЦЕНКА
LOOP_L, LOOP_W = 52.0, 10.0                                         # петля нагревателя: вылет назад (рис. 71) и уровень w в полости
# контур фланца: зад — низ — перед — верх (верхний задний угол срезан)
OUT = [(-15.0, -10.0), (-8.0, -17.0), (60.0, -17.0), (100.0, -13.0), (140.0, -8.0), (285.0, -5.0), (330.0, 1.0), (372.0, 7.0), (462.0, 7.0), (486.0, 20.0), (494.0, 92.0),
       (505.0, 112.0), (524.0, 140.0), (524.0, 170.0), (508.0, 177.0), (470.0, 192.0), (300.0, 193.0), (130.0, 192.0), (47.0, 191.0), (-14.0, 118.0)]


class Frame:
    """k = 0 — передняя крышка, 1 — задняя."""
    def __init__(self, k):
        self.k = k
        self.O = np.array([X0[k] / 1e3, Z_FACE, Y0 / 1e3])           # Blender: X = x, Y = −z, Z = y
        self.U = Vector((-1, 0, 0)); self.V = Vector((0, 0, 1)); self.W = Vector((0, 1, 0))
        self.E = np.array([self.U, self.V, self.W]).T

    def p(self, u, v=0.0, w=0.0):
        return Vector(self.O) + (self.U * u + self.V * v + self.W * w) / 1000.0

    def machine(self, u, v, w=0.0):
        b = self.p(u, v, w)
        return Vector((b.x, b.z, -b.y))

    def local(self, x, y, z):
        """Точка в осях двигателя (мм) → (u, v, w)."""
        return X0[self.k] - x, y - Y0, -z - Z_FACE * 1e3

    def mesh(self, lo, hi, step, fn):
        G = SD.Grid(self.O, self.E, (np.array(lo, float) - 0.0371) / 1000.0, np.array(hi, float) / 1000.0, step / 1000.0)
        return G.mesh_fn(fn, 1e3)


_YS = np.arange(0.10, 0.27, 0.002); _ZS = np.array([HB.side_z(float(y)) for y in _YS]) * 1e3


def bank_w(v):
    """Стенка ряда цилиндров над площадкой: w поверхности блока на высоте v."""
    return np.interp(v + Y0, _YS * 1e3, _ZS) - Z_FACE * 1e3


V_PAD = 196.0                                                       # верх обработанной площадки блока в осях крышки (y 0,181 при плоскости 232)


def outline2d(Q):
    d = SD.poly2d(Q[:, :2], OUT) - 2.0
    for bu, bv in BOLT7 + BOLT8 + BOLT9 + BOLT12:
        d = SD.smin(d, np.hypot(Q[:, 0] - bu, Q[:, 1] - bv) - 13.0, 8.0)
    return d


def _duct(Q, r):
    """Литые каналы масла: зад — порт элемента → мимо нижней шпильки → окно низа; перед — порт элемента → порт площадки."""
    a = [(56.0, 93.5, 38.0), (30.0, 72.0, 38.0), (21.0, 45.0, 38.0), (36.0, -1.0, 34.0)]
    d = np.min([SD.capsule(Q, a[i], a[i + 1], r) for i in range(3)], 0)
    return np.minimum(d, SD.capsule(Q, (428.0, 93.5, 24.5), (486.0, 139.0, 24.5), r))


def _hull(c, n=28):
    return SD.hull_circles(c, n)


HEAD = _hull([(486.0, 139.0, 29.0), (457.0, 178.0, 14.0), (509.0, 161.0, 14.0), (450.0, 143.0, 14.0), (480.0, 105.0, 13.0)])
REAR = _hull([(0.0, -3.0, 14.0), (52.0, -4.0, 13.0), (62.0, 30.0, 14.0), (58.0, 96.0, 18.0), (-1.0, 128.0, 13.0), (3.0, 91.0, 14.0)])


def cover_f(Q, heat=False):
    """Крышка 6215-61-2113 по рис. 70 (heat — 6215-61-2712 по рис. 71: вместо круглого прилива горловина нагревателя, открытая в полость воды): фланец с ушками, тело с карманами головок, головка с площадкой, задний прилив, рёбра, приливы портов."""
    u, v, w = Q[:, 0], Q[:, 1], Q[:, 2]
    f2 = outline2d(Q)
    d = SD.extrude(f2, w, 1.0, W_FL, 2.0)
    body = SD.extrude(np.maximum(SD.poly2d(Q[:, :2], OUT) + 1.0, 0.7 * (20.0 - v) - 14.0), w, 1.0, W_BODY, 5.0)
    for bu, bv in BOLT7:                                            # карман под головку болта: наружу открыт, как «чаша» на рис. 70
        t = 1.0 if bv > 100 else -1.0
        pk = np.maximum(SD.poly2d(Q[:, :2], _hull([(bu, bv, 16.0), (bu, bv + t * 40.0, 17.0)])), W_FL - w)
        body = SD.smax(body, -pk, 3.0)
    d = SD.smin(d, body, 4.0)
    for bu, bv in BOLT7[7:]:                                        # наружный валик чаш верхних ушек
        r = np.abs(np.hypot(u - bu, v - bv) - 19.5) - 3.0
        d = SD.smin(d, np.maximum(np.maximum(r, v - bv), np.abs(w - 16.0) - 14.0), 3.0)
    # головка, купол над ней, задний прилив
    d = SD.smin(d, SD.extrude(SD.poly2d(Q[:, :2], HEAD), w, 1.0, W_PAD, 1.5), 8.0)
    dome = SD.box(Q, (437.0, 172.0, 20.0), (26.0, 36.0, 17.0), 15.0)
    d = SD.smin(d, dome, 10.0)
    rear = SD.extrude(SD.poly2d(Q[:, :2], REAR), w, 1.0, LUG_W[9], 6.0)
    d = SD.smin(d, rear, 8.0)
    # рёбра: продольное и два поперечных, внизу — круглый прилив
    for c, h in (((217.0, 132.5, 28.0), (134.0, 4.0, 6.0)), ((221.0, 90.0, 28.0), (4.0, 92.0, 6.0)), ((351.0, 92.0, 28.0), (4.0, 40.0, 6.0))):
        d = SD.smin(d, SD.box(Q, c, h, 2.0), 5.0)
    d = SD.smin(d, HPI._cy(Q, 2, (*HEAT, 0), 31.0, 1.0, W_HEAT + 4.0, 2.5) if heat else HPI._cy(Q, 2, (245.0, 42.0, 0), 21.0, 10.0, 33.0, 3.0), 8.0)
    d = SD.smin(d, HPI._cy(Q, 2, (257.0, 165.0, 0), 13.0, 10.0, W_PAD, 1.5), 6.0)          # бобышка (257, 172, 42) рис. 70 — назначение не установлено
    # передний порт элемента: прилив Ø56 и канал к площадке
    d = SD.smin(d, HPI._cy(Q, 2, (428.0, 93.5, 0), 28.0, 5.0, W_PAD, 5.0), 6.0)
    d = SD.smin(d, _duct(Q, 11.5) - 6.0, 6.0)
    for su, sv in STUDS:
        d = SD.smin(d, HPI._cy(Q, 2, (su, sv, 0), 15.5, 5.0, W_NUT, 1.5), 4.0)
    for pts, k in ((BOLT8, 8), (BOLT9, 9)):
        for bu, bv in pts: d = SD.smin(d, HPI._cy(Q, 2, (bu, bv, 0), 13.0, 1.0, LUG_W[k], 1.5), 4.0)
    # ---- полость воды с внутренними приливами портов и рубашкой канала
    cav = SD.box(Q, (0.5 * sum(CAV_U), 0.5 * sum(CAV_V), 0.0), (0.5 * (CAV_U[1] - CAV_U[0]), 0.5 * (CAV_V[1] - CAV_V[0]), W_CAV), 14.0)
    for pu, pv in PORTS: cav = SD.smax(cav, -HPI._cy(Q, 2, (pu, pv, 0), 26.0, W_PORT, 60.0), 2.0)
    for su, sv in STUDS: cav = np.maximum(cav, -HPI._cy(Q, 2, (su, sv, 0), 11.0, W_PORT, 60.0))
    cav = SD.smax(cav, -(_duct(Q, 11.5) - 6.0), 2.0)
    cuts = [cav, _duct(Q, 11.5)]
    if heat:                                                        # гнездо нагревателя: резьба, фаска кольца 23, площадка фланца; карман петли — часть полости воды
        cuts += [HPI._cy(Q, 2, (*HEAT, 0), 17.65, LOOP_W - 5.5, W_HEAT + 9.0), HPI._cy(Q, 2, (*HEAT, 0), 20.3, W_HEAT - 3.0, W_HEAT + 1.0), HPI._cy(Q, 2, (*HEAT, 0), 23.5, W_HEAT, W_HEAT + 9.0),
                 SD.box(Q, (HEAT[0] - LOOP_L / 2 - 1.0, HEAT[1], LOOP_W), (LOOP_L / 2 + 6.0, 13.5, 5.5), 4.0)]
    cuts += [HPI._cy(Q, 2, (*PORTS[0], 0), 15.0, -2.0, 38.0), HPI._cy(Q, 2, (*PORTS[1], 0), 15.0, -2.0, 25.0)]                # порты элемента
    cuts += [np.maximum(HPI._cy(Q, 2, (pu, pv, 0), 22.2, W_PORT - 3.0, W_PORT + 2.7), -HPI._cy(Q, 2, (pu, pv, 0), 17.8, W_PORT - 4.0, W_PORT + 4.0)) for pu, pv in PORTS]   # канавки колец 3
    cuts += [HPI._cy(Q, 2, (*OIL[0], 0), R_WIN, -2.0, 34.0), HPI._cy(Q, 2, (*OIL[1], 0), R_WIN, -2.0, 24.0), HPI._cy(Q, 2, (*OIL[1], 0), R_PORT, 10.0, W_PAD + 2.0)]
    for su, sv in STUDS:
        cuts += [HPI._cy(Q, 2, (su, sv, 0), 6.6, -2.0, W_NUT + 30.0), HPI._cy(Q, 2, (su, sv, 0), 10.3, W_NUT - 2.0, W_NUT + 2.0), HPI._cy(Q, 2, (su, sv, 0), 15.0, W_NUT, 90.0)]
    cuts.append(np.maximum(SD.poly2d(Q[:, :2], _hull([(56.0, 51.5, 15.0), (110.0, 51.5, 15.0)])), W_NUT - w))                   # выход ключа к гайке нижней шпильки сзади
    for k, pts in ((7, BOLT7), (8, BOLT8), (9, BOLT9), (12, BOLT12)):
        for bu, bv in pts:
            cuts.append(HPI._cy(Q, 2, (bu, bv, 0), 5.6, -2.0, 90.0))
            if k in LUG_W: cuts.append(HPI._cy(Q, 2, (bu, bv, 0), 10.4, LUG_W[k], 90.0))
    cuts.append(HPI._cy(Q, 2, (*BOLT13, 0), 4.25, W_PAD - 19.0, W_PAD + 2.0))
    cuts.append(HPI._cy(Q, 2, (257.0, 165.0, 0), 5.0, W_PAD - 20.0, W_PAD + 2.0))
    d = np.maximum(d, -np.min(cuts, 0))
    near = SD.poly2d(Q[:, :2], HEAD) < 4.0
    d = np.where(near, np.maximum(d, w - W_PAD), d)
    d = np.where(v > V_PAD, np.maximum(d, 0.8 * (bank_w(v) + 3.0 - w)), d)                                                    # над площадкой блока — по наклонной стенке ряда + 3 мм
    return np.maximum(d, 1.0 - w)


def plate10_f(Q):
    """Крышка 10 6215-61-2171: глухая плита площадки головки, канавка кольца 11, в центре — резьба пробки 14."""
    w = Q[:, 2]; c = OIL[1]
    d = SD.extrude(SD.poly2d(Q[:, :2], _hull([(*c, 27.0), (*BOLT12[0], 13.0), (*BOLT12[1], 13.0), (*BOLT13, 13.0)])), w, W_PAD, W_PAD + T10, 2.0)
    d = np.maximum(d, -np.maximum(HPI._cy(Q, 2, (*c, 0), 22.9, W_PAD - 1.0, W_PAD + 2.7), -HPI._cy(Q, 2, (*c, 0), 19.6, W_PAD - 2.0, W_PAD + 4.0)))
    for q in (*BOLT12, BOLT13): d = np.maximum(d, -HPI._cy(Q, 2, (*q, 0), 5.6, W_PAD - 1.0, W_PAD + T10 + 2.0))
    d = np.maximum(d, -HPI._cy(Q, 2, (*c, 0), 6.4, W_PAD - 1.0, W_PAD + T10 + 2.0))
    return np.maximum(d, W_PAD - w)


def _round_rect(u0, u1, v0, v1, r, n=8):
    pts = []
    for cu, cv, a0 in ((u1 - r, v0 + r, -90.0), (u1 - r, v1 - r, 0.0), (u0 + r, v1 - r, 90.0), (u0 + r, v0 + r, 180.0)):
        for k in range(n + 1):
            t = math.radians(a0 + 90.0 * k / n)
            pts.append((cu + r * math.cos(t), cv + r * math.sin(t)))
    return pts


def _pair(bm, F, w0, outer, inset):
    """Пара пластин: нижняя и верхняя 0,8 мм с отверстиями портов и обод по контуру; между ними полость масла, открытая в порты."""
    holes = [(q, 15.0) for q in PORTS]
    HPI._plate(bm, lambda t, a, b: F.p(a, b, t), w0, w0 + 0.8, outer, holes)
    HPI._plate(bm, lambda t, a, b: F.p(a, b, t), w0 + T_PAIR - 0.8, w0 + T_PAIR, outer, holes)
    HPI._plate(bm, lambda t, a, b: F.p(a, b, t), w0 + 0.8, w0 + T_PAIR - 0.8, outer, [inset[::-1]])


def _wave(v0, v1, w0, w1, pitch, t):
    """Гофра турбулизатора в плоскости (v, w): замкнутый тонкий контур толщиной t."""
    n = int((v1 - v0) / (pitch / 2)); top = [(v0 + k * (v1 - v0) / n, w1 - t / 2 if k % 2 else w0 + t / 2) for k in range(n + 1)]
    return [(a, b + t / 2) for a, b in top] + [(a, b - t / 2) for a, b in top][::-1]


def element(F, ob):
    """Элемент 600-651-1610: 11 пар пластин с турбулизаторами, кольца коллекторов, концевые плиты, горловины под кольца 3, 4 шпильки M12 (Ø — ОЦЕНКА)."""
    outer = _round_rect(*EL_U, *EL_V, EL_R); inset = _round_rect(EL_U[0] + 1.2, EL_U[1] - 1.2, EL_V[0] + 1.2, EL_V[1] - 1.2, EL_R - 1.2)
    bm = bmesh.new(); W0 = [W_PAIR0 + k * P_PAIR for k in range(N_PAIR)]
    for w0 in W0:
        _pair(bm, F, w0, outer, inset)
        HPI._plate(bm, lambda t, a, b: F.p(t, a, b), PORTS[0][0] + 24.0, PORTS[1][0] - 24.0, _wave(EL_V[0] + 8.0, EL_V[1] - 8.0, w0 + 0.9, w0 + T_PAIR - 0.9, 4.0, 0.3), [])
    top0 = W0[-1] + T_PAIR
    for pu, pv in PORTS:
        for k in range(N_PAIR): HPI._ring(bm, F.p(pu, pv, 0), F.W, 15.0, 18.5, W_EL + 2.0 if k == 0 else W0[k - 1] + T_PAIR, W0[k], 0.2)
        HPI._ring(bm, F.p(pu, pv, 0), F.W, 15.0, 24.5, top0 + 2.5, W_PORT - 0.1, 0.3)
    HPI._plate(bm, lambda t, a, b: F.p(a, b, t), W_EL, W_EL + 2.0, outer, [])
    HPI._plate(bm, lambda t, a, b: F.p(a, b, t), top0, top0 + 2.5, outer, [(q, 15.0) for q in PORTS])
    for su, sv in STUDS: FST.stud(bm, F.p(su, sv, top0 + 2.5), F.W, 0.012, (W_NUT + 17.0 - top0 - 2.5) / 1e3)
    return ob("element", "600-651-1610", bm, "steel_light", RHO_ST)


def gasket_outline(step=1.0):
    """Контур прокладки 6 — след фланца крышки (marching squares), против часовой."""
    from skimage.measure import find_contours
    us = np.arange(-40.0, 550.0, step); vs = np.arange(-40.0, 220.0, step); UU, VV = np.meshgrid(us, vs, indexing="ij")
    D = outline2d(np.stack([UU.ravel(), VV.ravel()], 1)).reshape(UU.shape)
    pts = [(us[0] + p[0] * step, vs[0] + p[1] * step) for p in max(find_contours(D, 0.0), key=len)[:-1:3]]
    return pts if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) > 0 else pts[::-1]


def heater(F, coll, M):
    """Нагреватель 22 600-815-9650 с проводом и разъёмом, кольцо 23, стяжка 21. Петля Ø8 и корпус — как у нагревателя блока (hd785_eng_blockcov), трасса провода — ОЦЕНКА по рис. 71."""
    import hd785_eng_lib as L
    import hd785_frame as HF
    from hd785_eng_breather import tie
    k = L.K(coll, M, FIG, "ocB_"); q = lambda u, v, w: L.V(*(np.array(F.machine(u, v, w)) * 1e3)); u0, v0 = HEAT; c = q(u0, v0, W_HEAT); a = -np.eye(3)[2]
    bm = bmesh.new(); L.rev(bm, c, a, [(0, -13.0), (17.0, -13.0), (17.6, -12.0), (17.6, 0), (21.0, 0), (21.0, 4.0), (0, 4.0)], 48, False)
    FST.hex_body(bm, L.mv(c + a * 4.02), L.dv(a), 0.027, 0.013, conv=HF._bl); L.rev(bm, c + a * 17.04, a, [(0, 0), (12.0, 0), (12.0, 12.0), (9.0, 18.0), (0, 18.0)], 32, False)
    w1 = W_HEAT - 12.6; e = u0 - LOOP_L
    L.pipe(bm, L.fillet([q(u0, v0 + 8.0, w1), q(u0, v0 + 8.0, LOOP_W), q(e, v0 + 8.0, LOOP_W), q(e, v0 - 8.0, LOOP_W), q(u0, v0 - 8.0, LOOP_W), q(u0, v0 - 8.0, w1)], [8.0, 7.6, 7.6, 8.0]), 4.0, 0.0, 14)
    pts = L.fillet([c + a * 34.9, c + a * 66.0, c + a * 66.0 - np.eye(3)[1] * 66.0, c + a * 44.0 - np.eye(3)[1] * 104.0], [26.0, 26.0]); L.pipe(bm, pts, 3.0, 0.0, 14)
    t = L.nrm(pts[-1] - pts[-2]); f = pts[-1]; X_ = np.eye(3)[0]; n = np.cross(t, X_)
    L.plate(bm, f + t * 0.02, X_, n, t, L.rpoly([(-7, -9), (7, -9), (7, 9), (-7, 9)], 1.5), 26.0, [L.rpoly([(-5.2, -7.2), (5.2, -7.2), (5.2, 7.2), (-5.2, 7.2)], 1.0)], r=0.0)
    L.rev(bm, f, t, [(0, 0), (4.0, 0), (4.0, 1.0), (0, 1.0)], 12, False); k.ob("heater22", "600-815-9650", bm, "steel", 5000.0)
    k.oring("6150-21-1190", c - a * 1.6, a, 18.9, 1.3); tie(k, "08034-20536", f - t * 14.0, t, 3.0, n)


def build(coll, M):
    HW._fig(FIG); out = gasket_outline(); inner = _round_rect(*CAV_U, *CAV_V, 16.0)
    for k in (0, 1):
        F = Frame(k); side = "F" if k == 0 else "B"
        ob = lambda tag, pn, bm, mat="steel", rho=RHO_ST: HPI._obj(coll, M, "oc%s_%s" % (side, tag), pn, bm, mat, rho)
        holes = [inner[::-1]] + [(q, 5.6) for q in BOLT7 + BOLT8 + BOLT9 + BOLT12] + [(q, R_WIN) for q in OIL]
        bm = bmesh.new(); HPI._plate(bm, lambda t, a, b: F.p(a, b, t), 0.0, 1.0, out, holes); ob("gasket6", "6215-61-2810", bm, "rubber", RHO_RB)
        if k == 0: ob("cover1", "6215-61-2113", F.mesh((-24.0, -26.0, 0.0), (532.0, 222.0, 64.0), 1.4, cover_f), "steel", RHO_CI)
        else: ob("cover6", "6215-61-2712", F.mesh((-24.0, -26.0, 0.0), (532.0, 222.0, 64.0), 1.4, lambda Q: cover_f(Q, True)), "steel", RHO_CI); heater(F, coll, M)
        element(F, ob)
        for pu, pv in PORTS:
            bm = bmesh.new(); HPI._torus(bm, F.p(pu, pv, W_PORT + 1.45), F.W, 20.0, 1.6, 48, 10); ob("oring3", "6210-61-2520", bm, "rubber", RHO_RB)
        for su, sv in STUDS:
            bm = bmesh.new(); HPI._torus(bm, F.p(su, sv, W_NUT - 0.9), F.W, 9.0, 1.1, 36, 8); ob("oring4", "07000-A2016", bm, "rubber", RHO_RB)
            bm = bmesh.new(); FST.ring_washer(bm, F.p(su, sv, W_NUT), F.W, 0.0061, 0.0132, 0.004); FST.hex_body(bm, F.p(su, sv, W_NUT + 3.9), F.W, 0.012, 0.010, bore=0.0060); ob("nut5", "6215-61-2580", bm, "zinc")
        for n, pts, pn, L in ((7, BOLT7, "01010-81030", 0.030), (8, BOLT8, "01010-81065", 0.065), (9, BOLT9, "01010-81075", 0.075)):
            for bu, bv in pts: bm = bmesh.new(); FST.bolt(bm, F.p(bu, bv, LUG_W[n]), F.W, 0.010, L); ob("bolt%d" % n, pn, bm, "zinc")
        if k == 0:
            c = OIL[1]; wt = W_PAD + T10
            ob("cover10", "6215-61-2171", F.mesh((430.0, 105.0, W_PAD - 1.0), (528.0, 198.0, wt + 1.0), 0.8, plate10_f), "steel", RHO_ST)
            bm = bmesh.new(); HPI._torus(bm, F.p(*c, W_PAD + 1.35), F.W, 21.25, 1.45, 48, 10); ob("oring11", "07000-73040", bm, "rubber", RHO_RB)
            for q, pn, L, tag in ((BOLT12[0], "01010-81085", 0.085, "bolt12"), (BOLT12[1], "01010-81085", 0.085, "bolt12"), (BOLT13, "01010-81030", 0.030, "bolt13")):
                bm = bmesh.new(); FST.bolt(bm, F.p(*q, wt), F.W, 0.010, L); ob(tag, pn, bm, "zinc")
            bm = bmesh.new(); HPI._torus(bm, F.p(*c, wt + 1.0), F.W, 8.2, 1.0, 36, 8); ob("oring15", "07002-21423", bm, "rubber", RHO_RB)
            bm = bmesh.new(); FST.hex_plug(bm, F.p(*c, wt + 2.0 - 13.5), F.W, 0.0093, 0.0225); ob("plug14", "07040-11409", bm, "zinc")
    return coll


def block_holes():
    """Отверстия блока (оси двигателя, м): (точка на плоскости, ось внутрь, r, глубина) — M10 болтов 7, 8, 9 и 12 (у задней крышки — болты соединителя 8), окна масла Ø36."""
    inw = Vector((0, 0, 1)); out = []
    for k in (0, 1):
        F = Frame(k)
        out += [(F.machine(*q), inw, 0.00425, L) for pts, L in ((BOLT7, 0.020), (BOLT8, 0.028), (BOLT9, 0.020), (BOLT12, 0.030)) for q in pts]
        out += [(F.machine(*q), inw, R_WIN / 1e3, 0.014) for q in OIL]
    return out


def block_pads():
    """Площадки блока под прокладки 6: [(контур [(x, y)] м, |z| плоскости)] — прилив до плоскости И срез всего, что выше неё (стенка ряда выше y 0,155 выступает)."""
    return [([tuple(Frame(k).machine(*q)[:2]) for q in gasket_outline(3.0)], Z_FACE) for k in (0, 1)]


def block_pockets():
    """Ниши блока под элементы 2: (x0, x1, y0, y1, |z| дна, r углов), м — элемент + 3 мм по кругу, 4 мм ко дну. Углы не меньше R 34: при R 30 и отступе 5 мм
    масляное окно Ø36 выходило в нишу; теперь металл до окна 4,1 мм, до болтов 3,8…4,8 мм."""
    F = [Frame(k) for k in (0, 1)]
    return [(f.machine(EL_U[1] + 3, 0).x, f.machine(EL_U[0] - 3, 0).x, f.machine(0, EL_V[0] - 3).y, f.machine(0, EL_V[1] + 3).y, Z_FACE + (W_EL - 4.0) / 1e3, 0.034) for f in F]


build_oilcooler = build
