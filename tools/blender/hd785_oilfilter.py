"""Фильтр масла SAA12V140E-3 (HD785-7): головка с 4 патронами A3110-003001A (рис. 67), трубки и соединители A3110-003002
(рис. 68), плита 6219-11-8620 с планками на правом впускном коллекторе A1310-002002 поз. 12–15, 19, 20, 24–26 (рис. 3).

Источники и таблица размеров: docs/measure/oil_cooler_filter_A3310_A3110.md (раздел «Фильтр масла»).
Порядок работы (CLAUDE.md «Порядок работы по узлу ДВС»): сначала узел задаётся параметрами и полем формы (env_m) для монтажного
листа qa/install_drawing.py; сетки деталей с внутренностями — build() — после чистого листа.

Оси: машинные мм (x вдоль коленвала, перёд = −x; y вверх от оси коленвала; z вбок, правый ряд — −z).
Место (ОЦЕНКА по [Ф-дв] 1,87 мм/пкс и рис. 3, 67): плита 12 — на наружной стороне правого впускного коллектора (z −0,578), передние
0,64 м; головка — снаружи плиты под коллектором, патроны висят снаружи картера; трубы 15 / 16 — от заднего низа головки вниз-назад
к соединителю 8 на соединителе 1 у стенки блока за правым маслоохладителем; клапан 6215-51-5601 — на стенке блока рядом.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_sdf as SD  # noqa: E402

FIG_H, FIG_P, FIG_M = "A3110-003001A", "A3110-003002", "A1310-002002"
S = -1                                            # правая сторона
# ---------------- плита 12 (рис. 3) ----------------
HB_Z = -587.0                                     # опорная плоскость головки: от неё w наружу (станции, галереи, крышка 6 — на прежних местах)
PL_T = 12.0                                       # толщина плиты 12 — ОЦЕНКА (болт 19 M10 × 25: 12 в плите + 13 в приливе коллектора)
PL_Z = (-513.2, -513.2 - PL_T)                    # [Ф1] плита 12 прилегает к наружной стенке правого впускного коллектора: стойки z −0,513
                                                  # (лучи по сборке 20.12.2026). Было −0,578…−0,587 — габаритная рамка повёрнутого коллектора,
                                                  # плита висела в 69 мм от стенки (заказчик, IMG_2587)
PL_X, PL_Y = (-735.0, -100.0), (470.0, 655.0)     # [Ф2] за головкой и выше; низ y 0,47 — над клапанами PCV правого ТНВД (y ≤ 0,409)
PL_STEP = (-400.0, 638.0)                         # за x −0,386 верх плиты 0,638: над ней патрубок 6219-11-6410 (y ≥ 0,644, z до −0,512)
PL_HOLE = ((-670.0, 600.0), 35.0)                 # большое отверстие (рис. 3) — проход патрубка, ОЦЕНКА места и размера
# болты 19 / 20 — над головкой (фото [Ф-дв]: ряды болтов плиты выше головки) в приливы коллектора MPAD; приливы обходят кронштейн
# 6219-11-8610 (x −0,410…−0,302), подогреватель (x ≥ −0,176, y ≥ 0,624) и патрубок (y ≥ 0,644) — места ОЦЕНКА
B19 = [(x, 636.0) for x in (-600.0, -558.0, -516.0, -474.0, -432.0)] + [(-275.0, 604.0)]                        # ×6
B20 = [(x, 606.0) for x in (-600.0, -558.0, -516.0, -474.0, -432.0)] + [(x, 604.0) for x in (-235.0, -195.0, -125.0)]  # ×8
MP_D = 30.0                                       # глубина приливов (резьба M10 на 24 мм)
MPAD = (((-615.0, -418.0), (556.0, 652.0)), ((-294.0, -105.0), (556.0, 618.0)))   # приливы коллектора 6219-11-4210: x, y — ОЦЕНКА
# ---------------- головка 1 (рис. 67) ----------------
HD_X, HD_Y, HD_W = (-735.0, -100.0), (470.0, 580.0), 140.0   # [Ф3] низ головки y 0,47: низ патронов y 0,115 — над верхом правого
                                                  # лонжерона (лучи сверху: y = −0,135 + 0,363 (x + 0,80), лист 3); глубина 140
ST_X = [-650.0, -510.0, -370.0, -230.0]           # [Ф4] шаг 140 ([Ф-дв] 145 ± 15 %); задний патрон до x −0,162: лонжерон там y 0,097,
                                                  # низ патрона 0,115 (зазор 18); передний — до x −0,718, снаружи картера шестерён (|z| ≤ 0,545)
ST_W = 70.0                                       # ось патронов z −0,657: внутренний край −0,589 — снаружи держателей клапанов ТНВД
                                                  # (z −0,584) и пробки водяного насоса (−0,565), наружный −0,725
AD_T, AD_R = 25.0, 72.0                           # переходник 10: высота 25, Ø 144 (фото 6261-51-5121) — ОЦЕНКА
CT_R, CT_H = 59.2, 330.0                          # [Ф5] патрон 600-211-1341: Ø 118,4 (аналог 600-211-1340, fridayparts), высота 330 (komatsu.com).
                                                  # 20.12.2026 было Ø 136 по фото двигателя (ОЦЕНКА) — на 18 мм больше
CT_SEAM_R = 59.45                                 # завальцованный шов Ø 118,9 (fridayparts); резьба крышки M95 × 2,5; кольцо 101,6 / 118,9 (там же)
BV_Y = 545.0                                      # перепускные клапаны 2–5 — в наружной грани над станциями
B21 = [(x, 565.0) for x in (-720.0, -580.0, -440.0, -300.0, -160.0)]       # болты 21 M10 × 80 через верхний прилив — между станциями (карман R 11: верх 576, стенка 4)
B22 = [(x, 487.0) for x in (-580.0, -440.0, -300.0, -125.0)]               # болты 22 через нижние приливы между станциями (ОЦЕНКА длины 100);
                                                  # карман R 11 (476…498) — на 5 мм ниже галерей (503…529) и выше низа головки 470
L21, L22 = 80.0, 100.0                            # длины болтов 21 / 22; резьба — в плите 12 на всю толщину
CV6 = ((-735.0, -750.0), (485.0, 570.0), (12.0, 128.0))                    # крышка 6 на переднем торце: x, y, w
TB_PORT = [(-130.0, 35.0), (-130.0, 100.0)]        # порты труб 15 / 16 в низу заднего прилива головки (x, w) — сразу за задним патроном
TB_R = 16.0                                       # трубы 15 / 16 Ø 32 — ОЦЕНКА
# ---------------- соединители 1, 8 и клапан 6215-51-5601 на стенке блока за правым маслоохладителем ----------------
C1 = ((240.0, 355.0), (-30.0, 90.0), (-265.0, -320.0))      # соединитель 1: между ушком маслоохладителя (x ≤ 0,232) и ребром 0,365 — ОЦЕНКА
C8 = ((255.0, 340.0), (-10.0, 70.0), (-327.0, -385.0))      # соединитель 8 на проставке 9 (7 мм) — ОЦЕНКА
VALVE = ((440.0, 540.0), (-95.0, -15.0), (-265.0, -340.0))  # клапан 6215-51-5601 (корпус ≈ 2 : 1 : 1, фото) — между рёбрами 0,38 / 0,57
# спуск к соединителю 8: гиб R 30 вниз → внутрь заканчивается за 5 мм до фланца (тыл фланца z −0,398), труба входит во фланец
# перпендикулярно (заказчик 20.12.2026, IMG_2586: спуск на z −0,415 входил во фланец наискось, косой торец трубы торчал из-под фланца)
Z_DN = -398.0 - 30.0 - 5.0
FL8 = (34.0, 18.0)                                  # фланец трубы на соединителе 8: овал ±34 × ±18 (больше трубы Ø32; было прямоугольник ±14)
LANE_Z = -415.0                                   # [Ф6] дорожка и спуск труб вдоль борта (снаружи рейки и её датчика давления z ≥ −0,376): снаружи маслоохладителя (гайки до z −0,378), под
LANE_Y = (197.0, 143.0)                           # дорожкой трубок высокого давления (y 0,233), над перепускной трубой 5 (y ≤ 0,104); шаг 54 —
                                                  # между трубами головка болта 26 скоб 25 (зазор 4,5 мм до скоб)
C8_IN = (270.0, 325.0)                            # входы труб в соединитель 8 (x) — сверху
C8_OF = (1, 0)                                    # вход для трубы k: верхняя 15 (y 0,197) — дальний x 0,325, нижняя 16 — ближний 0,270.
                                                  # 20.12.2026 было наоборот: труба 15 спускалась на x 0,270 сквозь трубу 16 (оси пересекались)


def to_w(z):
    """Машинное z (мм) → w наружу от плиты 12."""
    return S * z - (-HB_Z)


def tube_paths():
    """Трассы труб 15 / 16 (машинные мм), прижатые к узлам: вниз от порта за задним патроном, внутрь к борту, вдоль борта по дорожке
    между маслоохладителем и трубками высокого давления, вниз в соединитель 8 — ОЦЕНКА трассы."""
    out = []
    for k, (px, pw) in enumerate(TB_PORT):
        z0 = HB_Z - pw; yr = LANE_Y[k]; j = C8_OF[k]; xc = C8_IN[j]
        yp = 25.0 + 30.0 * j                                                  # вход в наружную грань соединителя 8 (z −0,385) — горизонтально
        y_dn = 300.0 - (LANE_Y[0] - LANE_Y[1]) * k                             # наружная труба 16 спускается ниже: проходит под трубой 15 параллельно
        out.append([(px, HD_Y[0], z0), (px, y_dn, z0), (px + 12.0, yr + 30.0, LANE_Z - 20.0), (px + 45.0, yr, LANE_Z),
                    (xc - 35.0, yr, LANE_Z), (xc, yr - 35.0, Z_DN), (xc, yp, Z_DN), (xc, yp, C8[2][1] - 8.0)])
    return out


def self_lines():
    """Оси труб 15 / 16 после скругления (как в build) — для проверки своих трубок между собой на листе."""
    import hd785_turbo_oil as HTO
    from mathutils import Vector
    out = []
    for k, path in enumerate(tube_paths()):
        px, pw = TB_PORT[k]
        R = HTO._round([Vector(p) / 1000.0 for p in [(px, HD_Y[0] + 24.0, HB_Z - pw)] + list(path)], 0.030, 8)
        out.append(("труба %d" % (15 + k), [tuple(v * 1000.0) for v in R], TB_R))
    return out


def _box(P, lo, hi, r=2.0):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    return SD.box(P, (lo + hi) / 2, (hi - lo) / 2, r)


def _cyl_y(P, c, r, y0, y1):
    rad = np.hypot(P[:, 0] - c[0], P[:, 2] - c[1])
    return np.maximum(rad - r, np.maximum(y0 - P[:, 1], P[:, 1] - y1))


def _cyl_z(P, c, r, z0, z1):
    rad = np.hypot(P[:, 0] - c[0], P[:, 1] - c[1])
    lo, hi = min(z0, z1), max(z0, z1)
    return np.maximum(rad - r, np.maximum(lo - P[:, 2], P[:, 2] - hi))


def env_m(P):
    """Поле формы узла в машинных мм (отрицательно внутри) — для монтажного листа."""
    z_out = HB_Z - HD_W                                                      # наружная грань головки
    d = _box(P, (PL_X[0], PL_Y[0], PL_Z[1]), (PL_X[1], PL_Y[1], PL_Z[0]), 2.0)                 # плита 12
    d = np.maximum(d, -_cyl_z(P, PL_HOLE[0], PL_HOLE[1], PL_Z[0] + 5, PL_Z[1] - 5))
    d = np.maximum(d, -_box(P, (PL_STEP[0] + 14.0, PL_STEP[1], PL_Z[1] - 5), (PL_X[1] + 5, PL_Y[1] + 5, PL_Z[0] + 5), 0.5))   # ступень верха
    d = np.minimum(d, _box(P, (HD_X[0], HD_Y[0], z_out), (HD_X[1], HD_Y[1], PL_Z[1]), 10.0))  # головка — от плиты
    for x in PL_BLOCKS:                                                       # планки 13 / 14
        d = np.minimum(d, _box(P, (x - 14.0, 586.0, PL_Z[1] - 10.0), (x + 14.0, 598.0, PL_Z[1]), 1.0))
    for xs in ST_X:
        zc = HB_Z - ST_W
        d = np.minimum(d, _cyl_y(P, (xs, zc), AD_R + 4.0, HD_Y[0] - 6.0, HD_Y[0] + 2.0))      # площадка станции
        d = np.minimum(d, _cyl_y(P, (xs, zc), AD_R, AD_FL[0], HD_Y[0] - 6.0))                  # переходник 10
        d = np.minimum(d, _cyl_y(P, (xs, zc), CT_SEAM_R, CT_TOP - CT_H, AD_FL[0]))            # патрон 20 с кольцом
        d = np.minimum(d, _cyl_z(P, (xs, BV_Y), 14.0, z_out, z_out - 18.0))  # пробка 2 перепускного клапана
    d = np.minimum(d, _box(P, (CV6[0][1], CV6[1][0], HB_Z - CV6[2][1]), (CV6[0][0], CV6[1][1], HB_Z - CV6[2][0]), 3.0))
    for bx, by in B19 + B20:
        d = np.minimum(d, _cyl_z(P, (bx, by), 8.7, PL_Z[1], PL_Z[1] - 7.0))
    for path in tube_paths():                                                 # трубы 15 / 16
        for a, b in zip(path[:-1], path[1:]):
            d = np.minimum(d, SD.capsule(P, a, b, TB_R))
    for k, xc in enumerate(C8_IN):                                           # фланцы труб на соединителе 8 и головки болтов 17
        yp = 25.0 + 30.0 * k
        d = np.minimum(d, _box(P, (xc - FL8[0], yp - FL8[1], C8[2][1] - 13.0), (xc + FL8[0], yp + FL8[1], C8[2][1] - 1.0), FL8[1] - 0.5))
        for s in (-1, 1):
            d = np.minimum(d, _cyl_z(P, (xc + 22.0 * s, yp), 8.7, C8[2][1] - 13.0, C8[2][1] - 20.0))
    d = np.minimum(d, _box(P, (C1[0][0], C1[1][0], C1[2][1]), (C1[0][1], C1[1][1], C1[2][0]), 4.0))
    d = np.minimum(d, _box(P, (C8[0][0], C8[1][0], C8[2][1]), (C8[0][1], C8[1][1], C8[2][0]), 4.0))
    d = np.minimum(d, _box(P, (VALVE[0][0], VALVE[1][0], VALVE[2][1]), (VALVE[0][1], VALVE[1][1], VALVE[2][0]), 4.0))
    for x0 in PLATE23_X:                                                      # кронштейны 23, скобы 25, болты 24 / 26
        d = np.minimum(d, p23_f(P, x0))
        for k in range(2):
            d = np.minimum(d, strap_f(P, x0, k))
    return d


def p23_f(P, x0):
    """Кронштейн 23: бобышка на стенке блока, полка под болт 24, стенка-ребро, лицевая пластина под скобы 25."""
    q = P23; w = q["w"]
    d = _cyl_z(P, (x0, q["bolt_y"]), q["boss_r"], q["boss"][1], q["boss"][0])
    d = np.minimum(d, _box(P, (x0 - w, q["base_y"][0], q["base"][1]), (x0 + w, q["base_y"][1], q["base"][0]), 1.0))
    d = np.minimum(d, _box(P, (x0 + q["web_x"][0], q["web_y"][0], q["face"][0]), (x0 + q["web_x"][1], q["web_y"][1], q["base"][1]), 1.0))
    d = np.minimum(d, _box(P, (x0 - w, q["face_y"][0], q["face"][1]), (x0 + w, q["face_y"][1], q["face"][0]), 1.0))
    return d


def strap_f(P, x0, k):
    """Скоба 25 вокруг трубы k: дуга R 17,2 снаружи трубы и два ушка на лицевой пластине (у трубы 16 — поверх ушка трубы 15)."""
    y, z = P[:, 1], P[:, 2]
    yc = LANE_Y[k]; zf = P23["face"][1] - STRAP_T / 2 - STRAP_T * k                    # средняя плоскость ушек
    c = math.acos(max(-1.0, min(1.0, (LANE_Z - zf) / STRAP_R)))                          # угол встречи дуги с плоскостью ушек (от −z)
    dy, dz = y - yc, z - LANE_Z
    phi = np.arctan2(dy, -dz)
    rad = np.hypot(dy, dz)
    d_arc = np.where(np.abs(phi) <= c, np.abs(rad - STRAP_R), np.inf)
    ye = STRAP_R * math.sin(c)
    ears = []
    for sg in (-1, 1):
        y0 = yc + sg * ye
        inner = (k == 0 and sg < 0) or (k == 1 and sg > 0)                               # ушко между трубами — под болт 26
        y1 = (P23["b26_y"] - 14.0 if sg < 0 else P23["b26_y"] + 14.0) if inner else (P23["face_y"][1] - 2.0 if sg > 0 else P23["face_y"][0] + 2.0)
        lo, hi = min(y0, y1), max(y0, y1)
        ears.append(np.hypot(np.maximum(np.maximum(lo - y, y - hi), 0.0), z - zf))
    d = np.minimum(d_arc, np.min(ears, 0)) - STRAP_T / 2
    return np.maximum(d, np.abs(P[:, 0] - x0) - STRAP_W / 2)


def draw_spec(side=-1):
    """Описание листа для qa/install_drawing.py: окно (машинные мм), поле, сечение, подписи."""
    return {"title": "Фильтр масла A3110-003001A, трубки A3110-003002, плита 6219-11-8620 (A1310-002002) — ПРАВЫЙ борт",
            "zone": ((-760.0, 620.0), (-180.0, 700.0), (-820.0, -240.0)),
            "env": env_m, "x_sec": -260.0, "front_right": True,
            "self_lines": self_lines(), "self": ("of_",), "contacts": {"intake_manifold": "плита 12 на коллекторе", "cylinder_block": "соединитель 1, клапан, бобышки 23 на стенке",
                                           "ocR_cover1": "бобышка кронштейна 23 над кромкой фланца крышки (0,2 мм)",
                                           "ocR_gasket6": "бобышка кронштейна 23 над прокладкой (1,6 мм)"},
            "moving": {"fuel_supply_tube@6219-71-5121": "трубки 6219-71-5121 насос → рейка: трасса внутрь (y 0,30, z −0,52), лист по сборке",
                       "plug@6215-81-9510": "пробки 6215-81-9510 стенок: справа из-под соединителя 1 вперёд",
                       "o_ring@6215-81-9710": "пробки 6215-81-9510 стенок: справа из-под соединителя 1 вперёд"}}


# =====================================================================================================================
#  Сетки деталей (после чистого монтажного листа). Размеры — машинные мм; FST/HTO получают машинные точки (conv=HF._bl).
# =====================================================================================================================
RHO_ST, RHO_CI, RHO_RB, RHO_PP = 7850.0, 7200.0, 1200.0, 900.0
GAL_Y, GAL_W = 516.0, (35.0, 100.0)               # [Ф7] галереи головки вдоль x: подвод (к трубе 15) и отвод (к трубе 16) — ОЦЕНКА;
                                                  # 20.12.2026 было y 510: галерея R 13 (497…523) сообщалась с карманами болтов 22 (479…501)
PAD_B = HD_Y[0] - 6.0                             # низ площадок станций 464
AD_FL = (PAD_B - 15.0, PAD_B)                     # фланец переходника 10: 449…464, R 74
AD_RF = 74.0
CT_TOP = AD_FL[0] - 2.5                           # верх шва патрона 446,5: видимая щель 2,5 мм до фланца переходника, в ней — кольцо
                                                  # патрона (фото komatsu.com 600-211-1341: кольцо внутри шва). 20.12.2026 было 10 мм
CT_GASKET = (51.0, 57.4, 442.5, AD_FL[0])          # кольцо патрона: R 51…57,4 (по ID 101,6, внутри загиба шва), сжато до 6,5 мм
NIP = (41.0, 47.4, 11.5)                          # резьбовой хвостовик переходника M95 × 2,5: R 41…47,4, длина 11,5 (≈ 4,5 витка) — ОЦЕНКА
INLET_R = 32.0                                    # окна подвода: канавка головки, 6 отверстий фланца переходника, 8 окон крышки патрона
LABEL_PHI = (-25.0, 78.0, 180.0, -118.0)             # поворот надписи каждого патрона от наружной стороны (−z), ° — патрон после затяжки
                                                  # останавливается в случайном положении: наружу, вбок, к двигателю, вбок назад
LABEL_Y = (230.0, 350.0)                          # полоса печати на патроне (фото komatsu.com 600-211-1341_PB-JPG-01, ОЦЕНКА по пропорциям)
B13_R = 64.0                                      # болты 13 переходника на R 64 (головки снаружи прокладки патрона R 44…52)
CV6_B = [(495.0, 607.0), (560.0, 607.0), (495.0, 707.0), (560.0, 707.0)]   # болты 8 крышки 6 (y, −z)
PLATE23_X = (-52.5, 97.5)                         # кронштейны 23 на обработанной стенке между ушками болтов 7 крышки маслоохладителя
                                                  # (x −0,090 / −0,015 / 0,060 / 0,135, y 0,155, R 12): бобышка Ø17,6 в полосе площадки y 0,150…0,168 (выше — стенка
                                                  # уходит наружу: z −0,269 на y 0,172, −0,287 на 0,190, луч 20.12) — ОЦЕНКА места и формы
P23 = {"bolt_y": 159.0, "boss_r": 8.8, "wall_z": -265.0, "boss": (-265.0, -290.0), "base": (-290.0, -298.0), "base_y": (151.0, 190.0),
       "web_x": (10.0, 17.0), "web_y": (178.0, 190.0), "face": (-391.0, -399.0), "face_y": (120.0, 222.0), "w": 15.0, "b26_y": 170.0}
                                                  # болт 24 M10 × 55 = бобышка 25 + полка 8 + 22 в блоке
STRAP_R, STRAP_T, STRAP_W = 17.2, 2.0, 16.0       # скобы 25: лента 2 × 16 вокруг трубы, ушки на лицевой пластине 23 — ОЦЕНКА
TOP_PLUGS = [("6215-81-9520", "6215-81-9720", -600.0, 35.0), ("6215-81-9510", "6215-81-9710", -400.0, 100.0)]   # пробки 14, 18 (контроль)
PL_BLOCKS = (-160.0, -400.0, -356.0, -312.0)      # планки 13, 14 ×3 на плите над головкой (y 586…598) между болтами 19 / 20 — ОЦЕНКА места
C1_PORTS = [((275.0, 50.0), 11.0, "a"), ((320.0, 50.0), 11.0, "b"), ((300.0, 10.0), 6.0, "s"), ((300.0, 75.0), 6.0, "p")]
C1_B7 = [(250.0, -18.0), (345.0, -18.0), (250.0, 78.0), (345.0, 78.0), (250.0, 30.0), (345.0, 30.0)]          # болты 7 ×6 соединителя 1 в блок
C8_B = [(262.0, 0.0), (333.0, 0.0), (262.0, 62.0), (333.0, 62.0), (297.0, -2.0), (297.0, 64.0), (297.0, 30.0)]  # болты 12 ×5, 13, 14
VALVE_B35 = [(450.0, -88.0), (530.0, -88.0), (450.0, -22.0), (530.0, -22.0)]
VALVE_B31 = [(-25.0, -285.0), (-82.0, -285.0), (-55.0, -325.0)]
VALVE_BORES = ((-35.0, 9.0), (-72.0, 11.0))        # расточки клапанов 25 / 27 (y, R) на z −300
VALVE_PORTS = [((470.0, -35.0), 8.0), ((510.0, -72.0), 8.0), ((500.0, -35.0), 8.0), ((470.0, -72.0), 3.0)]


def zw(w):
    return HB_Z - w                               # w наружу от опорной плоскости головки → машинное z


def seat(L):
    """Машинное z опорной грани головки болта длиной L (мм), ввёрнутого в плиту 12 на всю её толщину."""
    return PL_Z[1] - (L - PL_T)


def mpad_f(P):
    """Приливы правого впускного коллектора 6219-11-4210 под болты 19 / 20 (часть отливки коллектора) — ОЦЕНКА формы."""
    d = None
    for (x0, x1), (y0, y1) in MPAD:
        b = _box(P, (x0, y0, PL_Z[0]), (x1, y1, PL_Z[0] + MP_D), 4.0)
        d = b if d is None else np.minimum(d, b)
    return d


def patch_manifold(o):
    """Приливы под болты 19 / 20 на коллекторе o (объединение EXACT) и резьбовые отверстия M10 (сверло Ø8,5 × 24)."""
    import bpy
    from mathutils import Vector
    import hd785_frame as HF
    E = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float).T
    lo = np.array([min(a[0][0] for a in MPAD) - 6, min(a[1][0] for a in MPAD) - 6, PL_Z[0] - 6]) - 0.0371
    hi = np.array([max(a[0][1] for a in MPAD) + 6, max(a[1][1] for a in MPAD) + 6, PL_Z[0] + MP_D + 6])
    G = SD.Grid((0.0, 0.0, 0.0), E, lo / 1e3, hi / 1e3, 1.0 / 1e3)
    bm = G.mesh(mpad_f(G.P * 1e3) / 1e3)
    me = bpy.data.meshes.new("mpad"); bm.to_mesh(me); bm.free()
    t = bpy.data.objects.new("mpad", me); bpy.context.scene.collection.objects.link(t)
    m = o.modifiers.new("mpad", "BOOLEAN"); m.operation = "UNION"; m.solver = "EXACT"; m.object = t
    new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.remove(m); old = o.data; o.data = new; bpy.data.meshes.remove(old)
    bpy.data.objects.remove(t, do_unlink=True); bpy.data.meshes.remove(me)
    HF._drill(o, [(Vector((bx / 1e3, by / 1e3, PL_Z[0] / 1e3)), (0, 0, 1), 0.00425, 0.024) for bx, by in B19 + B20])
    o["mpad"] = 1


def _cyl_x(P, c, r, x0, x1):
    rad = np.hypot(P[:, 1] - c[0], P[:, 2] - c[1])
    return np.maximum(rad - r, np.maximum(x0 - P[:, 0], P[:, 0] - x1))


def _ring_groove(P, c, R, axis, a0, a1, h=1.3):
    """Кольцевая канавка (тор-прямоугольник) радиуса R ± h между a0…a1 по оси axis ('x', 'y', 'z')."""
    i = "xyz".index(axis); oth = [k for k in range(3) if k != i]
    rad = np.hypot(P[:, oth[0]] - c[0], P[:, oth[1]] - c[1])
    return np.maximum(np.abs(rad - R) - h, np.maximum(min(a0, a1) - P[:, i], P[:, i] - max(a0, a1)))


def head_f(P):
    """Головка 6219-51-6111: корпус, площадки станций, карманы болтов 21 / 22; галереи, расточки станций, перепускные клапаны."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    d = _box(P, (HD_X[0], HD_Y[0], zw(HD_W)), (HD_X[1], HD_Y[1], PL_Z[1]), 10.0)
    for xs in ST_X:
        d = SD.smin(d, _cyl_y(P, (xs, zw(ST_W)), AD_RF + 2.0, PAD_B, HD_Y[0] + 4.0), 4.0)
    cut = []
    for gw in GAL_W:                                                      # галереи R 13; у заднего торца — резьба пробок 16 (R 9,5)
        cut.append(_cyl_x(P, (GAL_Y, zw(gw)), 13.0, HD_X[0] - 2.0, HD_X[1] - 12.0))
        cut.append(_cyl_x(P, (GAL_Y, zw(gw)), 9.5, HD_X[1] - 13.0, HD_X[1] + 2.0))
        cut.append(_ring_groove(P, (GAL_Y, zw(gw)), 24.0, "x", HD_X[0] - 1.0, HD_X[0] + 3.2, 1.6))   # канавка кольца 7
    for (px, pw) in TB_PORT:                                              # порты труб снизу — в галереи
        cut.append(_cyl_y(P, (px, zw(pw)), 17.2, HD_Y[0] - 2.0, GAL_Y))
    for xs in ST_X:
        zc = zw(ST_W)
        cut += [_cyl_y(P, (xs, zc), 22.3, PAD_B - 2.0, PAD_B + 26.0),      # гнездо хвостовика переходника (кольцо 12)
                _cyl_y(P, (xs, zc), 12.0, PAD_B, BV_Y + 6.0),               # центральный отвод — до расточки перепускного клапана
                np.maximum(np.hypot(x - xs, y - 528.0) - 8.0, np.maximum(z - zc, zw(GAL_W[1]) - 6.0 - z)),   # поперечный канал к галерее отвода
                _cyl_y(P, (xs + INLET_R, zw(GAL_W[0])), 6.0, PAD_B - 2.0, GAL_Y),   # подвод из галереи к кольцевой канавке станции
                _cyl_z(P, (xs, BV_Y), 7.0, zw(HD_W) - 2.0, zw(HD_W) + 28.0),     # расточка перепускного клапана: резьба пробки 2
                _cyl_z(P, (xs, BV_Y), 6.0, zw(HD_W) + 28.0, zw(GAL_W[0]) + 5.0),
                _cyl_y(P, (xs, zw(GAL_W[0])), 4.0, GAL_Y, BV_Y),                # подвод к седлу клапана из галереи подвода
                np.maximum(np.abs(np.hypot(x - xs, z - zc) - INLET_R) - 5.0, np.maximum(PAD_B - 2.0 - y, y - PAD_B - 5.0)),   # кольцевая канавка подвода
                _ring_groove(P, (xs, zc), 55.0, "y", PAD_B - 1.0, PAD_B + 3.2, 1.6)]                                       # канавка кольца 11
        for k in range(4):                                                # резьба M8 болтов 13
            a = math.radians(45.0 + 90.0 * k)
            cut.append(_cyl_y(P, (xs + B13_R * math.cos(a), zc + B13_R * math.sin(a)), 3.4, PAD_B - 2.0, PAD_B + 37.0))
    for bx, by in B21:                                                    # карманы и проходы болтов 21 (M10 × 80: 68 в головке + 12 в плите)
        cut += [_cyl_z(P, (bx, by), 11.0, zw(HD_W) - 2.0, seat(L21)), _cyl_z(P, (bx, by), 5.6, seat(L21), PL_Z[1] + 1.0)]
    for bx, by in B22:                                                    # болты 22 (ОЦЕНКА длины 100: 88 + 12)
        cut += [_cyl_z(P, (bx, by), 11.0, zw(HD_W) - 2.0, seat(L22)), _cyl_z(P, (bx, by), 5.6, seat(L22), PL_Z[1] + 1.0)]
    for yy, zz in CV6_B:                                                  # резьба болтов 8 крышки 6
        cut.append(_cyl_x(P, (yy, -zz), 4.25, HD_X[0] - 2.0, HD_X[0] + 22.0))
    for pn, po, px, pw in TOP_PLUGS:                                      # пробки 14, 18 сверху над галереями
        cut.append(_cyl_y(P, (px, zw(pw)), 7.0, GAL_Y, HD_Y[1] + 2.0))
    cut.append(_cyl_y(P, (TB_PORT[0][0], (zw(GAL_W[0]) + zw(GAL_W[1])) / 2), 4.25, HD_Y[0] - 2.0, HD_Y[0] + 18.0))   # болт 22 пластины 20
    return np.maximum(d, -np.min(cut, 0))


def conn1_f(P):
    """Соединитель 6219-51-5110: корпус на стенке блока, ушки болтов 7, каналы a / b от блока к проставке 9, каналы s / p."""
    y = P[:, 1]
    d = _box(P, (C1[0][0], C1[1][0], C1[2][1]), (C1[0][1], C1[1][1], C1[2][0]), 5.0)
    cut = []
    for c, r, nm in C1_PORTS:
        cut.append(_cyl_z(P, c, r, C1[2][0] + 1.0, (C1[2][1] - 1.0) if nm in "ab" else -295.0))
        cut.append(_ring_groove(P, c, 13.0 if nm in "ab" else (9.5 if nm == "s" else 13.0), "z", C1[2][0] + 1.0, C1[2][0] - 2.6, 1.3))
    cut.append(_cyl_y(P, (300.0, -292.0), 6.0, C1[1][0] - 1.0, 10.0))     # канал s → к крышке 5 снизу
    cut += [_cyl_z(P, c, 5.6, C1[2][0] + 1.0, C1[2][1] - 1.0) for c in C1_B7]
    cut += [_cyl_z(P, c, 4.25, -300.0, C1[2][1] - 1.0) for c in C8_B]       # резьба болтов 12–14
    cut.append(_cyl_y(P, (300.0, -305.0), 4.25, C1[1][0] - 1.0, C1[1][0] + 16.0))   # болт 4 крышки 5
    return np.maximum(d, -np.min(cut, 0))


def conn8_f(P):
    """Соединитель 6219-51-5100: корпус на проставке 9, каналы a / b к фланцам труб 15 / 16 на наружной грани, 4 конические пробки."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    d = _box(P, (C8[0][0], C8[1][0], C8[2][1]), (C8[0][1], C8[1][1], C8[2][0]), 5.0)
    cut = [_cyl_z(P, c, 11.0, C8[2][0] + 1.0, -350.0) for c in ((275.0, 50.0), (320.0, 50.0))]
    for k, xc in enumerate(C8_IN):
        yp = 25.0 + 30.0 * k
        cut += [_cyl_z(P, (xc, yp), 12.0, -360.0, C8[2][1] - 1.0),
                np.maximum(np.hypot(x - xc, z + 355.0) - 9.0, np.maximum(min(yp, 50.0) - y, y - max(yp, 50.0)))]
        cut += [_cyl_z(P, (xc + 22.0 * s, yp), 4.25, -365.0, C8[2][1] - 1.0) for s in (-1, 1)]       # резьба болтов 17
    cut += [_cyl_z(P, c, 5.6, C8[2][0] + 1.0, C8[2][1] - 1.0) for c in C8_B]
    for cx in (C8[0][0], C8[0][1]):                                       # конические пробки 07043 ×4 на торцах
        for cy in (30.0, 55.0):
            cut.append(np.maximum(np.hypot(y - cy, z + 356.0) - 4.6, np.abs(x - cx) - 10.0))
    cut.append(np.maximum(np.hypot(x - 297.0, z + 356.0) - 6.0, np.abs(y - C8[1][0]) - 14.0))   # пробка 27 снизу
    return np.maximum(d, -np.min(cut, 0))


def valve_body_f(P):
    """Корпус 6215-51-5511 клапана 6215-51-5601: расточки клапанов 25 / 27 вдоль x, каналы в блок, ушки болтов 35."""
    d = _box(P, (VALVE[0][0], VALVE[1][0], VALVE[2][1]), (VALVE[0][1], VALVE[1][1], VALVE[2][0]), 4.0)
    cut = []
    for yy, r in VALVE_BORES:
        cut += [_cyl_x(P, (yy, -300.0), r, VALVE[0][0] - 1.0, VALVE[0][1] + 1.0),
                _ring_groove(P, (yy, -300.0), r + 1.8, "x", VALVE[0][0] - 1.0, VALVE[0][0] + 2.6, 1.2)]   # канавки колец 32 / 33
    for c, r in VALVE_PORTS:
        cut += [_cyl_z(P, c, r, VALVE[2][0] + 1.0, -300.0), _ring_groove(P, c, r + 2.0, "z", VALVE[2][0] + 1.0, VALVE[2][0] - 2.4, 1.1)]
    cut += [_cyl_z(P, c, 5.6, VALVE[2][0] + 1.0, VALVE[2][1] - 1.0) for c in VALVE_B35]
    cut += [_cyl_x(P, (yy, zz), 3.4, VALVE[0][1] - 14.0, VALVE[0][1] + 1.0) for yy, zz in VALVE_B31]
    return np.maximum(d, -np.min(cut, 0))


def block_holes():
    """Отверстия в блоке (машинные м): (точка на стенке, ось внутрь, r, глубина) — резьба болтов 7 соединителя 1 и 35 клапана,
    каналы соединителя и клапана (глухие, литые каналы блока не моделированы), резьба болтов 24 пластин 23."""
    from mathutils import Vector
    inw = Vector((0, 0, 1)); out = []
    out += [(Vector((x / 1e3, y / 1e3, -0.265)), inw, 0.00425, 0.025) for x, y in C1_B7]
    out += [(Vector((c[0] / 1e3, c[1] / 1e3, -0.265)), inw, r / 1e3, 0.012) for c, r, nm in C1_PORTS]
    out += [(Vector((x / 1e3, y / 1e3, -0.265)), inw, 0.00425, 0.015) for x, y in VALVE_B35]
    out += [(Vector((c[0] / 1e3, c[1] / 1e3, -0.265)), inw, r / 1e3, 0.012) for c, r in VALVE_PORTS]
    out += [(Vector((x / 1e3, P23["bolt_y"] / 1e3, P23["wall_z"] / 1e3)), inw, 0.00425, 0.025) for x in PLATE23_X]
    return out


def label_png(path):
    """Печать патрона 600-211-1341 по фото komatsu.com (600-211-1341_PB-JPG-01…08): белым по чёрному — метка, KOMATSU, значок
    масленки с каплей, OIL FILTER, номер; по бокам (±75°) — значок установки патрона. Развёртка 360° × полоса LABEL_Y, 11 пкс/мм."""
    from PIL import Image, ImageDraw, ImageFont
    W, Hh = 4096, 1320
    k = W / (2 * math.pi * CT_R)                                                 # пкс/мм по окружности
    im = Image.new("RGBA", (W, Hh), (255, 255, 255, 0)); dr = ImageDraw.Draw(im)
    fdir = "/usr/share/fonts/opentype/inter/"
    font = lambda name, h: ImageFont.truetype(fdir + name, int(h * k / 0.72))
    row = lambda y: (LABEL_Y[1] - y) * Hh / (LABEL_Y[1] - LABEL_Y[0])
    cx = W / 2
    def text(s, y, h, f, sp=0.0):
        ft = font(f, h); w = sum(dr.textlength(ch, font=ft) for ch in s) + sp * k * (len(s) - 1)
        x = cx - w / 2
        for ch in s:
            dr.text((x, row(y)), ch, font=ft, fill=(255, 255, 255, 255), anchor="lm"); x += dr.textlength(ch, font=ft) + sp * k
    dr.rectangle((cx - 0.8 * k, row(339.5), cx + 0.8 * k, row(335.5)), fill=(255, 255, 255, 255))          # метка
    text("KOMATSU", 318.0, 7.2, "InterDisplay-Bold.otf", 0.4)
    c = (cx, row(293.0)); r = 4.2 * k                                                                            # значок: масленка с каплей
    dr.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), outline=(255, 255, 255, 255), width=int(0.7 * k))
    dr.polygon([(c[0], c[1] - 2.4 * k), (c[0] - 1.6 * k, c[1] + 0.8 * k), (c[0] + 1.6 * k, c[1] + 0.8 * k)], fill=(255, 255, 255, 255))
    dr.ellipse((c[0] - 1.6 * k, c[1] - 0.4 * k, c[0] + 1.6 * k, c[1] + 2.4 * k), fill=(255, 255, 255, 255))
    dr.line((c[0] - 4.5 * k, c[1] + 6.0 * k, c[0] + 4.5 * k, c[1] + 6.0 * k), fill=(255, 255, 255, 255), width=int(0.6 * k))
    text("OIL  FILTER", 270.0, 4.4, "Inter-SemiBold.otf", 0.5)
    text("600-211-1341", 257.5, 4.2, "Inter-Bold.otf", 0.2)
    for sg in (-1, 1):                                                                                           # значки установки ±75°
        ux = cx + sg * (75.0 / 360.0) * W
        dr.rounded_rectangle((ux - 3.5 * k, row(300.0), ux + 3.5 * k, row(288.0)), radius=int(1.2 * k), outline=(255, 255, 255, 255), width=int(0.5 * k))
        dr.arc((ux - 4.0 * k, row(308.0) - 2.0 * k, ux + 4.0 * k, row(308.0) + 2.0 * k), 200, 340, fill=(255, 255, 255, 255), width=int(0.5 * k))
        dr.ellipse((ux - 0.8 * k, row(316.5) - 0.8 * k, ux + 0.8 * k, row(316.5) + 0.8 * k), fill=(255, 255, 255, 255))
        ft = font("Inter-SemiBold.otf", 2.0)
        dr.text((ux, row(283.0)), "3/4~1", font=ft, fill=(255, 255, 255, 255), anchor="mm")
    im.save(path)
    return path


def _label(coll, M, xs, zc, B, rev, ob, phi0=0.0):
    """Слой печати 0,04 мм на патроне: кольцо R CT_R … CT_R + 0,04 в полосе LABEL_Y, развёртка (u — угол от наружной стороны −z,
    v — высота), материал — белая краска с прозрачностью по картинке label_png (картинка упаковывается в .blend)."""
    import bpy
    import bmesh
    import tempfile
    bm = bmesh.new()
    rev(bm, (xs, LABEL_Y[0], zc), (0, 1, 0), [(CT_R + 0.01, 0.0), (CT_R + 0.05, 0.0), (CT_R + 0.05, LABEL_Y[1] - LABEL_Y[0]), (CT_R + 0.01, LABEL_Y[1] - LABEL_Y[0])], 192, True)
    o = ob("cartridge20_label", "600-211-1341", bm, "steel", 1200.0)
    me = o.data
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        us = []
        for li in poly.loop_indices:
            co = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
            mx, my, mz = co.x * 1e3, co.z * 1e3, -co.y * 1e3                          # Blender → машинные мм
            phi = (math.atan2(mx - xs, -(mz - zc)) - phi0 + math.pi) % (2 * math.pi) - math.pi     # от середины надписи
            us.append((li, 0.5 - phi / (2 * math.pi), (my - LABEL_Y[0]) / (LABEL_Y[1] - LABEL_Y[0])))   # снаружи текст слева направо
        if max(u for _, u, _ in us) - min(u for _, u, _ in us) > 0.5:
            us = [(li, u + 1.0 if u < 0.5 else u, v) for li, u, v in us]
        for li, u, v in us:
            uv.data[li].uv = (u, min(max(v, 0.0), 1.0))
    mat = bpy.data.materials.get("label_600-211-1341")
    if mat is None:
        img = bpy.data.images.load(label_png(os.path.join(tempfile.gettempdir(), "label_600-211-1341.png"))); img.pack()
        mat = bpy.data.materials.new("label_600-211-1341"); mat.use_nodes = True; nt = mat.node_tree
        bs = nt.nodes["Principled BSDF"]; tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img
        bs.inputs["Base Color"].default_value = (0.85, 0.85, 0.85, 1.0); bs.inputs["Roughness"].default_value = 0.25
        nt.links.new(tx.outputs["Alpha"], bs.inputs["Alpha"])
        try:
            mat.blend_method = "HASHED"
        except (AttributeError, TypeError):
            pass
    me.materials.clear(); me.materials.append(mat)
    return o


def build(coll, M):
    import bmesh
    from mathutils import Vector
    import hd785_fastener as FST
    import hd785_wheel as HW
    import hd785_frame as HF
    import hd785_fuelpump_in as HPI
    import hd785_turbo_oil as HTO
    B = lambda x, y, z: HF._bl(Vector((x / 1e3, y / 1e3, z / 1e3)))
    D = lambda x, y, z: HF._bl(Vector((x, y, z))).normalized()
    E = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float).T                # столбцы: машинные x, y, z → Blender
    V3 = lambda x, y, z: Vector((x / 1e3, y / 1e3, z / 1e3))

    def ob(tag, pn, bm, mat="steel", rho=RHO_ST):
        return HPI._obj(coll, M, "of_" + tag, pn, bm, mat, rho)

    def sdf(lo, hi, step, fn):
        G = SD.Grid((0.0, 0.0, 0.0), E, (np.array(lo, float) - 0.0371) / 1e3, np.array(hi, float) / 1e3, step / 1e3)   # сдвиг: узлы сетки не на плоскостях
        return G.mesh(fn(G.P * 1e3) / 1e3)

    def rev(bm, c, a, prof, seg=40, closed=False):
        HPI._rev(bm, B(*c), D(*a), prof, seg, closed)

    def bolt(tag, pn, p, a, d, L):
        bm = bmesh.new(); FST.bolt(bm, V3(*p), Vector(a), d, L, conv=HF._bl); ob(tag, pn, bm, "zinc")

    def washer(tag, pn, p, a, ri, ro, t, mat="zinc"):
        bm = bmesh.new(); FST.ring_washer(bm, V3(*p), Vector(a), ri, ro, t, conv=HF._bl); ob(tag, pn, bm, mat)

    def plug(tag, pn, p, a, r, L):
        bm = bmesh.new(); FST.hex_plug(bm, V3(*p), Vector(a), r, L, conv=HF._bl); ob(tag, pn, bm, "zinc")

    def oring(tag, pn, c, a, R, r):
        bm = bmesh.new(); HPI._torus(bm, B(*c), D(*a), R, r, 48, 10); ob(tag, pn, bm, "rubber", RHO_RB)

    def rect(a0, a1, b0, b1):
        return [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]

    zc = zw(ST_W)
    # ---------------- плита 12 и детали A1310-002002 ----------------
    HW._fig(FIG_M)
    outl = [(PL_X[0], PL_Y[0]), (PL_X[1], PL_Y[0]), (PL_X[1], PL_STEP[1]), (PL_STEP[0] + 14.0, PL_STEP[1]), (PL_STEP[0], PL_Y[1]),
            (PL_X[0] + 40.0, PL_Y[1]), (PL_X[0], PL_Y[1] - 40.0)]
    holes = [(PL_HOLE[0], PL_HOLE[1])] + [((bx, by), 5.6) for bx, by in B19 + B20] + [((bx, by), 4.25) for bx, by in B21 + B22]
    holes += [((x, 592.0), 2.4) for x in PL_BLOCKS] + [((-719.0, 618.0), 4.25)]
    bm = bmesh.new(); HPI._plate(bm, lambda t, a, b: B(a, b, t), PL_Z[0], PL_Z[1], outl, holes); ob("plate12", "6219-11-8620", bm)
    for k, x in enumerate(PL_BLOCKS):                                          # планки 13 / 14 на штифтах 15 (ОЦЕНКА места)
        bm = bmesh.new(); HPI._plate(bm, lambda t, a, b: B(a, b, t), PL_Z[1], PL_Z[1] - 10.0, rect(x - 14.0, x + 14.0, 586.0, 598.0), [((x, 592.0), 2.4)])
        ob("plate13" if k == 0 else "plate14", "6219-11-8630" if k == 0 else "6219-11-8640", bm)
        bm = bmesh.new(); rev(bm, (x, 592.0, PL_Z[0] + 0.5), (0, 0, -1), [(0, 0), (2.3, 0), (2.3, 19.0), (0, 19.0)], 16); ob("pin15", "04025-00524", bm)
    for bx, by in B19:
        bolt("bolt19", "01435-01025", (bx, by, PL_Z[1]), (0, 0, -1), 0.010, 0.025)
    for bx, by in B20:
        bolt("bolt20", "01435-01030", (bx, by, PL_Z[1]), (0, 0, -1), 0.010, 0.030)
    bm = bmesh.new(); HPI._plate(bm, lambda t, a, b: B(a, b, t), PL_Z[1], PL_Z[1] - 3.0, rect(-731.0, -707.0, 606.0, 630.0), [((-719.0, 618.0), 5.6)])
    ob("bracket24", "6215-51-5870", bm)                                       # кронштейн 24 в переднем верхнем углу плиты (ОЦЕНКА)
    washer("washer26", "01643-31032", (-719.0, 618.0, PL_Z[1] - 3.0), (0, 0, -1), 0.0055, 0.010, 0.0025)
    bolt("bolt25", "01010-81025", (-719.0, 618.0, PL_Z[1] - 5.5), (0, 0, -1), 0.010, 0.025)
    # ---------------- головка 1, крышка 6, перепускные клапаны, пробки ----------------
    HW._fig(FIG_H)
    ob("head1", "6219-51-6111", sdf((HD_X[0] - 6, PAD_B - 6, zw(HD_W) - 6), (HD_X[1] + 6, HD_Y[1] + 6, PL_Z[1] + 2), 1.5, head_f), "steel", RHO_CI)
    bm = bmesh.new()
    HPI._plate(bm, lambda t, a, b: B(t, a, -b), CV6[0][1], CV6[0][0], rect(CV6[1][0], CV6[1][1], -zw(CV6[2][0]), -zw(CV6[2][1])), [((yy, zz), 5.6) for yy, zz in CV6_B])
    ob("cover6", "6219-51-5950", bm)
    for gw in GAL_W:
        oring("oring7", "07000-E3045", (HD_X[0] + 1.2, GAL_Y, zw(gw)), (1, 0, 0), 24.0, 1.2)
    for yy, zz in CV6_B:
        washer("washer9", "01640-21016", (CV6[0][1], yy, -zz), (-1, 0, 0), 0.0055, 0.010, 0.0025)
        bolt("bolt8", "01010-81035", (CV6[0][1] - 2.5, yy, -zz), (-1, 0, 0), 0.010, 0.035)
    for xs in ST_X:                                                            # перепускные клапаны: пробка 2, шайба 3, пружина 4, тарелка 5
        washer("washer3", "07005-03016", (xs, BV_Y, zw(HD_W)), (0, 0, -1), 0.0081, 0.0125, 0.0015, "bronze")
        plug("plug2", "6216-51-6420", (xs, BV_Y, zw(HD_W) + 10.5), (0, 0, -1), 0.0093, 0.020)
        bm = bmesh.new(); HPI._helix(bm, B(xs, BV_Y, zw(HD_W) + 14.0), D(0, 0, 1), 0.0045, 0.0007, 0.040, 7.0); ob("spring4", "600-211-1870", bm, "steel")
        bm = bmesh.new(); rev(bm, (xs, BV_Y, zw(HD_W) + 54.0), (0, 0, 1), [(0, 0), (5.8, 0), (5.8, 3.0), (4.0, 5.0), (0, 5.0)], 28); ob("packing5", "6162-53-5450", bm, "rubber", RHO_RB)
    for (pn, po, px, pw) in TOP_PLUGS:                                         # пробки 14 / 18 с кольцами 15 / 19
        oring("oring_top", po, (px, HD_Y[1] + 1.0, zw(pw)), (0, 1, 0), 8.6, 1.0)
        plug("plug_top", pn, (px, HD_Y[1] - 11.5, zw(pw)), (0, 1, 0), 0.0093, 0.0225)
    for gw in GAL_W:                                                           # пробки 16 ×2 с кольцами 17 на заднем торце галерей
        oring("oring17", "6215-81-9730", (HD_X[1] + 1.0, GAL_Y, zw(gw)), (1, 0, 0), 11.2, 1.0)
        plug("plug16", "6215-81-9530", (HD_X[1] - 13.6, GAL_Y, zw(gw)), (1, 0, 0), 0.0127, 0.024)
    # ---------------- переходники 10, кольца 11 / 12, болты 13, патроны 20 ----------------
    for xs in ST_X:
        circ = lambda R, n=64: [(R * math.cos(2 * math.pi * j / n), R * math.sin(2 * math.pi * j / n)) for j in range(n)]
        ring = lambda R, r, n: [((R * math.cos(2 * math.pi * (j + 0.5) / n), R * math.sin(2 * math.pi * (j + 0.5) / n)), r) for j in range(n)]
        pxz = lambda t, a, b: B(xs + a, t, zc + b)
        # переходник 10: фланец с 6 окнами подвода и 4 отверстиями болтов 13, хвостовик выхода в головку (кольцо 12), ступица выхода
        # в центральную трубу патрона, резьбовой хвостовик M95 под патрон
        bm = bmesh.new()
        HPI._plate(bm, pxz, AD_FL[0], AD_FL[1], circ(AD_RF), [((0.0, 0.0), 12.0)] + ring(INLET_R, 4.5, 6) +
                   [((B13_R * math.cos(math.radians(45.0 + 90.0 * k)), B13_R * math.sin(math.radians(45.0 + 90.0 * k))), 4.5) for k in range(4)])
        rev(bm, (xs, AD_FL[0], zc), (0, 1, 0), [(12.0, -24.0), (19.5, -24.0), (19.5, 0.2), (12.0, 0.2)], 48, True)
        rev(bm, (xs, AD_FL[0], zc), (0, 1, 0), [(12.0, 14.8), (22.0, 14.8), (22.0, 26.0), (20.6, 26.0), (20.6, 29.5), (22.0, 29.5), (22.0, 39.0), (12.0, 39.0)], 48, True)
        FST.threaded_sleeve(bm, V3(xs, AD_FL[0] - NIP[2], zc), Vector((0, 1, 0)), (NIP[2] + 0.2) / 1e3, 0.095, 0.0025, NIP[0] / 1e3,
                            external=True, ph=0.0, n=72, conv=HF._bl)                 # хвостовик M95 × 2,5 с резьбой (было гладкое кольцо)
        ob("adapter10", "6261-51-5121", bm, "steel", RHO_CI)
        oring("oring11", "07000-72105", (xs, PAD_B + 0.7, zc), (0, 1, 0), 55.0, 1.0)
        oring("oring12", "07000-72040", (xs, AD_FL[0] + 27.75, zc), (0, 1, 0), 21.8, 1.2)
        for k in range(4):
            a = math.radians(45.0 + 90.0 * k)
            bolt("bolt13", "01435-00850", (xs + B13_R * math.cos(a), AD_FL[0], zc + B13_R * math.sin(a)), (0, -1, 0), 0.008, 0.050)
        # патрон 600-211-1341 (фото komatsu.com): стакан 0,8 с завальцованным швом, крышка с резьбой M95 и 8 окнами подвода, кольцо в
        # загибе шва, штора, концевые крышки, центральная труба, антидренажный клапан; печать — отдельный слой (label)
        yb = CT_TOP - CT_H
        bm = bmesh.new()
        rev(bm, (xs, yb, zc), (0, 1, 0), [(0.5, 0.0), (49.0, 0.0), (56.8, 1.5), (CT_R, 8.0), (CT_R, CT_H - 9.0), (CT_SEAM_R, CT_H - 8.0), (CT_SEAM_R, CT_H - 1.3),
                                          (58.9, CT_H), (58.0, CT_H - 0.2), (57.6, CT_H - 1.5), (57.6, CT_H - 5.0), (CT_R - 0.8, CT_H - 5.0),
                                          (CT_R - 0.8, 8.3), (56.5, 2.3), (49.0, 0.8), (0.5, 0.8)], 96, True)
        ob("cartridge20", "600-211-1341", bm, "steel")
        bm = bmesh.new()
        HPI._plate(bm, pxz, CT_TOP - 12.5, CT_TOP - 9.5, circ(47.7), [((0.0, 0.0), 19.6)] + ring(INLET_R + 1.0, 5.0, 8))
        rev(bm, (xs, CT_TOP - 12.5, zc), (0, 1, 0), [(50.4, 0.0), (58.3, 0.0), (58.3, 8.0), (50.4, 8.0)], 96, True)
        # внутренняя резьба M95 × 2,5 ступицы крышки (было: проволочная спираль): от диска до верха шва, фаза — вершина хвостовика
        # переходника во впадине (хвостовик от y AD_FL − 11,5, ступица от CT_TOP − 9,5: сдвиг 1,75 мм по модулю шага)
        y_h = CT_TOP - 9.5; ph_h = ((AD_FL[0] - NIP[2]) + 1.25 - y_h) % 2.5
        FST.threaded_sleeve(bm, V3(xs, y_h, zc), Vector((0, 1, 0)), (CT_TOP - 0.3 - y_h) / 1e3, 0.095, 0.0025, 50.5 / 1e3,
                            external=False, ph=ph_h / 1e3, n=72, conv=HF._bl)
        ob("cartridge20_base", "600-211-1341", bm, "steel")
        g = CT_GASKET
        bm = bmesh.new(); rev(bm, (xs, g[2], zc), (0, 1, 0), [(g[0], 0.0), (g[1], 0.0), (g[1], g[3] - g[2]), (g[0], g[3] - g[2])], 96, True)
        ob("cartridge20_gasket", "600-211-1341", bm, "rubber", RHO_RB)
        star = [((55.0 if j % 2 == 0 else 34.0) * math.cos(math.pi * j / 48), (55.0 if j % 2 == 0 else 34.0) * math.sin(math.pi * j / 48)) for j in range(96)]
        bm = bmesh.new(); HPI._plate(bm, pxz, yb + 18.0, CT_TOP - 23.5, star, [((0.0, 0.0), 30.0)])
        ob("cartridge20_media", "600-211-1341", bm, "paper" if "paper" in M else "rubber", RHO_PP)
        for y0, ri in ((yb + 13.0, 28.0), (CT_TOP - 23.5, 19.7)):
            bm = bmesh.new(); rev(bm, (xs, y0, zc), (0, 1, 0), [(ri, 0.0), (56.0, 0.0), (56.0, 5.0), (ri, 5.0)], 64, True); ob("cartridge20_endcap", "600-211-1341", bm, "steel")
        bm = bmesh.new(); rev(bm, (xs, yb + 18.0, zc), (0, 1, 0), [(28.0, 0.0), (29.5, 0.0), (29.5, CT_TOP - 23.5 - yb - 18.0), (28.0, CT_TOP - 23.5 - yb - 18.0)], 32, True)
        ob("cartridge20_tube", "600-211-1341", bm, "steel")
        bm = bmesh.new(); rev(bm, (xs, CT_TOP - 14.0, zc), (0, 1, 0), [(26.0, 0.0), (46.0, 0.0), (46.0, 1.5), (26.0, 1.5)], 64, True)
        ob("cartridge20_valve", "600-211-1341", bm, "rubber", RHO_RB)
        _label(coll, M, xs, zc, B, rev, ob, math.radians(LABEL_PHI[ST_X.index(xs)]))
    for bx, by in B21:                                                         # болты 21 / 22 головки в плиту
        bolt("bolt21", "01435-01080", (bx, by, seat(L21)), (0, 0, -1), 0.010, L21 / 1e3)
    for bx, by in B22:
        bolt("bolt22", "01436-01020", (bx, by, seat(L22)), (0, 0, -1), 0.010, L22 / 1e3)
    # ---------------- клапан 6215-51-5601 на стенке блока ----------------
    ob("valve_body23", "6215-51-5511", sdf((VALVE[0][0] - 4, VALVE[1][0] - 4, VALVE[2][1] - 4), (VALVE[0][1] + 4, VALVE[1][1] + 4, VALVE[2][0] + 1), 1.0, valve_body_f), "steel", RHO_CI)
    bm = bmesh.new(); HPI._plate(bm, lambda t, a, b: B(t, a, b), VALVE[0][1], VALVE[0][1] + 8.0, rect(-93.0, -17.0, -337.0, -268.0), [((yy, zz), 4.5) for yy, zz in VALVE_B31])
    ob("valve_cover24", "6215-51-5540", bm)
    for yy, zz in VALVE_B31:
        bolt("valve_bolt31", "01010-80812", (VALVE[0][1] + 8.0, yy, zz), (1, 0, 0), 0.008, 0.012)
    (ya, ra), (yb, rb) = VALVE_BORES
    bm = bmesh.new(); rev(bm, (460.0, ya, -300.0), (1, 0, 0), [(0, 0), (ra - 0.3, 0), (ra - 0.3, 22.0), (6.0, 26.0), (0, 26.0)], 32); ob("valve25", "6215-51-5550", bm)
    bm = bmesh.new(); HPI._helix(bm, B(486.0, ya, -300.0), D(1, 0, 0), 0.0060, 0.0011, 0.053, 7.0); ob("spring26", "6215-51-5560", bm)
    bm = bmesh.new(); rev(bm, (VALVE[0][1] - 1.0, ya, -300.0), (1, 0, 0), [(0, 0), (ra - 0.5, 0), (ra - 0.5, 1.0), (0, 1.0)], 32); ob("shim34", "11T-27-11190", bm)
    bm = bmesh.new(); rev(bm, (456.0, yb, -300.0), (1, 0, 0), [(0, 0), (rb - 0.3, 0), (rb - 0.3, 30.0), (0, 30.0)], 32); ob("valve27", "6215-51-1730", bm)
    bm = bmesh.new(); HPI._helix(bm, B(486.0, yb, -300.0), D(1, 0, 0), 0.0075, 0.0013, 0.053, 6.0); ob("spring28", "6215-51-1791", bm)
    for (yy, r), pn, opn in zip(VALVE_BORES, ("6215-51-5571", "6215-51-5591"), ("07000-72018", "07000-73022")):
        plug("valve_plug", pn, (VALVE[0][0] + 13.2, yy, -300.0), (-1, 0, 0), 2.0 * r / 1.5 / 1e3, 0.022)
        oring("valve_oring", opn, (VALVE[0][0] + 1.2, yy, -300.0), (1, 0, 0), r + 1.8, 1.0)
    for x, y in VALVE_B35:
        bolt("valve_bolt35", "01010-81090", (x, y, VALVE[2][1]), (0, 0, -1), 0.010, 0.090)
    for (c, r), pn in zip(VALVE_PORTS, ("07000-73038", "07000-73038", "07000-73038", "07000-72018")):
        oring("oring36" if pn.endswith("73038") else "oring37", pn, (c[0], c[1], VALVE[2][0] - 1.2), (0, 0, 1), r + 2.0, 0.9)
    # ---------------- трубки A3110-003002 ----------------
    HW._fig(FIG_P)
    ob("connector1", "6219-51-5110", sdf((C1[0][0] - 4, C1[1][0] - 4, C1[2][1] - 4), (C1[0][1] + 4, C1[1][1] + 4, C1[2][0] + 1), 1.0, conn1_f), "steel", RHO_CI)
    for (c, r, nm) in C1_PORTS:
        if nm == "s":
            oring("oring2", "07000-72018", (c[0], c[1], C1[2][0] - 1.2), (0, 0, 1), 9.5, 0.9)
        else:
            oring("oring3", "07000-73042", (c[0], c[1], C1[2][0] - 1.2), (0, 0, 1), 13.0, 1.0)
    for x, y in C1_B7:
        bolt("bolt7", "01010-81080", (x, y, C1[2][1]), (0, 0, -1), 0.010, 0.080)
    bm = bmesh.new(); HPI._plate(bm, lambda t, a, b: B(a, t, b), C1[1][0] - 1.0, C1[1][0], rect(270.0, 330.0, -315.0, -270.0), [((300.0, -292.0), 6.5), ((300.0, -305.0), 5.6)])
    ob("gasket6", "6215-51-5490", bm, "rubber", RHO_RB)
    bm = bmesh.new(); HPI._plate(bm, lambda t, a, b: B(a, t, b), C1[1][0] - 8.0, C1[1][0] - 1.0, rect(270.0, 330.0, -315.0, -270.0), [((300.0, -305.0), 5.6)])
    ob("cover5", "6215-51-5481", bm)
    bolt("bolt4", "01436-01025", (300.0, C1[1][0] - 8.0, -305.0), (0, -1, 0), 0.010, 0.025)
    bm = bmesh.new(); HPI._plate(bm, lambda t, a, b: B(a, b, t), C1[2][1], C8[2][0], rect(C8[0][0], C8[0][1], C8[1][0], C8[1][1]),
                                 [((275.0, 50.0), 15.5), ((320.0, 50.0), 15.5)] + [(c, 5.6) for c in C8_B])
    ob("spacer9", "6219-51-5150", bm)
    oring("oring10", "07000-73045", (275.0, 50.0, C1[2][1] - 1.0), (0, 0, -1), 14.0, 1.0)
    for (cx, zz) in ((275.0, C8[2][0] + 1.0), (320.0, C1[2][1] - 1.0), (320.0, C8[2][0] + 1.0)):
        oring("oring11", "07000-73040", (cx, 50.0, zz), (0, 0, 1), 14.0, 1.0)
    ob("connector8", "6219-51-5100", sdf((C8[0][0] - 4, C8[1][0] - 4, C8[2][1] - 4), (C8[0][1] + 4, C8[1][1] + 4, C8[2][0] + 1), 1.0, conn8_f), "steel", RHO_CI)
    for cx, sx in ((C8[0][0], -1), (C8[0][1], 1)):
        for cy in (30.0, 55.0):
            bm = bmesh.new(); FST.stud(bm, V3(cx - sx * 10.0, cy, -356.0), Vector((sx, 0, 0)), 0.010, 0.0105, conv=HF._bl, socket=0.004); ob("taper_plug", "07043-70108", bm, "zinc")
    plug("plug27", "07040-12012", (297.0, C8[1][0] + 12.0, -356.0), (0, -1, 0), 0.0080, 0.020)
    oring("oring28", "07002-22034", (297.0, C8[1][0] - 1.0, -356.0), (0, 1, 0), 8.0, 1.0)
    for pn, (x, y), L in zip(["01436-01050"] * 5 + ["01435-01035", "01435-01095"], C8_B, [0.050] * 5 + [0.035, 0.095]):
        bolt("bolt12" if L == 0.050 else ("bolt13p" if L == 0.035 else "bolt14"), pn, (x, y, C8[2][1]), (0, 0, -1), 0.010, L)
    for k, path in enumerate(tube_paths()):                                     # трубы 15 / 16: Ø32 × 2,5, фланец на соединителе 8, бурт у головки
        px, pw = TB_PORT[k]
        pts = [V3(px, HD_Y[0] + 24.0, zw(pw))] + [V3(*p) for p in path]
        bm = bmesh.new(); HTO._pipe(bm, HTO._round(pts, 0.030, 8), TB_R / 1e3, (TB_R - 2.5) / 1e3, 24)
        j = C8_OF[k]; xc, yp = C8_IN[j], 25.0 + 30.0 * j
        hx, hy = FL8                                                            # овал: правая полуокружность снизу вверх, левая сверху вниз
        stad = [(xc + hx - hy + hy * math.cos(math.radians(-90 + 15 * j)), yp + hy * math.sin(math.radians(-90 + 15 * j))) for j in range(13)] + \
               [(xc - hx + hy + hy * math.cos(math.radians(90 + 15 * j)), yp + hy * math.sin(math.radians(90 + 15 * j))) for j in range(13)]
        HPI._plate(bm, lambda t, a, b: B(a, b, t), C8[2][1] - 1.0, C8[2][1] - 13.0, stad,
                   [((xc, yp), 13.5)] + [((xc + 22.0 * s, yp), 5.6) for s in (-1, 1)])
        rev(bm, (px, HD_Y[0] - 2.0, zw(pw)), (0, 1, 0), [(15.8, 0.0), (20.5, 0.0), (20.5, 2.0), (15.8, 2.0)], 32, True)   # бурт под пластиной 20
        ob("tube15" if k == 0 else "tube16", "6219-51-5810" if k == 0 else "6219-51-5820", bm)
        oring("oring18", "07000-73045", (xc, yp, C8[2][1] - 0.5), (0, 0, 1), 17.5, 0.5)
        for s in (-1, 1):
            bolt("bolt17", "01010-81030", (xc + 22.0 * s, yp, C8[2][1] - 13.0), (0, 0, -1), 0.010, 0.030)
        oring("oring19", "6219-51-5610", (px, HD_Y[0] + 12.0, zw(pw)), (0, 1, 0), 16.9, 0.3)
        bm = bmesh.new(); rev(bm, (px, HD_Y[0] - 18.0, zw(pw)), (0, 1, 0), [(16.2, 0.0), (24.0, 0.0), (24.0, 10.0), (16.2, 10.0)], 32, True); ob("grommet21", "6219-51-5620", bm, "rubber", RHO_RB)
    px = TB_PORT[0][0]; z0, z1 = zw(TB_PORT[0][1]), zw(TB_PORT[1][1]); zm = (z0 + z1) / 2
    bm = bmesh.new()
    HPI._plate(bm, lambda t, a, b: B(a, t, b), HD_Y[0] - 8.0, HD_Y[0] - 2.0, rect(px - 30.0, px + 30.0, z1 - 30.0, z0 + 30.0),
               [((px, z0), 16.4), ((px, z1), 16.4), ((px, zm), 5.6)])
    ob("plate20", "6215-51-5650", bm)
    bolt("bolt22p", "01435-01025", (px, HD_Y[0] - 8.0, zm), (0, -1, 0), 0.010, 0.025)
    for x in PLATE23_X:                                                         # кронштейны 23 на рёбрах блока, скобы 25 вокруг труб, болты 24 / 26
        q = P23
        hole = lambda P, x=x: np.maximum(-_cyl_z(P, (x, q["bolt_y"]), 5.6, q["boss"][0] + 1.0, q["base"][1] - 1.0),
                                         -_cyl_z(P, (x, q["b26_y"]), 3.4, q["face"][0] + 1.0, q["face"][1] - 1.0))
        ob("plate23", "6219-51-5830", sdf((x - 18, q["face_y"][0] - 3, q["face"][1] - 3), (x + 18, q["face_y"][1] + 3, q["boss"][0] + 1), 0.6,
                                          lambda P, x=x: np.maximum(p23_f(P, x), hole(P))))
        bolt("bolt24", "01435-01055", (x, q["bolt_y"], q["base"][1]), (0, 0, -1), 0.010, 0.055)
        for k in range(2):
            yc = LANE_Y[k]
            ob("clamp25", "6165-61-6791", sdf((x - 10, yc - 40, LANE_Z - 22), (x + 10, yc + 40, q["face"][1] + 1), 0.4,
                                               lambda P, x=x, k=k: np.maximum(strap_f(P, x, k), -_cyl_z(P, (x, q["b26_y"]), 4.5, -460.0, -380.0))), "zinc")
        bolt("bolt26", "01435-00820", (x, q["b26_y"], q["face"][1] - 2.0 * STRAP_T), (0, 0, -1), 0.008, 0.020)
    return coll


build_oilfilter = build
