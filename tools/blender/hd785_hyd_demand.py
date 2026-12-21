"""Распределительный клапан рулевого управления (demand valve) 702-21-02700 на кронштейне гидробака.

Группы каталога: H0100-011007…011009 (рис. 357–359, клапан с внутренними деталями), H0100-011010 (рис. 360, крепление).
Таблица размеров и источники — docs/measure/hyd_demand_valve.md (мануал SRU05913-00 стр. 227–229: виды, разрезы, пружины, моменты).

Оси клапана (мм): u — вдоль золотника от торца корпуса со стороны крышки 3 (u = 0) к пробке 4 (u = L); v — от грани портов
C / E / F / D / G (v = 0) вглубь корпуса к опорной грани (v = 143); w — от грани портов A / B (w = 0) к противоположной (w = 234).
На машине (рис. 360, 367–369): грань портов C / E / F — вверх (трубы к клапану подъёма и рулевому клапану подходят сверху),
порты A / B — к лонжерону (−X), корпус пружины — вперёд (−Y): u → +Y, v → −Z, w → +X (тройка (u, w, v) правая).
Клапан стоит опорной гранью на кронштейне бака 561-60-81141 (лист 9 мм, верх Z 1,421), 3 болта M12 × 30 снизу —
только через лист перед полкой бака (Y < −0,86): ввёртывание 30 − 9 − 3,2 = 17,8 мм. Место клапана на кронштейне — ОЦЕНКА.
Мир — оси сцены самосвала (м): X — влево, Y — назад, Z — вверх.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hd785_sdf as SD  # noqa: E402
import hd785_pto_pumps as PP  # noqa: E402

# ---------------------------------------------------------------- таблица (docs/measure/hyd_demand_valve.md), мм
# Масштабы: разрез B-B стр. 228 — 3,10 пкс/мм (пружина в сборе 155 мм = 480 пкс); виды стр. 227 — 2,50 пкс/мм (длина корпуса
# 715 пкс = 286 мм по B-B). До 21.12.2026 виды стр. 227 мерились 2,61 пкс/мм — все размеры с них были занижены на 4,4 %
# (наложение сечения модели на разрез B-B: корпус короче на 8 мм, ниже на 6 мм). K227 — пересчёт старых замеров стр. 227.
K227 = 2.61 / 2.50
L, VB, WB = 286.0, 143.0 * K227, 240.0        # корпус 1: длина u (B-B: 886 пкс), глубина v (стр. 227), высота w (B-B: 743 пкс)
WB_R = 222.0                                  # низ правого торца (B-B: от u 195 скос до w 222 у торца)
AX = (82.0 * K227, 106.8)                     # ось золотника (v, w): v — вид сверху стр. 227; w — B-B (331 пкс от верха)
R_SP = 19.0                                   # расточка золотника Ø38 (разрез B-B: поясы 120 пкс / 3,10)
CHK = (AX[0], 41.5, 13.5)                     # обратный клапан (поз. 10–14): ось (v, w), расточка Ø27 — B-B: ось 128,5 пкс от верха
RLF = (AX[0], 201.9, 19.0)                    # разгрузочный клапан 709-10-56500: ось (v, w), посадка Ø38 (B-B 110 пкс; кольцо B3032 31,7 × 3,1 — ОЦЕНКА)
RLF_T = 21.0                                  # резьба клапана у торца M42 (ОЦЕНКА по фланцу Ø50 на B-B)
CHK_SEAL = 17.6                               # посадка пробки 12 Ø35,2: кольцо 07000-B3030 (29,7 × 3,1 — ОЦЕНКА по коду размера)
PLG3 = (AX[0], 178.4, 19.9)                   # пробка 20 (мануал «3»): ось (v, w), посадка Ø39,8 — кольцо 07000-B3034 (33,7 × 3,1 — ОЦЕНКА)
ORF = (AX[0], 160.0)                          # пробка 07040-11209 с дросселем 702-21-26162 (B-B: ось 496 пкс от верха, под фланцем крышки)
# порты: (центр u, центр второй оси, Ø канала, шаг отверстий по u, шаг по второй оси, резьба мм) — центры: B-B и стр. 227 × K227
PORT_AB = {"A": (52.6, AX[0]), "B": (155.5, AX[0])}         # грань w = 0, вторая ось v (B-B: Т-образные каналы 658 / 977 пкс)
CODE61_15 = (35.7, 69.9, 12.0)                               # 1½" код 61: короткий × длинный шаг, M12 (A / B: короткий — вдоль u)
PORT_C = (96.0 * K227, AX[1], 38.0)                          # грань v = 0, вторая ось w (на оси золотника); длинный шаг 69,9 вдоль u
PORT_E = (182.5, 189.0, 30.0, 66.7, 31.8, 12.0)                # 1¼" код 62; центр — наложение на стр. 227 (2,50 пкс/мм) 21.12.2026
PORT_F = (59.5, 203.0, 26.0, 66.7, 31.8, 12.0)                 # слив: шаг 65 × 32 по стр. 227 → 1¼" код 62 (было 58,7 × 30,2 — ошибка класса)
PORT_D = (202.0 * K227, AX[1], 19.0, 22.2, 47.6, 8.0)           # ¾" код 61 (разъёмный фланец 07371-30638, болты M8 × 30)
BLK31 = dict(u=(4.2, 33.9), w=(87.7, 170.6), h=20.0 * K227)   # блок LS 702-21-26180: наложение на вид стр. 227 (21.12.2026; было w 57…157)
FACE = -2.0                                                  # привалочная плоскость площадки портов C / E / F / D (выступ 2 мм над гранью v = 0)
W_P29 = 155.0                                                # пробка 29 на блоке — шестигранник на виде стр. 227 (w 155)
P32 = (130.0, -10.5)                                         # пробка 32 (M10) на торце блока u0: (w, v от площадки) — ОЦЕНКА
COVER = dict(t=36.0, a=117.0 * K227, b=82.0, bv=45.0 * K227, bw=21.0 * K227)   # крышка 3: фланец (v стр. 227) × 82 (w, B-B) × 36 (u, B-B), болты M18
HOUS = dict(R=29.0, Ri=23.5, L=115.0, bot=19.0)              # корпус пружины Ø58 / Ø47, за фланцем 115, днище 19 (B-B: торец в 151 мм от корпуса)
SPCH = dict(R=24.0, u1=22.0)                                 # расточка под пружину в корпусе клапана Ø48 до u 22 (B-B: витки заходят на 68 пкс)
STOP = dict(R=12.0, u1=-60.0)                                # упор хода золотника на днище корпуса пружины Ø24 (B-B), ОЦЕНКА: заодно с крышкой
SPRING = dict(D=40.0, d=6.5, inst=155.0, free=221.7, n=17)   # пружина золотника 702-21-26141 (стр. 229): Ø40, в сборе 155
PLATE15 = dict(a=84.0 * K227, b=34.0 * K227, t=18.0 * K227, bv=30.0 * K227)   # планки 15 702-13-41320 (вид Z стр. 227), болты 16 M12
MOUNT = [(57.0, 42.0), (57.0, 198.0), (167.0, 120.0)]        # резьба M12 под болты крепления (u, w) на опорной грани v = VB — ОЦЕНКА
# место на машине
X_AB = 1.050                                   # грань портов A / B (w = 0)
Y_U0 = -1.054                                  # торец u = 0 (крышка 3 — впереди); u = L → Y −0,768 (головки болтов кронштейна на −0,75)
Z_TOP = 1.421 + VB / 1000.0                    # грань C / E (v = 0); опорная грань на верху кронштейна Z 1,421
EU, EV, EW = np.array([0.0, 1.0, 0.0]), np.array([0.0, 0.0, -1.0]), np.array([1.0, 0.0, 0.0])
O = np.array([X_AB, Y_U0, Z_TOP])


def W(u, v, w):
    """Локальные мм → мир, м."""
    return O + (u * EU + v * EV + w * EW) / 1000.0


def rbox(x, y, z, lo, hi, r):
    c = [(a + b) / 2 for a, b in zip(lo, hi)]
    h = [(b - a) / 2 - r for a, b in zip(lo, hi)]
    qx, qy, qz = np.abs(x - c[0]) - h[0], np.abs(y - c[1]) - h[1], np.abs(z - c[2]) - h[2]
    out = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2)
    return out + np.minimum(np.maximum(np.maximum(qx, qy), qz), 0) - r


def cyl_u(u, v, w, vc, wc, R, u0, u1):
    return np.maximum(np.hypot(v - vc, w - wc) - R, np.maximum(u0 - u, u - u1))


def cyl_v(u, v, w, uc, wc, R, v0, v1):
    return np.maximum(np.hypot(u - uc, w - wc) - R, np.maximum(v0 - v, v - v1))


def cyl_w(u, v, w, uc, vc, R, w0, w1):
    return np.maximum(np.hypot(u - uc, v - vc) - R, np.maximum(w0 - w, w - w1))


def _capsule(u, v, w, a0, a1, R):
    """Капсула (цилиндр со сферическими концами) от a0 до a1 (u, v, w мм)."""
    P = np.stack([u, v, w], 1)
    A, B = np.asarray(a0, float), np.asarray(a1, float)
    ab = B - A
    t = np.clip(((P - A) @ ab) / (ab @ ab), 0.0, 1.0)
    return np.linalg.norm(P - (A + t[:, None] * ab), axis=1) - R


def port_holes(dd, fn, c1, c2, s1, s2, d_thr, depth, face0):
    """4 резьбовых отверстия (сверло 0,85 d) вокруг порта: fn(центр по 1-й оси, по 2-й, R, от, до)."""
    for a in (-1, 1):
        for b in (-1, 1):
            dd = np.maximum(dd, -fn(c1 + a * s1 / 2, c2 + b * s2 / 2, 0.425 * d_thr, face0 - 1.0, face0 + depth))
    return dd


def body_sdf(u, w, v):
    """Корпус 1 (литьё, мм; (u, w, v) — правая тройка)."""
    d = rbox(u, v, w, (0.0, 0.0, 0.0), (L, VB, WB), 7.0)
    # правый торец уже (вид сверху / Z: торцевая часть u > 228 по v 10…112)
    d = np.maximum(d, -rbox(u, v, w, (232.0 * K227, 112.0 * K227, -5.0), (L + 5, VB + 5, WB + 5), 6.0))
    d = np.maximum(d, (w + (WB - WB_R) / (L - 195.0) * (u - 195.0) - WB) / math.hypot(1.0, (WB - WB_R) / (L - 195.0)))   # скос низа у правого торца
    # площадки портов: A / B на грани w = 0 (две «лопасти»), C / E / F / D на грани v = 0 — выступ 2 мм
    k = K227
    pab = np.minimum(rbox(u, v, w, (8.0 * k, 29.0 * k, -2.0), (100.0 * k, 136.0 * k, 3.0), 14.0), rbox(u, v, w, (101.0 * k, 29.0 * k, -2.0), (194.0 * k, 136.0 * k, 3.0), 14.0))
    pab = np.minimum(pab, rbox(u, v, w, (60.0 * k, 52.0 * k, -2.0), (140.0 * k, 112.0 * k, 3.0), 10.0))
    pce = rbox(u, v, w, (1.0, FACE, 46.0 * k), (225.0 * k, 3.0, 222.0 * k), 16.0)
    d = SD.smin(np.minimum(d, pab), pce, 1.5)
    # ------------- расточки и каналы
    d = np.maximum(d, -cyl_u(u, v, w, AX[0], AX[1], R_SP, -1.0, L + 1.0))                     # золотник Ø38 насквозь
    d = np.maximum(d, -cyl_u(u, v, w, AX[0], AX[1], SPCH["R"], -1.0, SPCH["u1"]))              # расточка под пружину Ø48
    d = np.maximum(d, -cyl_u(u, v, w, AX[0], AX[1], 21.5, L - 24.0, L + 1.0))                 # под пробку 4 (M42)
    d = np.maximum(d, -cyl_u(u, v, w, AX[0], AX[1], 24.2, L - 3.2, L + 1.0))                  # канавка кольца 5 у торца
    for g0, g1 in ((40.0, 62.0), (140.0, 170.0), (195.0, 230.0)):                              # кольцевые камеры (B-B: порты A, B, нижняя)
        d = np.maximum(d, -cyl_u(u, v, w, AX[0], AX[1], 25.0, g0, g1))
    d = np.maximum(d, -cyl_u(u, v, w, CHK[0], CHK[1], CHK[2], 128.0, L + 1.0))              # обратный клапан Ø23
    d = np.maximum(d, -cyl_u(u, v, w, CHK[0], CHK[1], CHK_SEAL, L - 30.0, L + 1.0))          # посадка пробки 12 Ø35,2
    d = np.maximum(d, -cyl_u(u, v, w, RLF[0], RLF[1], RLF[2], -1.0, 97.0))                   # разгрузочный клапан: посадка Ø38
    d = np.maximum(d, -cyl_u(u, v, w, RLF[0], RLF[1], RLF_T - 0.8, -1.0, 30.0))              # резьба M42 (сверло)
    d = np.maximum(d, -cyl_u(u, v, w, RLF[0], RLF[1], 24.2, -1.0, 2.6))                      # канавка кольца 4 у торца
    d = np.maximum(d, -cyl_u(u, v, w, PLG3[0], PLG3[1], PLG3[2], L - 34.0, L + 1.0))         # посадка пробки 20 Ø39,8
    d = np.maximum(d, -cyl_u(u, v, w, PLG3[0], PLG3[1], 12.0, L - 52.0, L - 33.0))           # канал за пробкой 20
    d = np.maximum(d, -cyl_u(u, v, w, ORF[0], ORF[1], 5.1, -1.0, 14.0))                      # под пробку 07040-11209 (M12)
    d = np.maximum(d, -cyl_u(u, v, w, ORF[0], ORF[1], 7.2, -1.0, 1.6))                       # канавка её кольца
    d = np.maximum(d, -cyl_u(u, v, w, ORF[0], ORF[1], 3.6, 13.0, 60.0))                      # гнездо дросселя Ø7,2 (B-B)
    d = np.maximum(d, -cyl_u(u, v, w, ORF[0], ORF[1], 2.0, 59.0, 104.0))                     # канал дросселя (B-B: до u 104)
    # литой нижний канал (B-B): от дна разгрузочного клапана под золотником к пробке 20 и кольцевой камере 195…230 — ОЦЕНКА формы
    seg = lambda a0, a1, R: _capsule(u, v, w, a0, a1, R)
    d = np.maximum(d, -seg((96.0, AX[0], 210.0), (238.0, AX[0], 210.0), 9.0))
    d = np.maximum(d, -seg((238.0, AX[0], 210.0), (238.0, AX[0], 128.0), 9.0))
    d = np.maximum(d, -seg((108.0, AX[0], 158.0), (108.0, AX[0], 210.0), 9.0))             # B-B: полость u 100…118 — сверление дросселя
    for k, (uc, vc) in PORT_AB.items():                                                        # A / B: от грани w = 0 до расточки
        d = np.maximum(d, -cyl_w(u, v, w, uc, vc, 15.5, -3.0, AX[1]))
        d = port_holes(d, lambda a, b, R, f0, f1: cyl_w(u, v, w, a, b, R, f0, f1), uc, vc, CODE61_15[0], CODE61_15[1], CODE61_15[2], 22.0, -2.0)
    d = np.maximum(d, -cyl_v(u, v, w, PORT_C[0], PORT_C[1], PORT_C[2] / 2, -3.0, AX[0]))
    d = port_holes(d, lambda a, b, R, f0, f1: cyl_v(u, v, w, a, b, R, f0, f1), PORT_C[0], PORT_C[1], CODE61_15[1], CODE61_15[0], 12.0, 22.0, -2.0)
    # глубина каналов: E — до нижнего литого канала (выход приоритетного потока к рулевому клапану, за ним разгрузочный клапан);
    # F — слив, через сверление к разгрузочному клапану; D — аварийный насос, до правой кольцевой камеры золотника (21.12.2026:
    # E и D были глухими — проверка связности полостей)
    for (uc, wc, dia, s1, s2, thr), dep in ((PORT_E, AX[0]), (PORT_F, 60.0), (PORT_D, AX[0] - 24.0)):
        d = np.maximum(d, -cyl_v(u, v, w, uc, wc, dia / 2, -3.0, dep))
        d = port_holes(d, lambda a, b, R, f0, f1: cyl_v(u, v, w, a, b, R, f0, f1), uc, wc, s1, s2, thr, 1.6 * thr + 6.0, -2.0)
    d = np.maximum(d, -cyl_v(u, v, w, PORT_F[0], PORT_F[1], 8.0, 55.0, VB - 50.0 + 0.0))      # слив F → к разгрузочному клапану
    d = np.maximum(d, -cyl_v(u, v, w, 17.0, AX[1], 4.0, -3.0, AX[0] - 16.0))                 # канал LS под дроссель 28 → камера пружины
    d = np.maximum(d, -cyl_v(u, v, w, 17.0, AX[1], 6.1, -3.0, FACE + 14.0))                  # резьба дросселя 28 (M14)
    d = np.maximum(d, -cyl_v(u, v, w, 17.0, W_P29, 3.0, -3.0, 10.0))                          # канал от пробки 29 (ОЦЕНКА)
    for a in (-1, 1):                                                                         # крышка 3: резьба M18 × 25
        for b in (-1, 1):
            d = np.maximum(d, -cyl_u(u, v, w, AX[0] + a * COVER["bv"], AX[1] + b * COVER["bw"], 7.75, -1.0, 32.0))
    for wc in (CHK[1], PLG3[1]):                                                              # планки 15: резьба M12 × 22
        for a in (-1, 1):
            d = np.maximum(d, -cyl_u(u, v, w, AX[0] + a * PLATE15["bv"], wc, 5.1, L - 22.0, L + 1.0))
    for uc, wc in MOUNT:                                                                      # крепление: M12 × 24 снизу
        d = np.maximum(d, -cyl_v(u, v, w, uc, wc, 5.1, VB - 24.0, VB + 1.0))
    return d


def env_world(Wp):
    """Огибающая клапана для монтажного листа (мир, м): корпус, крышка с корпусом пружины, разгрузочный клапан, блок LS,
    планки 15, пробка 4, головка 23."""
    Lc = (Wp - O) * 1000.0
    u, v, w = Lc @ EU, Lc @ EV, Lc @ EW
    d = rbox(u, v, w, (0.0, -2.0, -2.0), (L, VB, WB), 6.0)
    d = np.minimum(d, rbox(u, v, w, (-COVER["t"], AX[0] - COVER["a"] / 2, AX[1] - COVER["b"] / 2), (0.0, AX[0] + COVER["a"] / 2, AX[1] + COVER["b"] / 2), 4.0))
    d = np.minimum(d, cyl_u(u, v, w, AX[0], AX[1], HOUS["R"] + 1.0, -COVER["t"] - HOUS["L"], 0.0))
    d = np.minimum(d, cyl_u(u, v, w, RLF[0], RLF[1], 30.0, -76.0, 0.0))
    d = np.minimum(d, rbox(u, v, w, (BLK31["u"][0], -BLK31["h"] - 22.0, BLK31["w"][0]), (BLK31["u"][1], 0.0, BLK31["w"][1]), 2.0))
    for wc in (CHK[1], PLG3[1]):
        d = np.minimum(d, rbox(u, v, w, (L, AX[0] - PLATE15["a"] / 2, wc - PLATE15["b"] / 2), (L + PLATE15["t"] + 10.0, AX[0] + PLATE15["a"] / 2, wc + PLATE15["b"] / 2), 2.0))
    d = np.minimum(d, cyl_u(u, v, w, AX[0], AX[1], 26.0, L, L + 24.0))
    d = np.minimum(d, cyl_v(u, v, w, PORT_D[0], PORT_D[1], 36.0, -52.0, 0.0))
    for uc, wc in MOUNT:                                               # болты крепления под листом кронштейна (лист 9, шайба 3,2, головка 8)
        d = np.minimum(d, cyl_v(u, v, w, uc, wc, 12.0, VB + 9.0, VB + 9.0 + 3.2 + 8.0))
    return d / 1000.0


def env_m(P):
    Wp = np.stack([P[:, 2] / 1e3, P[:, 0] / 1e3 - 3.11, P[:, 1] / 1e3 + 1.7], 1)
    return env_world(Wp) * 1000.0


def draw_spec(side=1):
    return {"title": "Распределительный клапан рулевого управления 702-21-02700 на кронштейне гидробака (H0100-011007…011010, рис. 357–360)",
            "zone": ((1850.0, 2450.0), (-360.0, 30.0), (900.0, 1450.0)),
            "env": env_m, "x_sec": 2210.0, "front_right": False, "self": ("hyd_dv_",),
            "contacts": {"=hydtank_bracket_front": "опорная грань клапана на кронштейне бака 561-60-81141 (стык, болты снизу)"},
            "moving": {}}


# ================================================================ построение (Blender)
def build(coll, M):
    import bmesh
    from mathutils import Vector
    import hd785_fastener as FST
    import hd785_frame as HF
    import hd785_wheel as HW
    out = []
    RHO_ST, RHO_FE, RHO_RB = 7850.0, 7200.0, 1250.0
    V3 = lambda p: Vector(tuple(float(c) for c in p))

    def ob(fig, tag, pn, bm, mat, rho, sub=False):
        HW._fig(fig)
        nm = "hyd_dv_%s" % tag
        o = HF._obj(coll, M, nm, bm, mat, rho, True)
        o = HW._mark(o, nm, pn, o["mass"])
        o["sub"] = bool(sub)
        out.append(o)
        return o

    def rev(c_u, c_v, c_w, axis, prof, nseg=64, closed=False, bm=None):
        """Тело вращения: ось вдоль axis ('u' / 'v' / 'w', знак — направление) через (u, v, w); prof [(t мм, ρ мм)]."""
        sgn = -1.0 if axis.startswith("-") else 1.0
        a = {"u": EU, "v": EV, "w": EW}[axis[-1]] * sgn
        r1 = EW if axis[-1] != "w" else EU
        r2 = np.cross(a, r1)
        return PP.loft(bm or bmesh.new(), W(c_u, c_v, c_w), a, r1, r2, prof, nseg, closed)

    def oring(fig, tag, pn, c, axis, Rc, ra, rb):
        sgn = -1.0 if axis.startswith("-") else 1.0
        a = {"u": EU, "v": EV, "w": EW}[axis[-1]] * sgn
        r1 = EW if axis[-1] != "w" else EU
        r2 = np.cross(a, r1)
        C = W(*c)
        pts = [C + Rc / 1000.0 * (math.cos(t) * r1 + math.sin(t) * r2) for t in np.linspace(0, 2 * math.pi, 120, endpoint=False)]
        return ob(fig, tag, pn, PP.sweep(bmesh.new(), pts, a, PP.ell_sec(ra, rb, 14), closed=True), "rubber", RHO_RB)

    def axis_vec(axis):
        sgn = -1.0 if axis.startswith("-") else 1.0
        return {"u": EU, "v": EV, "w": EW}[axis[-1]] * sgn

    def bolt(fig, tag, pn, seat, axis, d, Lb):
        """Головка у seat (локальные мм), стержень — вдоль axis (в деталь)."""
        bm = bmesh.new()
        FST.bolt(bm, V3(W(*seat)), V3(-axis_vec(axis)), d / 1000.0, Lb / 1000.0)
        return ob(fig, tag, pn, bm, "zinc", RHO_ST)

    def washer(fig, tag, pn, p0, axis, ri, ro, t):
        """Шайба от p0 (на поверхности детали) наружу — против axis (axis — в деталь)."""
        bm = bmesh.new()
        FST.ring_washer(bm, V3(W(*p0)), V3(-axis_vec(axis)), ri / 1000.0, ro / 1000.0, t / 1000.0)
        return ob(fig, tag, pn, bm, "zinc", RHO_ST)

    def plug(fig, tag, pn, p_in, axis_out, d_thr, Lp):
        """Пробка с шестигранником: p_in — дно резьбы (локальные мм), axis_out — наружу."""
        bm = bmesh.new()
        FST.hex_plug(bm, V3(W(*p_in)), V3(axis_vec(axis_out)), d_thr / 1500.0, Lp / 1000.0)
        return ob(fig, tag, pn, bm, "zinc", RHO_ST)

    F7, F8, F9, F10 = "H0100-011007", "H0100-011008", "H0100-011009", "H0100-011010"
    # ------------------------------------------------------------ корпус 1 (поле, шаг 0,8 мм)
    Ew = np.stack([EU, EW, EV], 1)                                  # (u, w, v) — правая тройка
    G = SD.Grid(O, Ew, (np.array((-8.0, -8.0, -6.0)) - 0.0371) / 1e3, np.array((L + 8.0, WB + 8.0, VB + 6.0)) / 1e3, 0.0008)
    P = G.P * 1000.0
    bm = G.mesh(body_sdf(P[:, 0], P[:, 1], P[:, 2]) / 1e3)
    ob(F7, "body1", "702-21-02700", bm, "steel_light" if "steel_light" in M else "steel", RHO_FE)
    # ------------------------------------------------------------ золотник 2, пружина 6, крышка 3, болты 7 / шайбы 8, кольцо 9
    sp = [(-47.0, 0.0), (-47.0, 11.0), (-46.0, 12.0), (SPCH["u1"], 12.0), (SPCH["u1"], 18.9), (62.0, 18.9), (64.0, 14.0), (76.0, 14.0),
          (78.0, 18.9), (123.0, 18.9), (125.0, 14.0), (138.0, 14.0), (140.0, 18.9), (160.0, 18.9), (162.0, 14.0), (176.0, 14.0),
          (178.0, 18.9), (228.0, 18.9), (230.0, 12.0), (238.0, 0.0)]                  # B-B: шток Ø24, поясы Ø37,8 (ОЦЕНКА по пкс)
    ob(F7, "spool2", "(702-21-02700)", rev(0.0, AX[0], AX[1], "u", sp, 72), "steel", RHO_ST)
    bm = bmesh.new()                                                # пружина: от днища корпуса пружины до бурта золотника
    u0 = -COVER["t"] - HOUS["L"] + HOUS["bot"] + SPRING["d"] / 2      # от днища корпуса пружины (u −132) до пояса золотника (u 22):
    u1 = SPCH["u1"] - SPRING["d"] / 2                                   # в сборе 154 мм (стр. 229: 155)
    n = SPRING["n"]
    Rm = (SPRING["D"] - SPRING["d"]) / 2
    pts = []
    for t in np.linspace(0.0, 1.0, int(n * 36) + 1):
        ang = 2 * math.pi * n * t
        pts.append(W(u0 + (u1 - u0) * t, AX[0] + Rm * math.cos(ang), AX[1] + Rm * math.sin(ang)))
    PP.sweep(bm, pts, EU, PP.circ_sec(SPRING["d"] / 2, 12), closed=False)
    ob(F7, "spring6", "702-21-26141", bm, "steel", RHO_ST)
    cu = -COVER["t"]                                                # крышка 3: фланец + корпус пружины с днищем
    Gc = SD.Grid(W(cu, 0, 0), Ew, (np.array((-HOUS["L"] - 2.0, AX[1] - 46.0, AX[0] - 62.0)) - 0.0371) / 1e3,
                 np.array((COVER["t"] + 1.0, AX[1] + 46.0, AX[0] + 62.0)) / 1e3, 0.0006)
    Pc = Gc.P * 1000.0
    uu, ww, vv = Pc[:, 0] + cu, Pc[:, 1], Pc[:, 2]
    dc = rbox(uu, vv, ww, (cu, AX[0] - COVER["a"] / 2, AX[1] - COVER["b"] / 2), (0.0, AX[0] + COVER["a"] / 2, AX[1] + COVER["b"] / 2), 6.0)
    dc = SD.smin(dc, cyl_u(uu, vv, ww, AX[0], AX[1], HOUS["R"], cu - HOUS["L"], cu + 2.0), 4.0)
    dc = np.maximum(dc, -cyl_u(uu, vv, ww, AX[0], AX[1], HOUS["Ri"], cu - HOUS["L"] + HOUS["bot"], 1.0))   # полость пружины
    tip = cu - HOUS["L"] + HOUS["bot"]                                                                     # упор на днище: Ø24 с конусом
    post = np.maximum(np.hypot(vv - AX[0], ww - AX[1]) - np.where(uu < STOP["u1"] - 8.0, STOP["R"], STOP["R"] - (uu - STOP["u1"] + 8.0) * 0.75),
                      np.maximum(tip - 1.0 - uu, uu - STOP["u1"]))
    dc = np.minimum(dc, post)
    dc = np.maximum(dc, -np.maximum(np.abs(np.hypot(vv - AX[0], ww - AX[1]) - HOUS["R"]) - 1.2, np.abs(uu - (cu - HOUS["L"] + 10.0)) - 1.5))  # проточка
    for a in (-1, 1):
        for b in (-1, 1):
            dc = np.maximum(dc, -cyl_u(uu, vv, ww, AX[0] + a * COVER["bv"], AX[1] + b * COVER["bw"], 9.5, cu - 1.0, 1.0))
    dc = np.maximum(dc, -np.maximum(np.abs(np.hypot(vv - AX[0], ww - AX[1]) - 36.0) - 1.4, -uu - 2.4))   # канавка кольца 9 (B2070: 69,6 × 2,4 — ОЦЕНКА)
    ob(F7, "cover3", "702-21-26380", Gc.mesh(dc / 1e3), "steel", RHO_ST)
    oring(F7, "oring9", "07000-B2070", (-1.2, AX[0], AX[1]), "u", 36.0, 1.2, 1.2)
    for a in (-1, 1):
        for b in (-1, 1):
            p = (cu, AX[0] + a * COVER["bv"], AX[1] + b * COVER["bw"])
            washer(F7, "swasher8", "01602-21854", p, "u", 9.25, 14.7, 4.5)
            bolt(F7, "bolt7", "01010-61865", (cu - 4.5, p[1], p[2]), "u", 18.0, 65.0)
    # ------------------------------------------------------------ пробка 4 с кольцом 5 (правый торец, 181–240 Н·м)
    bm = rev(L - 24.0, AX[0], AX[1], "u", [(0.0, 0.0), (0.0, 20.8), (24.0, 20.8), (24.0, 0.0)], 64)
    FST.hex_body(bm, V3(W(L, AX[0], AX[1])), V3(EU), 0.030, 0.018, chamfer_top=True, chamfer_bot=False)
    ob(F7, "plug4", "281-64-14450", bm, "steel", RHO_ST)
    oring(F7, "oring5", "07002-64234", (L - 1.5, AX[0], AX[1]), "u", 22.5, 1.4, 1.2)
    # ------------------------------------------------------------ обратный клапан: тарелка 10, пружина 11, пробка 12, кольца 13 / 14
    ob(F7, "poppet10", "702-13-46290", rev(132.0, CHK[0], CHK[1], "u", [(0.0, 0.0), (0.0, 6.0), (6.0, 11.3), (26.0, 11.3), (26.0, 7.0), (40.0, 7.0), (40.0, 0.0)], 48), "steel", RHO_ST)
    bm = bmesh.new()
    pts = [W(172.0 + 47.0 * t, CHK[0] + 8.5 * math.cos(2 * math.pi * 7 * t), CHK[1] + 8.5 * math.sin(2 * math.pi * 7 * t)) for t in np.linspace(0, 1, 7 * 30 + 1)]
    PP.sweep(bm, pts, EU, PP.circ_sec(1.6, 10), closed=False)
    ob(F7, "spring11", "701-30-67130", bm, "steel", RHO_ST)
    ob(F7, "plug12", "702-21-26390", rev(L - 30.0, CHK[0], CHK[1], "u", [(0.0, 0.0), (0.0, 16.5), (1.0, 17.5), (16.0, 17.5), (16.0, 15.0), (23.0, 15.0),
       (23.0, 17.5), (30.0, 17.5), (30.0, 3.4), (18.0, 3.4), (18.0, 0.0)], 64), "steel", RHO_ST)          # канавка кольца, резьба M8 под болт 18
    oring(F7, "oring13", "07000-B3030", (L - 9.0, CHK[0], CHK[1]), "u", 16.25, 1.25, 1.55)
    bm = rev(L - 13.8, CHK[0], CHK[1], "u", [(0.0, 15.05), (1.5, 15.05), (1.5, 17.5), (0.0, 17.5)], 64, closed=True)
    ob(F7, "backup14", "07001-03030", bm, "plastic" if "plastic" in M else "rubber", 1400.0)
    # пробка 20 (мануал «3») с кольцами 21 / 22
    ob(F7, "plug20", "702-13-41160", rev(L - 34.0, PLG3[0], PLG3[1], "u", [(0.0, 0.0), (0.0, 18.8), (1.0, 19.8), (20.0, 19.8), (20.0, 16.85), (27.0, 16.85),
       (27.0, 19.8), (34.0, 19.8), (34.0, 3.4), (22.0, 3.4), (22.0, 0.0)], 64), "steel", RHO_ST)
    oring(F7, "oring21", "07000-B3034", (L - 9.0, PLG3[0], PLG3[1]), "u", 18.35, 1.45, 1.55)
    ob(F7, "backup22", "07001-03034", rev(L - 13.8, PLG3[0], PLG3[1], "u", [(0.0, 16.9), (1.5, 16.9), (1.5, 19.8), (0.0, 19.8)], 64, closed=True),
       "plastic" if "plastic" in M else "rubber", 1400.0)
    # планки 15 ×2, болты 16 M12 × 40 (×4) с шайбами 17, болты 18 M8 × 30 (×2) с шайбами 19 — в пробки 12 / 20
    for i, wc in enumerate((CHK[1], PLG3[1])):
        Gp = SD.Grid(W(L, AX[0], wc), Ew, (np.array((-1.0, -PLATE15["b"] / 2 - 2, -PLATE15["a"] / 2 - 2)) - 0.0371) / 1e3,
                     np.array((PLATE15["t"] + 1.0, PLATE15["b"] / 2 + 2, PLATE15["a"] / 2 + 2)) / 1e3, 0.0005)
        Pp = Gp.P * 1000.0
        pu, pw, pv = Pp[:, 0], Pp[:, 1], Pp[:, 2]
        dp = rbox(pu, pv, pw, (0.0, -PLATE15["a"] / 2, -PLATE15["b"] / 2), (PLATE15["t"], PLATE15["a"] / 2, PLATE15["b"] / 2), 3.0)
        for a in (-1, 1):
            dp = np.maximum(dp, -cyl_u(pu, pv, pw, a * PLATE15["bv"], 0.0, 6.75, -1.0, PLATE15["t"] + 1))
        dp = np.maximum(dp, -cyl_u(pu, pv, pw, 0.0, 0.0, 4.5, -1.0, PLATE15["t"] + 1))
        ob(F7, "plate15_%d" % i, "702-13-41320", Gp.mesh(dp / 1e3), "steel", RHO_ST)
        for a in (-1, 1):
            p = (L + PLATE15["t"], AX[0] + a * PLATE15["bv"], wc)
            washer(F7, "swasher17", "01602-21236", p, "-u", 6.2, 10.6, 3.1)
            bolt(F7, "bolt16", "01010-81240", (L + PLATE15["t"] + 3.1, p[1], p[2]), "-u", 12.0, 40.0)
        p = (L + PLATE15["t"], AX[0], wc)
        washer(F7, "swasher19", "01602-20825", p, "-u", 4.2, 7.3, 2.0)
        bolt(F7, "bolt18", "01010-80830", (L + PLATE15["t"] + 2.0, AX[0], wc), "-u", 8.0, 30.0)
    # ------------------------------------------------------------ порт D: головка 23 с кольцом 24, разъёмные фланцы 25, болты 26, шайбы 27
    ud, wd = PORT_D[0], PORT_D[1]
    bm = rev(ud, FACE, wd, "-v", [(0.0, 9.5), (0.0, 12.4), (2.4, 12.4), (2.4, 15.4), (0.0, 15.4), (0.0, 16.0), (1.0, 16.5), (8.0, 16.5),
                                 (9.0, 12.5), (42.0, 12.5), (42.0, 9.5)], 64, closed=True)    # головка ¾" код 61, канавка кольца 24
    ob(F7, "head23", "07378-10600", bm, "steel", RHO_ST)
    oring(F7, "oring24", "07000-B3025", (ud, FACE - 1.2, wd), "-v", 13.9, 1.45, 1.15)
    for i, hs in enumerate((-1, 1)):                  # половины разъёмного фланца по обе стороны головки (поперёк — u), болты на концах (вдоль w)
        Gf = SD.Grid(W(ud, FACE, wd), np.stack([EU, EW, -EV], 1), (np.array((-23.0, -34.0, 0.0)) - 0.0371) / 1e3, np.array((23.0, 34.0, 16.0)) / 1e3, 0.0005)
        Pf = Gf.P * 1000.0
        fu, fw, fh = Pf[:, 0], Pf[:, 1], Pf[:, 2]
        rr = np.hypot(fu, fw)
        df = rbox(fu * hs, fw, fh, (0.5, -31.0, 3.0), (20.5, 31.0, 14.0), 2.0)
        df = np.maximum(df, -np.maximum(rr - 16.8, fh - 9.0))            # выточка под бурт головки (бурт R 16,5 до v −9)
        df = np.maximum(df, -(rr - 12.9))                                # проход шейки головки R 12,5
        for b in (-1, 1):
            df = np.maximum(df, -(np.hypot(fu - hs * PORT_D[3] / 2, fw - b * PORT_D[4] / 2) - 4.5))
        ob(F7, "sflange25_%d" % i, "07371-30638", Gf.mesh(df / 1e3), "steel", RHO_ST)
    for a in (-1, 1):
        for b in (-1, 1):
            p = (ud + a * PORT_D[3] / 2, FACE - 14.0, wd + b * PORT_D[4] / 2)
            washer(F7, "swasher27", "01602-20825", p, "v", 4.2, 7.3, 2.0)
            bolt(F7, "bolt26", "01010-80830", (p[0], FACE - 16.0, p[2]), "v", 8.0, 30.0)
    # ------------------------------------------------------------ блок LS 31 с дросселем 28, пробки 29 / 32 с кольцами 30 / 33
    Gb = SD.Grid(W(0.0, FACE, 0.0), Ew, (np.array((BLK31["u"][0] - 1, BLK31["w"][0] - 1, -BLK31["h"] - 1)) - 0.0371) / 1e3,
                 np.array((BLK31["u"][1] + 1, BLK31["w"][1] + 1, 0.5)) / 1e3, 0.0005)                # v блока — от площадки портов
    Pb = Gb.P * 1000.0
    bu, bw, bv = Pb[:, 0], Pb[:, 1], Pb[:, 2]
    db = rbox(bu, bv, bw, (BLK31["u"][0], -BLK31["h"], BLK31["w"][0]), (BLK31["u"][1], 0.0, BLK31["w"][1]), 3.0)
    db = np.maximum(db, -cyl_v(bu, bv, bw, 17.0, AX[1], 7.5, -BLK31["h"] - 1, 1.0))
    db = np.maximum(db, -cyl_v(bu, bv, bw, 17.0, W_P29, 6.1, -BLK31["h"] - 1, -4.0))          # резьба M14 пробки 29
    db = np.maximum(db, -cyl_v(bu, bv, bw, 17.0, W_P29, 8.4, -BLK31["h"] - 1, -BLK31["h"] + 1.6))  # канавка кольца 30
    db = np.maximum(db, -cyl_v(bu, bv, bw, 17.0, W_P29, 3.0, -5.0, 1.0))                     # канал к корпусу
    u0 = BLK31["u"][0]
    db = np.maximum(db, -cyl_u(bu, bv, bw, P32[1], P32[0], 3.0, u0 + 11.0, 26.0))             # канал от пробки 32
    db = np.maximum(db, -cyl_u(bu, bv, bw, P32[1], P32[0], 4.3, u0 - 1.0, u0 + 13.0))        # резьба M10 пробки 32
    db = np.maximum(db, -cyl_u(bu, bv, bw, P32[1], P32[0], 6.2, u0 - 1.0, u0 + 1.6))         # канавка кольца 33
    ob(F7, "block31", "702-21-26180", Gb.mesh(db / 1e3), "steel", RHO_ST)
    bm = rev(17.0, FACE + 14.0, AX[1], "-v", [(0.0, 0.0), (0.0, 7.0), (14.0 + BLK31["h"], 7.0), (14.0 + BLK31["h"], 0.0)], 32)
    FST.hex_body(bm, V3(W(17.0, FACE - BLK31["h"], AX[1])), V3(-EV), 0.012, 0.010, chamfer_top=True, chamfer_bot=False)
    ob(F7, "orifice28", "702-21-26151", bm, "steel", RHO_ST)
    plug(F7, "plug29", "07040-11409", (17.0, FACE - BLK31["h"] + 14.4, W_P29), "-v", 14.0, 24.0)
    oring(F7, "oring30", "07002-61423", (17.0, FACE - BLK31["h"] + 0.8, W_P29), "-v", 7.7, 0.65, 0.75)
    plug(F7, "plug32", "07040-11007", (BLK31["u"][0] + 12.0, FACE + P32[1], P32[0]), "-u", 10.0, 20.0)
    oring(F7, "oring33", "07002-61023", (BLK31["u"][0] + 0.8, FACE + P32[1], P32[0]), "-u", 5.55, 0.6, 0.75)
    # ------------------------------------------------------------ разгрузочный клапан 709-10-56500 с кольцами (H0100-011008)
    rl = [(0.0, 0.0), (0.0, 18.95), (36.0, 18.95), (36.0, 15.85), (41.0, 15.85), (41.0, 18.95), (67.0, 18.95), (67.0, RLF_T), (97.0, RLF_T),
          (97.0, 26.0), (120.0, 26.0), (122.0, 13.0), (150.0, 13.0), (150.0, 8.0), (172.0, 8.0), (172.0, 0.0)]   # t от дна (u 97) наружу
    bm = rev(97.0, RLF[0], RLF[1], "-u", rl, 64)
    FST.hex_body(bm, V3(W(-25.0, RLF[0], RLF[1])), V3(-EU), 0.024, 0.022, chamfer_top=True, chamfer_bot=True)
    FST.hex_body(bm, V3(W(-60.0, RLF[0], RLF[1])), V3(-EU), 0.012, 0.010, chamfer_top=True, chamfer_bot=True)
    ob(F8, "relief1", "709-10-56500", bm, "steel", RHO_ST)
    oring(F8, "oring2", "07000-B3032", (59.2, RLF[0], RLF[1]), "u", 17.4, 1.5, 1.55)
    ob(F8, "backup3", "07001-03032", rev(56.0, RLF[0], RLF[1], "u", [(0.0, 15.9), (1.5, 15.9), (1.5, 18.95), (0.0, 18.95)], 64, closed=True),
       "plastic" if "plastic" in M else "rubber", 1400.0)
    oring(F8, "oring4", "07002-65234", (1.3, RLF[0], RLF[1]), "u", 22.7, 1.4, 1.2)
    # ------------------------------------------------------------ дроссель 702-21-26162 с кольцами B2018 ×4, пробка 07040-11209 с кольцом (H0100-011009)
    # гильза дросселя Ø7 в гнезде Ø7,2 (B-B), 4 канавки колец; дроссельное отверстие Ø1 — ОЦЕНКА.
    # Размер колец 07000-B2018 по коду (≈ 17,7 × 2,4) с гнездом Ø7,2 на разрезе не сходится — кольца по гнезду, НЕТ ДАННЫХ.
    orp = [(0.0, 0.5), (0.0, 3.5)]
    for g in (4.0, 9.0, 30.0, 35.0):
        orp += [(g, 3.5), (g, 2.7), (g + 1.4, 2.7), (g + 1.4, 3.5)]
    orp += [(40.0, 3.5), (40.0, 0.5)]
    ob(F9, "orifice1", "702-21-26162", rev(16.0, ORF[0], ORF[1], "u", orp, 32, closed=True), "steel", RHO_ST)
    for i, g in enumerate((4.0, 9.0, 30.0, 35.0)):
        oring(F9, "oring2_%d" % i, "07000-B2018", (16.0 + g + 0.7, ORF[0], ORF[1]), "u", 3.15, 0.44, 0.55)
    plug(F9, "plug3", "07040-11209", (12.0, ORF[0], ORF[1]), "-u", 12.0, 20.0)
    oring(F9, "oring4", "07002-61223", (0.8, ORF[0], ORF[1]), "-u", 6.6, 0.55, 0.75)
    # ------------------------------------------------------------ крепление: болты M12 × 30 снизу через лист кронштейна, шайбы (H0100-011010)
    for uc, wc in MOUNT:
        p = (uc, VB + 9.0, wc)
        washer(F10, "washer2", "01643-31232", p, "-v", 6.5, 12.0, 3.2)   # под листом кронштейна (axis — в лист, вверх)
        bolt(F10, "bolt1", "01010-81230", (uc, VB + 9.0 + 3.2, wc), "-v", 12.0, 30.0)
    return out


def bracket_holes():
    """Проходные отверстия Ø13,5 под болты крепления в листе кронштейна бака: [(точка на верхней грани, ось вниз, r, глубина)] мир, м."""
    return [(W(uc, VB, wc), np.array([0.0, 0.0, -1.0]), 0.00675, 0.012) for uc, wc in MOUNT]


def count_main(objs):
    return sum(1 for o in objs if not o.get("sub"))


CATALOG_QTY = 55 + 4 + 7 + 6    # H0100-011007 (33 строки, 55 шт.), 011008 (4), 011009 (7), 011010 (6) = 72


def seal_caps(u, v, w):
    """Заглушки штатных отверстий корпуса для проверки герметичности (мм, поле < 0 — заглушка): пластины 4 мм на торцах u = 0 / L
    (крышка 3, пробки 4 / 12 / 20, разгрузочный клапан, пробка дросселя), на грани портов C / E / F / D и блока LS (v = 0)
    и на грани A / B (w = 0) — только в пределах граней корпуса, наружный воздух вокруг остаётся связным."""
    inU, inV, inW = np.maximum(-u, u - L), np.maximum(-v, v - VB), np.maximum(-w, w - WB)
    d = np.full(u.shape, 1e9)
    d = np.minimum(d, np.maximum(np.maximum(u - 1.0, -u - 3.0), np.maximum(inV, inW)))
    d = np.minimum(d, np.maximum(np.maximum(L - 1.0 - u, u - L - 3.0), np.maximum(inV, inW)))
    d = np.minimum(d, np.maximum(np.maximum(v - 0.5, -v - 3.0), np.maximum(inU, inW)))
    d = np.minimum(d, np.maximum(np.maximum(w - 0.5, -w - 3.0), np.maximum(inU, inV)))
    return d
