"""Маслоохладители SAA12V140E-3 (HD785-7), каталог A3310-001001 (рис. 70), — две крышки с элементами на стенках картера.

Источники и таблица размеров: docs/measure/oil_cooler_filter_A3310_A3110.md (рис. 70, 18, 68; фото элемента 600-651-1610 komatsu.com).

Состав одной стороны (рис. 70): крышка 1 6215-61-2113 (отливка: фланец с ушками, «корыто» над элементом, головка с площадкой подвода
воды, задняя опора), элемент 2 600-651-1610 (пакет из 11 пар пластин с турбулизаторами, коллекторы масла на концах, 2 + 2 шпильки),
кольца 3 6210-61-2520 на портах элемента, кольца 4 07000-A2016 под гайками 5 6215-61-2580, прокладка-рамка 6 6215-61-2810,
болты 7 01010-81030 (12), 8 01010-81065 (1), 9 01010-81075 (2). Один раз на двигатель: крышка 10 6215-61-2171 с кольцом 11
07000-73040 и болтами 12 01010-81085 (2) и 13 01010-81030 (1) — на площадке левой крышки; пробка 14 07040-11409 с кольцом 15
07002-21423 — на верху головки правой крышки.

Место (рис. 70, рис. 18 — обработанная площадка на стенке картера): правая крышка — передняя половина правой стенки, головкой
вперёд; её площадка воды принимает фланец колена 6219-61-7110 водяного насоса (hd785_waterpump: x −0,3375, y 0,1565, плоскость
z −0,366). Левая — та же отливка, повёрнутая на 180° вокруг вертикали (головка назад), сдвинута назад до x −0,355, чтобы пройти
левый ТНВД (x ≤ −0,393) — ОЦЕНКА места. Площадка головки левой крышки закрыта крышкой 10.

Работа (ОЦЕНКА каналов, сверено по составу рис. 70 и прокладке-рамке):
  вода: колено насоса → площадка головки → камера подвода → полость крышки (открыта к стенке блока, закрыта прокладкой-рамкой) →
        вдоль пакета → окно у заднего конца полости → рубашка блока (литой канал блока не моделирован, окно — глухое);
        левая сторона: вода из блока через переднее окно полости (литой канал от насоса — не моделирован);
  масло: канал блока → отверстие во фланце у порта 1 → литой канал в приливе крышки → порт элемента (кольцо 3) → внутри пар пластин
        вдоль турбулизаторов → порт 2 → прилив → фланец → канал блока к соединителю 6219-51-5110 фильтра (рис. 68, не построен).

Система крышки (мм): u — вдоль крышки от торца головки, v — вверх от низа корыта, w — наружу от стенки блока (w = 0 — стенка, 0…1 —
прокладка). Правая: начало x −0,380, y −0,045, z −0,265; u = +x, w = −z. Левая: начало x +0,235, y −0,045, z +0,265; u = −x, w = +z
(тот же поворот, не зеркало).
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

FIG = "A3310-001001"
RHO_ST, RHO_CI, RHO_RB = 7850.0, 7200.0, 1200.0
Z_FACE = 0.265                                    # [О1] плоская стенка картера |z| (hd785_block.Z_WALL)
Y0 = -0.045                                       # [О2] низ корыта крышки: над кронштейнами перепускной трубы (верх −0,051)
ORIGIN_X = {-1: -0.380, 1: 0.235}                 # [О3] торец головки: правая — у колена насоса, левая — за ТНВД L.H. (ОЦЕНКА)
L_C, H_C, H_HEAD, U_HEAD = 590.0, 195.0, 210.0, 120.0   # [О4] крышка 0,59 × 0,195 м (рис. 70: ≈ 3 шага цилиндров); головка до v 210 = y 0,165:
                                                  # выше y 0,168 стенка блока уходит наружу и стоят крышки толкателей 6215-21-6420 (чертёж 20.12)
W_FL, W_OUT, W_PAD = 15.0, 98.0, 101.0            # [О5] фланец 1…15, наружная грань корыта 98, площадка головки 101 (= плоскость колена z −0,366)
CAV = ((18.0, 572.0), (18.0, 165.0), (-1.0, 93.0))  # [О6] полость: стенка 6 мм с боков, 5 мм снаружи, сверху 30 мм (резьба болтов площадки
                                                  # v 171…180 не выходит в воду); открыта к блоку
PAD_C, PAD_R, PORT_R = (42.5, 201.5), 50.0, 19.0  # [О7] площадка воды: центр = ось фланца колена; порт Ø38 (кольцо крышки 10 — 07000-73040)
PAD_B = [(PAD_C[0] + 52.0 * math.cos(math.radians(t)), PAD_C[1] + 52.0 * math.sin(math.radians(t))) for t in (90.0, 210.0, 330.0)]   # болты 42 колена / 12, 13 крышки 10
EL_U, EL_V, EL_W = (25.0, 565.0), (35.0, 160.0), (13.0, 93.0)   # [О8] элемент 540 × 125 × 80 (фото: ширина/длина 0,232; 11 пластин)
EL_R = 28.0                                       # скругление углов пластин в плане («стадион» по фото 09)
PORTS = [(60.0, 97.5), (530.0, 97.5)]             # [О9] порты элемента (u, v): вход у головки, выход у задней опоры
STUDS = [(u + s * 30.0, 135.5) for u, _ in PORTS for s in (-1, 1)]   # шпильки M10 элемента над портом (гайки 5): канал масла идёт от порта вниз
N_PAIR, T_PAIR, P_PAIR = 11, 4.0, 7.0             # [О10] пары пластин: толщина 4, шаг 7 (зазор под воду 3), сталь 0,8
W_PAIR0 = 16.0
BOLT7 = ([(u, 200.0) for u in (140.0, 215.0, 290.0, 365.0, 440.0, 515.0, 580.0)] + [(u, -10.0) for u in (150.0, 380.0, 560.0)]   # [О13] 12 болтов;
         + [(-11.0, 25.0), (-11.0, 85.0)])       # низ — мимо кронштейнов перепускной трубы 11, 20 (u 240…332, 430…522 справа)
BOLT8 = [(60.0, -10.0)]                           # длинный болт под головкой (ушко w 1…50; спереди — корпус водяного насоса x ≤ −0,396)
BOLT9 = [(601.0, 40.0), (601.0, 155.0)]           # задняя опора (ушки w 1…60)
LUG_W = {7: 15.0, 8: 50.0, 9: 60.0}
OIL_V = 9.0                                       # [О11] сверление масла через низ фланца в блок (u портов, v 9)
WIN = [((62.5, 60.0), 22.0), ((540.0, 97.5), 22.0)]   # [О12] окна воды в стенке блока (u, v), R — внутри рамки прокладки
PLUG14 = (90.0, 30.0)                             # пробка 14 на верху головки правой крышки (u, w)
W_OVH, T_PADTHR = 72.0, 29.0                      # [О15] навес площадки колена от w 72 (крышка толкателей 6215-21-6420 у верха головки — до w 70,
                                                  # чертёж 20.12), резьба болтов площадки 29 мм (болты 42 колена M10 × 40: 12 + 28)
PAD_MARGIN = 3.0                                  # [О16] обработанная площадка блока под крышку: след фланца и ушек + 3 мм, на 0,1 мм ниже стенки
                                                  # (рис. 18: на месте маслоохладителя рёбер перегородок нет)


class Frame:
    def __init__(self, s):
        self.s = s
        x0 = ORIGIN_X[s]
        # Blender: X = x, Y = −z, Z = y.  u = −s·x (правая: +x), v = y, w = наружу (правая: −z → Blender +Y)
        self.O = np.array([x0, -s * Z_FACE, Y0])
        self.U = Vector((-s, 0, 0)); self.V = Vector((0, 0, 1)); self.W = Vector((0, -s, 0))
        self.E = np.array([self.U, self.V, self.W]).T

    def p(self, u, v=0.0, w=0.0):
        return Vector(self.O) + (self.U * u + self.V * v + self.W * w) / 1000.0

    def machine(self, u, v, w=0.0):
        b = self.p(u, v, w)
        return Vector((b.x, b.z, -b.y))

    def mesh(self, lo, hi, step, fn):
        G = SD.Grid(self.O, self.E, (np.array(lo, float) - 0.0371) / 1000.0, np.array(hi, float) / 1000.0, step / 1000.0)
        return G.mesh(fn(G.P * 1000.0) / 1000.0)


def _hull_pad():
    return SD.hull_circles([(PAD_C[0], PAD_C[1], PAD_R)] + [(a, b, 13.0) for a, b in PAD_B], 32)


W10 = (W_PAD + 10.0, W_PAD + 85.0 - T_PADTHR)      # [О14] крышка 10: ушко 10 мм под болт 13 (M10 × 30 = 10 + 20 в резьбе) и тело 56 мм под
                                                  # болты 12 (M10 × 85 = 56 + 29 в резьбе площадки) — толщина по длине болтов, ОЦЕНКА формы
PLATE10_BOLTS = [(W10[0], "01010-81030", 0.030, "bolt13"), (W10[1], "01010-81085", 0.085, "bolt12"), (W10[1], "01010-81085", 0.085, "bolt12")]


def plate10_f(Q):
    """Крышка 10 6215-61-2171: заглушка площадки воды левой крышки, канавка кольца 11."""
    w = Q[:, 2]
    d = SD.extrude(SD.poly2d(Q[:, :2], _hull_pad()), w, W_PAD, W10[0], 2.0)
    body = SD.hull_circles([(PAD_C[0], PAD_C[1], 30.0)] + [(a, b, 13.0) for a, b in PAD_B[1:]], 32)
    d = SD.smin(d, SD.extrude(SD.poly2d(Q[:, :2], body), w, W_PAD + 5.0, W10[1], 3.0), 4.0)
    groove = np.maximum(HPI._cy(Q, 2, (PAD_C[0], PAD_C[1], 0), 22.9, W_PAD - 1.0, W_PAD + 2.4), -HPI._cy(Q, 2, (PAD_C[0], PAD_C[1], 0), 20.1, W_PAD - 2.0, W_PAD + 3.0))
    d = np.maximum(d, -groove)
    for bu, bv in PAD_B:
        d = np.maximum(d, -HPI._cy(Q, 2, (bu, bv, 0), 5.6, W_PAD - 1.0, W10[1] + 2.0))
    return np.maximum(d, W_PAD - w)


def cover_f(Q):
    """Крышка 6215-61-2113: фланец, корыто, головка, площадка воды, приливы масла, бобышки гаек, ушки болтов."""
    u, v, w = Q[:, 0], Q[:, 1], Q[:, 2]
    fl = SD.box(Q, (L_C / 2, H_C / 2, (1 + W_FL) / 2), (L_C / 2, H_C / 2, (W_FL - 1) / 2), 3.0)
    pan = SD.box(Q, (L_C / 2, H_C / 2, (1 + W_OUT) / 2), (L_C / 2 - 8, H_C / 2 - 8, (W_OUT - 1) / 2), 12.0)
    head = SD.box(Q, (U_HEAD / 2, H_HEAD / 2, (1 + W_OUT) / 2), (U_HEAD / 2, H_HEAD / 2, (W_OUT - 1) / 2), 10.0)
    pad = SD.extrude(SD.poly2d(Q[:, :2], _hull_pad()), w, W_OVH, W_PAD, 2.0)        # площадка — навес снаружи над крышками толкателей (до w 56)
    d = SD.smin(SD.smin(fl, pan, 6.0), head, 10.0)
    d = SD.smin(d, pad, 8.0)
    # рёбра жёсткости на наружной грани (рис. 70: рамка с продольным и поперечным ребром)
    ribs = [SD.box(Q, (U_HEAD + (L_C - U_HEAD) / 2, H_C / 2, W_OUT), ((L_C - U_HEAD) / 2 - 10, 5.0, 4.0), 2.0),
            SD.box(Q, (330.0, H_C / 2, W_OUT), (5.0, H_C / 2 - 12, 4.0), 2.0)]
    for r in ribs:
        d = SD.smin(d, r, 4.0)
    # приливы масляных каналов: от порта элемента вниз к фланцу; бобышки гаек шпилек
    for pu, pv in PORTS:
        d = SD.smin(d, SD.box(Q, (pu, (OIL_V + pv) / 2 + 6, 103.5), (15.0, (pv - OIL_V) / 2 + 14, 8.5), 6.0), 6.0)   # прилив w 95…112
    for su, sv in STUDS:
        d = SD.smin(d, HPI._cy(Q, 2, (su, sv, 0), 14.0, 90.0, 103.0, 1.5), 4.0)
    # ушки болтов
    for k, pts in ((7, BOLT7), (8, BOLT8), (9, BOLT9)):
        for bu, bv in pts:
            d = SD.smin(d, HPI._cy(Q, 2, (bu, bv, 0), 12.0, 1.0, LUG_W[k], 1.5), 5.0)
    # ---- вычитания
    cav = SD.box(Q, ((CAV[0][0] + CAV[0][1]) / 2, (CAV[1][0] + CAV[1][1]) / 2, (CAV[2][0] + CAV[2][1]) / 2),
                 ((CAV[0][1] - CAV[0][0]) / 2, (CAV[1][1] - CAV[1][0]) / 2, (CAV[2][1] - CAV[2][0]) / 2), 6.0)
    inlet = SD.box(Q, (PAD_C[0], 178.0, 55.0), (19.0, 28.0, 25.0), 6.0)              # камера подвода: от порта вниз в полость (v 150…206)
    port = HPI._cy(Q, 2, (PAD_C[0], PAD_C[1], 0), PORT_R, W_OVH + 4.0, W_PAD + 2.0)
    cuts = [cav, inlet, port]
    for pu, pv in PORTS:                                                            # порт элемента → прилив → вниз → сквозь фланец в блок
        cuts += [HPI._cy(Q, 2, (pu, pv, 0), 12.5, 90.0, 106.0), HPI._cy(Q, 1, (pu, 0, 103.0), 6.0, OIL_V, pv),   # канал R 6 на w 103: стенка 4 мм до полости
                 HPI._cy(Q, 2, (pu, OIL_V, 0), 6.0, -1.0, 103.0)]
    for su, sv in STUDS:
        cuts += [HPI._cy(Q, 2, (su, sv, 0), 5.6, 85.0, 105.0), HPI._cy(Q, 2, (su, sv, 0), 8.7, 100.6, 105.0)]   # отверстие и выточка кольца 4
    for k, pts in ((7, BOLT7), (8, BOLT8), (9, BOLT9)):
        for bu, bv in pts:
            cuts.append(HPI._cy(Q, 2, (bu, bv, 0), 5.6, -1.0, LUG_W[k] + 2.0))
    for bu, bv in PAD_B:                                                            # резьба M10 болтов площадки, глубина 36 (дно навеса w 62)
        cuts.append(HPI._cy(Q, 2, (bu, bv, 0), 4.25, W_PAD - T_PADTHR, W_PAD + 2.0))
    cuts.append(HPI._cy(Q, 1, (PLUG14[0], 0, PLUG14[1]), 6.0, H_HEAD - 14.0, H_HEAD + 2.0))
    d = np.maximum(d, -np.min(cuts, 0))
    near_pad = SD.poly2d(Q[:, :2], _hull_pad()) < 15.0
    d = np.where(near_pad, np.maximum(d, w - W_PAD), d)                            # площадка ровно по плоскости фланца колена (галтели не выпирают)
    return np.maximum(d, 1.0 - w)                                                   # ровная привалочная плоскость w = 1


def _round_rect(u0, u1, v0, v1, r, n=8):
    pts = []
    for cu, cv, a0 in ((u1 - r, v0 + r, -90.0), (u1 - r, v1 - r, 0.0), (u0 + r, v1 - r, 90.0), (u0 + r, v0 + r, 180.0)):
        for k in range(n + 1):
            t = math.radians(a0 + 90.0 * k / n)
            pts.append((cu + r * math.cos(t), cv + r * math.sin(t)))
    return pts


def _circ(c, r, n=28):
    return [(c[0] + r * math.cos(-2 * math.pi * k / n + 0.07), c[1] + r * math.sin(-2 * math.pi * k / n + 0.07)) for k in range(n)]


def _pair(bm, F, w0, outer, inset):
    """Пара пластин: нижняя и верхняя пластины 0,8 мм с отверстиями портов и обод по контуру — три замкнутых тела; между ними
    полость масла, открытая в порты (масло из коллектора входит в пару)."""
    holes = [(q, 12.0) for q in PORTS]
    HPI._plate(bm, lambda t, a, b: F.p(a, b, t), w0, w0 + 0.8, outer, holes)
    HPI._plate(bm, lambda t, a, b: F.p(a, b, t), w0 + T_PAIR - 0.8, w0 + T_PAIR, outer, holes)
    HPI._plate(bm, lambda t, a, b: F.p(a, b, t), w0 + 0.8, w0 + T_PAIR - 0.8, outer, [inset[::-1]])


def _wave(v0, v1, w0, w1, pitch, t):
    """Гофра турбулизатора в плоскости (v, w): замкнутый тонкий контур толщиной t."""
    n = int((v1 - v0) / (pitch / 2))
    top = []
    for k in range(n + 1):
        vv = v0 + k * (v1 - v0) / n
        ww = w1 - t / 2 if k % 2 else w0 + t / 2
        top.append((vv, ww))
    up = [(a, b + t / 2) for a, b in top]; dn = [(a, b - t / 2) for a, b in top]
    return up + dn[::-1]


def element(coll, M, F, ob):
    """Элемент 600-651-1610: 11 пар пластин (полость масла внутри, турбулизатор), кольца-перемычки коллекторов, плиты, шпильки."""
    outer = _round_rect(EL_U[0], EL_U[1], EL_V[0], EL_V[1], EL_R)
    inset = _round_rect(EL_U[0] + 1.2, EL_U[1] - 1.2, EL_V[0] + 1.2, EL_V[1] - 1.2, EL_R - 1.2)
    bm = bmesh.new()
    pairs = []
    for k in range(N_PAIR):
        w0 = W_PAIR0 + k * P_PAIR
        _pair(bm, F, w0, outer, inset)
        pairs.append(w0)
        wv = _wave(EL_V[0] + 8.0, EL_V[1] - 8.0, w0 + 0.9, w0 + T_PAIR - 0.9, 4.0, 0.3)          # турбулизатор: гофра шагом 4 мм
        HPI._plate(bm, lambda t, a, b: F.p(t, a, b), PORTS[0][0] + 22.0, PORTS[1][0] - 22.0, wv, [])
    for pu, pv in PORTS:                                                    # кольца коллекторов в зазорах воды; под первой парой — до нижней плиты
        for k in range(N_PAIR):
            w_lo = EL_W[0] + 2.0 if k == 0 else pairs[k - 1] + T_PAIR
            HPI._ring(bm, F.p(pu, pv, 0), F.W, 12.0, 15.5, w_lo, pairs[k], 0.2)
    HPI._plate(bm, lambda t, a, b: F.p(a, b, t), EL_W[0], EL_W[0] + 2.0, outer, [])                      # нижняя плита (к блоку)
    top0 = pairs[-1] + T_PAIR
    HPI._plate(bm, lambda t, a, b: F.p(a, b, t), top0, EL_W[1], outer, [(q, 16.5) for q in PORTS])          # верхняя плита с гнёздами колец 3
    for su, sv in STUDS:                                                    # шпильки M10 приварены к верхней плите: сквозь стенку крышки до гайки 5
        FST.stud(bm, F.p(su, sv, EL_W[1]), F.W, 0.010, 0.0225)
    return ob("element", "600-651-1610", bm, "steel_light" if "steel_light" in M else "steel", RHO_ST)


def gasket_outline(step=1.0):
    """Контур прокладки-рамки 6 = след фланца крышки на плоскости w = 1 (marching squares по полю крышки)."""
    from skimage.measure import find_contours
    us = np.arange(-30.0, L_C + 30.0, step); vs = np.arange(-30.0, H_HEAD + 30.0, step)
    UU, VV = np.meshgrid(us, vs, indexing="ij")
    Q = np.stack([UU.ravel(), VV.ravel(), np.full(UU.size, 1.5)], 1)
    fl = SD.box(Q, (L_C / 2, H_C / 2, 8.0), (L_C / 2, H_C / 2, 7.0), 3.0)
    head = SD.box(Q, (U_HEAD / 2, H_HEAD / 2, 49.5), (U_HEAD / 2, H_HEAD / 2, 48.5), 10.0)
    d = SD.smin(fl, head, 10.0)
    for k, pts in ((7, BOLT7), (8, BOLT8), (9, BOLT9)):
        for bu, bv in pts:
            d = SD.smin(d, HPI._cy(Q, 2, (bu, bv, 0), 12.0, 1.0, LUG_W[k], 1.5), 5.0)
    D = d.reshape(UU.shape)
    cs = max(find_contours(D, 0.0), key=len)
    pts = [(us[0] + p[0] * step, vs[0] + p[1] * step) for p in cs[:-1:2]]
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    return pts if area > 0 else pts[::-1]                       # против часовой — как у HPI._plate


def build(coll, M):
    HW._fig(FIG)
    for s in (-1, 1):
        F = Frame(s)
        side = "R" if s < 0 else "L"
        ob = lambda tag, pn, bm, mat="steel", rho=RHO_ST: HPI._obj(coll, M, "oc%s_%s" % (side, tag), pn, bm, mat, rho)
        # ---- прокладка 6 (рамка): контур фланца, окно = полость, отверстия болтов и масла
        out = gasket_outline()
        inner = _round_rect(CAV[0][0] + 1.0, CAV[0][1] - 1.0, CAV[1][0] + 1.0, CAV[1][1] - 1.0, 6.0)
        holes = [inner[::-1]] + [((bu, bv), 5.6) for pts in (BOLT7, BOLT8, BOLT9) for bu, bv in pts] + [((pu, OIL_V), 6.5) for pu, _ in PORTS]
        bm = bmesh.new(); HPI._plate(bm, lambda t, a, b: F.p(a, b, t), 0.0, 1.0, out, holes)
        ob("gasket6", "6215-61-2810", bm, "rubber", RHO_RB)
        # ---- крышка 1
        ob("cover1", "6215-61-2113", F.mesh((-26.0, -25.0, 0.5), (L_C + 26.0, H_HEAD + 12.0, 108.0), 1.25, cover_f), "steel", RHO_CI)
        # ---- элемент 2, кольца 3, кольца 4, гайки 5
        element(coll, M, F, ob)
        for pu, pv in PORTS:
            bm = bmesh.new(); HPI._torus(bm, F.p(pu, pv, EL_W[1] - 1.5), F.W, 14.25, 1.5, 48, 10); ob("oring3", "6210-61-2520", bm, "rubber", RHO_RB)
        for su, sv in STUDS:
            bm = bmesh.new(); HPI._torus(bm, F.p(su, sv, 103.0 - 1.2), F.W, 7.45, 1.2, 36, 8); ob("oring4", "07000-A2016", bm, "rubber", RHO_RB)
            bm = bmesh.new()
            FST.hex_body(bm, F.p(su, sv, 103.0), F.W, 0.010, 0.010, bore=0.0050)
            ob("nut5", "6215-61-2580", bm, "zinc")
        # ---- болты 7, 8, 9 с головками на ушках
        for k, pts, pn, L in ((7, BOLT7, "01010-81030", 0.030), (8, BOLT8, "01010-81065", 0.065), (9, BOLT9, "01010-81075", 0.075)):
            for bu, bv in pts:
                bm = bmesh.new(); FST.bolt(bm, F.p(bu, bv, LUG_W[k]), F.W, 0.010, L); ob("bolt%d" % k, pn, bm, "zinc")
        if s > 0:
            # ---- крышка 10 с кольцом 11 и болтами 12 × 2, 13 на площадке воды левой крышки
            ob("cover10", "6215-61-2171", F.mesh((PAD_C[0] - 72, PAD_C[1] - 72, W_PAD - 1.0), (PAD_C[0] + 72, PAD_C[1] + 72, W10[1] + 1.0), 0.8, plate10_f), "steel", RHO_ST)
            bm = bmesh.new(); HPI._torus(bm, F.p(PAD_C[0], PAD_C[1], W_PAD + 1.2), F.W, 21.5, 1.2, 48, 10); ob("oring11", "07000-73040", bm, "rubber", RHO_RB)
            for (bu, bv), (wh, pn, L, tag) in zip(PAD_B, PLATE10_BOLTS):
                bm = bmesh.new(); FST.bolt(bm, F.p(bu, bv, wh), F.W, 0.010, L); ob(tag, pn, bm, "zinc")
        else:
            # ---- пробка 14 с кольцом 15 на верху головки правой крышки (выпуск воздуха из камеры подвода)
            bm = bmesh.new(); HPI._torus(bm, F.p(PLUG14[0], H_HEAD + 1.0, PLUG14[1]), F.V, 8.2, 1.0, 36, 8); ob("oring15", "07002-21423", bm, "rubber", RHO_RB)
            bm = bmesh.new(); FST.hex_plug(bm, F.p(PLUG14[0], H_HEAD + 2.0 - 13.5, PLUG14[1]), F.V, 0.0093, 0.0225); ob("plug14", "07040-11409", bm, "zinc")
    return coll


def block_holes():
    """Отверстия в блоке (машинные координаты): (точка на стенке, ось внутрь, r, глубина) — резьба M10 болтов 7, 8, 9,
    окна воды (глухие, литой канал блока не моделирован), сверления масла у портов."""
    out = []
    for s in (-1, 1):
        F = Frame(s); inw = Vector((0, 0, -s))
        for pts in (BOLT7, BOLT8, BOLT9):
            out += [(F.machine(bu, bv), inw, 0.00425, 0.020) for bu, bv in pts]
        out += [(F.machine(cu, cv), inw, r / 1000.0, 0.012) for (cu, cv), r in WIN]
        out += [(F.machine(pu, OIL_V), inw, 0.006, 0.015) for pu, _ in PORTS]
    return out


def block_pads():
    """Обработанные площадки блока под крышки: (x0, x1, y0, y1, сторона) в машинных координатах (м) — прямоугольник следа
    прокладки-рамки с ушками + PAD_MARGIN. В блоке срезается всё, что выше плоскости |z| 0,2649 (рёбра перегородок)."""
    out = []
    for s in (-1, 1):
        F = Frame(s)
        P = np.array([[*F.machine(a, b)] for a, b in gasket_outline(2.0)])
        out.append((P[:, 0].min() - PAD_MARGIN / 1000, P[:, 0].max() + PAD_MARGIN / 1000, P[:, 1].min() - PAD_MARGIN / 1000,
                    min(P[:, 1].max() + PAD_MARGIN / 1000, 0.168), s))
    return out


build_oilcooler = build
