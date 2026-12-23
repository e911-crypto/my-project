"""Литое тело концевой секции выпускного коллектора 6215-11-5111 / 6215-11-5131 (рис. A1510-004001, поз. 3, 4).

Тело строится как поле расстояний (SDF): наружная отливка — гладкое объединение трубы, колена, фланцев,
бобышек и ниппеля; полость — отдельное тело (канал трубы, колено, воронки окон, расточка ниппеля) со стенкой 6 мм.
Поверхность — marching cubes (scikit-image) с шагом 0,5 мм. Так отливка замкнута по построению: вырез окна
не может выйти наружу, а стенка задаётся разностью наружного и внутреннего тел.

Каждая константа ссылается на строку таблицы docs/measure/exhaust_end_6215-11-5111.md.
Канонические оси (мм): u — вдоль двигателя от центра окна qa (у ниппеля) к глухому концу qb (u = 199);
y — вдоль оси цилиндра от оси фланца; d — глубина от плоскости фланца головки к развалу.
"""
import numpy as np

H = 0.5                       # шаг сетки, мм
PITCH = 199.0                 # шаг окон (шаг цилиндров); размеры с фото сняты при старом шаге 190 → множитель KF
KF = PITCH / 190.0
T_G, T_FL = 1.5, 18.5 * KF         # прокладка; толщина фланца (табл.: «Толщина фланца ≈18,5»)
D_FB = T_G + T_FL             # тыльная плоскость фланца, опора проставок
FU, FV, FR = 36.5 * KF, 52.5 * KF, 6.0 * KF  # полуразмеры фланца (табл.: «Фланец ≈73 × 105»), радиус углов — ОЦЕНКА
WU, WV, WR = 26.5 * KF, 30.5 * KF, 15.0 * KF  # окно (табл.: «Окно ≈53 × 61», «Радиус углов окна ≈15»)
BX, BY, BR = 22.1 * KF, 40.75 * KF, 5.7  # болты (табл.: шаг 44,2 × 81,5, Ø10–11)
DC = 44.5 * KF                     # ось трубы (табл.: «Ось трубы, глубина d ≈44,5»)
TY, TD = 29.0 * KF, 36.0 * KF           # полуоси наружного овала трубы (табл.: «Ø трубы ≈58» по y — 2 вида; по d ≈72 — ОЦЕНКА по p05)
WALL = 6.0                    # стенка отливки — ОЦЕНКА (типично для чугунного коллектора)
UE = PITCH + FU               # наружная кромка дальнего фланца (табл.: «Конец колена»)
RB = 34.0 * KF                     # радиус оси колена (табл.: «Колено 90°» — перебор по двум видам: p05 + 5131 p10, камеры solvePnP)
DT = DC                       # глубина оси овала трубы (по умолчанию соосна ниппелю)
U1, DK = PITCH - RB, DT - RB  # центр колена (u, d): ось трубы поворачивает на 90° вниз прямо в дальнее окно (u = PITCH)
NOSE, COLF, COLB = -108.0 * KF, -77.0 * KF, -65.0 * KF   # торец ниппеля, лицо и тыл бурта (фото p10: 225, 160, 135 пкс × 0,4816)
R_SPG, R_COL, R_NECK = 32.75 * KF, 42.5 * KF, 33.5 * KF  # ниппель Ø65,5, бурт Ø85 (табл.), шейка — ОЦЕНКА
R_BORE = 26.5 * KF                 # расточка ниппеля: стенка 6,25
POST_U = (-47.75 * KF, 47.75 * KF, PITCH - 54.0 * KF)    # станции стоек (табл.: «Станции стоек» — профиль высоты силуэта p10 + перспектива p05)
POST_D = ((27.5 * KF, 104.0 * KF), (74.5 * KF, 104.0 * KF))   # (глубина d, длина по y) (табл.: «Глубина d нижней/верхней стойки»; длина 104 — p10, наложение маски)
R_POST = 11.25 * KF                # Ø22,5 (табл.: «Ø торца стойки»)
R_TAP, L_TAP = 4.25, 20.0     # резьба М10 на торцах +y (болты рис. 14 и 15 — М10; было М8) (табл.: «Торцы стоек»; крепление экрана A1570) — ОЦЕНКА резьбы
RIB_W, RIB_D = 3.0, 5.5       # литой гребень по низу трубы (фото p10: полоса по оси трубы) — ОЦЕНКА размеров
K_BODY, K_FL = 4.0, 2.0       # литейные галтели (у фланца меньше: по маске p10 фланец не сливается со стойками)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b + (a - b) * h - k * h * (1.0 - h)


def slab(t, t0, t1):
    return np.maximum(t0 - t, t - t1)


def ell2(p, q, a, b):
    k0 = np.sqrt((p / a) ** 2 + (q / b) ** 2)
    k1 = np.sqrt((p / a ** 2) ** 2 + (q / b ** 2) ** 2) + 1e-9
    return np.where(k0 < 1e-4, -min(a, b), k0 * (k0 - 1.0) / k1)   # в самом центре формула iq даёт 0/0


def ell3(p, q, r, a, b, c):
    k0 = np.sqrt((p / a) ** 2 + (q / b) ** 2 + (r / c) ** 2)
    k1 = np.sqrt((p / a ** 2) ** 2 + (q / b ** 2) ** 2 + (r / c ** 2) ** 2) + 1e-9
    return np.where(k0 < 1e-4, -min(a, b, c), k0 * (k0 - 1.0) / k1)


def rrect(p, q, hx, hy, r):
    dx = np.abs(p) - hx + r
    dy = np.abs(q) - hy + r
    return np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0) - r


def rcyl(rad, t, R, t0, t1, rr):
    """Цилиндр со скруглёнными кромками: rad — расстояние до оси, t — координата вдоль оси."""
    a = rad - R + rr
    b = np.abs(t - (t0 + t1) / 2) - (t1 - t0) / 2 + rr
    return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - rr


def funnel(u, y, d, c):
    """Окно фланца → канал трубы: прямо 53×61 до d = 5, затем сужение по y до ±16 к d = 20 (табл.: «Переход окно → труба»)."""
    hy = np.clip(WV - (d - 5.0) * (WV - 16.0) / 15.0, 16.0, WV)
    r = np.minimum(WR, hy - 1.0)
    return np.maximum(rrect(u - c, y, WU, hy, r), slab(d, -3.0, 25.0))   # до канала трубы/колена, не выше (стенка колена)


def core(u, y, d):
    """Труба (овал) и колено глухого конца — общая основа наружного тела и канала.
    Овал протягивается вдоль непрерывной оси: прямая по u → дуга 90° радиуса RB → спуск по −d в дальнее окно.
    Без обрезающих плоскостей: на стыках сечения совпадают, поэтому эквидистанта (канал = core + WALL) не даёт перегородок."""
    arc = (u > U1) & (d > DK)
    leg = (u > U1) & ~arc
    n = np.where(arc, np.hypot(u - U1, d - DK) - RB, np.where(leg, u - PITCH, d - DT))   # смещение от оси в плоскости колена
    cap = np.where(leg, -5.0 - d, np.where(arc, -1e3, -60.0 - u))                           # торцы протяжки
    return np.maximum(ell2(y, n, TY, TD), cap)


def outer(u, y, d):
    body = core(u, y, d)
    neck = np.maximum(np.hypot(y, d - DC) - R_NECK, slab(u, COLB - 1.0, -40.0))
    body = smin(body, neck, K_BODY)
    for uc in POST_U:
        for dc, L in POST_D:
            body = smin(body, rcyl(np.hypot(u - uc, d - dc), y, R_POST, -L / 2, L / 2, 1.0), K_BODY)
    rib = np.maximum(np.maximum(np.abs(y) - RIB_W, slab(u, COLB, PITCH)), slab(d, RIB_D, D_FB))
    body = smin(body, rib, 2.0)
    for c in (0.0, PITCH):
        fl = np.maximum(rrect(u - c, y, FU, FV, FR), slab(d, T_G, D_FB))
        body = smin(body, fl, K_FL)
    rad = np.hypot(y, d - DC)
    body = smin(body, rcyl(rad, u, R_COL, COLF, COLB, 1.0), 2.0)
    body = np.minimum(body, rcyl(rad, u, R_SPG, NOSE, COLF + 1.0, 1.5))
    return np.maximum(body, T_G - d)                       # привалочная плоскость фланцев — плоская


def inner(u, y, d):
    cav = core(u, y, d) + WALL                              # канал — эквидистанта трубы и купола: стенка WALL везде
    cav = smin(cav, np.maximum(np.hypot(y, d - DC) - R_BORE, slab(u, NOSE - 5.0, -45.0)), 3.0)
    for c in (0.0, PITCH):
        cav = smin(cav, funnel(u, y, d, c), 3.0)
    return cav


def holes(u, y, d):
    h = np.full(u.shape, 1e3, np.float32)
    for c in (0.0, PITCH):
        for su in (-1, 1):
            for sv in (-1, 1):
                h = np.minimum(h, np.maximum(np.hypot(u - c - su * BX, y - sv * BY) - BR, slab(d, -3.0, 30.0)))
    for uc in POST_U:
        for dc, L in POST_D:
            h = np.minimum(h, np.maximum(np.hypot(u - uc, d - dc) - R_TAP, slab(y, L / 2 - L_TAP, L / 2 + 2.0)))
    return h


def field(u, y, d):
    return np.maximum(np.maximum(outer(u, y, d), -inner(u, y, d)), -holes(u, y, d))


def grid():
    o = 0.137                 # сдвиг сетки: узлы не попадают точно на поверхности (иначе вырожденные треугольники)
    us = np.arange(NOSE - 5.0 + o, UE + 5.0 + H, H, dtype=np.float32)
    ys = np.arange(-62.0 + o, 62.0 + H, H, dtype=np.float32)
    ds = np.arange(-3.0 + o, 97.0 + H, H, dtype=np.float32)
    return us, ys, ds


def sample(fn=field, chunk=24):
    us, ys, ds = grid()
    V = np.empty((len(us), len(ys), len(ds)), np.float32)
    Y, D = np.meshgrid(ys, ds, indexing="ij")
    for i in range(0, len(us), chunk):
        uu = us[i:i + chunk][:, None, None]
        V[i:i + chunk] = fn(uu, Y[None], D[None])
    return V, (us[0], ys[0], ds[0])


def mesh():
    """Вершины (мм, канонические оси u, y, d) и треугольники наружной поверхности отливки."""
    from skimage.measure import marching_cubes
    V, o = sample()
    V[0], V[-1], V[:, 0], V[:, -1], V[:, :, 0], V[:, :, -1] = 1, 1, 1, 1, 1, 1
    vt, fc, _, _ = marching_cubes(V, 0.0, spacing=(H, H, H))
    return vt + np.array(o, np.float32), fc.astype(np.int64)
