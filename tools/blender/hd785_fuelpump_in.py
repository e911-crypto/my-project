"""Насос высокого давления Denso HP0 (6219-71-1101 L.H. / 6219-71-1201 R.H.) — корпус и внутренние детали.

Каталог: A4010-001001A / 001004A (рис. 73 / 76: корпус ND094110-0230, элементы ND094040-0380, толкатели, кулачковый вал
ND094191-0590, подшипники, крышка, датчик), A4010-001002 / 001005 (рис. 74: подкачивающий насос ND094200-0430).
Устройство — руководство Denso «Common Rail System (CRS) Operation», стр. 1-12…1-17: два плунжера в ряд, кулачки по 3 выступа,
клапан PCV сверху каждого элемента, нагнетательный клапан сбоку, импульсный диск датчика G между кулачками, трохоидный
подкачивающий насос на заднем конце кулачкового вала; вал насоса — половина оборотов коленвала.
Размеры — docs/measure/fuel_supply_pump_HP0.md. Масштаб рис. 73 по гайке M8 (0,735 мм/пкс) оказался мал: на стр. 328 мануала подъёмы трубок
6219-71-5141 стоят на x −432 / −374, шаг 58 мм, как у входов рейки; рис. 89 (масштаб по кольцу G100): шаг 54…55, верх PCV 231 над осью вала, верх блока
149, блок 133…143. Числа ниже записаны в прежних координатах; карты KU / KW раздвигают их по осям u и w без изменения отверстий, резьб и крепежа.

Система насоса (мм): u — назад от привалочной плоскости фланца, w — к головкам (ось плунжеров), v — вбок (сторона нагнетания).
"""
import copy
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
import hd785_frame as HF  # noqa: E402

RHO_ST, RHO_AL, RHO_RB, RHO_CU = 7850.0, 2700.0, 1200.0, 8900.0
FIG_B = {"fl": "A4010-001001A", "fh": "A4010-001004A"}
FIG_F = {"fl": "A4010-001002", "fh": "A4010-001005"}

# ---- таблица размеров (docs/measure/fuel_supply_pump_HP0.md), мм
U_EL = (42.0, 84.0)                    # Н3: оси плунжеров (шаг 42)
W_TOP = 122.0                          # Н4: верхняя плоскость корпуса от оси вала
U_BODY = 122.0                         # Н2: задняя плоскость корпуса
R_TAP = 16.0                           # Н5: толкатель Ø32
R_ROLL = 9.0                           # Н6: ролик Ø18 (ОЦЕНКА)
CAM_R0, CAM_H, CAM_N = 16.0, 8.0, 3    # Н7: основная окружность R16, подъём 8 (ОЦЕНКА), 3 выступа (Denso)
CAM_PH = (math.radians(30.0), math.radians(90.0))   # фазы кулачков: плунжер 1 в ВМТ, плунжер 2 в НМТ (сдвиг 60°)
R_PL = 5.0                             # Н8: плунжер Ø10 (ОЦЕНКА — в источниках нет)
STUD = 19.0                            # Н9: шпильки фланца элемента по диагонали (±19, ±19)
DV_W, DV_TILT, DV_TIP = 144.0, math.radians(20.0), 75.0   # Н10: ось нагнетательного клапана: высота, наклон вверх, конец штуцера
R_FB = 33.0                            # Н11: болты крышки подшипника
E_ROT = 1.5                            # Н12: эксцентриситет трохоидной пары (ОЦЕНКА)
U_FEED = 150.5                         # Н13: задняя плоскость корпуса подкачивающего насоса
FB23 = [(25.5, 62.0), (-25.5, 62.0), (25.5, -39.0), (-25.5, -39.0)]   # болты 23 корпуса подкачивающего насоса
FB17 = [(24.0, 24.0), (-24.0, 24.0), (-24.0, -24.0), (24.0, -24.0)]   # болты 17 крышки
SCR7 = [(23.2 * math.cos(math.radians(45 + 90 * k)), 23.2 * math.sin(math.radians(45 + 90 * k))) for k in range(4)]
PB_VW = [(62.0 * math.cos(math.radians(a)), 62.0 * math.sin(math.radians(a))) for a in (0.0, 40.0, -40.0, 180.0, 140.0, 220.0)]   # Н1: 6 болтов фланца по бокам блока
KU = ((-300.0, -300.0), (18.0, 18.0), (20.0, 36.5), (40.0, 56.5), (51.0, 74.5), (90.0, 113.5), (90.6, 123.1), (400.0, 432.5))      # u: прежняя → настоящая
KW = ((-300.0, -300.0), (66.0, 66.0), (74.0, 101.0), (132.2, 159.2), (134.2, 164.2), (400.0, 430.0))                             # w: верх блока 122 → 149, ось нагнетания 144 → 174
DU_EL, DU_R, DW_T = (16.5, 32.5), 32.5, 27.0                                                 # сдвиг элементов по u, всего заднего, верха блока
W_PCV = 231.0                                                                              # верх клапана PCV (рис. 89, стр. 328)
PORT_V, PORT_W, PORT_U = {"19": -22.0, "21": 32.0}, 98.0, 8.0                                # рис. 74, 75, 77: клапан 19 и винт 21 — на задней грани, оси вдоль вала, шаг 54 вдоль V (рис. 77: 53,6; рис. 75: 55,4); высота и вынос бобышек — ОЦЕНКА
T_LINK, T_EYE, T_W = 11.0, 13.0, 1.5                                                          # ухо перемычки 6217-71-5910, ухо трубки, шайба 18
PN_B = {"fl": ("ND094110-0230", "ND094191-0590"), "fh": ("ND094110-0270", "ND094191-0571")}      # рис. 73 / 76: корпус 1 и вал 12 — разные номера у L.H. и R.H.
COVB = [(R_FB * math.cos(math.radians(45 + 90 * k)), R_FB * math.sin(math.radians(45 + 90 * k))) for k in range(4)]


class PF:
    """Система насоса: (u, v, w) мм → Blender. F — система привода (hd785_fuelpump.Frame), L — плоскость фланца, rot — довёрнут наружу."""

    def __init__(self, F, L, rot):
        ph = math.radians(rot)
        self.O = np.array(F.P(L)); self.U = Vector((1, 0, 0))
        self.V = F.D((0.0, math.cos(ph), -math.sin(ph))); self.W = F.D((0.0, math.sin(ph), math.cos(ph)))
        self.E = np.array([self.U, self.V, self.W]).T
        self.rot, self.id = ph, False

    du, id = None, True                    # без __init__ (hd785_thermostat) — прямые координаты, без карт

    def el(self, k):
        """Система элемента k: u сдвинута целиком, w — по карте."""
        q = copy.copy(self); q.du = DU_EL[k]; return q

    def r(self):
        """Настоящие координаты без карт."""
        q = copy.copy(self); q.id = True; return q

    def fw(self, u, w):
        return (u, w) if self.id else (float(np.interp(u, *zip(*KU))) if self.du is None else u + self.du, float(np.interp(w, *zip(*KW))))

    def back(self, Q):
        """Настоящие координаты → прежние (для полей)."""
        if self.id:
            return Q
        q = np.array(Q, float); q[:, 0] = np.interp(q[:, 0], *list(zip(*KU))[::-1]) if self.du is None else q[:, 0] - self.du; q[:, 2] = np.interp(q[:, 2], *list(zip(*KW))[::-1]); return q

    def p(self, u, v=0.0, w=0.0):
        u, w = self.fw(u, w)
        return Vector(self.O) + (self.U * u + self.V * v + self.W * w) / 1000.0

    def d(self, u, v, w):
        return (self.U * u + self.V * v + self.W * w).normalized()

    def grid(self, lo, hi, step):
        return SD.Grid(self.O, self.E, (np.array(lo, float) - 0.0371) / 1000.0, np.array(hi, float) / 1000.0, step / 1000.0)   # сдвиг: узлы сетки не на плоскостях стыков

    def mesh(self, lo, hi, step, fn, raw=False):
        (u0, w0), (u1, w1) = self.fw(lo[0], lo[2]), self.fw(hi[0], hi[2])
        G = self.grid((u0, lo[1], w0), (u1, hi[1], w1), step)
        return G.mesh_fn((lambda Q: fn(self.back(Q), Q[:, 0])) if raw else (lambda Q: fn(self.back(Q))), 1e3)


# ------------------------------ сеточные помощники ------------------------------
def _obj(coll, M, tag, pn, bm, mat, rho=RHO_ST):
    o = HF._obj(coll, M, tag, bm, mat, rho, True)
    return HW._mark(o, tag, pn, o["mass"])


def _rev(bm, c, a, prof, seg=40, closed=False):
    """Тело вращения: профиль [(r, t)] мм вокруг оси через c (м) вдоль a."""
    a = Vector(a).normalized(); c = Vector(c)
    u = Vector((1, 0, 0)) if abs(a.x) < 0.9 else Vector((0, 1, 0))
    u = (u - a * u.dot(a)).normalized(); v = a.cross(u)
    rings = [[bm.verts.new(c + a * (t / 1000.0) + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * (max(r, 0.05) / 1000.0)) for k in range(seg)] for r, t in prof]
    n = len(rings)
    for i in range(n if closed else n - 1):
        A, B = rings[i], rings[(i + 1) % n]
        for k in range(seg):
            bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
    if not closed:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _knurl(bm, c, a, r0, r1, t0, t1, n=32):
    """Накатная гайка: n зубцов между радиусами r0 и r1."""
    a = Vector(a).normalized(); c = Vector(c); u = Vector((1, 0, 0)) if abs(a.x) < 0.9 else Vector((0, 1, 0)); u = (u - a * u.dot(a)).normalized(); v = a.cross(u); m = 4 * n; X = []
    for t, k in ((t0, 0.0), (t0 + 1.0, 1.0), (t1 - 1.0, 1.0), (t1, 0.0)):
        X.append([bm.verts.new(c + a * (t / 1000.0) + (u * math.cos(2 * math.pi * i / m) + v * math.sin(2 * math.pi * i / m)) * ((r0 + (r1 - r0) * k * (i % 4 in (1, 2))) / 1000.0)) for i in range(m)])
    for A, B in zip(X[:-1], X[1:]):
        for i in range(m):
            bm.faces.new((A[i], A[(i + 1) % m], B[(i + 1) % m], B[i]))
    bm.faces.new(X[0][::-1]); bm.faces.new(X[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _ring(bm, c, a, ri, ro, t0, t1, ch=0.3, seg=48):
    ch = min(ch, 0.3 * (ro - ri), 0.3 * (t1 - t0))
    _rev(bm, c, a, [(ri + ch, t0), (ro - ch, t0), (ro, t0 + ch), (ro, t1 - ch), (ro - ch, t1), (ri + ch, t1), (ri, t1 - ch), (ri, t0 + ch)], seg, True)


def _torus(bm, c, a, R, r, seg=48, n=12):
    _rev(bm, c, a, [(R + r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)], seg, True)


def _trochoid(ro, e, z, gap):
    """Внутренний ротор r(θ) на z лепестков к наружному с отверстием ro(θ) (z + 1 впадин, центр смещён на +e по второй оси): огибающая за полный цикл минус зазор gap, мм."""
    TH = np.linspace(0, 2 * np.pi, 720, endpoint=False); q = np.linspace(0, 2 * np.pi, 7200, endpoint=False); rq = np.array([ro(k) for k in q]); best = np.full(720, 99.0)
    for a in np.linspace(0, 2 * np.pi * (z + 1), 720 * (z + 1), endpoint=False):
        b = a * z / (z + 1); x = rq * np.cos(q + b); y = rq * np.sin(q + b) + e; t = (np.arctan2(y, x) - a) % (2 * np.pi); np.minimum.at(best, (t / (2 * np.pi) * 720 + 0.5).astype(int) % 720, np.hypot(x, y))
    best -= gap; return lambda th: float(np.interp(th % (2 * math.pi), np.append(TH, 2 * np.pi), np.append(best, best[0])))


def _loft(bm, P, st, n=120, inner=None, c=(0.0, 0.0), ci=None):
    """Тело вдоль оси u: st = [(u, r | r(θ))], центр сечения c = (v, w); inner — радиус или r(θ) сквозного отверстия (центр ci)."""
    TH = [2 * math.pi * k / n for k in range(n)]
    ci = c if ci is None else ci

    def ring(u, rr, cc):
        return [bm.verts.new(P.p(u, cc[0] + (rr(t) if callable(rr) else rr) * math.cos(t), cc[1] + (rr(t) if callable(rr) else rr) * math.sin(t))) for t in TH]

    R = [ring(u, rr, c) for u, rr in st]
    for A, B in zip(R[:-1], R[1:]):
        for k in range(n):
            bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]))
    if inner is None:
        bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])
    else:
        I0, I1 = ring(st[0][0], inner, ci), ring(st[-1][0], inner, ci)
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((I0[k], I1[k], I1[j], I0[j]))
            bm.faces.new((R[0][k], I0[k], I0[j], R[0][j])); bm.faces.new((R[-1][k], R[-1][j], I1[j], I1[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _helix(bm, c, a, R, r, L, turns, seg=10, per=18):
    """Пружина: проволока r по винтовой линии радиуса R, высота L от c вдоль a (м)."""
    a = Vector(a).normalized(); c = Vector(c)
    u = Vector((1, 0, 0)) if abs(a.x) < 0.9 else Vector((0, 1, 0))
    u = (u - a * u.dot(a)).normalized(); v = a.cross(u)
    n = max(8, int(turns * per)); rings = []
    for i in range(n + 1):
        t = 2 * math.pi * turns * i / n; z = r + (L - 2 * r) * i / n
        e1 = u * math.cos(t) + v * math.sin(t)
        tan = ((-u * math.sin(t) + v * math.cos(t)) * (2 * math.pi * R * turns) + a * (L - 2 * r)).normalized()
        e2 = tan.cross(e1).normalized()
        ctr = c + a * z + e1 * R
        rings.append([bm.verts.new(ctr + (e1 * math.cos(2 * math.pi * k / seg) + e2 * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)])
    for A, B in zip(rings[:-1], rings[1:]):
        for k in range(seg):
            bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _cap_screw(bm, base, a, d, L):
    """Винт с цилиндрической головкой и внутренним шестигранником: головка от base вдоль +a, стержень L вдоль −a (мм)."""
    a = Vector(a).normalized()
    k = 0.8 * d
    _rev(bm, base, a, [(0, 0), (k, 0), (k, d - 0.4), (k - 0.4, d), (0.42 * d, d), (0.42 * d, 0.5 * d), (0, 0.45 * d)], 28)
    FST.stud(bm, Vector(base) - a * 0.00003, -a, d / 1000.0, L / 1000.0)


def _box(bm, P, c, half):
    vs = [bm.verts.new(P.p(c[0] + sx * half[0], c[1] + sy * half[1], c[2] + sz * half[2])) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _plate(bm, pt, u0, u1, outer, holes, seg=32):
    """Плоская пластина t0…t1: pt(t, a, b) → точка; контур outer [(a, b)], круглые отверстия holes [((a, b), r)]."""
    from mathutils.geometry import tessellate_polygon
    loops = [list(outer)] + [list(h) if isinstance(h, list) else [(h[0][0] + h[1] * math.cos(-2 * math.pi * k / seg + 0.1), h[0][1] + h[1] * math.sin(-2 * math.pi * k / seg + 0.1)) for k in range(seg)] for h in holes]   # отверстие: ((a, b), r) или список точек
    flat = [q for lp in loops for q in lp]
    tris = tessellate_polygon([[Vector((q[0], q[1], 0.0)) for q in lp] for lp in loops])
    A = [bm.verts.new(pt(u0, q[0], q[1])) for q in flat]; B = [bm.verts.new(pt(u1, q[0], q[1])) for q in flat]
    for t in tris:
        bm.faces.new([A[i] for i in t]); bm.faces.new([B[i] for i in reversed(t)])
    o = 0
    for lp in loops:
        n = len(lp)
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((A[o + k], A[o + j], B[o + j], B[o + k]))
        o += n
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _cy(Q, ax, c, R, h0, h1, r=0.0):
    return SD.cyl(Q, c, ax, R, h0, h1, r)


def _cyl_ax(Q, A, e, R, h0, h1):
    """Цилиндр вдоль произвольной оси e через точку A (мм), от h0 до h1 вдоль оси."""
    q = Q - np.asarray(A, float); e = np.asarray(e, float)
    t = q @ e
    rad = np.linalg.norm(q - t[:, None] * e, axis=1)
    return np.maximum(rad - R, np.maximum(h0 - t, t - h1))


# ------------------------------ кинематика ------------------------------
def cam_r(th, k):
    return CAM_R0 + 0.5 * CAM_H * (1.0 - math.cos(CAM_N * (th - CAM_PH[k])))


def roller_w(k):
    """Высота оси ролика над осью вала для кулачка k (точное касание ролика с профилем кулачка)."""
    best = 0.0
    for i in range(1440):
        th = 2 * math.pi * i / 1440; r = cam_r(th, k); x = r * math.cos(th)
        if abs(x) < R_ROLL:
            best = max(best, r * math.sin(th) + math.sqrt(R_ROLL ** 2 - x * x))
    return best


def pump_bolts_bc(rot):
    """Болты фланца насоса (v, w) → (b, c) системы привода при довороте насоса rot (град)."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return [(v * c + w * s, -v * s + w * c) for v, w in PB_VW]


def delivery(P, k):
    """Нагнетательный клапан элемента k: начало оси (Blender), направление, конец штуцера."""
    e = P.d(0.0, math.cos(DV_TILT), math.sin(DV_TILT))
    A = P.el(k).p(U_EL[k], 0.0, DV_W)
    return A, e, A + e * (DV_TIP / 1000.0)


# ------------------------------ поля корпусов ------------------------------
def housing_f(Q, PB, ur):
    u, v, w = Q[:, 0], Q[:, 1], Q[:, 2]; r = np.hypot(v, w)
    f2 = r - 58.0
    for bv, bw in PB:
        f2 = SD.smin(f2, np.hypot(v - bv, w - bw) - 13.0, 6.0)
    d = np.maximum(f2, np.abs(u - 6.0) - 6.0)                                                 # фланец: плоская пластина 12 мм (без наплывов на плоскости)
    d = SD.smin(d, SD.box(Q, (67.0, 0.0, 37.0), (55.0, 34.0, 85.0), 5.0), 6.0)                # блок плунжеров
    d = SD.smin(d, _cy(Q, 0, (0, 0, 0), 46.0, 12.0, U_BODY, 3.0), 8.0)                          # кулачковая камера
    d = SD.smin(d, _cy(Q, 1, (64.0, 0, 0.0), 13.0, 38.0, 58.0, 0.5), 4.0)                       # бобышка датчика G
    d = np.minimum(d, _cy(Q, 1, (82.0, 0, 0.0), 8.0, 38.0, 58.0, 0.5))
    for uu in (30.0, 100.0):
        d = SD.smin(d, _cy(Q, 1, (uu, 0, 112.0), 10.0, 26.0, 36.0, 1.5), 3.0)                   # бобышки топливной галереи
        d = SD.smin(d, _cy(Q, 1, (uu, 0, 112.0), 10.0, -36.0, -26.0, 1.5), 3.0)
    d = SD.smin(d, _cy(Q, 1, (64.0, 0, 0.0), 10.0, -52.0, -40.0, 1.5), 3.0)                     # бобышка пробки 33
    d = SD.smin(d, SD.box(Q, (67.0, -34.0, 60.0), (25.0, 2.0, 12.0), 1.5), 2.0)                 # площадка таблички
    d = np.maximum(d, np.maximum(-u, u - U_BODY))
    cav = [_cy(Q, 0, (0, 0, 0), 36.0, 22.0, 104.0, 3.0), _cy(Q, 0, (0, 0, 0), 26.1, -2.0, 23.0), _cy(Q, 0, (0, 0, 0), 29.0, -2.0, 1.8),
           _cy(Q, 0, (0, 0, 0), 20.02, 103.0, 119.2), _cy(Q, 0, (0, 0, 0), 14.0, 118.0, U_BODY + 2.0),
           _cy(Q, 0, (0, 18.0, 112.0), 3.5, 20.0, U_BODY + 2.0), _cy(Q, 0, (0, -18.0, 112.0), 3.5, 20.0, 110.0),
           _cy(Q, 1, (64.0, 0, 0.0), 9.0, 30.0, 60.0), _cy(Q, 1, (82.0, 0, 0.0), 2.5, 44.0, 60.0), _cy(Q, 1, (64.0, 0, 0.0), 4.3, -54.0, -34.0),
           _cy(Q, 1, (30.0, 0, 112.0), 5.2, 17.0, 38.0), _cy(Q, 1, (100.0, 0, 112.0), 4.3, 17.0, 38.0),
           _cy(Q, 1, (30.0, 0, 112.0), 3.4, -38.0, -17.0), _cy(Q, 1, (100.0, 0, 112.0), 5.2, -38.0, -17.0),
           _cy(Q, 0, (0, 0.0, 100.0), 2.5, 108.0, U_BODY + 2.0),
           np.maximum(np.maximum(r - 53.5, 50.5 - r), u - 2.4)]                                   # канавка кольца 37
    Q0 = Q
    for k, ue in enumerate(U_EL):
        Q = Q0.copy(); Q[:, 0] = ur - DU_EL[k]
        cav.append(_cy(Q, 2, (ue, 0, 0), R_TAP + 0.05, 0.0, W_TOP + 2.0))
        for sg in (1.0, -1.0):
            cav.append(_cy(Q, 2, (ue + sg * STUD, sg * STUD, 0), 3.4, 108.0, W_TOP + 2.0))
    Q = Q0
    cav += [_cy(Q, 0, (0, bv, bw), 5.6, -2.0, 14.0) for bv, bw in PB]
    cav += [_cy(Q, 0, (0, bv, bw), 2.5, -2.0, 14.0) for bv, bw in COVB]
    cav += [_cy(Q, 0, (0, bv, bw), 2.5, 108.0, U_BODY + 2.0) for bv, bw in FB23]
    return SD.smax(d, -np.min(cav, 0), 0.3)


def cover_f(Q):
    d = _cy(Q, 0, (0, 0, 0), 39.0, -8.5, -0.5, 1.5)
    d = SD.smin(d, _cy(Q, 0, (0, 0, 0), 17.0, -16.0, -8.0, 1.5), 3.0)
    d = np.minimum(d, _cy(Q, 0, (0, 0, 0), 25.95, -1.0, 15.2, 0.5))
    cav = [_cy(Q, 0, (0, 0, 0), 9.5, -17.0, 16.0), _cy(Q, 0, (0, 0, 0), 15.02, -17.0, -9.0), _cy(Q, 0, (0, 0, 0), 20.02, 3.0, 16.0)]
    cav += [_cy(Q, 0, (0, bv, bw), 3.4, -10.0, 1.0) for bv, bw in COVB]
    return np.maximum(d, -np.min(cav, 0))


def element_f(Q, ue):
    q = Q - np.array([ue, 0.0, 0.0]); w = q[:, 2]; rr = np.hypot(q[:, 0], q[:, 1])
    d = _cy(q, 2, (0, 0, 0), R_TAP - 0.1, 100.0, 122.5, 0.6)
    d = np.minimum(d, _cy(q, 2, (0, 0, 0), 8.5, 78.0, 101.0, 0.6))
    f2 = rr - 19.0
    for sg in (1.0, -1.0):
        f2 = SD.smin(f2, np.hypot(q[:, 0] - sg * STUD, q[:, 1] - sg * STUD) - 9.0, 8.0)
    d = np.minimum(d, np.maximum(f2, np.abs(w - 127.0) - 5.0))                                  # ромбический фланец 122…132, плоский
    d = SD.smin(d, _cy(q, 2, (0, 0, 0), 17.0, 131.0, 158.0, 2.0), 2.0); d = SD.smin(d, _cy(q, 2, (0, 0, 0), 21.0, 152.0, 158.0, 1.5), 8.0)
    A = (0.0, 0.0, DV_W); e = (0.0, math.cos(DV_TILT), math.sin(DV_TILT))
    d = SD.smin(d, _cyl_ax(q, A, e, 9.5, 4.0, 40.0), 2.0)                                       # бобышка нагнетательного клапана
    cav = [_cy(q, 2, (0, 0, 0), R_PL + 0.02, 76.0, 140.0), _cy(q, 2, (0, 0, 0), 7.0, 139.5, 151.0), _cy(q, 2, (0, 0, 0), 9.0, 150.0, 159.0),
           _cy(q, 1, (0, 0, 112.0), 2.0, 9.0, 17.0), _cy(q, 2, (0, 9.5, 0), 1.5, 112.0, 151.0),
           _cyl_ax(q, A, e, 2.0, 0.0, 41.0), _cyl_ax(q, A, e, 4.5, 13.5, 27.0), _cyl_ax(q, A, e, 6.0, 26.5, 41.0)]
    cav += [np.maximum(14.5 - rr, np.abs(w - wg) - 1.1) for wg in (106.0, 116.0)]               # канавки колец 5
    cav += [_cy(q, 2, (sg * STUD, sg * STUD, 0), 4.5, 120.0, 133.0) for sg in (1.0, -1.0)]
    return np.maximum(d, -np.min(cav, 0))


def tappet_f(Q, ue, wc):
    """Толкатель: стакан Ø32 с пазом под ролик, отверстиями оси ролика и чашкой под нижнюю тарелку пружины."""
    q = Q - np.array([ue, 0.0, wc])
    d = _cy(q, 2, (0, 0, 0), R_TAP - 0.03, -7.0, 29.0, 0.6)
    cav = [_cy(q, 2, (0, 0, 0), 13.0, 17.0, 31.0), SD.box(q, (0.0, 0.0, 1.0), (8.3, 12.5, 9.0), 1.0), _cy(q, 0, (0, 0, 0), 3.56, -17.0, 17.0)]
    return np.maximum(d, -np.min(cav, 0))


def sensor_f(Q):
    u, v, w = Q[:, 0], Q[:, 1], Q[:, 2]; r = np.hypot(u - 64.0, w)
    f2 = np.minimum(r - 14.0, np.hypot(u - 82.0, w) - 7.0)
    d = np.minimum(_cy(Q, 1, (64.0, 0, 0.0), 8.8, 27.5, 59.0, 0.5), np.maximum(f2, np.abs(v - 60.5) - 2.0))
    d = np.minimum(d, _cy(Q, 1, (64.0, 0, 0.0), 9.0, 62.0, 80.0, 1.0))
    cav = [_cy(Q, 1, (82.0, 0, 0.0), 3.3, 57.0, 64.0), np.maximum(7.6 - r, np.abs(v - 51.0) - 1.2)]
    return np.maximum(d, -np.min(cav, 0))


def feed_ports(P):
    """Порты задней грани подкачивающего насоса (рис. 74): {номер: (центр торца бобышки, ось)}; P — система насоса."""
    q = P.r(); return {k: (q.p(U_FEED + DU_R + PORT_U, v, PORT_W), P.U) for k, v in PORT_V.items()}


def feed_f(Q):
    u, v, w = Q[:, 0], Q[:, 1], Q[:, 2]; r = np.hypot(v, w); wr = np.interp(w, *zip(*KW)); rp = {k: np.hypot(v - a, wr - PORT_W) for k, a in PORT_V.items()}
    d = SD.box(Q, (136.25, 0.0, 37.0), (14.25, 32.0, 83.0), 4.0)
    d = SD.smin(d, _cy(Q, 1, (136.0, 0, 0.0), 10.0, -40.0, -30.0, 1.5), 3.0)                    # бобышка всасывания
    d = SD.smin(d, np.maximum(rp["21"] - 13.0, 128.0 - u), 4.0); d = np.maximum(d, np.maximum(U_BODY - u, u - U_FEED))       # прилив порта 21
    for k in PORT_V:                                                                             # бобышки портов 19 и 21 на задней грани
        d = SD.smin(d, np.maximum(rp[k] - 11.5, np.maximum(140.0 - u, u - U_FEED - PORT_U)), 1.5)
    cav = [_cy(Q, 0, (0, 0, 0), 27.05, 130.0, U_FEED + 2.0), _cy(Q, 0, (0, 0, 0), 11.02, 121.0, 127.2), _cy(Q, 0, (0, 0, 0), 6.6, 121.0, 131.0),
           np.maximum(np.maximum(r - 24.5, 21.5 - r), u - 124.1), _cy(Q, 0, (0, 18.0, 112.0), 6.8, 121.0, 124.1),
           _cy(Q, 2, (136.0, 18.0, 0), 3.0, 20.0, 124.0), _cy(Q, 2, (136.0, 18.0, 0), 5.2, 109.0, 124.0), _cy(Q, 0, (0, 18.0, 112.0), 3.5, 121.0, 137.0),
           _cy(Q, 1, (136.0, 0, 95.0), 3.0, 6.0, 24.0), _cy(Q, 1, (136.0, 0, 95.0), 5.2, 21.0, 34.0),
           np.maximum(rp["19"] - 5.2, 141.0 - u), np.maximum(rp["21"] - 5.2, 141.0 - u), np.maximum(rp["19"] - 3.0, 133.0 - u),
           np.maximum(np.hypot(u - 136.0, wr - PORT_W) - 3.0, np.abs(v + 2.0) - 20.0),
           _cy(Q, 1, (136.0, 0, 0.0), 5.2, -42.0, -24.0),
           _cy(Q, 2, (136.0, -15.0, 0), 3.4, 104.0, 122.0), _cy(Q, 2, (136.0, 0.0, 0), 3.4, -48.0, -25.0),
           _cy(Q, 0, (0, 0.0, 100.0), 3.4, 121.0, U_FEED + 2.0)]
    cav += [_cy(Q, 0, (0, bv, bw), 3.4, 121.0, U_FEED + 2.0) for bv, bw in FB23]
    cav += [_cy(Q, 0, (0, bv, bw), 2.5, 137.0, U_FEED + 2.0) for bv, bw in FB17]
    cav += [_cy(Q, 0, (0, bv, bw), 1.6, 124.0, 131.0) for bv, bw in SCR7]
    return SD.smax(d, -np.min(cav, 0), 0.4)


def plate_f(Q, u0, u1, flip):
    """Торцевая пластина трохоидной пары: диск с двумя серповидными окнами (всасывание / нагнетание) и 4 отверстиями винтов."""
    v, w = Q[:, 1], Q[:, 2] - E_ROT * 0.5; r = np.hypot(v, w); th = np.arctan2(w, v * (-1.0 if flip else 1.0))
    d = _cy(Q, 0, (0, 0, 0), 26.9, u0, u1, 0.3)
    kid = np.maximum(np.abs(r - 10.5) - 2.2, np.abs(np.abs(th) - math.pi / 2) - 0.5 * math.pi * 0.55)   # два окна слева и справа
    kid = np.maximum(kid, -np.abs(v) + 2.5)
    cav = [_cy(Q, 0, (0, 0, 0), 6.6, u0 - 1, u1 + 1), kid] + [_cy(Q, 0, (0, bv, bw), 2.2, u0 - 1, u1 + 1) for bv, bw in SCR7]
    return np.maximum(d, -np.min(cav, 0))


def case_f(Q):
    d = _cy(Q, 0, (0, 0, 0), 26.9, 134.05, 146.0, 0.3)
    cav = [_cy(Q, 0, (0, 0.0, E_ROT), 17.6, 133.0, 147.0)] + [_cy(Q, 0, (0, bv, bw), 2.2, 133.0, 147.0) for bv, bw in SCR7]
    return np.maximum(d, -np.min(cav, 0))


def feedcover_f(Q):
    u, v, w = Q[:, 0], Q[:, 1], Q[:, 2]; r = np.hypot(v, w)
    f2 = r - 31.0
    for bv, bw in FB17:
        f2 = SD.smin(f2, np.hypot(v - bv, w - bw) - 7.0, 3.0)
    d = np.maximum(f2, np.abs(u - (U_FEED + 4.0)) - 4.0)                                         # плоская плита 8 мм с ушками
    for k in range(6):                                                                           # рёбра жёсткости
        a = math.pi * k / 6
        t = v * math.cos(a) + w * math.sin(a); n = -v * math.sin(a) + w * math.cos(a)
        rib = np.maximum(np.maximum(np.abs(n) - 1.5, np.abs(t) - 28.0), np.maximum(U_FEED + 6.0 - u, u - (U_FEED + 11.0)))
        d = SD.smin(d, rib, 1.5)
    d = np.maximum(d, U_FEED - u)
    cav = [_cy(Q, 0, (0, 0, 0), 27.0, U_FEED - 2.0, U_FEED + 4.0), np.maximum(np.maximum(r - 30.4, 28.0 - r), u - (U_FEED + 1.8))]
    cav += [_cy(Q, 0, (0, bv, bw), 3.4, U_FEED - 2.0, U_FEED + 14.0) for bv, bw in FB17]
    return np.maximum(d, -np.min(cav, 0))


# ------------------------------ сборка ------------------------------
def build(coll, M, key, F, L, rot):
    """Насос в сборе на плоскости фланца привода u = 0 (a = L). Возвращает PF."""
    P = PF(F, L, rot); U, V, W = P.U, P.V, P.W
    PB = PB_VW
    HW._fig(FIG_B[key])
    ob = lambda tag, pn, bm, mat="steel", rho=RHO_ST: _obj(coll, M, "fuel_pump_" + tag, pn, bm, mat, rho)
    # ---- корпус, крышка подшипника, прокладка, уплотнения
    ob("housing", PN_B[key][0], P.mesh((-1, -76, -76), (U_BODY + 1, 76, W_TOP + 1), 0.9, lambda Q, ur: housing_f(Q, PB, ur), True), "steel_light", RHO_AL)
    ob("cover", "ND094104-0160", P.mesh((-17, -41, -41), (16, 41, 41), 0.8, cover_f), "steel_light", RHO_AL)
    bm = bmesh.new(); _plate(bm, P.p, -0.5, 0.0, [(38.8 * math.cos(2 * math.pi * k / 72), 38.8 * math.sin(2 * math.pi * k / 72)) for k in range(72)], [((0.0, 0.0), 29.5)] + [(b, 3.4) for b in COVB])
    ob("shim_cover", "ND094095-0370 (T = 0,5)", bm, "bronze", RHO_ST)
    bm = bmesh.new(); _ring(bm, P.p(0), U, 8.6, 15.0, -15.5, -9.5); ob("seal", "ND949150-3200", bm, "rubber", RHO_RB)
    bm = bmesh.new(); _torus(bm, P.p(0.65), U, 27.5, 1.1); ob("oring_cover", "ND094086-0150", bm, "rubber", RHO_RB)
    bm = bmesh.new(); _torus(bm, P.p(1.25), U, 52.0, 1.15); ob("oring_flange", "ND094086-0210", bm, "rubber", RHO_RB)
    for bv, bw in COVB:
        bm = bmesh.new(); FST.ring_washer(bm, P.p(-9.7, bv, bw), U, 0.0032, 0.006, 0.0012); ob("washer_cover", "ND094092-0010", bm, "zinc")
        bm = bmesh.new(); _cap_screw(bm, P.p(-9.7, bv, bw), -U, 6.0, 20.0); ob("bolt_cover", "ND949044-3320", bm, "zinc")
    # ---- кулачковый вал: резьба, конус, шейки, два кулачка по 3 выступа, импульсный диск датчика G, хвостовик привода подкачивающего насоса
    def pulsar(th):
        a = math.degrees(th) % 360.0
        return 21.0 if any(abs((a - x + 180.0) % 360.0 - 180.0) < 6.0 for x in (0.0, 120.0, 240.0, 40.0)) else 25.0
    c0, c1 = (lambda th: cam_r(th, 0)), (lambda th: cam_r(th, 1))
    slot = lambda th: 4.85 if (abs(6.0 * math.cos(th)) < 1.5 and math.sin(th) > 0) else 6.0        # шпоночный паз привода подкачивающего насоса
    st = [(-52.0, 5.2), (-51.0, 5.9), (-41.0, 5.9), (-41.0, 6.5), (-19.0, 8.4), (-18.0, 8.5), (16.0, 8.5), (16.0, 12.0)]
    for u0, u1, rr in ((U_EL[0] + DU_EL[0] - 11.0, U_EL[0] + DU_EL[0] + 11.0, c0), (81.5, 91.5, pulsar), (U_EL[1] + DU_EL[1] - 11.0, U_EL[1] + DU_EL[1] + 11.0, c1)):
        st += [(u0, 12.0), (u0, rr), (u1, rr), (u1, 12.0)]
    st += [(u + DU_R, r) for u, r in ((106.0, 12.0), (106.0, 8.5), (118.0, 8.5), (118.0, 6.0), (134.9, 6.0), (135.0, slot), (145.0, slot), (145.1, 6.0), (148.5, 6.0), (149.0, 5.5))]
    bm = bmesh.new(); _loft(bm, P.r(), st); ob("camshaft", PN_B[key][1], bm, "steel")
    for t0, cup0 in ((4.0, 3.5), (106.0, 107.6)):
        B0 = P.r().p(DU_R if t0 > 50 else 0.0); bm = bmesh.new(); _ring(bm, B0, U, 8.52, 12.3, t0, t0 + 12.0); _ring(bm, B0, U, 18.2, 19.98, cup0, cup0 + 11.0)
        for k in range(14):
            a = 2 * math.pi * k / 14
            _rev(bm, P.p(t0 + 6.0, 15.25 * math.cos(a), 15.25 * math.sin(a)), U, [(0, -4.5), (2.85, -4.5), (2.85, 4.5), (0, 4.5)], 12)
        ob("bearing", "ND949101-0250", bm, "steel")
    bm = bmesh.new(); _ring(bm, P.r().p(DU_R), U, 15.0, 19.6, 118.62, 119.15, 0.1); ob("shim_bearing", "ND094093-0100 (T = 0,6)", bm, "bronze")
    bm = bmesh.new(); _ring(bm, P.r().p(DU_R), U, 6.05, 8.0, 118.1, 120.0); ob("ring", "ND090207-0100", bm, "steel")
    bm = bmesh.new(); _torus(bm, P.p(123.0, 18.0, 112.0), U, 5.6, 1.0, 24); ob("oring_gallery", "ND094086-0160", bm, "rubber", RHO_RB)
    bm = bmesh.new(); _torus(bm, P.p(123.0), U, 23.0, 1.0); ob("oring_feed", "ND094086-0170", bm, "rubber", RHO_RB)
    # ---- плунжерные секции
    e = P.d(0.0, math.cos(DV_TILT), math.sin(DV_TILT))
    P0 = P
    for k, ue in enumerate(U_EL):
        P = P0.el(k); wc = roller_w(k); C = P.p(ue, 0, wc)
        bm = P.mesh((ue - 17, -17, wc - 8), (ue + 17, 17, wc + 30), 0.4, lambda Q, ue=ue, wc=wc: tappet_f(Q, ue, wc))
        _rev(bm, C, U, [(0, -15.0), (3.5, -15.0), (3.5, -8.0), (R_ROLL, -8.0), (R_ROLL, 8.0), (3.5, 8.0), (3.5, 15.0), (0, 15.0)], 40)   # ролик на оси
        ob("tappet", "ND094170-0110", bm, "steel")
        bm = bmesh.new(); _rev(bm, C, W, [(0, 17.05), (6.0, 17.05), (6.0, 20.0), (3.5, 20.0), (3.5, 26.0), (R_PL, 28.0), (R_PL, 128.0 + DW_T - roller_w(1)), (0, 128.0 + DW_T - roller_w(1))], 32)
        ob("plunger", "(плунжер, в сборе ND094040-0380)", bm, "steel")
        bm = bmesh.new(); _ring(bm, C, W, 3.7, 12.5, 20.05, 23.0); ob("spring_seat_lower", "ND094165-0031", bm, "steel")
        bm = bmesh.new(); _helix(bm, P.p(ue, 0, wc + 23.0), W, 0.0106, 0.0015, (96.0 + DW_T - wc - 23.0) / 1000.0, 9.0); ob("plunger_spring", "ND094164-0030", bm, "steel")
        bm = bmesh.new(); _ring(bm, P.p(ue, 0, 96.0), W, 9.2, 15.5, 0.0, 3.95); ob("spring_seat_upper", "ND094162-0031", bm, "steel")
        ob("element", "ND094040-0380", P.mesh((ue - 30, -30, 77), (ue + 30, 46, 160), 0.45, lambda Q, ue=ue: element_f(Q, ue)), "steel")
        for wg in (106.0, 116.0):
            bm = bmesh.new(); _torus(bm, P.p(ue, 0, wg), W, 15.3, 0.72); ob("oring_element", "ND094086-0100", bm, "rubber", RHO_RB)
        bm = bmesh.new()
        t0 = P.fw(0.0, 158.0)[1]; Z = P.r().p(ue + DU_EL[k]); _rev(bm, Z, W, [(0, t0 - 7.5), (8.9, t0 - 7.5), (8.9, t0 + 0.05), (21.5, t0 + 0.05), (21.5, t0 + 3.0), (0, t0 + 3.0)], 40)       # клапан PCV: накатная гайка, колпак, разъём (рис. 73, 89)
        _knurl(bm, Z, W, 21.6, 23.0, t0 + 3.05, t0 + 17.0); _rev(bm, Z, W, [(0, t0 + 17.05), (17.0, t0 + 17.05), (17.0, t0 + 25.0), (13.5, t0 + 30.0), (0, t0 + 30.0)], 40)
        _rev(bm, Z, W, [(0, t0 + 30.05), (8.5, t0 + 30.05), (8.5, W_PCV - 1.0), (7.5, W_PCV), (0, W_PCV)], 24)
        ob("pcv", "(клапан PCV, в сборе ND094040-0380)", bm, "zinc")
        A = P.p(ue, 0, DV_W)
        bm = bmesh.new(); _ring(bm, A, e, 1.0, 4.4, 14.0, 20.5); ob("delivery_valve", "ND094140-0040", bm, "steel")
        bm = bmesh.new(); _helix(bm, A + e * 0.0206, e, 0.0026, 0.0005, 0.0068, 5.0, 8, 14)
        _rev(bm, A, e, [(2.0, 27.5), (5.9, 27.5), (5.9, 40.2), (7.0, 40.2), (7.0, DV_TIP), (2.0, DV_TIP)], 32, True)
        _rev(bm, A, e, [(7.05, 43.0), (11.0, 43.0), (11.0, 56.0), (7.05, 56.0)], 6, True)
        ob("delivery_holder", "(держатель нагнетательного клапана, в сборе ND094040-0380)", bm, "zinc")
        bm = bmesh.new(); _torus(bm, A + e * 0.0412, e, 8.3, 1.1, 24); ob("oring_delivery", "ND094086-0090", bm, "rubber", RHO_RB)
        for sg in (1.0, -1.0):
            ps = P.p(ue + sg * STUD, sg * STUD, 110.0)
            bm = bmesh.new(); FST.stud(bm, ps, W, 0.008, 0.032); ob("stud", "(шпилька M8, в сборе " + PN_B[key][0] + ")", bm, "zinc")
            bm = bmesh.new(); FST.ring_washer(bm, ps + W * 0.022, W, 0.0042, 0.008, 0.0015); ob("washer_element", "ND949013-5880", bm, "zinc")
            bm = bmesh.new(); FST.nut(bm, ps + W * 0.0235, W, 0.008); ob("nut_element", "ND92156-08081", bm, "zinc")
    P = P0
    # ---- датчик G с прокладкой, шайбой и болтом
    S0 = P.p(64.0, 0, 0)
    ob("g_sensor", "ND949979-1300", P.mesh((47, 27, -16), (91, 81, 16), 0.5, sensor_f), "plastic" if "plastic" in M else "zinc")
    bm = bmesh.new(); _torus(bm, S0 + V * 0.051, V, 8.3, 0.7, 24); ob("oring_sensor", "ND949140-6310", bm, "rubber", RHO_RB)
    def shim_r(t):
        x = 18.0 * math.sin(t)
        return max(13.5, 18.0 * math.cos(t) + math.sqrt(49.0 - x * x)) if (abs(x) < 7.0 and math.cos(t) > 0) else 13.5
    outl = [(shim_r(2 * math.pi * k / 96) * math.cos(2 * math.pi * k / 96), shim_r(2 * math.pi * k / 96) * math.sin(2 * math.pi * k / 96)) for k in range(96)]
    bm = bmesh.new(); _plate(bm, lambda t, a, b: P.p(64.0 + a, t, b), 58.03, 58.47, outl, [((0.0, 0.0), 9.1), ((18.0, 0.0), 3.3)]); ob("shim_sensor", "ND094096-0080 (T = 0,4)", bm, "bronze")
    bm = bmesh.new(); FST.ring_washer(bm, P.p(82.0, 62.5, 0), V, 0.0032, 0.006, 0.0012); ob("washer_sensor", "ND90200-06081", bm, "zinc")
    bm = bmesh.new(); FST.bolt(bm, P.p(82.0, 63.7, 0), V, 0.006, 0.016); ob("bolt_sensor", "ND90107-06161", bm, "zinc")
    # ---- пробка 33, перепускной клапан 27, винт 35, винты-банджо подвода 29 / 31 (рис. 76: детали насоса; 20.12.2026 было «в группе
    # трубопроводов», не построены — бобышки грани +V стояли пустыми). Выноски рис. 76 (крупно): клапан 27 с ТРЕМЯ шайбами 28 — в передней наружной бобышке, винт 29 с двумя — на внутренней
    # грани, винт 31 с двумя шайбами 30 — в задней наружной (до 23.12.2026 клапан 27 и винт 29 стояли наоборот). Три шайбы — под проставку 24 6151-51-8490 (рис. 90 / 93) и ухо трубки 15 / 16
    bm = bmesh.new(); FST.ring_washer(bm, P.p(64.0, -52.0, 0), -V, 0.0052, 0.009, 0.0015); ob("washer_plug", "ND949018-0350", bm, "bronze", RHO_CU)
    bm = bmesh.new(); FST.hex_plug(bm, P.p(64.0, -41.5, 0), -V, 0.00667, 0.020); ob("plug", "ND090317-0480", bm, "zinc")
    for uu, n_v, stack, tag, pn_s, pn_w, d, ri, ro, tw in ((30.0, V, (36.0, 50.5, 65.0), "overflow_valve", "ND090310-0500", "ND090222-0070", 0.012, 0.0062, 0.0100, "washer_overflow"),
                                                           (100.0, -V, (36.0, 50.5), "screw_banjo", "ND949180-0310", "ND090222-0070", 0.012, 0.0062, 0.0100, "washer_screw"),
                                                           (100.0, V, (36.0, 50.5), "screw_banjo", "ND949180-0060", "ND090222-0120", 0.010, 0.0052, 0.0095, "washer_screw")):
        sv = 1.0 if n_v is V else -1.0
        for vw in stack:
            bm = bmesh.new(); FST.ring_washer(bm, P.p(uu, sv * vw, 112.0), n_v, ri, ro, 0.0015); ob(tw, pn_w, bm, "bronze", RHO_CU)
        g = stack[-1] + 1.5; bm = bmesh.new(); FST.bolt(bm, P.p(uu, sv * g, 112.0), n_v, d, (g - 17.0) / 1000.0); ob(tag, pn_s, bm, "zinc")
    bm = bmesh.new(); FST.ring_washer(bm, P.p(30.0, -36.0, 112.0), -V, 0.0042, 0.008, 0.0015); ob("washer_bleed", "ND949010-3020", bm, "bronze", RHO_CU)
    bm = bmesh.new(); FST.bolt(bm, P.p(30.0, -37.5, 112.0), -V, 0.008, 0.014); ob("screw_bleed", "ND090244-0010", bm, "zinc")
    # ---- подкачивающий насос (трохоидный) на заднем торце
    HW._fig(FIG_F[key])
    ob("feed_housing", "ND094210-0090", P.mesh((U_BODY - 1, -42, -47), (U_FEED + PORT_U + 1, 47, 121), 0.6, feed_f), "steel_light", RHO_AL)
    ob("feed_plate_a", "ND094241-0040", P.mesh((129, -28, -28), (135, 28, 28), 0.5, lambda Q: plate_f(Q, 130.1, 134.0, False)), "steel")
    ob("feed_case", "ND094231-0060", P.mesh((133, -28, -28), (147, 28, 28), 0.5, case_f), "steel")
    ob("feed_plate_b", "ND094244-0040", P.mesh((145, -28, -28), (151, 28, 28), 0.5, lambda Q: plate_f(Q, 146.05, 150.0, True)), "steel")
    ro = lambda th: 10.15 + E_ROT * math.cos(5 * (th + math.pi / 2)); ri = _trochoid(ro, E_ROT, 4, 0.05)      # лепестки внутреннего 7,1…10,1 (высота 2e); было 7,1…12,9 — роторы входили друг в друга на 5,8 мм
    bm = bmesh.new(); _loft(bm, P, [(134.1, ri), (145.95, ri)], 160, inner=lambda th: 7.9 if (abs(6.02 * math.cos(th)) < 1.56 and math.sin(th) > 0) else 6.02)
    ob("feed_rotor", "ND094230-0080", bm, "steel")                       # 23.12.2026: пара разделена — наружный ротор крутится вокруг своей оси (4/5 оборотов), одной деталью он бил в корпус на 1,15 мм
    bm = bmesh.new(); _loft(bm, P, [(134.1, 17.5), (145.95, 17.5)], 160, inner=ro, c=(0.0, E_ROT)); ob("feed_rotor_outer", "(наружный ротор, в сборе ND094230-0080)", bm, "steel")
    bm = bmesh.new(); _box(bm, P, (140.0, 0.0, 6.35), (4.9, 1.45, 1.45)); ob("feed_key", "ND094205-0060", bm, "steel")
    bm = bmesh.new(); _ring(bm, P.r().p(DU_R), U, 6.05, 11.0, 122.3, 127.0); ob("feed_seal", "ND094087-0050", bm, "rubber", RHO_RB)
    ob("feed_cover", "ND094251-0050", P.mesh((U_FEED - 1, -34, -34), (U_FEED + 12, 34, 34), 0.7, feedcover_f), "steel_light", RHO_AL)
    bm = bmesh.new(); _torus(bm, P.p(U_FEED + 0.9), U, 29.2, 0.85); ob("feed_oring", "ND094086-0200", bm, "rubber", RHO_RB)
    for bv, bw in SCR7:
        bm = bmesh.new(); _cap_screw(bm, P.p(150.0, bv, bw), U, 4.0, 22.0); ob("feed_screw", "ND094082-0040", bm, "zinc")
    for bv, bw in FB17:
        bm = bmesh.new(); _cap_screw(bm, P.p(U_FEED + 8.05, bv, bw), U, 6.0, 20.0); ob("feed_bolt_cover", "ND949044-3320", bm, "zinc")
    for bv, bw in FB23:
        bm = bmesh.new(); _cap_screw(bm, P.p(U_FEED, bv, bw), U, 6.0, 40.0); ob("feed_bolt_socket", "ND096449-0070", bm, "zinc")
    bm = bmesh.new(); _cap_screw(bm, P.p(U_FEED, 0.0, 100.0), U, 6.0, 40.0); ob("feed_bolt", "ND949044-3320", bm, "zinc")
    # обратные клапаны (2): вертикальный в нагнетательном канале и горизонтальный
    for p0, ax, v0 in ((P.p(136.0, 18.0, 96.0), W, 0.0), (P.p(136.0, 0, 95.0), V, 8.0)):
        bm = bmesh.new(); _rev(bm, p0, ax, [(0, v0), (2.8, v0), (2.8, v0 + 2.0), (1.6, v0 + 2.5), (1.6, v0 + 7.0), (0, v0 + 7.0)], 20); ob("feed_check_valve", "ND092121-0011", bm, "steel")
        bm = bmesh.new(); _helix(bm, Vector(p0) + ax * ((v0 + 7.1) / 1000.0), ax, 0.0022, 0.0004, 0.0060, 5.0, 8, 14); ob("feed_check_spring", "ND092124-0010", bm, "steel")
    bm = bmesh.new(); FST.ring_washer(bm, P.p(136.0, 18.0, 120.0), W, 0.0062, 0.010, 0.0015); ob("feed_gasket", "ND092125-0010", bm, "bronze", RHO_CU)
    bm = bmesh.new(); FST.hex_plug(bm, P.p(136.0, 18.0, 110.5), W, 0.008, 0.0183); ob("feed_chamber_plug", "ND092126-0010", bm, "zinc")
    bm = bmesh.new(); FST.ring_washer(bm, P.p(136.0, 32.0, 95.0), V, 0.0062, 0.010, 0.0015); ob("feed_gasket", "ND092125-0010", bm, "bronze", RHO_CU)
    bm = bmesh.new(); FST.hex_plug(bm, P.p(136.0, 22.5, 95.0), V, 0.008, 0.0183); ob("feed_chamber_plug", "ND092126-0010", bm, "zinc")
    # рис. 74 поз. 18–21: клапан перелива 19 (шайба, ухо перемычки, шайба, ухо трубки, шайба) и винт 21 с сеткой 20 (шайба, ухо перемычки, две шайбы)
    fp = feed_ports(P); mm = lambda b, t: b + U * (t / 1000.0)
    for k, tt in (("19", (0.0, T_W + T_LINK, 2 * T_W + T_LINK + T_EYE)), ("21", (0.0, T_W + T_LINK, 2 * T_W + T_LINK))):
        for t in tt:
            bm = bmesh.new(); FST.ring_washer(bm, mm(fp[k][0], t + 0.01), U, 0.0062, 0.010, 0.00148); ob("feed_washer", "ND090222-0070", bm, "bronze", RHO_CU)
    g = 3 * T_W + T_LINK + T_EYE; bm = bmesh.new(); FST.bolt(bm, mm(fp["19"][0], g), U, 0.012, (g + 16.0) / 1000.0); ob("feed_overflow_valve", "ND090310-0490", bm, "zinc")
    g = 3 * T_W + T_LINK; b0 = fp["21"][0]; bm = bmesh.new(); _rev(bm, b0, U, [(3.3, -1.98), (5.98, -1.98), (5.98, g + 0.1), (3.3, g + 0.1)], 32, True); FST.threaded_sleeve(bm, mm(b0, -2.0), -U, 0.014, 0.012, 0.0015, 0.0033, external=True, n=24)
    FST.hex_body(bm, mm(b0, g + 0.12), U, 0.012, 0.009); _rev(bm, mm(b0, g + 9.14), U, [(0, 0), (7.6, 0), (7.6, 3.0), (5.0, 6.0), (0, 6.0)], 32); ob("feed_screw_banjo", "ND092223-0042", bm, "zinc")
    bm = bmesh.new(); _rev(bm, mm(b0, -17.4), U, [(0, 0), (4.4, 0), (4.4, 1.2), (3.0, 1.35), (3.0, 5.0), (2.0, 6.0), (2.6, 6.5), (2.6, 24.0), (2.0, 24.5), (1.4, 26.0), (1.4, 29.0), (0, 29.0)], 28); ob("feed_filter", "ND092220-0040", bm, "bronze", RHO_CU)
    bm = bmesh.new(); FST.ring_washer(bm, P.p(136.0, -15.0, 120.0), W, 0.0042, 0.008, 0.0015); ob("feed_plug_washer", "ND949018-1500", bm, "bronze", RHO_CU)
    bm = bmesh.new(); FST.hex_plug(bm, P.p(136.0, -15.0, 109.5), W, 0.00533, 0.020); ob("feed_plug", "ND090317-0060", bm, "zinc")
    bm = bmesh.new(); FST.ring_washer(bm, P.p(136.0, 0.0, -46.0), -W, 0.0042, 0.008, 0.0015); ob("feed_plug_washer", "ND949018-1500", bm, "bronze", RHO_CU)
    bm = bmesh.new(); FST.hex_plug(bm, P.p(136.0, 0.0, -35.5), -W, 0.00533, 0.020); ob("feed_plug", "ND090317-0060", bm, "zinc")
    return P
