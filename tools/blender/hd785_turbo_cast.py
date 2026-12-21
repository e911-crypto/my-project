"""Корпус турбины 6505-61-4370 (KTR110L, рис. A1530-003001/-003002 поз. 17) — литое тело по SDF.

Размеры — docs/measure/turbo_KTR110L_6505-67-5030.md (строки таблицы указаны у констант).
Местные оси (мм): t — вдоль оси ротора, 0 — торец под пластины 18 (сторона подшипников), + к выходу;
p, q — в плоскости, перпендикулярной оси, как на фото 10 (вид со стороны подшипников вдоль +t): p — вправо, к торцу
входного фланца, q — вверх. Тройка (p, q, t) левая: в мир переводить базисом P, Q = P × T, T (см. hd785_turbo).
Угол θ — от +p против часовой на фото 10.
"""
import math

import numpy as np

from hd785_exhaust_cast import smin, slab, rrect, rcyl


def ell2(p, q, a, b):
    """Расстояние до эллипса (оценка iq) с полуосями-массивами."""
    k0 = np.sqrt((p / a) ** 2 + (q / b) ** 2)
    k1 = np.sqrt((p / a ** 2) ** 2 + (q / b ** 2) ** 2) + 1e-9
    return np.where(k0 < 1e-4, -np.minimum(a, b), k0 * (k0 - 1.0) / k1)

H = 1.0                       # шаг сетки, мм (проверочная сборка; для показа — 0,75)

# ---- улитка: наружный радиус по углу — среднее фото 10 и зеркального фото 09 (табл. «наружный радиус по 2 видам»)
# θ 375…450 (15…90°) закрыт горловиной; радиус там сведён плавно 92,9 → 131,1 (405…450): скачок на θ = 90° давал
# сквозную щель между улиткой и фланцем подшипников под горловиной (род outer 1 вместо 0)
_TH = [90, 105, 120, 135, 150, 165, 180, 195, 210, 225, 240, 255, 270, 285, 300, 315, 330, 345, 360, 375, 405, 450]
_RO = [131.1, 124.8, 120.7, 117.7, 114.9, 112.2, 109.8, 108.1, 106.3, 105.1, 103.9, 103.3, 102.8, 101.4, 100.5,
       99.5, 98.6, 97.0, 95.3, 92.9, 92.9, 131.1]
R_IN = 62.0                   # внутренняя граница сечения улитки (горло к колесу) — ОЦЕНКА: между расточкой Ø108,9 и Ø151
TC = 55.0                     # середина улитки по оси (fp2: максимум силуэта справа t 45–58)
K_AX = 1.55                   # отношение осевой полуоси сечения к радиальной (fp2: R ≥ 90 при t 21–95 на θ = 180°)
A_MAX = 50.0
WALL = 8.0                    # стенка отливки — ОЦЕНКА (чугун корпуса турбины)

# ---- входной фланец (табл.: «ширина поперёк оси 101», «центр отверстий по q 96,8», «t 12–160», «отверстия 74 × 113,6»)
PF, T_FLI = 114.0, 14.0       # торец фланца (p), толщина (фото 10: кромка с ребра x 1394–1454)
QF, TF = 96.8, 86.0           # центр отверстий
FQ, FT = 50.5, 74.0           # полуразмеры фланца
FHQ, FHT = 37.0, 56.8         # полушаги отверстий
F_HOLE = 6.75                 # отверстие под шпильку/болт М12 (как у площадки коллектора, Ø13,5)
F_NUT_R, F_NUT_L = 10.0, 16.0  # выборка под гайку за фланцем — ОЦЕНКА
F_EAR_D, F_EAR_T = 6.0, 36.0  # выборки боковых кромок между ушками (фото 03) — ОЦЕНКА, 1 вид
WIN_T, WIN_Q, WIN_R, WIN_C = 19.25, 31.5, 15.0, 23.6   # окна 38,5 × 63, скругление ≈15, центры TF ± 23,6 (fp6)

# ---- фланец со стороны подшипников (фото 10: пояс R 59,7–75,4, 8 отверстий М10 на Ø133)
RB_IN, RB_OUT, TB = 59.7, 75.4, 13.0
B_HOLES = [59.1, 89.0, 148.9, 179.3, 238.9, 269.0, 328.9, 358.8]
RBC_B, R_TAP_B, L_TAP_B = 66.5, 4.25, 12.0   # глубина 12 < TB 13 (болт М10×16 поз. 19 минус пластина 18): при 18 резьба
                                               # выходила за тыл фланца у r > 70 (до наружной 0,8 мм). ОЦЕНКА

# ---- выходной фланец (фото 09: 6 отверстий на Ø138,3; лепестки R 81,7, между ними R 70; расточка Ø119)
T_OUT, T_OF = 146.0, 12.0
O_HOLES = [31.1, 91.6, 150.6, 210.7, 270.3, 329.9]       # углы фото 09 зеркально (θ = 180° − α)
RBC_O, R_LOBE, R_FLAT = 69.15, 12.5, 70.0
R_TAP_O, L_TAP_O = 4.25, 9.5                              # М10 (сверло 8,5): по каталогу болты патрубков выпуска A1650-003001 поз. 16 / 21 —
                                                          # 01020-11025 М10×25 (21.12.2026; было М8 — ОЦЕНКА). В сцене — до пересборки
                                                          # двигателя резьба М8; глухие 9,5 < T_OF 12 (при 14 пробивали тыл лепестка)

# ---- проточная часть (фото 10: проход Ø90,2; ступень Ø108,9; расточка Ø119,4; фото 09: выход Ø119)
R_CB, T_CB = 59.7, 8.0        # расточка под фланец картриджа, глубина — ОЦЕНКА
R_ST = 54.45                  # ступень (носик картриджа / тепловой экран)
R_EX, T_EX0, T_EX1 = 45.1, 82.0, 95.0   # горло над выходом колеса (эксдьюсер Ø85,2 + зазор); выход колеса в 73 мм от
                                        # фланца картриджа (табл. «Колесо турбины: выход — плоскость фланца»), фланец на дне расточки t = 8
R_OUT = 59.5
NZ0, NZ1, R_NZ = TC - 9.0, TC + 9.0, 71.0   # щель соплового аппарата из улитки к колесу (по середине улитки) — ОЦЕНКА
T_SH0 = NZ0 - 2.0                       # начало обвода колеса


def r_outer(th):
    """Наружный радиус улитки по углу θ (град, любые)."""
    th = np.mod(th - 90.0, 360.0) + 90.0
    return np.interp(th, _TH, _RO)


def _polar(p, q):
    return np.hypot(p, q), np.degrees(np.arctan2(q, p))


def volute(p, q, t, w=0.0):
    r, th = _polar(p, q)
    ro = r_outer(th)
    b = (ro - R_IN) / 2.0
    a = np.minimum(K_AX * b, A_MAX)
    rc = (ro + R_IN) / 2.0
    return ell2(r - rc, t - TC, np.maximum(b - w, 2.0), np.maximum(a - w, 2.0))


P_N0 = 0.0                    # начало горловины: верх улитки (θ = 90°, центр сечения q ≈ 96,5 = центр фланца 96,8)


def _s(p):
    """Ход горловины: 0 у верха улитки (p = 0), 1 у p = 82 и дальше до фланца (прямой участок 18 мм под гайки). Сглажен."""
    u = np.clip((p - P_N0) / (PF - T_FLI - 18.0 - P_N0), 0.0, 1.0)
    return u * u * (3 - 2 * u)


def _neck_box(p, q, t, w, section_only=False):
    """Горловина — прямая труба по касательной от верха улитки к входному фланцу (фото 10: ось трубы q ≈ 97):
    сечение от овала улитки (q ±34,5, t = TC ± 48) к прямоугольнику за фланцем (q ±44, t = TF ± 50)."""
    s = _s(p)
    hq = 34.5 + (44.0 - 34.5) * s
    ht = 48.0 + (50.0 - 48.0) * s
    tc = TC + (TF - TC) * s
    rad = 30.0 - 14.0 * s
    sec = rrect(q - QF, t - tc, hq - w, ht - w, np.maximum(rad - w, 4.0))
    return sec if section_only else np.maximum(sec, slab(p, P_N0 + w, PF - 6.0))


def outer(p, q, t):
    r, th = _polar(p, q)
    body = volute(p, q, t)
    body = smin(body, _neck_box(p, q, t, 0.0), 14.0)
    body = smin(body, rcyl(r, t, 70.0, 0.0, T_OUT - 4.0, 4.0), 6.0)                 # пояс вокруг колеса и выхода
    # фланец стороны подшипников
    # галтель 12 (ОЦЕНКА): при 4 между тылом фланца (t 13) и плечом улитки у θ ≈ 90…110° оставалась сквозная щель r 70…77, t 10…18
    body = smin(body, rcyl(r, t, RB_OUT, 0.0, TB, 1.5), 12.0)
    # выходной фланец: шестилепестковый
    lob = r - R_FLAT
    for a in O_HOLES:
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        lob = np.minimum(lob, np.hypot(p - RBC_O * ca, q - RBC_O * sa) - R_LOBE)
    body = smin(body, np.maximum(lob, slab(t, T_OUT - T_OF, T_OUT)), 3.0)
    body = np.maximum(body, np.maximum(-t, t - T_OUT))                                # торцы корпуса — плоские
    # входной фланец с ушками: t 12…160 (табл.), выступает за выходной торец t 146 — ставится после обрезки торцов
    # (раньше обрезался по t 146 вместе с корпусом: верхние отверстия t 142,8 выходили пазами на кромку)
    fl = rrect(q - QF, t - TF, FQ, FT, 8.0)
    recess = np.maximum((FQ - F_EAR_D) - np.abs(q - QF), np.abs(t - TF) - F_EAR_T)     # выборки кромок между ушками
    fl = np.maximum(fl, -recess)
    body = smin(body, np.maximum(fl, slab(p, PF - T_FLI, PF)), 3.0)
    body = np.maximum(body, p - PF)                                                   # привалочная плоскость входа
    return body




def t_div(p, q):
    """Середина перегородки: в улитке — TC; вдоль горловины (q > 45…62, p > 0) — плавно к середине окон фланца TF."""
    w = _s(p) * np.clip((q - 40.0) / 10.0, 0.0, 1.0)
    return TC + (TF - TC) * w


def inner(p, q, t):
    """Полость без перегородки: улитка, два канала горловины, сопло, проточная часть колеса и выход."""
    r, th = _polar(p, q)
    cav = volute(p, q, t, WALL)
    s = _s(p)
    for sg in (-1, 1):
        tc = t_div(p, np.full_like(q, 1e3)) + sg * (22.0 + (WIN_C - 22.0) * s)
        ch = np.maximum(rrect(q - QF, t - tc, 26.0 + (WIN_Q - 26.0) * s, WIN_T, WIN_R), slab(p, P_N0 + WALL, PF + 2.0))
        ch = np.maximum(ch, _neck_box(p, q, t, WALL, section_only=True))      # канал — внутри сечения горловины минус стенка
        cav = smin(cav, ch, 5.0)
    cav = np.minimum(cav, np.maximum(slab(t, NZ0, NZ1), r - R_NZ))           # сопло: кольцевая щель к колесу
    tt = np.clip((t - T_SH0) / (T_EX0 - T_SH0), 0.0, 1.0)
    rs = R_ST + (R_EX - R_ST) * (tt * tt * (3 - 2 * tt))
    to = np.clip((t - T_EX1) / (T_OUT - T_EX1), 0.0, 1.0)
    rs = np.where(t > T_EX1, R_EX + (R_OUT - R_EX) * to, rs)
    rs = np.where(t < T_CB, R_CB, rs)
    cav = np.minimum(cav, np.maximum(r - rs, slab(t, -3.0, T_OUT + 3.0)))
    return cav


def divider(p, q, t):
    """Перегородка двухзаходного тракта (толщина 5; у окон — 8,7 между кромками каналов): от фланца до сопла."""
    r, th = _polar(p, q)
    # в улитке — только снаружи сопла (r > 72); в горловине (p > 52, q > 45) — на всё сечение: иначе каналы сообщались
    # под перегородкой до улитки (лишние ручки)
    zone = np.minimum(R_NZ + 1.0 - r, np.maximum(P_N0 + WALL - p, _neck_box(p, q, t, 0.0, section_only=True)))
    return np.maximum(np.abs(t - t_div(p, q)) - 2.5, zone)


def holes(p, q, t):
    r, th = _polar(p, q)
    h = np.full(np.broadcast(p, q, t).shape, 1e3, np.float32)
    for a in B_HOLES:
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        h = np.minimum(h, np.maximum(np.hypot(p - RBC_B * ca, q - RBC_B * sa) - R_TAP_B, slab(t, -3.0, L_TAP_B)))
    for a in O_HOLES:
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        h = np.minimum(h, np.maximum(np.hypot(p - RBC_O * ca, q - RBC_O * sa) - R_TAP_O, slab(t, T_OUT - L_TAP_O, T_OUT + 3.0)))
    for sq in (-1, 1):
        for st in (-1, 1):
            rr = np.hypot(q - QF - sq * FHQ, t - TF - st * FHT)
            h = np.minimum(h, np.maximum(rr - F_HOLE, slab(p, PF - T_FLI - 3.0, PF + 3.0)))          # сквозное Ø13,5
            # выборка под гайку М12 за тылом фланца (r 10, глубина 16) — ОЦЕНКА: отверстие идёт вплотную к стенке
            # горловины (кромка окна 43,15, кромка отверстия 36), без выборки оставался тонкий мостик в галтели (лишняя ручка)
            h = np.minimum(h, np.maximum(rr - F_NUT_R, slab(p, PF - T_FLI - F_NUT_L, PF - T_FLI)))
    return h


def field(p, q, t):
    o = outer(p, q, t)
    solid = np.minimum(np.maximum(o, -inner(p, q, t)), np.maximum(divider(p, q, t), o))
    return np.maximum(solid, -holes(p, q, t))


def grid(h=H):
    o = 0.137
    ps = np.arange(-125.0 + o, PF + 3.0 + h, h, dtype=np.float32)
    qs = np.arange(-115.0 + o, QF + FQ + 4.0 + h, h, dtype=np.float32)
    ts = np.arange(-3.0 + o, TF + FT + 4.0 + h, h, dtype=np.float32)
    return ps, qs, ts


def sample(fn=field, h=H, chunk=16):
    ps, qs, ts = grid(h)
    V = np.empty((len(ps), len(qs), len(ts)), np.float32)
    Q, T = np.meshgrid(qs, ts, indexing="ij")
    for i in range(0, len(ps), chunk):
        V[i:i + chunk] = fn(ps[i:i + chunk][:, None, None], Q[None], T[None])
    return V, (ps[0], qs[0], ts[0])


def mesh(h=H):
    """Вершины (мм, оси p, q, t) и треугольники наружной поверхности отливки."""
    from skimage.measure import marching_cubes
    V, o = sample(h=h)
    V[0], V[-1], V[:, 0], V[:, -1], V[:, :, 0], V[:, :, -1] = 1, 1, 1, 1, 1, 1
    vt, fc, _, _ = marching_cubes(V, 0.0, spacing=(h, h, h))
    return vt + np.array(o, np.float32), fc.astype(np.int64)
