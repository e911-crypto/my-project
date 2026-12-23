"""Турбокомпрессор KTR110L 6505-67-5030 в сборе (рис. A1530-003001, поз. 1–23) — тела по SDF (мм).
Оси — как у корпуса турбины (hd785_turbo_cast): t — ось ротора, 0 — торец корпуса турбины под пластины 18, + к выходу газов;
компрессор — в сторону −t. p — к входному фланцу турбины, q — вверх на фото 10.
Размеры корпуса турбины — docs/measure/turbo_KTR110L_6505-67-5030.md. Остальные детали построены быстро по тем же фото
(диаметры из таблицы: посадка Ø119,4, экран Ø105, эксдьюсер Ø85,2, вход компрессора Ø88,6, труба входа Ø118,4, хомут Ø192,6,
диск Ø170, пластины Ø105/149, окружность болтов Ø133); осевые размеры и сечение улитки компрессора — ОЦЕНКА.
PARTS: (метка, номер/позиция, функция SDF, материал, границы (p0, p1, q0, q1, t0, t1))."""
import math

import numpy as np

import hd785_turbo_cast as C
from hd785_exhaust_cast import smin, slab, rrect, rcyl

TAU = 2 * math.pi


def _pol(p, q):
    return np.hypot(p, q), np.arctan2(q, p)


def _ann(r, t, r0, r1, t0, t1):
    return np.maximum(np.maximum(r0 - r, r - r1), slab(t, t0, t1))


def _prof(t, pts):
    """Радиус по t: кусочно-линейный профиль [(t, r)], t по возрастанию."""
    ts, rs = zip(*pts)
    return np.interp(t, ts, rs)


def _blades(p, q, t, n, twist, t0, thick, phase=0.0):
    """Расстояние до ближайшей из n лопаток (тонкие винтовые пластины)."""
    r, th = _pol(p, q)
    a = th - phase - twist * (t - t0)
    w = (a + math.pi / n) % (TAU / n) - math.pi / n
    return np.abs(w) * np.maximum(r, 1.0) - thick / 2


# ---------------- корпус турбины (поз. 17) ----------------
def turbine_housing(p, q, t):
    return C.field(p, q, t)


# ---------------- пластины 18 ×2 и болты 19 ×8 ----------------
PL_T = 4.5


def _plate(k):
    def f(p, q, t):
        r, th = _pol(p, q)
        a0 = math.radians(44.0 + 180.0 * k)                       # разъём пластин — между парами отверстий (59°/29° и 239°/209°)
        d = np.cos(th - a0 - math.pi / 2)                          # полуплоскость
        body = np.maximum(_ann(r, t, 52.6, 74.7, -PL_T, 0.0), -d * r + 1.0)
        for a in C.B_HOLES:
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            body = np.maximum(body, 5.5 - np.hypot(p - C.RBC_B * ca, q - C.RBC_B * sa))
        return body
    return f


def bolts19(p, q, t):
    d = np.full(np.broadcast(p, q, t).shape, 1e3, np.float32)
    for a in C.B_HOLES:
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        pp, qq = p - C.RBC_B * ca, q - C.RBC_B * sa
        rr, th = _pol(pp, qq)
        hexr = rr * np.cos((th + math.pi / 6) % (math.pi / 3) - math.pi / 6)          # шестигранник S17
        d = np.minimum(d, np.maximum(hexr - 8.5, slab(t, -PL_T - 6.4, -PL_T)))
        d = np.minimum(d, np.maximum(rr - 4.2, slab(t, -PL_T, 11.5)))               # М10×16
    return d


# ---------------- картридж 6505-67-5910 ----------------
T_DISC = -60.0            # середина диска (плоскость фланца t = 8 минус 67,8)
T_BACK = T_DISC - 5.0     # тыл колеса компрессора
T_IND = -138.0            # входная кромка колеса компрессора
T_NUT = -152.0


def center_housing(p, q, t):
    """Поз. 14 — корпус подшипников: фланец Ø119,4 в расточке корпуса турбины, шейка, прилив маслоподвода, конус к диску."""
    r, th = _pol(p, q)
    rp = _prof(t, [(-55.0, 60.0), (-50.0, 46.0), (-42.0, 40.0), (-8.0, 40.0), (-0.3, 47.0), (0.0, 59.6), (8.0, 59.6)])
    body = np.maximum(r - rp, slab(t, -55.0, 8.0))
    # середина корпуса — короб между двумя боковыми площадками с водяными отверстиями; форма по фото 6505-67-5910_03/04/05/07
    ap, aq = np.abs(p), np.abs(q)
    web = np.maximum(rrect(ap, aq, 44.0, 50.0, 12.0), slab(t, -44.0, -14.0))
    side = np.maximum(slab(ap, 37.0, SIDE_P), np.maximum(np.maximum(aq - PORT_Q, slab(t, -54.0, -12.0)), (aq * 0.5 + t * 0.866) - 15.5))
    body = smin(body, web, 6.0); body = smin(body, side, 5.0)
    body = smin(body, np.maximum(rrect(p, t + 25.0, 27.0, 15.0, 5.0), slab(q, -PORT_Q, PORT_Q)), 5.0)   # приливы масла: подвод сверху, слив снизу
    body = np.maximum(body, np.maximum(ap - SIDE_P, aq - PORT_Q))
    body = np.maximum(body, 12.5 - r)                                                                # расточка под подшипник
    body = np.maximum(body, -np.maximum(r - 31.0, t + 42.0))                                         # гнездо упорного подшипника и вставки
    for sg, rr_ in ((1, 6.0), (-1, 11.0)):                                                           # каналы подвода (Ø12) и слива (Ø22)
        body = np.maximum(body, -np.maximum(np.hypot(p, t + 25.0) - rr_, slab(sg * q, 12.0, PORT_Q + 3.0)))
        pb = PORT_B[sg]
        for pp_ in (-pb, pb):                                                                        # резьба М10 под болты фланцев A1530-003003 (поз. 24, 32)
            body = np.maximum(body, -np.maximum(np.hypot(p - pp_, t + 25.0) - 4.25, slab(sg * q, PORT_Q - 16.0, PORT_Q + 3.0)))
    # водяная рубашка: 4 отверстия Ø16, два стояка и кольцо у турбины (внутренняя форма — ОЦЕНКА); 8 резьб М10 под болты соединителей и заглушек
    wj = np.maximum(np.hypot(aq - W_PORT[0], t - W_PORT[1]) - 8.0, slab(ap, 24.0, SIDE_P + 3.0))
    wj = np.minimum(wj, np.maximum(slab(ap, 24.0, 33.0), np.maximum(aq - W_PORT[0], slab(t, -33.0, -22.0))))
    wj = np.minimum(wj, np.maximum(slab(ap, 24.0, 33.0), np.maximum(aq - 6.0, slab(t, -30.0, -5.0))))
    wj = np.minimum(wj, np.maximum(np.maximum(23.0 - r, r - 33.0), slab(t, -11.0, -5.0)))
    body = np.maximum(body, -wj)
    for bq, bt in W_BOLT:
        body = np.maximum(body, -np.maximum(np.hypot(aq - bq, t - bt) - 4.25, slab(ap, SIDE_P - 16.0, SIDE_P + 3.0)))
    return body


PORT_B = {1: 18.0, -1: 21.0}   # болты фланцев подвода / слива от оси канала поперёк оси ротора — ОЦЕНКА (бобышка 52 × 30;
#                                у слива шире: головки болтов 32 не должны заходить на трубку слива Ø22)
SIDE_P = 48.0                   # боковые площадки: половина ширины корпуса (фото 05: 97 мм при диске Ø193)
W_PORT = (31.1, -27.5)          # водяные отверстия Ø16: |q|, t; по два на борт
W_BOLT = ((10.2, -22.2), (52.0, -32.8))     # болты М10 каждого отверстия, шаг 43 (фото 6162-63-8570 и 5910_04), ±3 мм
PORT_Q, PORT_T = 62.0, -25.0   # торцы бобышек подвода (+q) и слива (−q), середина по оси ротора


def back_plate(p, q, t):
    """Поз. 2 — диск (задняя стенка компрессора) Ø170 с буртом под хомут."""
    r, th = _pol(p, q)
    d = np.maximum(_ann(r, t, 31.0, 85.0, T_DISC - 5.0, T_DISC + 5.0), (r - 85.0) + (t - (T_DISC + 1.0)) * 0.36)
    return np.maximum(d, -np.maximum(r - 63.5, t - (T_BACK + 1.2)))        # выточка 1,2 мм за колесом: оно вращалось вплотную к диску (23.12.2026), зазор — ОЦЕНКА


def heat_shield(p, q, t):
    """Поз. 9 — тепловой экран Ø105: тонкая чашка между корпусом подшипников и колесом турбины."""
    r, th = _pol(p, q)
    rr = _prof(t, [(8.0, 52.5), (12.0, 52.5), (30.0, 26.0)])
    return np.maximum(np.maximum(np.abs(r - rr) - 1.2, slab(t, 8.0, 30.0)), 15.0 - r)


def rotor(p, q, t):
    """Поз. 1 — ротор: вал с колесом турбины (12 лопаток; выход Ø85,2 на t ≈ 81)."""
    r, th = _pol(p, q)
    shaft = np.maximum(r - 9.85, slab(t, T_NUT - 14.0, 40.0))                 # 0,15…0,2 мм до втулок: шаг сетки давал касание
    hub = np.maximum(r - _prof(t, [(33.0, 14.0), (36.0, 50.0), (40.0, 50.0), (58.0, 24.0), (84.0, 15.0), (90.0, 9.0)]), slab(t, 33.0, 90.0))
    tt = np.clip((t - C.T_SH0) / (C.T_EX0 - C.T_SH0), 0.0, 1.0)
    tip = C.R_ST + (C.R_EX - C.R_ST) * (tt * tt * (3 - 2 * tt)) - 1.2      # зазор 1,2 мм до обвода корпуса
    bl = np.maximum(_blades(p, q, t, 12, 0.014, 36.0, 2.2), np.maximum(r - tip, slab(t, 36.0, 82.0)))
    return np.minimum(np.minimum(shaft, hub), bl)


def impeller(p, q, t):
    """Поз. 5 — колесо компрессора: 7 + 7 лопаток, вход Ø88,6."""
    r, th = _pol(p, q)
    hub = np.maximum(r - _prof(t, [(T_IND - 6.0, 13.0), (T_IND + 20.0, 17.0), (T_BACK - 14.0, 34.0), (T_BACK - 4.0, 62.0), (T_BACK, 62.0)]),
                     slab(t, T_IND - 6.0, T_BACK))
    tip = _prof(t, [(T_IND, 44.3), (T_IND + 35.0, 44.3), (T_BACK - 12.0, 55.0), (T_BACK - 5.0, 62.0)])
    full = np.maximum(_blades(p, q, t, 7, -0.011, T_BACK, 1.8), np.maximum(r - tip, slab(t, T_IND, T_BACK - 1.0)))
    half = np.maximum(_blades(p, q, t, 7, -0.011, T_BACK, 1.8, phase=math.pi / 7), np.maximum(r - tip, slab(t, T_IND + 28.0, T_BACK - 1.0)))
    return np.maximum(np.minimum(np.minimum(hub, full), half), 10.15 - r)


def lock_nut(p, q, t):
    """Поз. 6 — гайка колеса компрессора."""
    r, th = _pol(p, q)
    hexr = r * np.cos((th + math.pi / 6) % (math.pi / 3) - math.pi / 6)
    return np.maximum(np.maximum(hexr - 11.0, slab(t, T_NUT, T_IND - 6.0)), 10.15 - r)


def _ring(r0, r1, t0, t1):
    return lambda p, q, t: _ann(np.hypot(p, q), t, r0, r1, t0, t1)


# ---------------- корпус компрессора (поз. 20) ----------------
RC0 = 86.0                # радиус оси улитки у языка
TV = T_DISC - 5.0         # привалочная плоскость к диску (тыл улитки)
R_PIPE, R_PIPE_IN, T_PIPE = 59.2, 51.0, -200.0   # входная труба Ø118,4; торец — по высоте сборки 337 мм (fp2)
OUT_R, OUT_L = 38.0, 130.0                        # выходной патрубок Ø76 — ОЦЕНКА по фото 09
SCR_OFF = 10.0            # тыл улитки отступает от привалочной плоскости: в этом поясе сидит хомут (fp2: ярус хомута между улиткой и корпусом подшипников)
TH0 = math.radians(-90.0)                         # язык: выход по касательной внизу, в сторону +p (фото 09)


def _scroll(p, q, t, w=0.0):
    """Улитка компрессора: труба радиусом a(φ) 14 → 36 вокруг оси; φ растёт против часовой от языка."""
    r, th = _pol(p, q)
    f = ((th - TH0) % TAU) / TAU
    a = 14.0 + 22.0 * f
    rc = RC0 + 0.55 * (a - 14.0)
    d = np.hypot(r - rc, t - (TV - SCR_OFF - a - 2.0)) - (a - w)
    # выходной патрубок: от конца улитки (φ = 2π, точка (0, −rc)) по касательной в +p
    a1, rc1 = 36.0, RC0 + 0.55 * 22.0
    tube = np.maximum(np.hypot(q + rc1, t - (TV - SCR_OFF - a1 - 2.0)) - (OUT_R - w), slab(p, -2.0, OUT_L + (2.0 if w else 0.0)))
    return np.minimum(d, tube)


def _shroud_r(t):
    return _prof(t, [(T_PIPE, R_PIPE_IN), (T_IND - 30.0, R_PIPE_IN), (T_IND - 8.0, 45.3), (T_IND + 35.0, 45.3), (T_BACK - 12.0, 56.0),
                     (T_BACK - 5.0, 63.0)])


def _cbody(p, q, t):
    """Наружное тело корпуса компрессора без площадок (для поиска поверхности под площадки)."""
    r, th = _pol(p, q)
    body = _scroll(p, q, t)
    core = np.maximum(r - _prof(t, [(T_PIPE, R_PIPE), (TV - 62.0, R_PIPE), (TV - 50.0, 78.0), (TV, 85.0)]), slab(t, T_PIPE, TV))
    body = smin(body, core, 8.0)
    return smin(body, _ann(r, t, 60.0, 85.0, TV - SCR_OFF - 8.0, TV), 3.0)                      # фланец под хомут Ø170


# Площадки на переднем торце улитки — фото 09 корпуса 6505-61-2160 (вид по оси со стороны входа, 0,2125 мм/пкс, центр входа
# по окружности Хафа (926, 945) пкс; p — вправо, q — вверх на фото). Обе плоские, плоскость ⟂ оси ротора, выступают над литьём:
#   • под табличку поз. 22: светлая обработанная полоска (800…1000) × (1250…1312) пкс → 42,5 × 13,2 мм, центр (−5,5; −71,4) мм,
#     два отверстия под винты поз. 23 на (815, 1282) и (980, 1282) пкс → шаг 35 мм; выступ ≈ 2 мм (фото 03, 05) — ОЦЕНКА;
#   • литая площадка с номером «61-2160»: углы (555, 1105), (610, 1068), (778, 1235), (725, 1292) пкс → 52 × 14 мм,
#     центр (−55,0; −48,9) мм, длинная ось под −46° к p; выступ ≈ 5 мм (фото 03) — ОЦЕНКА.
# Было (ошибка): прилив 48 × 24 мм на боку улитки, выступ по радиусу до 116 мм — «плавник», места на фото нет.
# По указанию заказчика (18.12.2026) площадки, табличка поз. 22 и винты поз. 23 пока не строятся: передний торец улитки в
# модели — скруглённая впадина (перепад 18 мм под площадкой), а на фото он плоский; сначала исправить торец, потом площадки.


def compressor_housing(p, q, t):
    r, th = _pol(p, q)
    body = _cbody(p, q, t)
    body = np.maximum(body, np.maximum(t - TV, T_PIPE - t))
    body = np.maximum(body, np.where(p > OUT_L, 1.0, -1e3))                            # торец патрубка
    cav = _scroll(p, q, t, 4.5)
    cav = np.minimum(cav, np.maximum(r - _shroud_r(t), slab(t, T_PIPE - 2.0, T_BACK - 4.0)))      # вход и обвод колеса
    cav = np.minimum(cav, _ann(r, t, 0.0, 80.0, T_BACK - 6.5, TV + 2.0))                            # диффузор: щель от колеса
    cav = np.minimum(cav, _ann(r, t, 68.0, 80.0, TV - SCR_OFF - 12.0, TV + 2.0))                    # и кольцевой проход в улитку
    cav = np.minimum(cav, _ann(r, t, 0.0, 64.5, T_BACK - 6.5, TV + 2.0))
    return np.maximum(body, -cav)


# ---------------- хомут V-band (поз. 21) ----------------
def vband(p, q, t):
    r, th = _pol(p, q)
    tm = TV + 1.5                                                    # середина пакета «фланец корпуса 7 + диск 10»
    band = np.maximum(_ann(r, t, 85.5, 96.3, tm - 9.9, tm + 9.9), -np.maximum(r - 91.0, np.abs(t - tm) - 8.7))
    band = np.maximum(band, -np.maximum(np.abs(p) - 9.0, -q))                          # разъём сверху
    lug = np.minimum(np.maximum(np.maximum(np.abs(np.abs(p) - 17.0) - 7.0, slab(q, 92.0, 112.0)), np.abs(t - tm) - 8.0),
                     np.maximum(np.hypot(q - 104.0, t - tm) - 4.0, np.abs(p) - 34.0))  # ушки и стяжной болт
    return np.minimum(band, lug)


def _clock(fn):
    """Поворот корпуса компрессора на хомуте на 180°: выходной патрубок — от двигателя (−p), а не вниз в крышки головок.
    Угол установки — ОЦЕНКА (на хомуте корпус ставится в любое положение; по рис. A1530 не определён)."""
    return lambda p, q, t: fn(-p, -q, t)


PARTS = [
    ("housing_turbine", "6505-61-4370 (17)", turbine_housing, "cast_iron", (-125, 118, -115, 152, -1, 162)),
    ("plate_a", "6505-11-0520 (18)", _plate(0), "steel", (-78, 78, -78, 78, -6, 1)),
    ("plate_b", "6505-11-0520 (18)", _plate(1), "steel", (-78, 78, -78, 78, -6, 1)),
    ("bolts", "01020-01016 (19) ×8", bolts19, "zinc", (-78, 78, -78, 78, -12, 13)),
    ("housing_center", "поз. 14", center_housing, "cast_iron2", (-66, 66, -66, 66, -58, 9)),
    ("plate_back", "поз. 2", back_plate, "steel", (-88, 88, -88, 88, -67, -53)),
    ("shield_heat", "поз. 9", heat_shield, "steel_dark", (-54, 54, -54, 54, 7, 31)),
    ("rotor", "поз. 1", rotor, "inconel", (-54, 54, -54, 54, T_NUT - 15, 91)),
    ("impeller", "поз. 5", impeller, "aluminium", (-64, 64, -64, 64, T_IND - 7, T_BACK + 1)),
    ("nut_lock", "поз. 6", lock_nut, "steel", (-14, 14, -14, 14, T_NUT - 1, T_IND - 5)),
    ("spacer", "поз. 3", _ring(10.0, 13.5, T_BACK, T_BACK + 9.0), "steel", (-15, 15, -15, 15, T_BACK - 1, T_BACK + 10)),
    ("flinger", "поз. 4", _ring(10.0, 18.6, T_BACK + 9.0, T_BACK + 13.0), "steel", (-20, 20, -20, 20, T_BACK + 8, T_BACK + 14)),
    ("bearing_thrust", "поз. 8", _ring(10.5, 24.0, -48.0, -43.0), "bronze", (-25, 25, -25, 25, -49, -42)),
    ("bearing", "поз. 7", _ring(10.05, 12.45, -40.0, 2.0), "bronze", (-13, 13, -13, 13, -41, 3)),
    ("insert", "поз. 12", _ring(19.2, 30.0, -54.0, -49.0), "steel", (-31, 31, -31, 31, -55, -48)),
    ("ring_snap", "поз. 16", _ring(26.0, 30.9, -54.9, -54.1), "steel", (-31, 31, -31, 31, -56, -53)),
    ("ring_seal_a", "поз. 10", _ring(10.05, 12.4, 3.0, 4.5), "steel", (-13, 13, -13, 13, 2, 5)),
    ("ring_seal_b", "поз. 10", _ring(10.05, 12.4, 5.5, 7.0), "steel", (-13, 13, -13, 13, 5, 8)),
    ("ring_a", "поз. 11", _ring(11.0, 12.45, -41.4, -40.2), "steel", (-13, 13, -13, 13, -42, -40)),
    ("ring_b", "поз. 11", _ring(11.0, 12.45, 2.05, 2.9), "steel", (-13, 13, -13, 13, 2, 3)),
    ("oring", "поз. 13", _ring(30.05, 30.95, -52.0, -50.5), "rubber", (-32, 32, -32, 32, -53, -50)),
    ("pin_dowel", "поз. 15", lambda p, q, t: np.maximum(np.hypot(p - 20.0, q) - 2.0, slab(t, -47.5, -38.0)), "steel", (17, 23, -3, 3, -48, -37)),
    ("housing_blower", "6505-61-2160 (20)", _clock(compressor_housing), "aluminium_cast", (-135, 140, -136, 140, T_PIPE - 1, TV + 1)),
    ("vband", "6505-11-0450 (21)", vband, "stainless", (-100, 100, -100, 116, -80, -48)),
]


def sample(fn, box, h=1.0):
    p0, p1, q0, q1, t0, t1 = box
    ps = np.arange(p0 - 2 * h, p1 + 2 * h, h, dtype=np.float32)
    qs = np.arange(q0 - 2 * h, q1 + 2 * h, h, dtype=np.float32)
    ts = np.arange(t0 - 2 * h, t1 + 2 * h, h, dtype=np.float32)
    V = np.empty((len(ps), len(qs), len(ts)), np.float32)
    Q, T = np.meshgrid(qs, ts, indexing="ij")
    for i in range(0, len(ps), 16):
        V[i:i + 16] = fn(ps[i:i + 16][:, None, None], Q[None], T[None])
    return V, (ps, qs, ts)


def mesh(name, h=1.0):
    """Вершины (мм, p, q, t) и треугольники детали по метке."""
    from skimage.measure import marching_cubes
    lab, pn, fn, mat, box = next(x for x in PARTS if x[0] == name)
    V, (ps, qs, ts) = sample(fn, box, h)
    V[0], V[-1], V[:, 0], V[:, -1], V[:, :, 0], V[:, :, -1] = 1, 1, 1, 1, 1, 1
    vt, fc, _, _ = marching_cubes(V, 0.0, spacing=(h, h, h))
    return vt + np.array([ps[0], qs[0], ts[0]], np.float32), fc.astype(np.int64)


# ---------------- установка на двигатель (Blender) ----------------
MAT = {"cast_iron": ("steel", 7200.0), "cast_iron2": ("steel", 7200.0), "steel": ("steel_light", 7850.0), "steel_dark": ("black", 7850.0),
       "zinc": ("zinc", 7850.0), "inconel": ("steel", 8200.0), "aluminium": ("chrome", 2700.0), "aluminium_cast": ("steel_light", 2700.0),
       "bronze": ("zinc", 8800.0), "stainless": ("chrome", 7900.0), "rubber": ("rubber", 1150.0)}
GASKET_T = 0.0015
# Положение по фото заказчика IMG_2401 (двигатель спереди, со стороны демпфера): оба турбокомпрессора наверху развала,
# компрессором вперёд (входы с красными заглушками смотрят на демпфер), турбина сзади; выходной патрубок компрессора — наружу
# от развала со своей стороны, с подъёмом. На фото оба патрубка уходят от верхне-наружной части улитки вверх-наружу (≈30–45°);
# у одинаковых корпусов один патрубок касается улитки сверху, другой — сбоку: подъём R.H. 30°, L.H. 60° — ОЦЕНКА по фото.
OUT_ELEV = {1: 47.0, -1: 8.0}          # подъём выходного патрубка компрессора наружу: L.H. 47°, R.H. 8° — по рис. A1530-003004 (эллипс и силуэт патрубка), ±10°
FIG = {1: "A1530-003002", -1: "A1530-003001"}        # s = +1 (+z) — L.H.; оба узла из одинаковых корпусов, не зеркальных
ASSY = {1: "6505-67-5040", -1: "6505-67-5030"}
OUT_FACE = {1: ((-0.1349, 0.8249, 0.2997), 47.0), -1: ((-0.1349, 0.9203, -0.2738), 8.0)}   # центр торца выходного патрубка компрессора (оси двигателя, м), подъём наружу, ° — снято с готовой сетки 23.12.2026
TURBO_OIL = {}            # sgn → {"inlet"/"drain": {c, n, ew, ea}} — торцы бобышек масла в осях двигателя (для hd785_turbo_oil)


def build_turbos(coll, M, h_big=1.25, h_small=0.6):
    """Два турбокомпрессора на площадках центральных секций коллекторов (hd785_exhaust.TURBO_PADS; вызывать после build_exhaust).
    Фланец входа — вниз на площадку, окна вдоль трубы; ось турбины — наружу от развала (ОЦЕНКА, см. таблицу размеров).
    Прокладка 6218-11-5830, гайки 6114-11-5590 ×4 и болты 6138-13-4510 ×2 на турбину (A1530-003003 поз. 1–3)."""
    import bpy
    import bmesh
    from mathutils import Vector
    import hd785_exhaust as HE
    import hd785_frame as HF
    import hd785_wheel as HW
    out = []
    cache = {}
    for sgn, (O, XF_, nu, hv, Mx) in sorted(HE.TURBO_PADS.items()):
        HW._fig(FIG[sgn])
        # ориентация: фланец входа вниз на площадку (Pv = −nu); знак Qv выбирается так, чтобы компрессор (−t) смотрел вперёд по
        # двигателю (мир −X, к демпферу) — фото IMG_2401
        R3 = Mx.to_3x3()
        def loc(dw):                                        # направление в мире → машинные оси ряда
            b = R3.inverted() @ Vector(dw)
            return Vector((b[0], b[2], -b[1]))
        Pv = -nu
        Qv = hv.copy()
        if (R3 @ HF._bl(Qv.cross(Pv)))[0] < 0:              # Tv в мире по +X → компрессор назад: развернуть на 180° вокруг нормали
            Qv = -Qv
        Tv = Qv.cross(Pv)
        O2 = O + nu * GASKET_T
        # поворот корпуса компрессора на хомуте: выходной патрубок (−p у _clock) — наружу от развала с подъёмом OUT_ELEV
        side = 1.0 if (Mx @ HF._bl(O))[1] > 0 else -1.0
        e = math.radians(OUT_ELEV[sgn])
        D = loc((0.0, side * math.cos(e), math.sin(e)))
        th = math.atan2(-D.dot(Qv), -D.dot(Pv))
        rot_c, rot_s = math.cos(th), math.sin(th)          # поворот (−1, 0) на th → (−cos th, −sin th) ∥ (D·Pv, D·Qv)
        # корпус подшипников поз. 14 повёрнут на пластинах 18 так, чтобы подвод масла (+q) смотрел вверх, слив (−q) — вниз
        # (слив самотёком; фланцы и трубки A1530-003003 — сверху и снизу корпуса, рис. 10)
        U = loc((0.0, 0.0, 1.0))
        ph = math.atan2(-U.dot(Pv), U.dot(Qv))
        ch_c, ch_s = math.cos(ph), math.sin(ph)            # поворот (0, 1) на ph → (−sin ph, cos ph) ∥ (U·Pv, U·Qv)

        def W(v):                                           # (p, q, t) мм → местные координаты ряда, м
            return O2 + (Pv * (v[0] - C.PF) + Qv * (v[1] - C.QF) + Tv * (v[2] - C.TF)) * 0.001

        def emit(tag, pn, vt, fc, mat, rho, smooth=True):
            me = bpy.data.meshes.new(tag)
            me.from_pydata([tuple(HF._bl(W(v))) for v in vt], [], [tuple(int(i) for i in f) for f in fc])
            me.materials.append(M[mat])
            for poly in me.polygons:
                poly.use_smooth = smooth
            o = bpy.data.objects.new(tag, me); coll.objects.link(o)
            v = vt[fc]; vol = abs(np.einsum("ij,ij->i", v[:, 0], np.cross(v[:, 1], v[:, 2])).sum() / 6) * 1e-9
            o["mass"] = float(vol * rho)
            HW._mark(o, tag, pn, o["mass"]); o.matrix_world = Mx; out.append(o)
            return o
        for lab, pn, fn, mat, box in PARTS:
            if lab == "bolts":                                                   # поз. 19: 8 отдельных болтов М10 × 16 с резьбой через пластины 18
                import hd785_fastener as FST
                for ang in C.B_HOLES:
                    q = (C.RBC_B * math.cos(math.radians(ang)), C.RBC_B * math.sin(math.radians(ang)), -PL_T); b = bmesh.new()
                    FST.bolt(b, W(q), W((q[0], q[1], q[2] - 1.0)) - W(q), 0.010, 0.016, conv=HF._bl)
                    o = HF._obj(coll, M, "turbo_bolt19", b, "zinc", 7850.0, False); HW._mark(o, "turbo_bolt19", "01020-01016", o["mass"]); o.matrix_world = Mx; out.append(o)
                continue
            if lab not in cache:
                big = lab.startswith("housing_")
                cache[lab] = mesh(lab, h_big if big else h_small)
            vt, fc = cache[lab]
            if lab in ("housing_blower", "plate_name", "screws"):      # корпус компрессора повёрнут на хомуте вокруг оси ротора
                vt = np.stack([vt[:, 0] * rot_c - vt[:, 1] * rot_s, vt[:, 0] * rot_s + vt[:, 1] * rot_c, vt[:, 2]], 1).astype(np.float32)
            if lab == "housing_center":
                vt = np.stack([vt[:, 0] * ch_c - vt[:, 1] * ch_s, vt[:, 0] * ch_s + vt[:, 1] * ch_c, vt[:, 2]], 1).astype(np.float32)
            mm, rho = MAT[mat]
            num = pn.split(" ")[0] if pn[0].isdigit() else "%s-p%s" % (ASSY[sgn], pn.split(" ")[1].rstrip("."))
            emit("turbo_" + lab, num, vt, fc, mm, rho)
        def MW(v):                                          # (p, q, t) мм → машинные координаты двигателя (мир), м
            b = Mx @ HF._bl(W(v))
            return Vector((b[0], b[2], -b[1]))
        def RC(p_, q_, t_):                                 # точка корпуса подшипников с учётом его поворота
            return MW((p_ * ch_c - q_ * ch_s, p_ * ch_s + q_ * ch_c, t_))
        ports = {}
        for nm, sg in (("inlet", 1.0), ("drain", -1.0)):
            c0 = RC(0.0, sg * PORT_Q, PORT_T)
            ports[nm] = dict(c=c0, n=(RC(0.0, sg * (PORT_Q + 10.0), PORT_T) - c0).normalized(),
                             ew=(RC(10.0, sg * PORT_Q, PORT_T) - c0).normalized(), ea=(RC(0.0, sg * PORT_Q, PORT_T + 10.0) - c0).normalized())
        TURBO_OIL[sgn] = ports
        # прокладка, гайки, болты (bmesh, местные координаты ряда)
        HW._fig("A1530-003003")
        pad_c = O + nu * 0.00003
        b = bmesh.new()
        holes = [[(su * 0.0568 + 0.0068 * math.cos(TAU * k / 16), sv * 0.037 + 0.0068 * math.sin(TAU * k / 16)) for k in range(16)][::-1]
                 for su in (-1, 1) for sv in (-1, 1)]
        wins = [[(c + du, dv) for du, dv in ((-0.01925, -0.0315), (0.01925, -0.0315), (0.01925, 0.0315), (-0.01925, 0.0315))][::-1] for c in (-0.0236, 0.0236)]
        HF._prism_uv(b, pad_c, XF_, hv, nu, HF._ccw([(-0.074, -0.0505), (0.074, -0.0505), (0.074, 0.0505), (-0.074, 0.0505)]), GASKET_T - 0.00005,
                     holes=wins + holes)
        o = HF._obj(coll, M, "turbo_gasket", b, "black", 1800.0, False); HW._mark(o, "turbo_gasket", "6218-11-5830", o["mass"]); o.matrix_world = Mx; out.append(o)
        top = GASKET_T + C.T_FLI * 0.001                    # тыл фланца турбины над площадкой
        for k, (su, sv) in enumerate([(a, c) for a in (-1, 1) for c in (-1, 1)]):
            p = pad_c + XF_ * (su * 0.0568) + hv * (sv * 0.037)
            b = bmesh.new(); HF._nut(b, p + nu * top, nu, 0.012)
            o = HF._obj(coll, M, "turbo_nut", b, "zinc", 7850.0, False); HW._mark(o, "turbo_nut", "6114-11-5590", o["mass"]); o.matrix_world = Mx; out.append(o)
            if k in (1, 2):                                 # два болта снизу через площадку (на двух других — шпильки коллектора)
                b = bmesh.new(); HF._bolt(b, p - nu * HE.T_PAD, -nu, 0.012, HE.T_PAD + top + 0.012)
                o = HF._obj(coll, M, "turbo_bolt", b, "zinc", 7850.0, False); HW._mark(o, "turbo_bolt", "6138-13-4510", o["mass"]); o.matrix_world = Mx; out.append(o)
    return out
