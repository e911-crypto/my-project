"""Вентилятор 600-645-7450 (A5030-001001, рис. 112): параметры и геометрия, общие для чертежа (qa/fan_drawing.py)
и модели (hd785_fandrive.build). Таблица размеров и источники: docs/measure/fan_600-645-7450.md (строки Т1…Т20).

Устройство (рис. 112; фото docs/reference/fan_600-645-7450/: IMG_2593…2597, marun_front, marun_hub_number):
стальной штампованный спайдер (ступица-пластина с расточкой и 6 отверстиями под болты 2, шесть спиц, закрученных
у корня под угол лопасти); пластиковые лопасти (полиамид со стекловолокном) с гнездом на лицевой стороне, в гнездо
уложена спица; в пластик залита перфорированная стальная вставка, её кромка — открытая рамка вокруг спицы; сзади —
накладка; спица, вставка, лопасть и накладка склёпаны 2 рядами по 4 заклёпки.

Системы координат:
  машинные мм двигателя: x вдоль коленвала (перёд −x), y вверх, z вбок; ось вентилятора (y, z) = AX (hd785_fandrive);
  вид спереди: вверх +y, вправо +z; вращение по часовой (штамп ROTATION на ступице; вращение коленвала);
  лопасть k (вид спереди): x' — вдоль оси спицы от оси вентилятора, y' — по ходу вращения, n — по нормали
  к средней поверхности лопасти, + назад (к двигателю).
"""
import math

import numpy as np
from scipy import ndimage as ndi

N_BL = 6                               # Т2 лопастей
KF = 0.930                             # 22.12.2026: Ø1460 вместо 1560 — отверстие кожуха радиатора Ø1500 ([М82] в одном масштабе 2,12 мм/пкс) − 2 × 20 мм (CWH13075)
L = 520.0 * KF                         # Т1 длина спицы (ось → торец), мм
W = 100.0 * KF                              # Т5 ширина спицы
R_END = 12.0                           # Т5 скругление углов торца спицы
T_SP = 8.0                             # Т6 толщина спайдера (ОЦЕНКА)
R_BORE = 95.0                          # Т3 расточка ступицы Ø190
R_BOLT, D_HOLE = 112.0, 13.5           # Т4 6 отверстий Ø13,5 под болты 2 M12 на осях спиц, окружность Ø224
R_HUB, K_FIL = 165.0, 40.0             # Т7 пластина ступицы между спицами, галтель спица–ступица
TW = (170.0, 222.0)                    # Т8 зона закрутки спицы (от плоскости ступицы до угла BETA0)
BETA0, BETA_T = 20.0, 14.0             # Т9 угол установки: зона спицы / конец лопасти (ОЦЕНКА)
CAMB = 0.04                            # Т10 стрела прогиба профиля / хорда (ОЦЕНКА)
RIV_X = tuple(v * KF for v in (284.0, 351.0, 418.0, 485.0))   # Т11 4 пары заклёпок вдоль спицы (шаг 67 = 0,67 W, крайняя — 35 от торца)
RIV_YF = 23.4                          # Т11 ряды ±25 от оси спицы (в плоскости спицы)
RIV_D, RIV_HD, RIV_HT = 8.0, 14.0, 4.0  # Т11 заклёпка Ø8, полукруглая головка Ø14 × 4 (ОЦЕНКА)
RIM = 16.0                             # Т12 открытая рамка вставки вокруг спицы (0,16 W)
N_SP = (-9.0, -1.0)                    # Т13 спица в гнезде по нормали: n −9…−1 (заподлицо с бобышкой)
N_BOSS = (-9.0, 7.0)                   # Т13 бобышка гнезда: лицо −9, тыл +7
BOSS_OFF = 25.0                        # Т13 бобышка — контур гнезда + 25
T_BL = (7.0, 5.0)                      # Т14 толщина пера: r ≤ 600 / конец (ОЦЕНКА)
EDGE_R = 10.0                          # Т14 полоса скругления кромки пера
INS_T, INS_OFF, INS_IN = 2.0, 55.0, 8.0  # Т15 вставка: толщина, выход за гнездо, отступ от кромки пера
INS_HOLE, INS_PITCH = 6.0, 10.0        # Т15 отверстия вставки Ø6, шаг 10 (ОЦЕНКА)
STRAP = (65.5, 233.0, 467.0, 3.0)      # Т16 задняя накладка: ширина, x'0, x'1, толщина
X_ROOT = 0.46 * L                      # Т17 корень пера
TH0 = 0.0                              # угол спицы 0 (от +y по часовой), град

# Т18 план пера (вид спереди), полярные (r / L, φ°) относительно оси спицы, φ > 0 — по ходу вращения.
# Снято с фото marun_front.jpg: гомография по 6 торцам спиц и 6 отверстиям ступицы (rms 0,0065 L), среднее по парам
# противоположных лопастей (снимок под 36,5° — ошибка от шага лопастей у пары противоположна и гасится).
TR = [(0.50, -18.2), (0.55, -20.6), (0.60, -22.0), (0.65, -21.6), (0.70, -21.3), (0.80, -20.4), (0.90, -19.4),
      (1.00, -18.2), (1.10, -16.4), (1.20, -14.6), (1.30, -12.2), (1.36, -10.0), (1.40, -7.5)]
TIP = [(1.43, -2.0), (1.46, 5.0), (1.49, 11.0), (1.51, 16.5)]
LE = [(1.47, 20.5), (1.42, 23.0), (1.36, 25.2), (1.30, 25.7), (1.20, 24.8), (1.10, 23.4), (1.00, 22.2), (0.90, 21.4),
      (0.80, 20.9), (0.70, 21.0), (0.60, 21.6), (0.55, 19.5)]
ROOT = [(0.50, 0.160), (0.46, 0.150), (0.46, -0.160), (0.475, -0.158)]   # декартовы / L: передний угол, корень, задний угол
RC = 15.0                              # скругление выпуклых углов плана


def _ss(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def yp(y_f):
    """Плоскость спицы (истинная координата поперёк спицы) → y' пера в зоне спицы (вид спереди, сдвиг нормали)."""
    return y_f * math.cos(math.radians(BETA0)) + 5.0 * math.sin(math.radians(BETA0))


def _chaikin(P, it=3):
    for _ in range(it):
        Q = np.roll(P, -1, 0)
        P = np.stack([0.75 * P + 0.25 * Q, 0.25 * P + 0.75 * Q], 1).reshape(-1, 2)
    return P


def planform_poly():
    """Замкнутый контур пера (мм, x', y'), до скругления углов."""
    pol = lambda tab: [(r * L * math.cos(math.radians(f)), r * L * math.sin(math.radians(f))) for r, f in tab]
    pts = [(ROOT[3][0] * L, ROOT[3][1] * L)] + pol(TR) + pol(TIP) + pol(LE) + [(ROOT[0][0] * L, ROOT[0][1] * L), (ROOT[1][0] * L, ROOT[1][1] * L)]
    y0, y1 = ROOT[1][1] * L, ROOT[2][1] * L
    pts += [(ROOT[1][0] * L, y0 + (y1 - y0) * t) for t in np.linspace(0.08, 0.92, 9)] + [(ROOT[2][0] * L, y1)]
    return _chaikin(np.array(pts), 3)


def rbox(x, y, x0, x1, hw, rc, yc=0.0):
    """Знаковое расстояние до прямоугольника x0…x1, |y − yc| ≤ hw со скруглёнными углами rc."""
    cx, hx = (x0 + x1) / 2, (x1 - x0) / 2
    qx = np.abs(x - cx) - (hx - rc); qy = np.abs(y - yc) - (hw - rc)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rc


class Field:
    """Поля пера на сетке (x', y') шаг 1 мм: план, средняя поверхность, лицо / тыл по нормали."""
    def __init__(self, step=1.0):
        from PIL import Image, ImageDraw
        self.x0, self.y0, self.h = 180.0, -260.0, step
        nx, ny = int(660 / step) + 1, int(640 / step) + 1
        xs = self.x0 + step * np.arange(nx); ys = self.y0 + step * np.arange(ny)
        X, Y = np.meshgrid(xs, ys, indexing="ij")
        self.X, self.Y = X, Y
        poly = planform_poly()
        img = Image.new("1", (ny, nx), 0)                                   # растр: столбец — y', строка — x'
        ImageDraw.Draw(img).polygon([((py - self.y0) / step, (px - self.x0) / step) for px, py in poly], fill=1)
        inside = np.array(img, bool)
        sd = lambda m: (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) * step
        d = sd(inside)
        self.d_pl = sd(d <= -RC) - RC                                      # открытие: выпуклые углы R 15
        r = np.hypot(X, Y)
        self.beta = np.radians(np.where(r <= 540.0, BETA0, BETA0 + (BETA_T - BETA0) * np.clip((r - 540.0) / (785.0 - 540.0), 0, 1)))
        m = self.d_pl < 0
        ylo = np.where(m, Y, 1e9).min(1); yhi = np.where(m, Y, -1e9).max(1)         # протяжённость пера по y' на каждом x'
        ylo = np.where(ylo > 1e8, 0, ylo)[:, None]; yhi = np.where(yhi < -1e8, 0, yhi)[:, None]
        ch = np.maximum(yhi - ylo, 1.0)
        u = np.clip((Y - (ylo + yhi) / 2) / ch, -0.5, 0.5)
        wc = _ss((r - 560.0) / 80.0)
        camb = -CAMB * ch / np.cos(self.beta) * (1 - 4 * u * u) * wc
        self.Xs = -Y * np.tan(self.beta) + camb                            # средняя поверхность относительно X_m (вдоль x)
        gx, gy = np.gradient(self.Xs, step, step)
        nrm = np.sqrt(1 + gx * gx + gy * gy)
        self.N = np.stack([1 / nrm, -gx / nrm, -gy / nrm], -1)             # (x, x', y'): + назад
        # толщина
        t = np.interp(r, [600.0, 785.0], T_BL)
        nf, nb = -t / 2, t / 2
        dp = self.d_pocket(X, Y)
        wb = _ss(0.5 - (dp - BOSS_OFF) / 16.0)
        nf = nf + (N_BOSS[0] - nf) * wb; nb = nb + (N_BOSS[1] - nb) * wb
        wp = np.clip(-dp / 3.0, 0, 1)
        nf = nf + (N_SP[1] - nf) * wp
        e = np.clip(-self.d_pl / EDGE_R, 0, 1); q = np.maximum(np.sqrt(1 - (1 - e) ** 2), 0.12)
        mid, half = (nf + nb) / 2, (nb - nf) / 2
        self.nf, self.nb = mid - half * q, mid + half * q
        self.d_ins = np.maximum(dp - INS_OFF, self.d_pl + INS_IN)

    @staticmethod
    def d_pocket(x, y):
        """Гнездо спицы (рамка вставки), открыто к корню."""
        return rbox(x, y, 150.0, L + RIM, (W / 2 + RIM) * math.cos(math.radians(BETA0)), R_END + RIM, yp(0.0))

    @staticmethod
    def d_arm(x, y):
        return rbox(x, y, 150.0, L, (W / 2) * math.cos(math.radians(BETA0)), R_END, yp(0.0))

    def sample(self, arr, x, y):
        i = (np.asarray(x) - self.x0) / self.h; j = (np.asarray(y) - self.y0) / self.h
        a = arr if arr.ndim == 2 else None
        if a is not None:
            return ndi.map_coordinates(a, [i, j], order=1, mode="nearest")
        return np.stack([ndi.map_coordinates(arr[..., c], [i, j], order=1, mode="nearest") for c in range(arr.shape[-1])], -1)


_F = None


def field():
    global _F
    if _F is None:
        _F = Field()
    return _F


def rivets():
    """Заклёпки одной лопасти: (x', y' пера) — ряды ±RIV_YF в плоскости спицы."""
    return [(x, yp(s * RIV_YF)) for x in RIV_X for s in (-1, 1)]


def hex_holes(x, y):
    """Знаковое расстояние до ближайшего отверстия вставки (шестиугольная сетка)."""
    p = INS_PITCH; h = p * math.sqrt(3) / 2
    j = np.round(y / h); xo = (j % 2) * p / 2
    i = np.round((x - xo) / p)
    d = np.hypot(x - (i * p + xo), y - j * h)
    for dj in (-1, 1):
        jj = j + dj; xo2 = (jj % 2) * p / 2; ii = np.round((x - xo2) / p)
        d = np.minimum(d, np.hypot(x - (ii * p + xo2), y - jj * h))
    return d - INS_HOLE / 2


def to_machine(k, xp, yq, n, X_m, AX, F=None):
    """Точки пера k (x', y', n) → машинные мм (x, y, z)."""
    F = F or field()
    xs = F.sample(F.Xs, xp, yq); N = F.sample(F.N, xp, yq)
    X = X_m + xs + n * N[..., 0]; xv = xp + n * N[..., 1]; yv = yq + n * N[..., 2]
    th = math.radians(TH0) + 2 * math.pi * k / N_BL
    return np.stack([X, AX[0] + xv * math.cos(th) - yv * math.sin(th), AX[1] + xv * math.sin(th) + yv * math.cos(th)], -1)


def spider_d2(u, v):
    """Пластина спайдера в плоскости ступицы (u — вдоль +y, v — вдоль +z от оси), знаковое расстояние, мм."""
    rr = np.hypot(u, v)
    d = rr - R_HUB
    for k in range(N_BL):
        th = math.radians(TH0) + 2 * math.pi * k / N_BL
        xa = u * math.cos(th) + v * math.sin(th); ya = -u * math.sin(th) + v * math.cos(th)
        arm = rbox(xa, ya, 0.0, L, W / 2, R_END)
        a = np.clip(0.5 + 0.5 * (arm - d) / K_FIL, 0, 1)
        d = arm * (1 - a) + d * a - K_FIL * a * (1 - a)
        for xr, s in [(x, s) for x in RIV_X for s in (-1, 1)]:
            d = np.maximum(d, -(np.hypot(xa - xr, ya - s * RIV_YF) - RIV_D / 2 - 0.1))
        d = np.maximum(d, -(np.hypot(xa - R_BOLT, ya) - D_HOLE / 2))
    return np.maximum(d, -(rr - R_BORE))


def spider_map(u, v, nf, X_hm, AX):
    """Плоская пластина спайдера (u, v, nf) → машинные мм с закруткой спиц (вокруг оси спицы, BETA0 в зоне TW)."""
    ang = np.arctan2(v, u) - math.radians(TH0)
    k = np.round(ang / (2 * math.pi / N_BL)) % N_BL
    th = math.radians(TH0) + 2 * math.pi * k / N_BL
    xa = u * np.cos(th) + v * np.sin(th); ya = -u * np.sin(th) + v * np.cos(th)
    b = np.radians(BETA0) * _ss((xa - TW[0]) / (TW[1] - TW[0]))
    yv = ya * np.cos(b) + nf * np.sin(b)
    X = X_hm - ya * np.sin(b) + nf * np.cos(b)
    return np.stack([X, AX[0] + xa * np.cos(th) - yv * np.sin(th), AX[1] + xa * np.sin(th) + yv * np.cos(th)], -1)


def x_mean(X_hm):
    """Средняя поверхность пера на оси спицы: середина спицы (n = −5) на оси спицы X_hm."""
    return X_hm + 5.0 / math.cos(math.radians(BETA0))
