"""Водяной насос 6219-61-1150 с патрубками и перепускной трубой, SAA12V140E-3 (HD785-7).

Каталог: A5010-006001 (рис. 103: насос, корпус 6266-62-7510, колено 6219-61-7110), A5010-006002 (рис. 107: трубы 6219-61-7130 /
7120 / 7410 / 7420, муфты 07332-02000, кронштейны, хомуты). Таблица размеров и источники: docs/measure/water_pump_6219-61-1150.md.

Система насоса (мм): a — назад (машинная +x) от задней плоскости картера шестерён, b — наружу от оси насоса (машинная −z: насос
справа по ходу, рис. 107 и 28), c — вверх. Blender: X = a, Y = b, Z = c со сдвигом O.
Привод: шестерня 4 (z 25, m 4 — ОЦЕНКА) от большой промежуточной 6215-31-6120 (z 72): 1,44 × обороты коленвала.
Поток: колено 1 (от радиатора) → корпус 12 (вход снизу) → крыльчатка 2 → канал корпуса 1 → окно «c» → колено 36 → маслоохладитель;
нижний фланец колена 36 → трубы 5 / 18 / 14 → окно в боковой стенке блока; башня корпуса 1 ← корпус 23 ← труба 32 из блока
(перепуск термостата) → вниз по колонне → нижнее окно → вход корпуса 12.
"""
import math
import os
import sys

import bmesh
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_sdf as SD  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_ext_lib as X_  # noqa: E402
import hd785_frame as HF  # noqa: E402
import hd785_geartrain as HG  # noqa: E402
import hd785_turbo_oil as HTO  # noqa: E402

FIG, FIG_T = "A5010-006001", "A5010-006002"
RHO_ST, RHO_CI, RHO_BR, RHO_RB = 7850.0, 7200.0, 8700.0, 1200.0
YC, ZC = HG.wpump_c(-1)                          # ось насоса (машинные y, z)
O = np.array([HG.X_GK, -ZC, YC])                 # Blender: начало системы насоса
B_WALL = (abs(ZC) - HG.HB.Z_RH) * -1000.0             # боковая стенка блока в системе насоса: b = −95; рёбра перегородок — до b = −81
B_WALL205 = -118.0                               # стенка блока впереди площадки охладителя |z| 205 (b −121,8) минус 3,8 мм; площадка охладителя |z| 252 — с a 150
A_REAR = 100.0                                   # [Т10] глубина корпуса 1 (рис. 103: боковая грань колонны 97 мм)
R_CH, R_CHO = 71.0, 77.0                         # [Т11] камера крыльчатки Ø142 (кольцо 07000-G2140), стенка 6
PC = (145.0, 100.0)                              # [Т12] окно «c» (b, c): Ø74, кольцо 07000-G2090
LH = (130.0, -75.0)                              # [Т13] нижнее окно Ø50 (кольцо 07000-A2060); рис. 103: b 128
SP = (88.0, -25.0)                               # [Т14] малый канал Ø12 (кольцо 07000-A2016), ОЦЕНКА места
T_A, T_B = 50.0, 164.0                           # [Т15] башня 100 × 64 (a 0…100, b 134…198): ось канала; рис. 103 по калибровке k 0,5335 (окно c, болты 43, 24)
Z_P32 = 0.302                                       # торец прилива блока под трубу 32 (ОЦЕНКА места: рис. 103 даёт только сторону)
C_P32 = (0.185 - YC) * 1000.0                    # ось трубы 32: y 0,166 — плоская стенка блока ниже распредвала (выше — привод топливного насоса R.H.)
C_REAR = 176.0                                   # верх площадки под колено 36 (рис. 103: болты 43 / 46 на c 160…163)
C_TOP = C_P32 - 57.0                             # верх башни 198 (рис. 103: 212; ниже — гнездо трубы 32 под крышкой толкателей, ОЦЕНКА)
EAR22 = [(-35.0, 66.0), (54.0, -53.0)]           # болты 22 (b, c): нижнее наружное ушко — рис. 103, второе — ОЦЕНКА (по каталогу болтов два)
HB18 = [(-14.0, 108.0), (-100.0, -66.0)]         # болты 18 на ушках фланца камеры (рис. 103)
HB20 = [(158.0, -42.0), (158.0, -110.0)]         # болты 20 с шайбами 21 — у правого края, над и под нижним окном (рис. 103)
B43 = [(116.0, 160.0), (170.0, 37.0)]            # болты 43 фланца колена 36: верхний внутренний и нижний
B46 = [(186.0, 163.0)]                           # болт 46 с проставкой 45 и кронштейном 44 — верхний наружный угол фланца (рис. 103)
T24 = [(89.5, 139.0), (10.0, 186.0), (89.5, 185.5)]     # болты 24 (a, b) по углам башни (рис. 103)
C_23, C_PAD = 78.0, C_TOP + 91.0                 # опоры болтов 24 над прокладкой 26; верх площадки корпуса 23 под планку 27
P27 = [(2.0, 205.0), (82.0, 205.0)]              # болты 28 планки 27: шаг 80 (рис. 103)
LUG30 = (-38.0, 206.5, 11.0, 21.0)               # ушко планки 27 под болт 30: a, внутренняя плоскость b, высота оси над C_PAD, толщина. Рис. 103: ушко отогнуто НАРУЖУ на 12 мм
A_HS = 178.0                                     # [Т20] ось входного патрубка корпуса 12 (a), b = 0
C_BASE = (-128.0, -108.0)                        # [Т21] нижний фланец корпуса 12
B4 = [(A_HS + sa * 46.0, sb * 46.0) for sa in (1, -1) for sb in (1, -1)]      # болты 4 колена 1 (a, b)
A_OC, B_OC = 278.0, B_WALL                       # фланец колена 36 на водяном окне блока под передним маслоохладителем (рис. 18 вид Z, 70, 103): x −354,5, y −68
C_OC = 2.0                                       # до 23.12.2026 колено шло «к крышке маслоохладителя» (y +30) и резало топливный насос
B42 = [(A_OC - 20.6, C_OC + 53.9), (A_OC + 73.0, C_OC + 35.0), (A_OC - 36.0, C_OC - 57.0)]          # болты 42 (a, c); третий — ОЦЕНКА
A36, B36, C36 = 278.0, 55.0, -90.0               # нижний квадратный фланец колена 36 (рис. 103, 107): ось (a, b), плоскость c
B7 = [(A36 + 38.0, B36 + 38.0), (A36 - 38.0, B36 + 38.0), (A36 + 38.0, B36 - 38.0), (A36 - 38.0, B36 - 38.0)]      # первый — болт 9 с кронштейном 8, остальные — болты 7
B_BLK32 = (abs(ZC) - Z_P32) * -1000.0                                 # стенка блока на высоте трубы 32
LANE_B, LANE_C = 46.0, -150.0                    # коридор перепускной трубы: на 59 мм ниже фланца колена 36 (рис. 107), снаружи поддона
RIM_B, RIM_C = (abs(ZC) - 0.2335) * -1000.0, (-0.180 - YC) * 1000.0                                  # торец бобышек борта поддона (hd785_block.RAIL_BOSS): |z| 233,5, y −180
RIM_NEW = [(505.5, "11"), (785.0, "20")]         # вторые болты кронштейнов 11 и 20 — новые бобышки борта (первые — RAIL_BOSS x −0,182 и 0,229, стрелки «b», «a» рис. 107)
R_T, R_TI = 30.25, 27.0                          # трубы Ø60,5 (2″ = 50A под муфту 07332-02000; рис. 107 в масштабе 0,375 пкс/мм — Ø62); было Ø50,8
# фланец трубы 14 — на площадке правого торца корпуса термостатов 6219-11-6110 (рис. 107 при увеличении: штриховая деталь на окне
# заднего торца блока; рис. 101 — площадка 4 болта). Труба полного сечения Ø50,8, фланец 100 × 100 × 12, 4 болта 01010-81250.
A_END = (HG.HB.X_HALF - HG.X_GK) * 1000.0        # задний торец блока: a = 1274
_ZY = lambda z, y: (-(abs(ZC) - z) * 1000.0, (y - YC) * 1000.0)       # (|z|, y) машинные → (b, c)
def _pad14():
    import hd785_thermostat as HTH
    c, bolts = HTH.pad_machine()
    zb = lambda z: -z * 1000.0 - abs(ZC) * 1000.0                                             # машинный z → b (правый ряд — наружу)
    return (c.x - HG.X_GK) * 1000.0, zb(c.z), (c.y - YC) * 1000.0, [(zb(z), (y - YC) * 1000.0) for z, y in bolts]


TUBE1_END = (-0.457, 1.293, 3.655)               # центр фланца колена 1 в машине (hd785_coolant.E_FL)


def _inlet():
    """Фланец колена 1 под колено радиатора 82160 в осях двигателя (м; x назад, y вверх, z влево): (центр, нормаль наружу)."""
    import math as _m
    import hd785_engine_pose as _P
    c, q = _m.cos(_P.ALPHA), _m.sin(_P.ALPHA); inv = lambda y, z: (-(y * q + z * c), y * c - z * q); h = _m.sqrt(0.5)
    p = inv(TUBE1_END[1] - _P.Y0, TUBE1_END[2] - _P.Z0); n = inv(-h, h)                 # в машине нормаль 45° вперёд-вниз
    return (p[0], p[1], TUBE1_END[0]), (n[0], n[1], 0.0)


INLET_FLANGE = _inlet()                                                     # 22.12.2026: для hd785_coolant_pipes; тот же TUBE1_END, по которому строится колено
A_UP = 1215.0                                    # подъём трубы 14 за впускным коллектором (его конец a ≈ 1116)
BRK = [("11", "6219-61-7140", (450.5, 505.5)), ("20", "6219-61-7152", (785.0, 861.5))]     # кронштейны 11, 20: болты 12 / 21 (a) на борту блока
B_C27 = -12.8                                    # скоба 28 и кронштейн 27 (6219-61-7471) — на трубе 14, 0,34 м от её фланца (рис. 107)
# 20.12.2026: 11 — вперёд на 30 (543 → 513), 20 — назад на 30 (733 → 763): между ними на стенке топливный блок 6219-71-5580 (рис. 90 и
# фото — два источника; места кронштейнов — ОЦЕНКА). До рёбер блока ≥ 30 мм, до ушка болта 7 маслоохладителя (x 0,18) 7,5 мм.


def L2W(p):
    """Локальная точка (м) → Blender."""
    return Vector(O + np.asarray(p, float))


def mm(*a):
    return np.array(a, float) / 1000.0


def to_machine(a, b, c):
    """Точка системы насоса (мм) → машинные (x, y, z)."""
    p = L2W(mm(a, b, c)); return Vector((p.x, p.z, -p.y))


def _obj(coll, M, tag, pn, bm, mat, rho, mass=None):
    o = HF._obj(coll, M, tag, bm, mat, rho, True)
    return HW._mark(o, tag, pn, o["mass"] if mass is None else mass)


def _basis(a):
    a = Vector(a).normalized()
    u = Vector((1, 0, 0)) if abs(a.x) < 0.9 else Vector((0, 1, 0))
    u = (u - a * u.dot(a)).normalized()
    return a, u, a.cross(u)


def _rev(bm, c, a, prof, seg=48, closed=False):
    """Тело вращения: профиль [(r, t)] мм вокруг оси через c (мм) вдоль a; closed — замкнутый кольцевой профиль."""
    a, u, v = _basis(a); c = Vector(c) / 1000.0
    rings = [[bm.verts.new(L2W(c + a * (t / 1000.0) + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * (max(r, 0.05) / 1000.0)))
              for k in range(seg)] for r, t in prof]
    n = len(rings)
    for i in range(n if closed else n - 1):
        A, B = rings[i], rings[(i + 1) % n]
        for k in range(seg):
            bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
    if not closed:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _ring(bm, c, a, ri, ro, t0, t1, ch=0.4, seg=64):
    _rev(bm, c, a, [(ri + ch, t0), (ro - ch, t0), (ro, t0 + ch), (ro, t1 - ch), (ro - ch, t1), (ri + ch, t1), (ri, t1 - ch), (ri, t0 + ch)], seg, True)


def _torus(bm, c, a, R, r, seg=64, n=16):
    _rev(bm, c, a, [(R + r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)], seg, True)


def _plate(bm, org, ex, ey, poly, holes, t):
    """Плоская деталь: многоугольник poly (мм, в осях ex, ey от точки org) с отверстиями, толщина t вдоль ex × ey."""
    ex, ey = Vector(ex).normalized(), Vector(ey).normalized(); ez = ex.cross(ey); org = Vector(org)
    rings = [list(poly)] + [list(h) for h in holes]
    pts = [p for r in rings for p in r]
    tris = tessellate_polygon([[Vector((p[0], p[1], 0.0)) for p in r] for r in rings])
    W = lambda p, h: L2W((org + ex * p[0] + ey * p[1] + ez * h) / 1000.0)
    va = [bm.verts.new(W(p, 0.0)) for p in pts]; vb = [bm.verts.new(W(p, t)) for p in pts]
    for i, j, k in tris:
        bm.faces.new((va[k], va[j], va[i])); bm.faces.new((vb[i], vb[j], vb[k]))
    st = 0
    for r in rings:
        n = len(r)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((va[st + i], va[st + j], vb[st + j], vb[st + i]))
        st += n
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _circ(c, r, n=24, ph=0.013):
    return [(c[0] + r * math.cos(2 * math.pi * k / n + ph), c[1] + r * math.sin(2 * math.pi * k / n + ph)) for k in range(n)]


def _pipe(bm, pts, ro, ri, seg=24):
    """Труба вдоль точек pts (мм, система насоса), рамка без скручивания, торцы — кольца."""
    P = [Vector(p) / 1000.0 for p in pts]; n = len(P); ro, ri = ro / 1000.0, ri / 1000.0
    tg = [(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized() for i in range(n)]
    u = _basis(tg[0])[1]; Ro, Ri = [], []
    for i in range(n):
        u = (u - tg[i] * u.dot(tg[i])).normalized(); v = tg[i].cross(u)
        cs = [(math.cos(2 * math.pi * j / seg), math.sin(2 * math.pi * j / seg)) for j in range(seg)]
        Ro.append([bm.verts.new(L2W(P[i] + (u * c + v * s) * ro)) for c, s in cs])
        Ri.append([bm.verts.new(L2W(P[i] + (u * c + v * s) * ri)) for c, s in cs])
    for i in range(n - 1):
        for j in range(seg):
            k = (j + 1) % seg
            bm.faces.new((Ro[i][j], Ro[i][k], Ro[i + 1][k], Ro[i + 1][j])); bm.faces.new((Ri[i][j], Ri[i + 1][j], Ri[i + 1][k], Ri[i][k]))
    for j in range(seg):
        k = (j + 1) % seg
        bm.faces.new((Ro[0][j], Ri[0][j], Ri[0][k], Ro[0][k])); bm.faces.new((Ro[-1][j], Ro[-1][k], Ri[-1][k], Ri[-1][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _rod(bm, pts, r, seg=16):
    """Сплошной пруток вдоль точек pts (мм)."""
    P = [Vector(p) / 1000.0 for p in pts]; n = len(P); r = r / 1000.0
    tg = [(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized() for i in range(n)]
    u = _basis(tg[0])[1]; R = []
    for i in range(n):
        u = (u - tg[i] * u.dot(tg[i])).normalized(); v = tg[i].cross(u)
        R.append([bm.verts.new(L2W(P[i] + (u * math.cos(2 * math.pi * j / seg) + v * math.sin(2 * math.pi * j / seg)) * r)) for j in range(seg)])
    for i in range(n - 1):
        for j in range(seg):
            k = (j + 1) % seg
            bm.faces.new((R[i][j], R[i][k], R[i + 1][k], R[i + 1][j]))
    bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _path(pts, R):
    """Путь трубы со скруглёнными углами (мм → мм). HTO._round работает в МЕТРАХ (дробит прямые участки шагом 0,02 м):
    21.12.2026 точки передавались в мм — шаг 0,02 мм, ≈ 60 тыс. колец на трубу (труба 18: 4,0 млн граней, 730 тыс. складок
    от наложения колец; трубы 1, 5, 14 — 0,8…1,7 млн). Стало: перевод в м и обратно; 24 участка на изгиб — хорда изгиба
    R 60 отходит от дуги на 0,03 мм (допуск оптимизации 0,05 мм)."""
    return [tuple(p * 1000.0) for p in HTO._round([Vector(p) / 1000.0 for p in pts], R / 1000.0, 24)]


def _bolt(coll, M, tag, pn, base, a, d, L, washer=None):
    """Болт: опорная поверхность в base (мм), головка вдоль a, стержень длиной L (по каталогу) против a; washer = (номер, толщина) —
    шайба ложится на base, головка — на шайбу."""
    a = Vector(a).normalized(); base = Vector(base)
    if washer:
        bm = bmesh.new(); FST.ring_washer(bm, base / 1000.0, a, d / 2000.0 + 0.0005, d / 1000.0, washer[1] / 1000.0, conv=L2W)
        _obj(coll, M, tag + "_washer", washer[0], bm, "zinc", RHO_ST)
        base = base + a * washer[1]
    bm = bmesh.new(); FST.bolt(bm, base / 1000.0, a, d / 1000.0, L / 1000.0, conv=L2W)
    return _obj(coll, M, tag, pn, bm, "zinc", RHO_ST)


def _cy(Q, ax, c, R, h0, h1, r=0.0):
    return SD.cyl(Q, c, ax, R, h0, h1, r)


def _un(*f):
    return np.min(f, 0)


def _sdf(coll, M, tag, pn, field, lo, hi, step, mat, rho):
    G = SD.Grid(O, np.eye(3), mm(*lo), mm(*hi), step / 1000.0)
    bm = G.mesh_fn(field, 1e3)
    o = _obj(coll, M, tag, pn, bm, mat, rho); b = bmesh.new(); b.from_mesh(o.data)              # после слияния вершин у сетки поля бывает лишний треугольник-«лепесток»
    for _ in range(6):
        bad = [f for f in b.faces if any(len(e.link_faces) == 1 for e in f.edges)]
        if not bad or len(bad) > 40: break
        bmesh.ops.delete(b, geom=bad, context="FACES")
        if not any(len(e.link_faces) == 1 for e in b.edges): break
    if any(len(e.link_faces) == 1 for e in b.edges): bmesh.ops.holes_fill(b, edges=[e for e in b.edges if len(e.link_faces) == 1], sides=12)
    b.to_mesh(o.data); b.free(); return o


# ======================= корпус 1 =======================
def body_cavity(Q):
    cav = _un(_cy(Q, 0, (0, 0, 0), 34.0, -75.0, -47.0), _cy(Q, 0, (0, 0, 0), 18.0, -48.0, 5.0), _cy(Q, 0, (0, 0, 0), 29.0, 4.0, 17.0),
              _cy(Q, 0, (0, 0, 0), 16.0, 16.0, 43.0), _cy(Q, 0, (0, 0, 0), 22.0, 42.0, 58.0),
              _cy(Q, 0, (0, 0, 0), R_CH - 2.0, 57.0, A_REAR + 5.0))                        # черновые полости; точные расточки — bore_cutter
    vol = SD.capsule(Q, (76.0, 30.0, 8.0), (76.0, 145.0, 72.0), 17.0)                      # нагнетательный канал к окну «c»
    port = _cy(Q, 0, (0, PC[0], PC[1]), 37.0, 60.0, A_REAR + 5.0)
    tow = _run(Q, [(T_A, T_B, C_TOP + 25.0), (T_A, T_B, 168.0), (29.0, 160.0, 135.0), (29.0, 157.0, 60.0), (29.0, 145.0, LH[1] + 5.0)], 17.5)     # перепускная колонна: обходит окно «c» спереди
    low = _un(_cy(Q, 0, (0, LH[0], LH[1]), 25.0, 40.0, A_REAR + 5.0), SD.capsule(Q, (29.0, 145.0, LH[1] + 3.0), (42.0, LH[0], LH[1]), 17.5))
    sp = _un(_cy(Q, 0, (0, SP[0], SP[1]), 6.0, 34.0, A_REAR + 5.0), SD.capsule(Q, (35.0, 8.0, -2.0), (35.0, SP[0], SP[1]), 4.5))   # дренаж полости между уплотнениями
    cav = _un(cav, vol, port, tow, low, sp)
    hs = [_un(_cy(Q, 0, (0, b, c), 6.6, -5.0, 70.0), _cy(Q, 0, (0, b, c), 5.1, 69.0, A_REAR - 4.5)) for b, c in EAR22]
    hs += [_cy(Q, 0, (0, b, c), 5.1, A_REAR - L, A_REAR + 5.0) for L, (b, c) in zip((19.0, 19.0, 35.0, 35.0), HB18 + HB20)]
    hs += [_cy(Q, 0, (0, b, c), 4.25, A_REAR - 22.0, A_REAR + 5.0) for b, c in B43 + B46]
    hs += [_cy(Q, 2, (a, b, 0), 4.25, C_TOP - 23.0, C_TOP + 5.0) for a, b in T24]
    hs += [_cy(Q, ax, p, 8.0, *h) for ax, p, h in ((1, (29.0, 0, 53.0), (157.0, 220.0)), (1, (62.0, 0, LH[1]), (LH[0], 220.0)), (2, (62.0, LH[0], 0), (-140.0, LH[1])))]   # пробки 10, 16
    return _un(cav, *hs)


POLY_R = [(112, 176), (199, 176), (199, 135), (174, 0), (172, -124), (145, -124), (60, -96), (45, -40), (77, 55)]            # колонна у заднего торца (b, c), рис. 103: скос к камере — вдоль корпуса привода ТНВД
POLY_F = [(135, 176), (199, 176), (199, 135), (174, 0), (172, -124), (145, -124), (60, -96), (30, -40), (30, 38), (100, 42), (130, 52)]     # привалочная полоса у картера: перемычка ниже фланца привода ТНВД
PLUG_P = [((29.0, 187.0, 53.0), (0, 1, 0), "wp_plug10"), ((62.0, 177.0, LH[1]), (0, 1, 0), "wp_plug16"), ((62.0, LH[0], -129.0), (0, 0, -1), "wp_plug16")]     # пробки 10, 16: торец бобышки, ось


def FH_CLR(Q):
    """Зона венца шестерни привода правого ТНВД (вершины R 93,5) с зазором 1,5 мм: носок насоса R 49,9 заходил на 0,64 мм (испытание движением 23.12.2026). ОЦЕНКА."""
    y, z = HG.fph_c(); return _cy(Q, 0, (0, -z * (1000.0 if abs(z) < 10 else 1.0) - abs(ZC) * 1000.0, (y if abs(z) < 10 else y / 1000.0) * 1000.0 - YC * 1000.0), 95.0, -58.0, -17.0)


def body_field(Q):
    a, bc = Q[:, 0], Q[:, 1:3]; r = np.hypot(Q[:, 1], Q[:, 2])
    ch = SD.smax((r - np.interp(a, [26.0, 47.0], [58.0, R_CHO])) * 0.75, np.maximum(-a, a - A_REAR), 2.0)             # камера крыльчатки, впереди — горловина подшипника
    rim = _cy(Q, 0, (0, 0, 0), 92.0, 82.0, A_REAR, 3.0)                                                                # задний фланец камеры с ушками болтов 18
    for (b, c), (b1, c1) in zip(HB18, ((-8.0, 66.0), (-52.0, -36.0))):
        rim = SD.smin(rim, SD.extrude(SD.poly2d(bc, SD.hull_circles([(b, c, 13.0), (b1, c1, 24.0)], 24)), a, 78.0, A_REAR, 3.0), 6.0)
    d = SD.smin(ch, rim, 8.0)
    d = SD.smin(d, SD.capsule(Q, (92.0, -16.0, 100.0), (6.0, -35.0, 64.0), 11.0), 6.0)                                 # ребро от ушка вперёд к привалочной плоскости
    fl = SD.extrude(SD.poly2d(bc, SD.hull_circles([(0.0, 0.0, 58.0)] + [(b, c, 14.0) for b, c in EAR22], 24)), a, 0.0, 16.0, 3.0)
    for b, c in EAR22:
        fl = SD.smin(fl, _cy(Q, 0, (0, b, c), 13.0, 0.0, 92.0, 2.0), 6.0)
    d = SD.smin(d, fl, 6.0)
    col = SD.extrude(SD.poly2d(bc, [(p.x, p.y) if hasattr(p, "x") else tuple(p) for p in X_.rpoly(POLY_R, 9.0, 4)]), a, 28.0, A_REAR, 4.0)
    cof = SD.extrude(SD.poly2d(bc, [(p.x, p.y) if hasattr(p, "x") else tuple(p) for p in X_.rpoly(POLY_F, 9.0, 4)]), a, 0.0, 34.0, 4.0)
    tw = SD.box(Q, (T_A, 166.0, (C_TOP + 90.0) / 2), (50.0, 32.0, (C_TOP - 90.0) / 2 + 6.0), 9.0)                      # башня
    d = SD.smin(SD.smin(d, col, 10.0), SD.smin(cof, tw, 6.0), 6.0)
    for p, n, _ in PLUG_P:
        d = SD.smin(d, SD.capsule(Q, p, tuple(np.array(p) - 22.0 * np.array(n)), 14.0), 5.0)
        d = np.maximum(d, -np.maximum(((Q - np.array(p)) @ np.array(n, float)) * -1.0, np.linalg.norm(np.cross(Q - np.array(p), np.array(n, float)), axis=1) - 15.0))     # торец бобышки
    d = np.maximum(np.maximum(d, B_WALL205 - Q[:, 1]), np.maximum(-a, a - A_REAR))              # плоскости стыков и стенка блока
    d = np.maximum(d, Q[:, 2] - C_TOP)
    d = np.maximum(d, -np.maximum(Q[:, 0] - 36.0, Q[:, 1] + 61.0))                          # передняя нога блока R.H.: |z| до 264 на x −631…−600
    d = SD.smin(d, _cy(Q, 0, (0, 0, 0), 49.9, -55.0, 6.0, 1.0), 1.5)                        # носок с подшипником 8 (в окне картера)
    d = SD.smin(d, _cy(Q, 0, (0, 0, 0), 41.0, -69.0, -50.0, 1.0), 1.5)                      # его передняя часть — мимо обода большой промежуточной (R 144,4, межосевое 187,5)
    d = np.maximum(d, -FH_CLR(Q))                                                            # лыска под венец шестерни привода ТНВД R.H.
    return SD.smax(d, -body_cavity(Q), 0.8)


BORE = [(0.0, -76.0), (36.05, -76.0), (36.05, -67.6), (37.7, -67.6), (37.7, -65.6), (36.05, -65.6), (36.05, -46.0), (20.0, -46.0), (20.0, 2.3), (31.05, 2.3),
        (31.05, 18.7), (22.05, 18.7), (22.05, 29.0), (18.0, 29.0), (18.0, 40.7), (24.05, 40.7), (24.05, 55.0), (R_CH, 55.0), (R_CH, A_REAR + 6.0), (0.0, A_REAR + 6.0)]


def bore_cutter():
    """Точные расточки корпуса 1 по оси вала: гнёзда подшипников 8 и 7, канавка кольца 9, гнёзда уплотнений 6 и 5, камера крыльчатки."""
    bm = bmesh.new(); _rev(bm, (0, 0, 0), (1, 0, 0), BORE, 96)
    return bm


# ======================= корпус 12 (вход) =======================
HS_HULL = [(0.0, 0.0, 86.0), (LH[0], LH[1], 38.0)] + [(b, c, 15.0) for b, c in HB18 + HB20]
A_F12 = A_REAR + 14.0


def housing_cavity(Q):
    eye = SD.capsule(Q, (A_REAR - 5.0, 0.0, 0.0), (A_HS - 12.0, 0.0, -6.0), 40.0)
    duct = _cy(Q, 2, (A_HS, 0.0, 0), 37.0, C_BASE[0] - 5.0, -6.0)
    byp = _un(SD.capsule(Q, (A_REAR - 5.0, LH[0], LH[1]), (A_HS, LH[0] - 10.0, LH[1]), 24.0), SD.capsule(Q, (A_HS, LH[0] - 10.0, LH[1]), (A_HS, 20.0, LH[1]), 24.0))
    sp = _cy(Q, 0, (0, SP[0], SP[1]), 6.0, A_REAR - 5.0, A_REAR + 8.0)
    gr = [np.maximum(np.abs(np.hypot(Q[:, 1] - b, Q[:, 2] - c) - R) - w, np.abs(Q[:, 0] - A_REAR) - 2.4)           # канавки колец 13, 14, 15
          for b, c, R, w in ((0.0, 0.0, 73.4, 2.0), (LH[0], LH[1], 31.6, 1.6), (SP[0], SP[1], 9.4, 1.3))]
    hs = [_cy(Q, 0, (0, b, c), 6.6, A_REAR - 5.0, A_REAR + 60.0) for b, c in HB18 + HB20]
    hs += [_cy(Q, 0, (0, b, c), 13.5, A_REAR + 30.0, A_REAR + 70.0) for b, c in HB20] + [_cy(Q, 0, (0, b, c), 12.5, A_F12, A_F12 + 40.0) for b, c in HB18]   # опорные площадки
    hs += [_cy(Q, 2, (a, b, 0), 5.1, C_BASE[0] - 5.0, C_BASE[1] - 1.0) for a, b in B4]
    return _un(SD.smin(SD.smin(eye, duct, 10.0), byp, 6.0), sp, *gr, *hs)


def housing_field(Q):
    fl = SD.extrude(SD.poly2d(Q[:, 1:3], SD.hull_circles(HS_HULL, 32)), Q[:, 0], A_REAR, A_F12, 2.0)
    dome = SD.capsule(Q, (A_F12 - 30.0, 0.0, 0.0), (A_HS - 12.0, 0.0, -6.0), 47.0)
    duct = _cy(Q, 2, (A_HS, 0.0, 0), 45.0, C_BASE[1] - 2.0, -6.0)
    base = SD.box(Q, (A_HS, 0.0, (C_BASE[0] + C_BASE[1]) / 2), (63.0, 63.0, (C_BASE[1] - C_BASE[0]) / 2), 6.0)
    byp = _un(SD.capsule(Q, (A_F12 - 30.0, LH[0], LH[1]), (A_HS, LH[0] - 10.0, LH[1]), 31.0), SD.capsule(Q, (A_HS, LH[0] - 10.0, LH[1]), (A_HS, 20.0, LH[1]), 31.0))
    d = SD.smin(SD.smin(SD.smin(fl, dome, 10.0), SD.smin(duct, base, 8.0), 12.0), byp, 8.0)
    for b, c in HB20:
        d = SD.smin(d, _cy(Q, 0, (0, b, c), 14.0, A_REAR, A_REAR + 30.0, 2.0), 5.0)
    d = np.maximum(np.maximum(d, A_REAR - Q[:, 0]), np.where(Q[:, 0] < 146.0, B_WALL205, B_WALL + 2.8) - Q[:, 1])
    d = np.maximum(d, C_BASE[0] - Q[:, 2])
    return SD.smax(d, -housing_cavity(Q), 0.8)


# ======================= колено 36 =======================
P36 = [(A_REAR + 12.0, PC[0], PC[1]), (145.0, 139.0, 88.0), (198.0, 108.0, 36.0), (A_OC, B36, C_OC), (A_OC, B_OC + 12.0, C_OC)]          # фланец на корпусе 1 → вниз и назад под топливным насосом → окно блока


def _run(Q, pts, r):
    return _un(*[SD.capsule(Q, pts[i], pts[i + 1], r) for i in range(len(pts) - 1)])


def conn36_cavity(Q):
    cav = _un(_run(Q, [(A_REAR - 5.0,) + PC] + P36[1:4] + [(A_OC, B_OC - 5.0, C_OC)], 30.0), _cy(Q, 1, (A_OC, 0, C_OC), 37.0, B_OC - 5.0, B_OC + 14.0), _cy(Q, 2, (A36, B36, 0), 23.0, C36 - 5.0, C_OC))
    gr = np.maximum(np.abs(np.hypot(Q[:, 1] - PC[0], Q[:, 2] - PC[1]) - 46.5) - 1.9, np.abs(Q[:, 0] - A_REAR) - 2.4)                 # кольцо 38
    gr2 = np.maximum(np.abs(np.hypot(Q[:, 0] - A_OC, Q[:, 2] - C_OC) - 41.6) - 1.9, np.abs(Q[:, 1] - B_OC) - 2.4)                    # кольцо 37
    hs = [_cy(Q, 0, (0, b, c), 5.5, A_REAR - 5.0, A_REAR + 20.0) for b, c in B43 + B46] + [_cy(Q, 0, (0, b, c), 11.5, A_REAR + 12.0, A_REAR + 34.0) for b, c in B43 + B46]
    hs += [_cy(Q, 1, (a, 0, c), 5.5, B_OC - 5.0, B_OC + 20.0) for a, c in B42] + [_cy(Q, 1, (a, 0, c), 11.0, B_OC + 12.0, B_OC + 34.0) for a, c in B42]
    hs += [_cy(Q, 2, (a, b, 0), 4.25, C36 - 5.0, C36 + 24.0) for a, b in B7]
    hs += [_cy(Q, 0, (0, B36, C_OC), 13.0, A_OC, A_OC + 80.0), _cy(Q, 0, (0, B36, C_V), 4.0, A36 - 60.0, A36), _cy(Q, 1, (A36, 0, C_V), 5.0, B36, B36 + 60.0)]     # пробки 39, 40, кран 41
    return _un(cav, gr, gr2, *hs)


C_V = -46.0                                      # высота пробки 40 и крана 41 на горловине колена 36


def conn36_field(Q):
    f1 = SD.extrude(SD.poly2d(Q[:, 1:3], SD.hull_circles([(PC[0], PC[1], 51.0)] + [(b, c, 13.0) for b, c in B43 + B46], 32)), Q[:, 0], A_REAR, A_REAR + 12.0, 2.0)
    body = _run(Q, P36, 37.0)
    f2 = SD.extrude(SD.poly2d(Q[:, [0, 2]], SD.hull_circles([(A_OC, C_OC, 51.0)] + [(a, c, 13.0) for a, c in B42], 32)), Q[:, 1], B_OC, B_OC + 12.0, 2.0)
    neck = _cy(Q, 2, (A36, B36, 0), 31.0, C36 + 2.0, C_OC)
    f3 = SD.box(Q, (A36, B36, C36 + 8.0), (47.0, 47.0, 8.0), 6.0)
    f3 = np.maximum(f3, SD.poly2d(Q[:, 0:2], SD.hull_circles([(a, b, 10.0) for a, b in B7], 24)))
    for a, b in B7:
        f3 = SD.smin(f3, _cy(Q, 2, (a, b, 0), 9.0, C36, C36 + 27.0, 2.0), 3.0)
    bs = _un(_cy(Q, 0, (0, B36, C_OC), 19.0, A_OC, A_OC + 50.0, 2.0), _cy(Q, 0, (0, B36, C_V), 10.0, A36 - 42.0, A36, 2.0), _cy(Q, 1, (A36, 0, C_V), 11.0, B36, B36 + 41.0, 2.0))
    d = SD.smin(SD.smin(SD.smin(SD.smin(f1, body, 10.0), f2, 10.0), SD.smin(neck, f3, 8.0), 8.0), bs, 5.0)
    d = np.maximum(np.maximum(d, A_REAR - Q[:, 0]), np.maximum(B_OC - Q[:, 1], C36 - Q[:, 2]))
    return SD.smax(d, -conn36_cavity(Q), 0.8)


# ======================= корпус 23 (на башне), блок 27 =======================
PAD23 = [(72, 14), (72, 32), (44, 40), (-6, 46), (-24, 42), (-24, 26), (-6, 18), (-6, -12), (8, -27), (32, -27), (34, 12)]      # площадка на наружной грани (a, высота над C_TOP): 4 отверстия М10, рис. 103
H23 = [(62.0, 23.0), (-14.0, 34.0), (18.0, 8.0), (18.0, -16.0)]                          # резьбы площадки — под чужой кронштейн, номер НЕ УСТАНОВЛЕН


def conn23_field(Q):
    c0 = C_TOP + 1.0; h = Q[:, 2] - c0
    base = SD.box(Q, (T_A + 0.5, 166.0, c0 + C_23 / 2), (48.5, 32.0, C_23 / 2 + 0.01), 8.0)
    sock = _cy(Q, 1, (T_A, 0, C_P32), 31.0, T_B - 62.0, T_B + 16.0, 3.0)
    pad = SD.box(Q, (42.0, 204.0, (c0 + 40.0 + C_PAD) / 2), (50.0, 11.5, (C_PAD - c0 - 40.0) / 2), 5.0)                # площадка планки 27
    out = SD.extrude(SD.poly2d(np.stack([Q[:, 0], Q[:, 2] - C_TOP], 1), PAD23), Q[:, 1], 194.0, 208.5, 2.0)
    d = SD.smin(SD.smin(SD.smin(base, sock, 8.0), pad, 8.0), out, 4.0)
    d = np.maximum(np.maximum(d, -np.maximum(h, Q[:, 1] - 200.4)), Q[:, 2] - C_PAD)                                    # стык с башней (наружная площадка свисает снаружи неё)
    d = np.maximum(d, -np.maximum(Q[:, 0] - 2.0, Q[:, 1] - 171.5))                                                     # обход стенки картера шестерён
    cav = _un(_cy(Q, 2, (T_A, T_B, 0), 18.0, c0 - 5.0, C_P32), SD.capsule(Q, (T_A, T_B - 40.0, C_P32), (T_A, T_B, C_P32), 18.0), _cy(Q, 1, (T_A, 0, C_P32), 25.3, T_B - 70.0, T_B - 34.0),
              *[_cy(Q, 2, (a, b, 0), 5.5, c0 - 5.0, c0 + C_23 + 5.0) for a, b in T24], *[_cy(Q, 2, (a, b, 0), 11.5, c0 + C_23, c0 + C_23 + 40.0) for a, b in T24],
              *[_cy(Q, 2, (a, b, 0), 4.25, C_PAD - 26.0, C_PAD + 5.0) for a, b in P27], *[_cy(Q, 1, (a, 0, C_TOP + z), 4.25, 199.0 if z < 0 else 190.0, 215.0) for a, z in H23])
    return SD.smax(d, -cav, 0.8)


def block_bosses():
    """Прилив блока под трубу 32 с ушком болта 34: (точка, ось наружу, r, длина) — ОЦЕНКА места (рис. 103 даёт только сторону)."""
    L = Z_P32 - 0.200; o = Vector((0, 0, L))
    out = [(to_machine(T_A, B_BLK32, C_P32) + o, Vector((0, 0, -1)), 0.035, L), (to_machine(T_A, B_BLK32, C_P32 - 44.0) + o, Vector((0, 0, -1)), 0.013, L)]
    r = Vector((0, 0, 0.0438))                                                                # бобышки борта поддона под вторые болты кронштейнов 11 и 20 — как RAIL_BOSS
    return out + [(to_machine(a, RIM_B, RIM_C) + r, Vector((0, 0, -1)), 0.013, 0.0438) for a, _ in RIM_NEW]


def block_holes():
    """Отверстия в блоке (машинные координаты): (точка входа, ось внутрь, r, глубина) — гнездо трубы 32, окно и резьба фланца трубы 14,
    резьба болтов кронштейнов 11, 20, 27 и пластины 33."""
    inw = Vector((0, 0, 1))
    out = [(to_machine(T_A, B_BLK32, C_P32), inw, 0.0256, 0.030)]
    out += [(to_machine(T_A, B_BLK32, C_P32 - 44.0), inw, 0.00425, 0.020)]
    out += [(to_machine(a, RIM_B, RIM_C), inw, 0.0043, 0.022) for a, _ in RIM_NEW]
    p = to_machine(A_OC, B_OC, C_OC)                                                          # водяное окно под колено 36: Ø74, вниз от ниши переднего маслоохладителя (канал Ø40 — ОЦЕНКА)
    out += [(p, inw, 0.037, 0.045), (p + Vector((0.0004, 0, 0.0265)), Vector((0, 1, 0)), 0.020, 0.115)]
    out += [(to_machine(a, B_OC, c), inw, 0.00425, 0.030) for a, c in B42]
    return out


def _bearing(coll, M, tag, pn, a0, d, D, w, nb):
    bm = bmesh.new(); t = (D - d) / 2
    _ring(bm, (a0, 0, 0), (1, 0, 0), d / 2, d / 2 + 0.30 * t, 0.0, w, 0.8)
    _ring(bm, (a0, 0, 0), (1, 0, 0), D / 2 - 0.30 * t, D / 2, 0.0, w, 0.8)
    rb = 0.30 * t; Rm = (d + D) / 4
    for k in range(nb):
        th = 2 * math.pi * k / nb
        m = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=rb / 1000.0)
        bmesh.ops.translate(bm, verts=m["verts"], vec=L2W(mm(a0 + w / 2, Rm * math.cos(th), Rm * math.sin(th))))
    return _obj(coll, M, tag, pn, bm, "chrome", RHO_ST)


def impeller_field(Q):
    r = np.hypot(Q[:, 1], Q[:, 2]); th = np.arctan2(Q[:, 2], Q[:, 1]); a = Q[:, 0]
    hub = _un(_cy(Q, 0, (0, 0, 0), 21.0, 57.0, 90.0, 3.0), _cy(Q, 0, (0, 0, 0), 66.0, 57.0, 61.5, 1.0))
    N = 7; sp = th - 1.15 * np.log(np.maximum(r, 1.0) / 20.0)                             # лопатки — логарифмическая спираль, загнуты назад
    dv = np.abs(np.remainder(sp + math.pi / N, 2 * math.pi / N) - math.pi / N) * r * 0.66 - 2.6
    top = 90.0 - (r - 21.0) * 0.26                                                         # высота лопатки падает к ободу
    vane = np.maximum(np.maximum(dv, np.maximum(60.0 - a, a - top)), np.maximum(r - 66.0, 19.0 - r))
    d = SD.smin(hub, vane, 2.0)
    return np.maximum(d, 12.7 - r)


def build_pump(coll, M):
    HW._fig(FIG)
    X = (1, 0, 0)
    # ---- корпус 1, корпус 12, колено 36, корпус 23
    o = _sdf(coll, M, "wp_body", "6219-61-1150 (поз. 1)", body_field, (-72, -121, -132), (A_REAR + 2, 203, C_TOP + 2), 1.5, "steel", RHO_CI)
    HG.HB._boolean(o, bore_cutter()); HG.HB._weld(o); o["mass"] = HG.HB._vol(o) * RHO_CI
    _sdf(coll, M, "wp_housing", "6219-61-1120", housing_field, (A_REAR - 2, -121, C_BASE[0] - 2), (A_HS + 70, 190, 126), 1.5, "steel", RHO_CI)
    _sdf(coll, M, "wp_connector36", "6219-61-7110", conn36_field, (A_REAR - 2, B_OC - 2, C36 - 2), (A_OC + 90, 202, 179), 1.5, "steel", RHO_CI)
    _sdf(coll, M, "wp_connector23", "6266-62-7510", conn23_field, (-28, T_B - 66, C_TOP - 30), (104, 219, C_PAD + 2), 1.25, "steel", RHO_CI)
    # ---- вал 3, шестерня 4, подшипники 7, 8, кольцо 9, уплотнения 5, 6, крыльчатка 2
    bm = bmesh.new()
    _rev(bm, (0, 0, 0), X, [(0, -99.6), (14.0, -99.6), (15.0, -98.6), (15.0, -70.4), (19.0, -70.4), (19.0, -65.1), (15.0, -65.1), (15.0, 18.7), (12.5, 19.2),
                            (12.5, 92.0), (9.0, 92.0), (9.0, 100.0), (0, 100.0)], 48)
    _obj(coll, M, "wp_shaft", "6219-61-1230", bm, "steel_light", RHO_ST)
    xf, xb = HG.X_GK * 1e3 - 87.5, HG.X_GK * 1e3 - 70.5                                       # венец 17 мм в плоскости большой правой промежуточной
    g = HG.HE.gear(HG.N_WP, HG.HAND["wp"], HG.phases()["wp"], HG.XR, xf, xb, (YC * 1e3, ZC * 1e3),
                   [(39.0, xf), (36.5, xf + 3.0), (25.5, xf + 3.0), (22.5, xf - 2.0), (16.0, xf - 2.0), (15.0, xf - 1.0), (15.0, xb - 1.0), (16.0, xb), (39.0, xb)])
    HG._drill_bm(g, [((xf + 3.0, YC * 1e3 + 31.0 * math.cos(math.radians(a)), ZC * 1e3 + 31.0 * math.sin(math.radians(a))), (1, 0, 0), 3.4, 30.0) for a in (90, 210, 330)], 20)
    _obj(coll, M, "wp_gear", "6215-61-1160", g, "steel", RHO_ST)
    _bearing(coll, M, "wp_bearing8", "06340-06306", -65.0, 30.0, 72.0, 19.0, 8)
    _bearing(coll, M, "wp_bearing7", "06330-06206", 2.5, 30.0, 62.0, 16.0, 9)
    bm = bmesh.new()                                                                           # стопорное кольцо 9 с разрезом 20°
    _plate(bm, (-67.4, 0, 0), (0, 1, 0), (0, 0, 1), [(r * math.cos(math.radians(t)), r * math.sin(math.radians(t))) for r, ts in ((37.4, range(10, 351, 10)), (33.6, range(350, 9, -10))) for t in ts], [], 1.6)
    _obj(coll, M, "wp_snap_ring", "6162-63-1440", bm, "steel", RHO_ST)
    bm = bmesh.new(); _ring(bm, (20.5, 0, 0), X, 12.6, 21.9, 0.0, 8.0, 1.0)
    _obj(coll, M, "wp_oil_seal", "6150-61-1510", bm, "rubber", RHO_RB)
    bm = bmesh.new(); _ring(bm, (41.0, 0, 0), X, 12.6, 23.9, 0.0, 7.0, 1.0); _ring(bm, (48.2, 0, 0), X, 13.0, 20.0, 0.0, 8.0, 0.8)
    _obj(coll, M, "wp_water_seal", "6166-61-1511", bm, "steel_light", RHO_ST)
    _sdf(coll, M, "wp_impeller", "6219-61-1470", impeller_field, (56, -67, -67), (91, 67, 67), 0.8, "bronze", RHO_BR)
    # ---- кольца
    for tag, pn, c, a, R, r in (("wp_oring19", "07000-72100", (-2.3, 0, 0), X, 52.6, 2.25), ("wp_oring13", "07000-G2140", (A_REAR + 1.2, 0, 0), X, 73.4, 1.2),
                                ("wp_oring14", "07000-A2060", (A_REAR + 1.2, LH[0], LH[1]), X, 31.6, 1.2), ("wp_oring15", "07000-A2016", (A_REAR + 1.2, SP[0], SP[1]), X, 9.4, 1.1),
                                ("wp_oring38", "07000-G2090", (A_REAR + 1.2, PC[0], PC[1]), X, 46.5, 1.2), ("wp_oring37", "07000-G2080", (A_OC, B_OC + 1.2, C_OC), (0, 1, 0), 41.6, 1.2)):
        bm = bmesh.new(); _torus(bm, c, a, R, r); _obj(coll, M, tag, pn, bm, "rubber", RHO_RB)
    # ---- пробки 10, 16 с кольцами 11, 17; пробки 39, 40 и кран 41 колена 36
    for p0, a, tag in PLUG_P:
        bm = bmesh.new(); FST.hex_plug(bm, mm(*(Vector(p0) - Vector(a) * 12.0)), a, 0.0106, 0.020, conv=L2W)      # точка — торец бобышки: резьба 12 внутрь, кольцо в фаске под головкой
        _obj(coll, M, tag, "6215-81-9520", bm, "zinc", RHO_ST)
        bm = bmesh.new(); _torus(bm, Vector(p0) - Vector(a) * 0.95, a, 9.3, 0.95, 32, 10)
        _obj(coll, M, tag + "_oring", "6215-81-9720", bm, "rubber", RHO_RB)
    bm = bmesh.new(); FST.hex_plug(bm, mm(A_OC + 50.0 - 13.4, B36, C_OC), X, 0.0133, 0.024, conv=L2W)
    _obj(coll, M, "wp_plug39", "07043-70617", bm, "zinc", RHO_ST)
    bm = bmesh.new(); FST.stud(bm, mm(A36 - 31.5, B36, C_V), (-1, 0, 0), 0.008, 0.011, conv=L2W, socket=0.004)
    _obj(coll, M, "wp_plug40", "07043-70108", bm, "zinc", RHO_ST)
    bm = bmesh.new(); p = Vector((A36, B36 + 31.0, C_V)); n = Vector((0, 1, 0))                # сливной кран 41 — наружу из горловины: резьба, шестигранник, носик
    FST.stud(bm, mm(*p), n, 0.010, 0.010, conv=L2W); FST.hex_body(bm, Vector(mm(*(p + n * 10.0))), n, 0.011, 0.009, conv=L2W)
    _rev(bm, tuple(p + n * 19.0), tuple(n), [(0, 0), (5.0, 0), (5.0, 9.0), (3.5, 14.0), (0, 14.0)], 24)
    _obj(coll, M, "wp_drain_valve", "07730-50004", bm, "bronze", RHO_BR)
    # ---- крепёж насоса
    for b, c in EAR22:
        _bolt(coll, M, "wp_bolt22", "01011-81210", (-16.0, b, c), (-1, 0, 0), 12.0, 110.0)
    for b, c in HB18:
        _bolt(coll, M, "wp_bolt18", "01010-81230", (A_F12, b, c), X, 12.0, 30.0)
    for b, c in HB20:
        _bolt(coll, M, "wp_bolt20", "01011-81265", (A_REAR + 30.0, b, c), X, 12.0, 65.0, ("01643-31232", 2.5))
    for b, c in B43:
        _bolt(coll, M, "wp_bolt43", "01010-81030", (A_REAR + 12.0, b, c), X, 10.0, 30.0)
    for b, c in B46:                                                                           # поз. 44…46: проставка, кронштейн под жгут, болт М10 × 80
        bm = bmesh.new(); _ring(bm, (A_REAR + 12.0, b, c), X, 5.5, 10.0, 0.0, 44.0, 0.8); _obj(coll, M, "wp_spacer45", "6143-11-4290", bm, "zinc", RHO_ST)
        _bracket5860(coll, M, "wp_bracket44", (A_REAR + 56.0, b, c), X, (0, 1, 0)); _bolt(coll, M, "wp_bolt46", "01010-81080", (A_REAR + 60.0, b, c), X, 10.0, 80.0, ("01643-31032", 2.0))
    for a, c in B42:                                                                           # в блок, вокруг водяного окна
        _bolt(coll, M, "wp_bolt42", "01010-81040", (a, B_OC + 12.0, c), (0, 1, 0), 10.0, 40.0)
    c0 = C_TOP + 1.0
    bm = bmesh.new(); _plate(bm, (0, 0, C_TOP), (1, 0, 0), (0, 1, 0), SD.hull_circles([(T_A, T_B, 30.0)] + [(a, b, 9.0) for a, b in T24], 32),
                             [_circ((T_A, T_B), 18.0, 32)] + [_circ(p, 5.5, 12) for p in T24], 1.0)
    _obj(coll, M, "wp_gasket26", "6215-61-6531", bm, "rubber", RHO_RB)
    for a, b in T24:
        _bolt(coll, M, "wp_bolt24", "01011-81000", (a, b, c0 + C_23), (0, 0, 1), 10.0, 100.0, ("01643-31032", 2.0))
    # блок 27: планка на корпусе 23, 2 болта 28 вниз; болт 30 — стяжной в торец планки (назначение — НЕТ ДАННЫХ, ОЦЕНКА)
    ct = C_PAD; e0, e1 = LUG30[1], LUG30[1] + LUG30[3]
    pg = [(94.0, 194.5), (94.0, 215.5), (-9.0, 215.5), (-21.0, e1), (LUG30[0] - 12.0, e1), (LUG30[0] - 12.0, e0), (-24.0, e0), (-12.0, 194.5)]
    bm = bmesh.new(); _plate(bm, (0, 0, ct), (1, 0, 0), (0, 1, 0), pg, [_circ(q, 5.5, 12) for q in P27], 22.0)
    o27 = _obj(coll, M, "wp_block27", "6266-62-7520", bm, "steel", RHO_ST); pl = Vector((LUG30[0], LUG30[1] + LUG30[3], ct + LUG30[2]))
    HF._drill(o27, [(_eng(pl), _eng(pl - Vector((0, LUG30[3], 0))) - _eng(pl), 0.0056, LUG30[3] / 1000.0 + 0.002)])
    _bolt(coll, M, "wp_bolt30", "01010-81050", pl, (0, 1, 0), 10.0, 50.0, ("01643-31032", 2.0))
    import hd785_eng_lib as EL                                                                    # болт 50 = шайба 2 + ушко 21 + 27 резьбы: бобышка на кронштейне 23 генератора (рис. 124 — на нём лишние отверстия) — ОЦЕНКА
    q = _eng(pl - Vector((0, LUG30[3] + 0.3, 0))) * 1e3; d = _eng(pl - Vector((0, 50, 0))) - _eng(pl)
    EL.K(coll, M, FIG, "wp_").need("alt_bracket23@6219-81-6661", (q.x, q.y, q.z), (d.x, d.y, d.z), 4.25, 28.0, "болт 30 планки 27 водяного насоса (рис. 103)", boss=(13.0, 26.0))
    for a, b in P27:
        _bolt(coll, M, "wp_bolt28", "01010-81045", (a, b, ct + 22.0), (0, 0, 1), 10.0, 45.0, ("01643-31032", 2.0))
    # труба 32 с кольцами 35, пластина 33, болт 34
    b0, b1 = B_BLK32 - 28.0, T_B - 36.0; g = [B_BLK32 - 14.0, T_B - 52.0]
    prof = [(21.0, 0.0), (25.0, 0.0)]
    for gb in g:
        prof += [(25.0, gb - 1.5 - b0), (23.4, gb - 1.5 - b0), (23.4, gb + 1.5 - b0), (25.0, gb + 1.5 - b0)]
    bm = bmesh.new(); _rev(bm, (T_A, b0, C_P32), (0, 1, 0), prof + [(25.0, b1 - b0), (21.0, b1 - b0)], 48, True)
    _obj(coll, M, "wp_pipe32", "6215-61-7521", bm, "steel_light", RHO_ST)
    for b in g:
        bm = bmesh.new(); _torus(bm, (T_A, b, C_P32), (0, 1, 0), 24.35, 0.9, 48, 10)
        _obj(coll, M, "wp_oring35", "07000-G3045", bm, "rubber", RHO_RB)
    bm = bmesh.new(); _plate(bm, (T_A, B_BLK32 + 4.0, C_P32), (1, 0, 0), (0, 0, 1), SD.hull_circles([(0, 0, 33.0), (0.0, -44.0, 11.0)], 32), [_circ((0, 0), 25.4, 40), _circ((0.0, -44.0), 5.5, 12)], 4.0)
    _obj(coll, M, "wp_plate33", "6215-61-6520", bm, "steel", RHO_ST)
    _bolt(coll, M, "wp_bolt34", "01010-81020", (T_A, B_BLK32 + 4.0, C_P32 - 44.0), (0, 1, 0), 10.0, 20.0)
    build_tubes(coll, M)
    return coll


def _flange_plate(bm, org, ex, ey, poly, r_bore, bolts, r_b, t):
    _plate(bm, org, ex, ey, poly, [_circ((0, 0), r_bore, 40)] + [_circ(p, r_b, 12) for p in bolts], t)


def _eng(p):
    """Локальная точка насоса (мм) → оси двигателя (м; x назад, y вверх, z влево) для HF._drill и заявок на отверстия."""
    w = L2W(Vector(p) / 1000.0); return Vector((w[0], w[2], -w[1]))


def _bracket5860(coll, M, tag, p, n, e):
    """Кронштейн 6934-71-5860 (рис. 103, 107): уголок 4 × 25 с приварной гайкой М10. p — центр отверстия на опоре, n — наружу, e — куда смотрит стойка."""
    n, e, p = Vector(n), Vector(e), Vector(p); w = e.cross(n)
    prof = [(-13.0, 0.0), (18.0, 0.0), (20.8, 1.2), (22.0, 4.0), (22.0, 42.0), (18.0, 42.0), (18.0, 5.0), (17.0, 4.0), (-13.0, 4.0)]
    bm = bmesh.new(); _plate(bm, p - w * 12.5, e, n, prof, [], 25.0); q = p + e * 22.0 + n * 29.0
    FST.nut(bm, (q + e * 0.02) / 1000.0, e, 0.010, 0.008, conv=L2W)
    o = _obj(coll, M, tag, "6934-71-5860", bm, "zinc", RHO_ST)
    HF._drill(o, [(_eng(p + n * 4.0), _eng(p) - _eng(p + n * 4.0), 0.0055, 0.006), (_eng(q), _eng(q - e * 4.0) - _eng(q), 0.0055, 0.006)])
    return o


def build_tubes(coll, M):
    """Рис. 107: колено 1 от радиатора, перепускная труба 5 → 18 → 14 вдоль блока к его боковой стенке, муфты, кронштейны, хомуты."""
    HW._fig(FIG_T)
    # ---- колено 1 (6219-61-7130): фланец под корпус 12, труба Ø90 вниз-наружу, круглый фланец к шлангу радиатора
    c1 = C_BASE[0] - 1.0
    sq = [(-62.0, -62.0), (62.0, -62.0), (62.0, 62.0), (-62.0, 62.0)]; bl = [(a - A_HS, b) for a, b in B4]
    bm = bmesh.new(); _plate(bm, (A_HS, 0, c1 + 1.0), (1, 0, 0), (0, 1, 0), sq, [_circ((0, 0), 37.0, 40)] + [_circ(p, 6.6, 12) for p in bl], -1.0)
    _obj(coll, M, "wp_gasket3", "6215-61-7361", bm, "rubber", RHO_RB)
    # 22.12.2026: конец колена — квадратный фланец под патрубок радиатора 561-03-82160 (C0120-009001 рис. 193, [М82] сбоку: центр y 1,293, z 3,655 в машине,
    # нормаль 45° вперёд-вниз; x — по патрубку E радиатора −0,457) и фото двигателя side_pump (труба вниз до низа поддона, фланец косо вперёд);
    # было: круглый фланец «к шлангу» сбоку насоса, на 0,3 м выше
    import hd785_engine_pose as POSE
    Em = Vector((TUBE1_END[0], TUBE1_END[1], TUBE1_END[2]))
    w_ = Vector((0.0, 1.0, 0.0)); inv = POSE.matrix().inverted()
    def m2p(v, vec=False):                                                  # машина (x, y, z) -> система насоса (a, b, c), мм
        q = Vector((v[0], -v[2], v[1])); q = inv.to_3x3() @ q if vec else inv @ q
        x_, y_, z_ = q.x, q.z, -q.y
        return Vector((x_, -z_, y_)) if vec else Vector(((x_ - HG.X_GK) * 1000.0, (-z_ - abs(ZC)) * 1000.0, (y_ - YC) * 1000.0))
    e_end, e_dir = m2p(Em), m2p((0.0, -math.sqrt(0.5), math.sqrt(0.5)), True).normalized()
    RT1, RI1 = 52.0, 48.5
    pth = _path([(A_HS, 0, c1 - 12.0), (A_HS, 0, c1 - 60.0), tuple(e_end - e_dir * 165.0), tuple(e_end - e_dir * 12.0)], 110.0)
    bm = bmesh.new(); _pipe(bm, pth, RT1, RI1, 40)
    _flange_plate(bm, (A_HS, 0, c1), (1, 0, 0), (0, 1, 0), sq, RI1 - 7.0, bl, 6.6, -12.0)
    ev = Vector((0.0, 1.0, 0.0)); eu = e_dir.cross(ev).normalized()
    eb = [(sx * 52.0, sy * 52.0) for sx in (1, -1) for sy in (1, -1)]
    sq2 = [(-68.0, -68.0), (68.0, -68.0), (68.0, 68.0), (-68.0, 68.0)]
    _flange_plate(bm, e_end - e_dir * 16.0, tuple(eu), tuple(ev), sq2, RI1, eb, 5.1, 16.0)
    pb = Vector(pth[len(pth) // 2]); _ring(bm, pb, (0, -1, 0), 4.05, 9.0, 47.0, 58.0, 0.4, 24)       # бобышка пробки 2
    _obj(coll, M, "wp_tube1", "6219-61-7130", bm, "black", RHO_ST)
    bm = bmesh.new(); FST.stud(bm, mm(pb.x, pb.y - 49.0, pb.z), (0, -1, 0), 0.008, 0.009, conv=L2W, socket=0.004)
    _obj(coll, M, "wp_plug2", "07042-A0415", bm, "zinc", RHO_ST)
    for a, b in B4:
        _bolt(coll, M, "wp_bolt4", "01010-81230", (a, b, c1 - 12.0), (0, 0, -1), 12.0, 30.0)
    # ---- труба 5 (6219-61-7120): фланец под колено 36, вниз, назад и к блоку в коридор
    tri = SD.hull_circles([(a - A36, b - B36, 10.0) for a, b in B7], 24); b7 = [(a - A36, b - B36) for a, b in B7]
    bm = bmesh.new(); _plate(bm, (A36, B36, C36), (1, 0, 0), (0, 1, 0), tri, [_circ((0, 0), 23.0, 32)] + [_circ(p, 5.5, 12) for p in b7], -1.0)
    _obj(coll, M, "wp_gasket6", "6162-63-7390", bm, "rubber", RHO_RB)
    cf = C36 - 1.0
    p5 = _path([(A36, B36, cf - 9.0), (A36, B36, LANE_C), (352.0, B36, LANE_C), (412.0, LANE_B, LANE_C), (607.0, LANE_B, LANE_C)], 48.0)
    bm = bmesh.new(); _pipe(bm, p5, R_T, R_TI, 32); _flange_plate(bm, (A36, B36, cf), (1, 0, 0), (0, 1, 0), tri, R_TI, b7, 5.5, -10.0)
    _obj(coll, M, "wp_tube5", "6219-61-7120", bm, "black", RHO_ST)
    a9, b9 = B7[0]                                                                             # поз. 8…10: кронштейн под жгут под болтом М10 × 40
    _bracket5860(coll, M, "wp_bracket8", (a9, b9, cf - 10.0), (0, 0, -1), (0, 1, 0)); _bolt(coll, M, "wp_bolt9", "01010-81040", (a9, b9, cf - 14.0), (0, 0, -1), 10.0, 40.0, ("01643-31032", 2.0))
    for a, b in B7[1:]:
        _bolt(coll, M, "wp_bolt7", "01010-81030", (a, b, cf - 10.0), (0, 0, -1), 10.0, 30.0)
    # ---- труба 18, труба 14 с фланцем на корпусе термостатов, муфты 19
    AF, BF, CF, B16 = _pad14()                                                                 # центр площадки на задней грани корпуса термостатов и болты 16 (b, c)
    A_X, B_X, B_J = AF + 85.5, 238.0, 143.0            # поперечный участок проходит сквозь вырезы рёбер кронштейна 14 контроллера (рис. 141: вырезы на y 0,421); муфта B_J — снаружи кронштейна
    #                                                                # поперечный участок за корпусом термостатов; правый угол
    # труба 18 (рис. 107: S-образная): по коридору назад, подъём у заднего угла блока, назад и поворот поперёк
    bm = bmesh.new(); _pipe(bm, _path([(623.0, LANE_B, LANE_C), (900.0, LANE_B, LANE_C), (1080.0, B_X, LANE_C), (A_UP, B_X, LANE_C), (A_UP, B_X, CF), (A_X, B_X, CF), (A_X, B_J + 4.0, CF)], 62.0), R_T, R_TI, 32)
    _obj(coll, M, "wp_tube18", "6219-61-7410", bm, "black", RHO_ST)
    # труба 14: поперёк двигателя за корпусом термостатов, колено и фланец на его задней грани
    bm = bmesh.new()
    _pipe(bm, _path([(A_X, B_J - 4.0, CF), (A_X, BF, CF), (AF + 13.0, BF, CF)], 62.0), R_T, R_TI, 32)
    sq = SD.hull_circles([(q_, w_, 13.5) for q_ in (-45.5, 45.5) for w_ in (-45.5, 45.5)], 24); b16 = [(b - BF, c - CF) for b, c in B16]
    _plate(bm, (AF + 1.0, BF, CF), (0, 1, 0), (0, 0, 1), sq, [_circ((0, 0), R_TI, 32)] + [_circ(q, 6.6, 12) for q in b16], 12.0)
    _obj(coll, M, "wp_tube14", "6219-61-7420", bm, "black", RHO_ST)
    bm = bmesh.new(); _plate(bm, (AF, BF, CF), (0, 1, 0), (0, 0, 1), sq, [_circ((0, 0), R_TI, 32)] + [_circ(q, 6.6, 12) for q in b16], 1.0)
    _obj(coll, M, "wp_gasket15", "6215-61-7490", bm, "rubber", RHO_RB)
    for b, c in B16:
        _bolt(coll, M, "wp_bolt16", "01010-81250", (AF + 13.0, b, c), (1, 0, 0), 12.0, 50.0, ("01643-31232", 2.5))
    bm = bmesh.new(); _ring(bm, (A_X, B_J - 30.0, CF), (0, 1, 0), R_T + 0.1, R_T + 5.0, 0.0, 60.0, 1.0)      # муфта 19 на поперечном участке (14 — 18)
    _obj(coll, M, "wp_coupling_gasket", "07332-52000", bm, "hose", RHO_RB)
    bm = bmesh.new(); _ring(bm, (A_X, B_J - 26.0, CF), (0, 1, 0), R_T + 5.05, R_T + 7.0, 0.0, 52.0, 0.5)
    for s_ in (1, -1):
        _plate(bm, (A_X + R_T + 6.0, B_J - 26.0, CF + s_ * 2.0), (0, 1, 0), (1, 0, 0), [(0, 0), (52.0, 0), (52.0, 14.0), (0, 14.0)], [_circ((26.0 + da, 7.0), 3.3, 10) for da in (-14.0, 14.0)], -s_ * 3.0)
    _obj(coll, M, "wp_coupling_clamp", "07332-62000", bm, "zinc", RHO_ST)
    for db in (-14.0, 14.0):
        bm = bmesh.new(); FST.bolt(bm, mm(A_X + R_T + 13.0, B_J + db, CF + 5.0), (0, 0, 1), 0.006, 0.016, conv=L2W)
        FST.nut(bm, mm(A_X + R_T + 13.0, B_J + db, CF - 5.0 - 4.8), (0, 0, 1), 0.006, conv=L2W)
        _obj(coll, M, "wp_coupling_bolt", "07332-62000", bm, "zinc", RHO_ST)
    for a0 in (615.0,):                                                                  # муфта: резиновая манжета, обойма из двух половин, 2 стяжных болта
        bm = bmesh.new(); _ring(bm, (a0 - 30.0, LANE_B, LANE_C), (1, 0, 0), R_T + 0.1, R_T + 5.0, 0.0, 60.0, 1.0)
        _obj(coll, M, "wp_coupling_gasket", "07332-52000", bm, "hose", RHO_RB)
        bm = bmesh.new(); _ring(bm, (a0 - 26.0, LANE_B, LANE_C), (1, 0, 0), R_T + 5.05, R_T + 7.0, 0.0, 52.0, 0.5)
        for s in (1, -1):
            _plate(bm, (a0 - 26.0, LANE_B + R_T + 6.0, LANE_C + s * 2.0), (1, 0, 0), (0, 1, 0), [(0, 0), (52.0, 0), (52.0, 14.0), (0, 14.0)], [_circ((26.0 + da, 7.0), 3.3, 10) for da in (-14.0, 14.0)], s * 3.0)
        _obj(coll, M, "wp_coupling_clamp", "07332-62000", bm, "zinc", RHO_ST)
        for da in (-14.0, 14.0):
            bm = bmesh.new(); FST.bolt(bm, mm(a0 + da, LANE_B + R_T + 13.0, LANE_C + 5.0), (0, 0, 1), 0.006, 0.016, conv=L2W)
            FST.nut(bm, mm(a0 + da, LANE_B + R_T + 13.0, LANE_C - 5.0 - 4.8), (0, 0, 1), 0.006, conv=L2W)
            _obj(coll, M, "wp_coupling_bolt", "07332-62000", bm, "zinc", RHO_ST)
    # ---- кронштейны 11, 20, 27: уголок на стенке блока, седло 24 / 29, скоба 23 / 28, гайки 25 / 30, шайбы 26 / 31
    HW._fig(FIG_T); tk = 4.5; c_sh = LANE_C - R_T - 3.0; c_t = RIM_C + 11.0
    for pos, pn, (a1, a2) in BRK:                                                               # полка под трубой, стенка вверх к бобышкам борта поддона, болты 12 / 21 внутрь
        a0 = (a1 + a2) / 2.0; w = (a2 - a1) / 2.0 + 14.0
        prof = [(RIM_B, c_t), (RIM_B, c_sh - tk), (LANE_B + 46.0, c_sh - tk), (LANE_B + 46.0, c_sh), (RIM_B + tk, c_sh), (RIM_B + tk, c_t)]
        bm = bmesh.new(); _plate(bm, (a0 - w, 0, 0), (0, 1, 0), (0, 0, 1), prof, [], 2.0 * w)
        o = _obj(coll, M, "wp_bracket" + pos, pn, bm, "black", RHO_ST); hb = bmesh.new()
        for a in (a1, a2): HF_cyl(hb, (a, RIM_B - 2.0, RIM_C), (0, 1, 0), 5.5, tk + 4.0)
        for s in (1, -1): HF_cyl(hb, (a0, LANE_B + s * (R_T + 6.0), c_sh - tk - 2.0), (0, 0, 1), 5.6, tk + 4.0)
        HG.HB._boolean(o, hb)
        for a in (a1, a2): _bolt(coll, M, "wp_bracket_bolt", "01010-81025", (a, RIM_B + tk, RIM_C), (0, 1, 0), 10.0, 25.0, ("01643-31032", 2.0))
        _uclip(coll, M, (a0, LANE_B, LANE_C), (1, 0, 0), (0, 1, 0), tk)
    # кронштейн 27 — на трубе 14 (рис. 107): полка под трубой, стенка вниз, болты 32 спереди в приливы на верху картера маховика (место болтов — ОЦЕНКА)
    c27 = CF - R_T - 3.0; a27 = A_FL14 + 0.1; hb27 = [(b, BOLT27_C) for b in B27_B]
    prof = [(a27, BOLT27_C - 14.0), (a27 + tk, BOLT27_C - 14.0), (a27 + tk, c27 - tk), (A_X + 46.0, c27 - tk), (A_X + 46.0, c27), (a27, c27)]
    bm = bmesh.new(); _plate(bm, (0, B_C27 - 33.5, 0), (0, 0, 1), (1, 0, 0), [(c, a) for a, c in prof], [], 67.0)
    o = _obj(coll, M, "wp_bracket27", "6219-61-7471", bm, "black", RHO_ST); hb = bmesh.new()
    for b, c in hb27: HF_cyl(hb, (a27 - 2.0, b, c), (1, 0, 0), 5.5, tk + 4.0)
    for s in (1, -1): HF_cyl(hb, (A_X + s * (R_T + 6.0), B_C27, c27 - tk - 2.0), (0, 0, 1), 5.6, tk + 4.0)
    HG.HB._boolean(o, hb)
    for b, c in hb27:
        _bolt(coll, M, "wp_bracket_bolt", "01010-81025", (a27 + tk, b, c), (1, 0, 0), 10.0, 25.0, ("01643-31032", 2.0))
    _uclip(coll, M, (A_X, B_C27, CF), (0, 1, 0), (1, 0, 0), tk)


BOLT27_C = 415.2                                 # y 0,345: болты 32 — в резьбе М10 фланца кронштейна 14 контроллера, между его рёбрами (ОЦЕНКА; было — выдуманные приливы на картере маховика)
A_FL14 = 1304.0                                  # задняя грань фланца кронштейна 14 (x 671,5)
B27_B = (-32.8, 7.2)                             # болты 32: z −294 / −334 (hd785_el_ecu.B27)


def _uclip(coll, M, p, t, s, tk):
    """Седло 24 / 29, скоба 23 / 28 М10, шайбы 26 / 31, гайки 25 / 30. p — ось трубы, t — вдоль трубы, s — поперёк; полка толщиной tk под трубой."""
    p, t, s, u = Vector(p), Vector(t), Vector(s), Vector((0, 0, 1)); h = R_T + 3.0; rr = R_T + 6.0
    if t.dot(s.cross(u)) < 0: s = -s                                                            # правая тройка (s, u, t)
    seat = [(-22.0, -h), (22.0, -h)] + [((R_T + 0.2) * math.sin(math.radians(q)), -(R_T + 0.2) * math.cos(math.radians(q))) for q in range(56, -57, -8)]
    bm = bmesh.new(); _plate(bm, tuple(p - t * 12.0), tuple(s), tuple(u), seat, [], 24.0); _obj(coll, M, "wp_clip_seat", "07283-56170", bm, "zinc", RHO_ST)
    arc = [p + s * (rr * math.cos(math.radians(q))) + u * (rr * math.sin(math.radians(q))) for q in range(0, 181, 10)]
    bm = bmesh.new(); _rod(bm, [p + s * rr - u * 0.5] + arc + [p - s * rr - u * 0.5], 5.0)
    for k in (1, -1): FST.stud(bm, mm(*(p + s * (k * rr))), (0, 0, -1), 0.010, (h + tk + 14.0) / 1000.0, conv=L2W)
    _obj(coll, M, "wp_clip", "07283-36163", bm, "zinc", RHO_ST)
    for k in (1, -1):
        q = p + s * (k * rr) - u * (h + tk)
        bm = bmesh.new(); FST.ring_washer(bm, mm(*q), (0, 0, -1), 0.0055, 0.010, 0.002, conv=L2W); _obj(coll, M, "wp_clip_washer", "01643-31032", bm, "zinc", RHO_ST)
        bm = bmesh.new(); FST.nut(bm, mm(*(q - u * 2.0)), (0, 0, -1), 0.010, conv=L2W); _obj(coll, M, "wp_clip_nut", "01597-01009", bm, "zinc", RHO_ST)


def HF_cyl(bm, p0, a, r, L, seg=16):
    a, u, v = _basis(a); p0 = Vector(p0) / 1000.0
    ra = [bm.verts.new(L2W(p0 + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * (r / 1000.0))) for k in range(seg)]
    rb = [bm.verts.new(L2W(p0 + a * (L / 1000.0) + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * (r / 1000.0))) for k in range(seg)]
    bm.faces.new(ra); bm.faces.new(rb[::-1])
    for k in range(seg):
        bm.faces.new((ra[k], rb[k], rb[(k + 1) % seg], ra[(k + 1) % seg]))
