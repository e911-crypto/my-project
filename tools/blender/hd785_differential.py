# -*- coding: utf-8 -*-
"""Дифференциал заднего моста HD785-7 — F3500-011001 (картер дифференциала), 011002 (ведущая шестерня, стакан, муфта,
ведомая шестерня), 011003 (корпус дифференциала, крестовина, сателлиты, полуосевые шестерни). Реальная сборка, не «упаковка».

ИСТОЧНИКИ
  [С] Field Assembly Manual GEN00119-01 (docs/reference/hd785_manual/HD785-7_field_assembly_GEN00119-01.pdf), процесс 0190
      «Installation of drive shaft» — вид носка дифференциала на машине: выпуклый картер, фланец стакана, муфта-вилка.
  [М] Shop Manual, стр. 152 (SRU05909-00), разрез 9JY03186 (вид сверху: слева — перед машины, вертикаль — ось моста):
      ведущая коническая 14 з., ведомая 47 з. (3,357), полуосевая 24 з., сателлит 20 з.; шейка муфты под манжету Ø150;
      упорная шайба полуосевой шестерни 9 мм; моменты: болты стакана 490–607 Нм, болты ведомой шестерни 824–1030 Нм,
      болты корпуса дифференциала 578–745 Нм; масло T030 137 л; масса дифференциала 1127 кг.
  [К] LinkOne F3500-011001/002/003 (рис. 298–300): состав, номера, количество, порядок деталей.
  Масштаб разреза: шейка муфты Ø150 = 140 пикс. → 1,07 мм/пикс. Все размеры — замер по разрезу (± 10 мм), кроме
  указанных в мануале. Размеры крепежа — по номеру Komatsu (01010-6DDLL: болт М DD × LL).

КИНЕМАТИКА И СИЛОВОЙ ПОТОК
  карданный вал → муфта 561-22-71231 (шлицы) → ведущая шестерня (14 з., ось Z) на двух конических подшипниках в стакане
  561-22-71352 → ведомая шестерня (47 з., ось моста X), 32 болта М24 → корпус дифференциала (две половины, 12 болтов М24)
  → крестовина 561-22-61410 → 4 сателлита (20 з.) → 2 полуосевые шестерни 561-22-71430 (24 з.) → валы 561-22-72410.
  Корпус дифференциала вращается на двух конических подшипниках 561-22-61960 в опорах картера (крышки на 8 болтах М30),
  натяг и боковой зазор — гайками 585-22-21140 (стопоры 561-22-61150). Упорный винт 561-22-73510 — за ведомой шестернёй.
  Картер дифференциала крепится к картеру моста 24 болтами М24 (O-ring 581-22-21750, 2 штифта).

ЗУБЬЯ: конические шестерни построены в сферических координатах (вершина конусов — пересечение осей). Главная пара —
  спиральная (угол спирали 35° — ОЦЕНКА), внешнее конусное расстояние 365 мм, внешний модуль 14,9 мм; дифференциал —
  прямозубый, конусное расстояние 156 мм, модуль 10 мм (ОЦЕНКА по разрезу). Профиль зуба упрощённый (8 точек),
  боковой зазор модели больше паспортного (0,41–0,56 мм).

ОЦЕНКА / НЕТ ДАННЫХ
  – сторона ведомой шестерни (левый борт, +x) — по разрезу в предположении вида сверху;
  – форма опор картера (сплошные стойки), окна и рёбра корпуса дифференциала и стакана — упрощены: на рис. 298/300 литьё
    с окнами и рёбрами, размеров нет;
  – два набора прокладок 011002 (11 + 7 шт., 8,05 мм) поставлены одним пакетом под фланец стакана;
  – положение упорного винта 561-22-73510 (прилив на крышке опоры со стороны ведомой шестерни, 45°) — по рис. 298/300 и разрезу;
  – шлицы полуосевых шестерён — гладкие посадки; муфта 561-22-71231 и конец вала-шестерни — по разрезу 9JY03186 (hd785_couplings), прочие
    детали дифференциала — в масштабе 1,07 мм/пикс., который на 7…8 % мельче масштаба по шейке Ø150 (долг, drive_shafts.md).
"""
import math
import bmesh
import bpy
from mathutils import Vector

import hd785_frame as HF
from hd785_frame import _rev, _tube, _cyl, _bolt, _washer, _prism_zy, _circ, _obj
from hd785_final_drive import _union, _oring
import hd785_rear_brake as HRB

STEEL, RUBBER = 7850.0, 1150.0
TINY = HF.TINY
F1, F2, F3 = "F3500-011001", "F3500-011002", "F3500-011003"
FIGS = (F1, F2, F3)
X, Y, Z = Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0)), Vector((0.0, 0.0, 1.0))
O = Vector((0.0, 0.0, 0.0))

# ---- главная пара ----
N_P, N_G = 14, 47
D_P = math.atan2(N_P, N_G)                 # угол делительного конуса ведущей 16,59°
D_G = math.pi / 2 - D_P
S_OUT, S_IN = 0.365, 0.255                 # конусное расстояние: внешнее / внутреннее
ADD_M, DED_M = 0.0408, 0.0490              # угловые высоты головки / ножки (m = 14,9 мм)
TANB = math.tan(math.radians(35.0))        # спираль
# ---- дифференциал ----
N_S, N_PL = 24, 20
D_S = math.atan2(N_S, N_PL)                # полуосевая 50,19°
D_PL = math.pi / 2 - D_S
A_OUT, A_IN = 0.156, 0.112
ADD_D, DED_D = 0.064, 0.077
# ---- станции по оси ведущей шестерни (z) ----
Z_FL0, Z_FL1 = 0.240, 0.270                # фланец картера дифференциала (z 0,240 — плоскость картера моста)
DOWEL_A = (math.radians(3.0), math.radians(183.0))   # штифты фланца: между болтами, не на ребре сетки торца
R_FB, N_FB = 0.420, 24                     # болты М24×65 к картеру моста
R_OPEN = 0.385                             # расточка картера моста под буртик
Z_NOSE = 0.57595                           # торец горловины (под пакет прокладок 8,05 мм)
R_NB = 0.1748                              # расточка горловины под стакан
R_CB, N_CB = 0.202, 16                     # болты М20×80 стакана
# ---- муфта 561-22-71231 (docs/measure/drive_shafts.md, «Муфты») ----
Z_PAD = 0.845                              # площадки под чашки крестовины = привалочная плоскость заднего вала (hd785_shafts.Z_PIN)
Z_HUB = 0.6103                             # задний торец ступицы — у внутреннего кольца подшипника 561-22-71821 (по разрезу 9JY03186 — 236,8 мм от площадок, в модели 234,7)
Z_SPL1 = Z_PAD - 0.0988                    # передний торец вала-шестерни (зазор 1,6 мм до держателя — натяг подшипников)
# ---- опоры корпуса дифференциала ----
X_PD0, X_PD1 = 0.232, 0.335                # стойка / крышка по оси моста
R_BRG = 0.135                              # наружный Ø подшипника 561-22-61960 = 270
CAP_BX = (0.258, 0.312)                    # болты М30×80 крышки (x)
CAP_BY = 0.180
# ---- корпус дифференциала ----
R_RB, N_RB = 0.273, 32                     # болты М24×75 ведомой шестерни
R_HB, N_HB = 0.207, 12                     # болты М24×55 половин корпуса
X_FLG0, X_FLG1 = 0.185, 0.207              # фланец корпуса под ведомую шестерню
# упорный винт: остриё у тыльной стороны ведомой шестерни, ось под 45° в плоскости x–z
SCR_T = Vector((0.1962, 0.0, -0.315))
SCR_D = Vector((1.0, 0.0, -1.0)).normalized()
SCR_L = 0.170                              # длина винта (было 0,125: контргайка оказывалась в стенке картера) — ОЦЕНКА
SCR_BOSS = (0.044, 0.126, 0.045)           # бобышка стенки картера моста под винт: от и до вдоль оси винта от SCR_T, радиус — ОЦЕНКА


def E(a):
    return Vector((0.0, math.sin(a), math.cos(a)))


def _rz(bm, prof, seg=96):
    """Тело вращения вокруг оси ведущей шестерни (Z): prof — замкнутый контур [(z, r)]."""
    _rev(bm, O, Z, [(max(r, TINY), z) for z, r in prof], seg)


def _rx(bm, prof, seg=96):
    """Тело вращения вокруг оси моста (всегда ось +X — одинаковая фаза сетки у сопрягаемых деталей): [(x, r)]."""
    _rev(bm, O, X, [(max(r, TINY), x) for x, r in prof], seg)


def _scyl(bm, base, a, r, L, seg):
    """Сплошной цилиндр (торцы — многоугольники, без осевого канала) — та же фаза сетки, что у hd785_frame._rev."""
    a, base = Vector(a).normalized(), Vector(base)
    u, v = HF._perp(a)
    e = [u * math.cos(2 * math.pi * j / seg) + v * math.sin(2 * math.pi * j / seg) for j in range(seg)]
    r0 = [bm.verts.new(HF._bl(base + q * r)) for q in e]
    r1 = [bm.verts.new(HF._bl(base + q * r + a * L)) for q in e]
    for j in range(seg):
        k = (j + 1) % seg
        bm.faces.new((r0[j], r0[k], r1[k], r1[j]))
    bm.faces.new(r0[::-1])
    bm.faces.new(r1)


def _cut(o, cutters):
    """Булево вычитание цилиндров [(точка, ось, r, длина, сегментов)] — сплошными телами (в глухих отверстиях не остаётся игл)."""
    bm = bmesh.new()
    for base, a, r, L, seg in cutters:
        _scyl(bm, base, a, r, L, seg)
    return HRB._bool(o, bm, "DIFFERENCE")


def _prism(bm, o, eu, ev, ew, poly, h, holes=()):
    """Многоугольник [(u, v)] с отверстиями в плоскости (o; eu, ev), выдавленный вдоль ew на h."""
    from mathutils.geometry import tessellate_polygon
    o, eu, ev, ew = Vector(o), Vector(eu), Vector(ev), Vector(ew)
    rings = [list(poly)] + [list(q) for q in holes]
    pts = [p for r in rings for p in r]
    tris = tessellate_polygon([[Vector((p[0], p[1], 0.0)) for p in r] for r in rings])
    va = [bm.verts.new(HF._bl(o + eu * p[0] + ev * p[1])) for p in pts]
    vb = [bm.verts.new(HF._bl(o + eu * p[0] + ev * p[1] + ew * h)) for p in pts]
    for i, j, k in tris:
        bm.faces.new((va[i], va[j], va[k]))
        bm.faces.new((vb[k], vb[j], vb[i]))
    st = 0
    for r in rings:
        m = len(r)
        for i in range(m):
            j = (i + 1) % m
            bm.faces.new((va[st + i], va[st + j], vb[st + j], vb[st + i]))
        st += m


def _bevel(bm, a, u, v, N, delta, add, ded, back, s0, s1, phase, tanb=0.0, J=1):
    """Зубчатый венец конической шестерни: вершина конусов в начале координат, ось a, отсчёт угла от u к v.
    Сечения — на сферах радиуса s (s0…s1); зуб: вершина на угле delta + add, впадина delta − ded, тыльная сторона —
    конус back. phase — угол центра зуба на внешнем торце; tanb — тангенс угла спирали (0 — прямой зуб)."""
    a, u, v = Vector(a), Vector(u), Vector(v)
    tip, root = delta + add, delta - ded
    pitch = 2 * math.pi / N
    prof = [(tip - (tip - root) * f, pitch * (0.11 + 0.17 * f ** 0.8)) for f in (1.0, 0.55, 0.2, 0.0)]
    seq = [(d_, -h) for d_, h in prof] + [(d_, h) for d_, h in prof[::-1]]

    def loops(s):
        psi = tanb * math.log(s / s1) / math.sin(delta) if tanb else 0.0
        tl, bl = [], []
        for k in range(N):
            c = phase + k * pitch + psi
            for dl, h in seq:
                e = u * math.cos(c + h) + v * math.sin(c + h)
                tl.append(bm.verts.new(HF._bl((a * math.cos(dl) + e * math.sin(dl)) * s)))
                bl.append(bm.verts.new(HF._bl((a * math.cos(back) + e * math.sin(back)) * s)))
        return tl, bl
    L = [loops(s0 + (s1 - s0) * j / J) for j in range(J + 1)]
    n = 8 * N
    for j in range(J):
        (t0, b0), (t1, b1) = L[j], L[j + 1]
        for i in range(n):
            k = (i + 1) % n
            bm.faces.new((t0[i], t0[k], t1[k], t1[i]))
            bm.faces.new((b0[i], b1[i], b1[k], b0[k]))
    for t, b in (L[0], L[-1]):
        for i in range(n):
            k = (i + 1) % n
            bm.faces.new((t[i], b[i], b[k], t[k]))


def _taper(bm, a, t0, t1, r_in, r_out, n, big_at_t1):
    """Конический роликоподшипник одним объектом (кольца + n роликов) на оси a через начало координат, от t0 до t1."""
    a = Vector(a)
    w, t = t1 - t0, r_out - r_in
    ra, rb = r_in + 0.30 * t, r_in + 0.52 * t
    ca, cb = r_in + 0.58 * t, r_in + 0.80 * t
    xa, xb = (t0, t1) if big_at_t1 else (t1, t0)
    d = 1 if xb > xa else -1
    w = abs(w)
    cup = [(xa, ca), (xb, cb), (xb, r_out), (xa, r_out)]
    cone = [(xa, r_in), (xa, ra + 0.004), (xa + d * 0.10 * w, ra + 0.004), (xa + d * 0.10 * w, ra), (xb - d * 0.16 * w, rb),
            (xb - d * 0.16 * w, rb + 0.008), (xb, rb + 0.008), (xb, r_in)]
    _rev(bm, O, a, [(r, x) for x, r in cup], 120)
    _rev(bm, O, a, [(r, x) for x, r in cone], 96)
    rr_a, rr_b = (ca - ra) / 2 - 0.0004, (cb - rb) / 2 - 0.0004
    ma, mb = (ca + ra) / 2, (cb + rb) / 2
    xs, xe = xa + d * 0.13 * w, xb - d * 0.19 * w
    u, v = HF._perp(a)
    for k in range(n):
        th = 2 * math.pi * k / n
        e = u * math.cos(th) + v * math.sin(th)
        p0, p1 = a * xs + e * ma, a * xe + e * mb
        ax = p1 - p0
        _rev(bm, p0, ax, [(TINY, 0), (rr_a, 0), (rr_b, ax.length), (TINY, ax.length)], 14)


def fb_angles():
    return [math.radians(7.5 + 15.0 * k) for k in range(N_FB)]


def _zp(r, a, z):
    """Точка на окружности r вокруг оси Z (угол a от +x к +y)."""
    return Vector((r * math.cos(a), r * math.sin(a), z))


def housing_cutters():
    """Вырезы в картере моста под дифференциал: [(точка, ось, r, длина, сегментов)] — 24 резьбы М24 и 2 штифта Ø18."""
    cut = [(_zp(R_FB, a, Z_FL0 + 0.002), -Z, 0.0122, 0.038, 16) for a in fb_angles()]
    cut += [(_zp(R_FB, a, Z_FL0 + 0.002), -Z, 0.0090, 0.0235, 16) for a in DOWEL_A]
    cut.append((SCR_T + SCR_D * 0.020, SCR_D, 0.0152, 0.130, 16))        # резьба М30 упорного винта 561-22-73510 в бобышке задней стенки
    return cut


def build_differential(coll, M):
    """Строит F3500-011001…003; проверяет количество по hd785_rear_axle.ROWS. Возвращает список объектов."""
    out = []

    def emit(fig, label, num, bm, mat="steel", rho=STEEL, smooth=True):
        o = _obj(coll, M, "%s@%s@%s" % (label, num, fig), bm, mat, rho, smooth)
        out.append(o)
        return o

    def mesh_bm(o):
        b = bmesh.new()
        b.from_mesh(o.data)
        return b

    def drop(o):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(me)

    # ======================= F3500-011001: картер дифференциала, крышки опор, гайки, стопоры =======================
    # 1 картер (Case): фланец к картеру моста с буртиком и канавкой O-ring, конус, горловина под стакан
    bm = bmesh.new()
    # стенка — выпуклый купол («бочка»), как на фото Field Assembly Manual GEN00119-01, процесс 0190, и на разрезе мануала
    _rz(bm, [(Z_FL0, 0.445), (Z_FL1, 0.445), (Z_FL1, 0.392), (0.310, 0.385), (0.350, 0.360), (0.385, 0.315), (0.405, 0.260),
             (0.412, 0.222), (Z_NOSE, 0.222), (Z_NOSE, R_NB), (0.387, R_NB),
             (0.387, 0.200), (0.380, 0.245), (0.362, 0.295), (0.330, 0.337), (0.295, 0.360), (0.262, 0.368), (0.225, 0.368), (0.225, R_OPEN), (0.229, R_OPEN), (0.229, 0.3792),
             (0.2352, 0.3792), (0.2352, R_OPEN), (Z_FL0, R_OPEN)], 96)
    car = emit(F1, "case", "(без номера) Case", bm)
    # стойки опор: от плоскости разъёма z = 0 до стенки конуса; обрезаны по внутренней стороне стенки
    bm = bmesh.new()
    for sg in (1, -1):
        _prism(bm, (sg * X_PD0, -0.215, 0.0), Y, Z, X * sg, [(0, 0), (0.43, 0), (0.43, 0.36), (0, 0.36)], X_PD1 - X_PD0)
    legs = _obj(coll, M, "tmp_legs", bm, "steel", STEEL, False)
    clip = bmesh.new()
    _rz(clip, [(-0.01, 0.0), (-0.01, 0.362), (0.300, 0.362), (0.340, 0.340), (0.372, 0.300), (0.392, 0.250), (0.398, 0.210), (0.398, 0.0)], 96)
    HRB._bool(legs, clip, "INTERSECT")
    HRB._bool(car, mesh_bm(legs), "UNION")
    drop(legs)
    BORE = [(Vector((-0.45, 0.0, 0.0)), X, R_BRG, 0.90, 120)]
    _cut(car, BORE)                                                      # постели подшипников (вместе с крышками)
    cap_b = [(sg * xb, sy * CAP_BY) for sg in (1, -1) for xb in CAP_BX for sy in (1, -1)]
    cap_p = [(sg * 0.285, sy * 0.150) for sg in (1, -1) for sy in (1, -1)]
    _cut(car, [(Vector((x, y, -0.002)), Z, 0.0150, 0.047, 16) for x, y in cap_b])            # резьбы М30
    _cut(car, [(Vector((x, y, -0.002)), Z, 0.0090, 0.0235, 16) for x, y in cap_p])           # штифты Ø18
    cb_a = [2 * math.pi * (k + 0.5) / N_CB for k in range(N_CB)]
    _cut(car, [(_zp(R_CB, a, Z_NOSE + 0.002), -Z, 0.0102, 0.033, 16) for a in cb_a])         # резьбы М20 в горловине
    _cut(car, [(_zp(R_FB, a, Z_FL0 - 0.002), Z, 0.0125, 0.034, 16) for a in fb_angles()])    # 24 отверстия фланца
    _cut(car, [(_zp(R_FB, a, Z_FL0 - 0.002), Z, 0.0090, 0.0235, 16) for a in DOWEL_A])

    # 5, 6 крышки опор (Cap): полукольцо с приливами под болты; на крышке со стороны ведомой шестерни — прилив упорного винта
    arc = [(-0.180 * math.cos(math.radians(q)), 0.180 * math.sin(math.radians(q))) for q in range(55, -56, -5)]
    # приливы под болты: опорная площадка z = −0,040 от |y| 0,150 (под шайбу Ø52) до края 0,215
    cap_poly = [(0.0, 0.215), (-0.040, 0.215), (-0.040, 0.150)] + arc + [(-0.040, -0.150), (-0.040, -0.215), (0.0, -0.215)]
    for sg in (1, -1):
        bm = bmesh.new()
        x0, x1 = sorted((sg * X_PD0, sg * X_PD1))
        _prism_zy(bm, cap_poly, x0, x1)
        cap = emit(F1, "cap", "(без номера) Cap", bm, smooth=False)
        if sg > 0:
            T_, d_, n_ = SCR_T, SCR_D, Vector((1.0, 0.0, 1.0)).normalized()
            q = [T_ + d_ * t + n_ * w for t, w in ((0.085, 0.032), (0.085, -0.032), (0.040, -0.032))]
            arm = bmesh.new()
            _prism(arm, (0.0, -0.030, 0.0), X, Z, Y, [(0.236, -0.160), (0.300, -0.160)] + [(p.x, p.z) for p in q] + [(0.236, -0.300)], 0.060)
            # прилив винта на крышке НЕ ставится: по разрезу 9JY03186 и фото голого корпуса (rax/web_01, 06) упорный винт ввёрнут
            # в стенку картера моста, контргайка снаружи; было: рычаг крышки до z −0,398 (выдуман, сидел в стенке картера)
            arm.free()
        _cut(cap, BORE)
        _cut(cap, [(Vector((sg * xb, sy * CAP_BY, -0.042)), Z, 0.0160, 0.046, 16) for xb in CAP_BX for sy in (1, -1)])
        _cut(cap, [(Vector((sg * 0.285, sy * 0.150, -0.0215)), Z, 0.0090, 0.024, 16) for sy in (1, -1)])
        _cut(cap, [(Vector((sg * (X_PD1 + 0.002), sy * 0.022, -0.1575)), -X * sg, 0.0082, 0.0385, 12) for sy in (1, -1)])
        # 2, 3 болты М30×80 (8.8) и шайбы; 4 штифты
        for xb in CAP_BX:
            for sy in (1, -1):
                p = Vector((sg * xb, sy * CAP_BY, -0.040))
                bm = bmesh.new(); _tube(bm, p, -Z, 0.0155, 0.026, 0.005, 24); emit(F1, "washer", "01643-33080", bm)
                bm = bmesh.new(); _bolt(bm, p - Z * 0.005, -Z, 0.030, 0.080); emit(F1, "bolt", "01011-63080", bm, smooth=False)
        for sy in (1, -1):
            bm = bmesh.new(); _cyl(bm, Vector((sg * 0.285, sy * 0.150, -0.021)), Z, 0.009, 0.042, 16)
            emit(F1, "pin, dowel", "04020-01842", bm)
        # 10 регулировочная гайка 585-22-21140: кольцо с 12 пазами под стопор
        bm = bmesh.new()
        xn0, xn1 = 0.285, 0.307
        _rx(bm, [(sg * xn0, 0.105), (sg * xn0, R_BRG - 0.0003), (sg * xn1, R_BRG - 0.0003), (sg * xn1, 0.105)], 120)   # резьба: зазор 0,3 мм
        nut = emit(F1, "nut", "585-22-21140", bm)
        _cut(nut, [(Vector((sg * xn1, 0.0, 0.0)) + E(math.radians(30.0 * k + 0.4)) * 0.112, E(math.radians(30.0 * k + 0.4)), 0.010, 0.030, 16)
                   for k in range(12)])
        # 8 стопор 561-22-61150: пластина на торце крышки, усик в пазу гайки; 9 болты М16×40, 7 шайбы
        bm = bmesh.new()
        _prism(bm, (sg * X_PD1, 0.0, 0.0), Y, Z, X * sg, [(-0.036, -0.1725), (0.036, -0.1725), (0.036, -0.1425), (-0.036, -0.1425)], 0.006,
               holes=[_circ(sy * 0.022, -0.1575, 0.0085, 16) for sy in (1, -1)])
        lock = emit(F1, "lock", "561-22-61150", bm, smooth=False)
        fin = bmesh.new()
        _prism(fin, (0.0, -0.008, 0.0), X, Z, Y, [(sg * xx, zz) for xx, zz in ((0.3025, -0.119), (0.3408, -0.119), (0.3408, -0.150),
                                                                               (0.3352, -0.150), (0.3352, -0.133), (0.3025, -0.133))], 0.016)
        _union(lock, fin)
        for sy in (1, -1):
            p = Vector((sg * (X_PD1 + 0.006), sy * 0.022, -0.1575))
            bm = bmesh.new(); _washer(bm, p, X * sg, 0.016, 0.003); emit(F1, "washer", "01643-31645", bm)
            bm = bmesh.new(); _bolt(bm, p + X * sg * 0.003, X * sg, 0.016, 0.043); emit(F1, "bolt", "01010-61640", bm, smooth=False)

    # ======================= F3500-011002: ведущая шестерня, стакан, муфта, ведомая шестерня =======================
    # 17 ведущая коническая шестерня (14 з.) с валом: шейки подшипников Ø140 / Ø120, шлицевой конец Ø96, резьба М39 в торце
    bm = bmesh.new()
    _rz(bm, [(0.242, 0.0), (0.242, 0.056), (0.340, 0.056), (0.340, 0.080), (0.360, 0.080), (0.360, 0.070), (0.452, 0.070),
             (0.452, 0.066), (0.533, 0.066), (0.533, 0.060), (Z_HUB - 0.0004, 0.060), (Z_HUB + 0.0100, 0.0590), (Z_HUB + 0.0340, 0.0540), (Z_SPL1, 0.0540), (Z_SPL1, 0.0197), (0.584, 0.0197), (0.584, 0.0)], 96)
    pin = emit(F2, "pinion", "(без номера) Pinion", bm)
    tb = bmesh.new()
    _bevel(tb, Z, X, Y, N_P, D_P, ADD_M, DED_M, math.radians(8.0), S_IN, S_OUT, 0.0, TANB, 8)
    _union(pin, tb)
    # шлицы под муфту 9: R 54,0…59,2 (разрез 9JY03186; было — гладкая шейка R 48), в фазе выреза муфты
    import hd785_couplings as K
    sp = K.prism(K.spline_male("axle"), Z_HUB + 0.0330 - Z_PAD, -0.1115)                            # оси муфты; шлицы — с X 111 мм (разрез), перед ними шейка R 54 под кольцо 11
    sp = K.cut(sp, K.lathe([(0, 0.05), (0.0530, 0.05), (0.0530, -0.4), (0, -0.4)], 96, a0=0.05), lo=0.02); sp.transform(K.HEAD_Z(Z_PAD)); _union(pin, sp)
    # 18 ведомая коническая шестерня (47 з.): венец + тело с посадкой Ø484 на корпус дифференциала, 32 резьбы М24, 4 штифта
    bm = bmesh.new()
    _rx(bm, [(X_FLG0, 0.242), (X_FLG0, 0.352), (0.150, 0.352), (0.110, 0.250), (0.110, 0.242)], 96)
    gear = emit(F2, "gear", "(без номера) Gear", bm)
    tb = bmesh.new()
    _bevel(tb, X, Z, Y, N_G, D_G, ADD_M, DED_M, math.radians(60.0), S_IN, S_OUT, math.pi / N_G, TANB, 8)
    _union(gear, tb)
    rb_a = [2 * math.pi * (k + 0.5) / N_RB for k in range(N_RB)]
    dw_a = [math.pi / 2 * k + math.radians(0.9) for k in range(4)]     # между болтами; не на ребре сетки фланца
    _cut(gear, [(Vector((X_FLG0 + 0.002, 0, 0)) + E(a) * R_RB, -X, 0.0122, 0.059, 16) for a in rb_a])
    _cut(gear, [(Vector((X_FLG0 + 0.002, 0, 0)) + E(a) * R_RB, -X, 0.0090, 0.0235, 16) for a in dw_a])
    # 2 подшипник 561-22-71810 (у шестерни), 3 подшипник 561-22-71821 (передний)
    bm = bmesh.new(); _taper(bm, Z, 0.360, 0.450, 0.070, 0.160, 18, False); emit(F2, "bearing", "561-22-71810", bm, "steel_light")
    bm = bmesh.new(); _taper(bm, Z, 0.533, 0.610, 0.060, 0.150, 18, True); emit(F2, "bearing", "561-22-71821", bm, "steel_light")
    # 1 стакан 561-22-71352: гнёзда наружных колец, фланец на 16 болтов, канавка O-ring Ø340
    bm = bmesh.new()
    _rz(bm, [(0.352, 0.160), (0.450, 0.160), (0.450, 0.135), (0.533, 0.135), (0.533, 0.150), (0.610, 0.150), (0.610, 0.1632),
             (0.618, 0.1632), (0.618, 0.222), (0.584, 0.222), (0.584, 0.1745), (0.566, 0.1745), (0.566, 0.1694), (0.560, 0.1694),
             (0.560, 0.1745), (0.352, 0.1745)], 120)
    cage = emit(F2, "cage", "561-22-71352", bm)
    _cut(cage, [(_zp(R_CB, a, 0.582), Z, 0.0105, 0.038, 16) for a in cb_a])
    bm = bmesh.new(); _oring(bm, Vector((0, 0, 0.563)), Z, 2 * 0.1694, 0.0026); emit(F2, "o-ring", "07000-55340", bm, "rubber", RUBBER)
    # 14 прокладки (регулировка положения шестерни по пятну контакта): пакет 8,05 мм под фланцем стакана
    z = Z_NOSE
    for thk, nm, cnt in ((1.0, "1.0", 5), (0.3, "0.3", 6), (0.2, "0.2", 6), (0.05, "0.05", 1)):
        for _ in range(cnt):
            bm = bmesh.new(); _tube(bm, Vector((0, 0, z)), Z, 0.176, 0.222, thk / 1000.0, 96)
            o = emit(F2, "shim", "(без номера) Shim,T=%smm" % nm, bm)
            _cut(o, [(_zp(R_CB, a, z - 0.001), Z, 0.0105, thk / 1000.0 + 0.002, 16) for a in cb_a])
            z += thk / 1000.0
    # 6 крышка-стакан манжеты 561-22-71312 (фланец с 16 вырезами между болтами), 7 O-ring Ø315, 8 манжета 150
    bm = bmesh.new()
    _rz(bm, [(0.610, 0.140), (0.610, 0.1575), (0.618, 0.1575), (0.618, 0.222), (0.632, 0.222), (0.632, 0.135), (0.662, 0.105),
             (0.662, 0.090), (0.646, 0.090), (0.646, 0.079), (0.640, 0.079), (0.640, 0.108), (0.622, 0.140)], 120)
    cov = emit(F2, "cage", "561-22-71312", bm)
    _cut(cov, [(_zp(R_CB, a, 0.616), Z, 0.0105, 0.018, 16) for a in cb_a])
    _cut(cov, [(_zp(0.236, a + math.pi / N_CB, 0.616), Z, 0.020, 0.018, 24) for a in cb_a])
    bm = bmesh.new(); _oring(bm, Vector((0, 0, 0.614)), Z, 0.315, 0.0027); emit(F2, "o-ring", "07000-55315", bm, "rubber", RUBBER)
    bm = bmesh.new(); _rz(bm, [(0.646, 0.075), (0.646, 0.090), (0.662, 0.090), (0.662, 0.075)], 120)
    emit(F2, "seal, oil", "07012-50150", bm, "rubber", RUBBER)
    # 15, 16 болты М20×80 (490–607 Нм) и шайбы
    for a in cb_a:
        bm = bmesh.new(); _washer(bm, _zp(R_CB, a, 0.632), Z, 0.020, 0.004); emit(F2, "washer", "01643-32060", bm)
        bm = bmesh.new(); _bolt(bm, _zp(R_CB, a, 0.636), Z, 0.020, 0.084); emit(F2, "bolt", "01010-62080", bm, smooth=False)
    # 9 муфта 561-22-71231 (рис. 299 поз. 9, разрез 9JY03186 поз. 1): чаша с двумя проушинами под чашки крестовины 42C-20-12621, шлицы, шейка
    # манжеты Ø150. Было: диск R 171 с 4 вырезами. Осевые места 10–13 — по разрезу от площадок: торец держателя X 97,2 … 62,8
    bm = K.info("муфта 71231", K.coupling_axle()); bm.transform(K.HEAD_Z(Z_PAD))
    emit(F2, "coupling", "561-22-71231", bm)
    # 11 кольцо 427-22-19130 — в расточке муфты у торца шлицев; 10 держатель 561-22-71242 (34,4 мм), 12 шайба, 13 болт М39 × 170
    z0 = Z_PAD - 0.0972
    bm = bmesh.new()
    _rz(bm, [(z0, 0.0205), (z0, 0.0690), (z0 + 0.0010, 0.0700), (z0 + 0.0244, 0.0700), (z0 + 0.0344, 0.0600), (z0 + 0.0344, 0.0205)], 96)
    emit(F2, "holder", "561-22-71242", bm)
    bm = bmesh.new(); _oring(bm, Vector((0, 0, z0 - 0.0068)), Z, 2 * 0.0544, 0.0040); emit(F2, "o-ring", "427-22-19130", bm, "rubber", RUBBER)
    bm = bmesh.new(); _tube(bm, Vector((0, 0, z0 + 0.0344)), Z, 0.0205, 0.039, 0.006, 32); emit(F2, "washer, flat", "01643-33990", bm)
    bm = bmesh.new(); _bolt(bm, Vector((0, 0, z0 + 0.0404)), Z, 0.039, 0.170); emit(F2, "bolt", "561-22-71951", bm, smooth=False)

    # ======================= F3500-011003: корпус дифференциала, крестовина, сателлиты, полуосевые =======================
    arm_a = [math.pi / 2 * k for k in range(4)]
    hb_a = [math.radians(15.0 + 30.0 * k) for k in range(N_HB)]
    # 6 половина корпуса с фланцем ведомой шестерни (+x), 7 половина-чаша (−x); разъём — плоскость x = 0 по осям крестовины
    bm = bmesh.new()
    _rx(bm, [(0.0, 0.168), (0.100, 0.168), (0.143, 0.105), (0.143, 0.065), (0.200, 0.065), (0.200, 0.055), (0.290, 0.055), (0.290, 0.085),
             (0.225, 0.085), (0.225, 0.110), (X_FLG1, 0.125), (X_FLG1, 0.300), (X_FLG0, 0.300), (X_FLG0, 0.242), (0.150, 0.242),
             (0.150, 0.186), (0.050, 0.186), (0.050, 0.230), (0.0, 0.230)], 96)
    c6 = emit(F3, "case", "(без номера) Case", bm)
    bm = bmesh.new()
    _rx(bm, [(0.0, 0.168), (-0.100, 0.168), (-0.143, 0.105), (-0.143, 0.065), (-0.200, 0.065), (-0.200, 0.055), (-0.290, 0.055),
             (-0.290, 0.085), (-0.225, 0.085), (-0.225, 0.110), (-0.165, 0.125), (-0.125, 0.186), (-0.030, 0.186), (-0.030, 0.230),
             (0.0, 0.230)], 96)
    c7 = emit(F3, "case", "(без номера) Case", bm)
    for c in (c6, c7):
        _cut(c, [(E(a) * 0.150, E(a), 0.036, 0.040, 32) for a in arm_a])                     # гнёзда втулок крестовины
    _cut(c6, [(Vector((-0.002, 0, 0)) + E(a) * R_HB, X, 0.0122, 0.032, 16) for a in hb_a])
    _cut(c7, [(Vector((-0.032, 0, 0)) + E(a) * R_HB, X, 0.0125, 0.034, 16) for a in hb_a])
    _cut(c6, [(Vector((X_FLG0 - 0.002, 0, 0)) + E(a) * R_RB, X, 0.0125, 0.026, 16) for a in rb_a])
    _cut(c6, [(Vector((X_FLG0 - 0.002, 0, 0)) + E(a) * R_RB, X, 0.0090, 0.0232, 16) for a in dw_a])
    pin_a = (math.radians(47.0), math.radians(227.0))       # не на радиальном ребре сетки торца
    for sg, c in ((1, c6), (-1, c7)):
        _cut(c, [(Vector((sg * 0.141, 0, 0)) + E(a) * 0.085, X * sg, 0.004, 0.0125, 12) for a in pin_a])
    # 8, 9 болты М24×55 половин корпуса (578–745 Нм) и шайбы
    for a in hb_a:
        p = Vector((-0.030, 0, 0)) + E(a) * R_HB
        bm = bmesh.new(); _tube(bm, p, -X, 0.0125, 0.0205, 0.004, 24); emit(F3, "washer", "581-22-14680", bm)
        bm = bmesh.new(); _bolt(bm, p - X * 0.004, -X, 0.024, 0.055); emit(F3, "bolt", "01011-62455", bm, smooth=False)
    # 14, 15 болты М24×75 ведомой шестерни (824–1030 Нм) и шайбы; 13 штифты
    for a in rb_a:
        p = Vector((X_FLG1, 0, 0)) + E(a) * R_RB
        bm = bmesh.new(); _washer(bm, p, X, 0.024, 0.004); emit(F3, "washer", "01643-32460", bm)
        bm = bmesh.new(); _bolt(bm, p + X * 0.004, X, 0.024, 0.075); emit(F3, "bolt", "01010-62475", bm, smooth=False)
    for a in dw_a:
        bm = bmesh.new(); _cyl(bm, Vector((0.164, 0, 0)) + E(a) * R_RB, X, 0.009, 0.042, 16); emit(F3, "pin, dowel", "04020-01842", bm)
    # 16 подшипники корпуса 561-22-61960 (большой торец роликов — к корпусу)
    bm = bmesh.new(); _taper(bm, X, 0.225, 0.285, 0.085, R_BRG, 22, False); emit(F3, "bearing", "561-22-61960", bm, "steel_light")
    bm = bmesh.new(); _taper(bm, X, -0.285, -0.225, 0.085, R_BRG, 22, True); emit(F3, "bearing", "561-22-61960", bm, "steel_light")
    # 5 крестовина 561-22-61410: ступица с отверстием и 4 шипа Ø50
    bm = bmesh.new()
    _rx(bm, [(-0.030, 0.020), (-0.030, 0.052), (0.030, 0.052), (0.030, 0.020)], 48)
    sp = emit(F3, "shaft", "561-22-61410", bm, "steel_light")
    ab = bmesh.new()
    for a in arm_a:
        _cyl(ab, E(a) * 0.040, E(a), 0.025, 0.146, 32)
    _union(sp, ab)
    for a in arm_a:
        e = E(a)
        # 4 кольцо-гайка 561-88-68990, 2 втулка-подшипник 561-88-68850, 1 сателлит (20 з.), 3 втулка 561-22-71441
        bm = bmesh.new(); _tube(bm, e * 0.052, e, 0.025, 0.042, 0.012, 32); emit(F3, "nut", "561-88-68990", bm)
        bm = bmesh.new(); _tube(bm, e * 0.066, e, 0.025, 0.0325, 0.080, 32); emit(F3, "bearing", "561-88-68850", bm, "steel_light")
        bm = bmesh.new()
        _rev(bm, O, e, [(0.0325, 0.066), (0.040, 0.066), (0.078, 0.118), (0.078, 0.130), (0.070, 0.146), (0.0325, 0.146)], 32)
        pl = emit(F3, "pinion", "(без номера) Pinion", bm)
        tb = bmesh.new()
        _bevel(tb, e, X, e.cross(X), N_PL, D_PL, ADD_D, DED_D, math.radians(25.0), A_IN, A_OUT, 0.0)
        _union(pl, tb)
        bm = bmesh.new()
        _rev(bm, O, e, [(0.025, 0.146), (0.055, 0.146), (0.055, 0.154), (0.036, 0.154), (0.036, 0.186), (0.025, 0.186)], 32)
        emit(F3, "sleeve", "561-22-71441", bm)
    for sg in (1, -1):
        # 12 полуосевая шестерня 561-22-71430 (24 з.): ступица Ø130 в корпусе, отверстие под вал Ø87
        bm = bmesh.new()
        _rx(bm, [(sg * 0.062, 0.0440), (sg * 0.062, 0.058), (sg * 0.110, 0.100), (sg * 0.134, 0.100), (sg * 0.134, 0.065),
                 (sg * 0.200, 0.065), (sg * 0.200, 0.0440)], 96)
        sgr = emit(F3, "gear", "561-22-71430", bm)
        tb = bmesh.new()
        _bevel(tb, X * sg, Z, Y, N_S, D_S, ADD_D, DED_D, math.radians(36.0), A_IN, A_OUT, math.pi / N_S)
        _union(sgr, tb)
        # 11 упорная шайба 561-22-61530 (9 мм, предел 8,5), 10 штифты
        bm = bmesh.new(); _rx(bm, [(sg * 0.134, 0.068), (sg * 0.134, 0.100), (sg * 0.143, 0.100), (sg * 0.143, 0.068)], 96)
        tw = emit(F3, "washer", "561-22-61530", bm)
        _cut(tw, [(Vector((sg * 0.132, 0, 0)) + E(a) * 0.085, X * sg, 0.004, 0.013, 12) for a in pin_a])
        for a in pin_a:
            bm = bmesh.new(); _cyl(bm, Vector((sg * 0.1355, 0, 0)) + E(a) * 0.085, X * sg, 0.004, 0.016, 12)
            emit(F3, "pin", "561-22-61990", bm)
    # 17, 18 болты М24×65 картера дифференциала к картеру моста и шайбы; 19 O-ring; 20 штифты
    for a in fb_angles():
        bm = bmesh.new(); _washer(bm, _zp(R_FB, a, Z_FL1), Z, 0.024, 0.004); emit(F3, "washer", "01643-32460", bm)
        bm = bmesh.new(); _bolt(bm, _zp(R_FB, a, Z_FL1 + 0.004), Z, 0.024, 0.065); emit(F3, "bolt", "01010-62465", bm, smooth=False)
    bm = bmesh.new(); _oring(bm, Vector((0, 0, 0.2321)), Z, 2 * 0.3792, 0.0028); emit(F3, "o-ring", "581-22-21750", bm, "rubber", RUBBER)
    for a in DOWEL_A:
        bm = bmesh.new(); _cyl(bm, _zp(R_FB, a, 0.219), Z, 0.009, 0.042, 16); emit(F3, "pin, dowel", "04020-01842", bm)
    # 22 упорный винт 561-22-73510 (М30) и 21 контргайка 01582-03024
    bm = bmesh.new()
    _cyl(bm, SCR_T, SCR_D, 0.0150, SCR_L, 16)             # сквозь бобышку стенки картера моста (SCR_BOSS), контргайка на её торце
    _rev(bm, SCR_T + SCR_D * SCR_L, SCR_D, [(TINY, 0), (0.012, 0), (0.012, 0.015), (TINY, 0.015)], 6)
    emit(F3, "screw", "561-22-73510", bm, smooth=False)
    bm = bmesh.new()
    n_ = Vector((1.0, 0.0, 1.0)).normalized()
    _prism(bm, SCR_T + SCR_D * (SCR_BOSS[1] + 0.0002), n_, Y, SCR_D, _circ(0.0, 0.0, HF._hexr(0.030), 6), 0.024, holes=[_circ(0.0, 0.0, 0.0153, 16)])
    emit(F3, "nut", "01582-03024", bm, smooth=False)

    # ---- сверка количества с каталогом ----
    import hd785_rear_axle as HRA
    got, need = {}, {}
    for o in out:
        lab, num, fig = o.name.split("@")[:3]
        fig = fig.split(".")[0]
        got[(fig, num)] = got.get((fig, num), 0) + 1
    for fig, key, nm, q in HRA.ROWS:
        if fig in FIGS:
            need[(fig, key)] = need.get((fig, key), 0) + q
    bad = [(k, need.get(k, 0), got.get(k, 0)) for k in set(need) | set(got) if need.get(k, 0) != got.get(k, 0)]
    if bad:
        raise AssertionError("дифференциал: количество не совпадает с каталогом: %s" % sorted(bad))
    print("ДИФФЕРЕНЦИАЛ: позиций %d, деталей %d, масса по объёму %.0f кг (мануал: 1127 кг); главная пара %d/%d = %.3f"
          % (len(need), len(out), sum(o["mass"] for o in out), N_G, N_P, N_G / N_P))
    return out
