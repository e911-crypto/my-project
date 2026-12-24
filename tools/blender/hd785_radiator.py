"""Komatsu HD785-7 — радиатор в сборе 561-03-84301 и его обвязка на раме, версия 3 (22.12.2026):
C0110-019001 (рис. 182: опоры 1 / 2, охладители наддувочного воздуха 4, кожух 13, баки 16 / 20, крестовина 17, кронштейны),
C0110-019002 (рис. 183: сердцевины 1…3, уплотнения, подушки, рама 22 с конденсатором 31 и маслоохладителем 25, уголки 37…40),
C0110-019003A (рис. 184: пьедесталы 1 с шарнирами 2, тяги 13 с кронштейнами 12), C0110-019004 (рис. 185: щитки с резиновыми
кромками), C0110-019011 (рис. 192: сетка вентилятора, крышки 10 / 11 / 14, пластина 17). Облицовка M3110 — hd785_grille.py.
Таблица размеров и источники — docs/measure/cooling_C0110.md, раздел «Версия 3».

Все размеры сняты с четырёх видов [М82] в ОДНОМ масштабе 2,12 мм/пкс (22.12.2026; прежде горизонталь считалась по 2,264 мм/пкс —
радиатор был на 6,8 % шире): x = (601,5 − px_сзади)·S, y = 2,133 + (832,5 − py_сзади)·S = 2,133 + (779,5 − py_сбоку)·S,
z = 4,381 + (350 − px_сбоку)·S. Проверка масштаба: патрубок E Ø114,3 — 53 пкс (2,16), колено Ø103 — 49 пкс (2,10), [С] 950 пкс = 2,010 м
(2,116), наружная кромка щитков ±518,5 пкс = ±1,099 при облицовке ±1,108 по брошюре (2,137).

Строится в местных осях [М82] и сдвигается в машину на SHIFT (docs/measure/engine_pose.md). Оси машины: x — влево (+), y — вверх
от грунта, z — вперёд; Blender X = x, Y = −z, Z = y (hd785_frame._bl).
Проба: PYTHONPATH=<scratchpad>/bpy_site python3 tools/blender/hd785_radiator.py -- <файл.blend>
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Matrix
import hd785_frame as F
import hd785_fastener as FST
import hd785_engine_pose as POSE
from hd785_frame import _bl, _circ, _prism_uv, _rev
from hd785_exhaust_pipe import fillet, tube, superell, sweep_solid, circle
from hd785_front_support import rrect, hexa

STEEL, AL, RUB = 7850.0, 2700.0, 1150.0
G1, G2, G3, G4, G11 = "C0110-019001", "C0110-019002", "C0110-019003A", "C0110-019004", "C0110-019011"
EX, EY, EZ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
SHIFT = Vector((0.0, 0.225, 0.070))            # местные оси → машина

# ---- рама радиатора
XP = 0.876                                     # полуширина пакета сердцевин = внутренний край полок опор (сзади 188 / 1015 пкс)
XW, TW = 0.9285, 0.010                         # наружная грань стенки опоры (164 пкс), толщина
ZR, ZF, TF = 4.387, 4.645, 0.008               # задняя / передняя грани полок опоры, толщина полок
Y_S0, Y_ST2 = 1.250, 2.9075                    # низ опоры, верх её верхней плиты (под полкой кронштейна 27)
# ---- сердцевины: швы x +0,411 / +0,052 / −0,412 (сзади 401…414, 570…584, 787…800 пкс): поз. 3 — 445 мм (+x), поз. 2 — узкая, поз. 1 ×2
SEAM, GC, DC = (0.411, 0.052, -0.412), 0.006, 0.125
ZC0 = 0.5 * (ZR + ZF) - DC / 2
XIN = (0.5215, 0.2947, -0.0615, -0.5215)       # патрубки сверху (спереди 965, 858, 690, 473 пкс)
Y_H1, Y_H0, H_H = 2.900, 1.3885, 0.060          # верх верхнего / низ нижнего бачка сердцевины, высота бачка
Y_IN, R_IN = 2.8785, 0.0275                     # ось патрубка сердцевины (сбоку 426,5 пкс), наружный радиус Ø55
Z15 = (4.485, 4.547)                           # болты 15 по глубине
# ---- верхний бак 16, кронштейн 27
YTU0, YTU1, ZT0, ZT1 = 2.945, 3.100, 4.660, 4.829
ZW0, ZW1 = 4.610, 4.620                        # стенка кронштейна 27 (сбоку 237…243 пкс)
T_SH27 = 0.012
Y_SH = Y_ST2 + T_SH27                          # верх полки 27
XSH, Y_WT = 0.9625, 3.070                      # полуширина полки, верх стенки между косынками
GUS = (0.868, 0.298, -0.306, -0.870)           # косынки 27 (сзади 192, 461, 746, 1012 пкс)
OVW = ((0.5684, 0.459), (0.148, 0.234), (-0.150, 0.2435), (-0.6218, 0.459))   # овальные окна стенки (центр, длина)
OVS = ((-0.6405, 0.311), (-0.1485, 0.249), (0.1935, 0.136), (0.6375, 0.311))  # окна полки (сверху 258…368, 443…531, Ø584…632, 710…820)
PORT_A, PORT_M = ((0.5684, 2.993), (-0.5675, 2.993)), (-0.764, 3.005)         # входы A Ø60,5, подпитка Ø48,6
R_A, R_M = 0.03025, 0.0243
VENT = ((0.6255, 3.020), (-0.6295, 3.020)); R_V = 0.0055                      # штуцеры воздухоотвода Ø11 под рукав 3/8" (09483-10316, наруж. Ø18 — на фото CPH13045 виден рукав)
Z_PE = 4.555                                   # концы патрубков (сверху 896…900 пкс)
CAPS, X_LS, Z_TC = (-0.353, -0.226), -0.1125, 4.710                           # горловины, бобышка датчика уровня (сверху)
CAP_DIR = ((-1.0, 0.0, 0.0), (-0.80, 0.0, 0.60))                             # отводы горловин: рис. 189 (вправо; вправо-вперёд). Было (−0,82; −0,57) — назад, в кронштейн 27
B30 = ((0.828, 3.042), (0.628, 3.084), (0.367, 3.084), (0.367, 3.042), (0.124, 3.084), (0.0, 3.042), (-0.130, 3.084), (-0.372, 3.042),
       (-0.372, 3.084), (-0.524, 3.084))        # болты 30 (сзади)
# ---- нижний бак 20
YTL, YLH, YLB, XL = 1.384, 1.250, 0.898, 0.649
PORT_E, R_E = (-0.457, 0.911), 0.05715
PORT_D = (0.777, 1.333)
PORT_G = ((0.588, 1.093), (-0.586, 1.063))
PORT_F = (0.0, 1.137)
B_F = [(sx * 0.054, sy * 0.060) for sx in (1, -1) for sy in (1, -1)]
ZL0, ZL1 = 4.396, 4.631                        # задняя / передняя стенки бака (сбоку 343 / 232 пкс)
Z_E, Z_G, Z_F = 4.312, 4.258, 4.290            # торцы патрубков E / D, G, площадки F
# ---- кожух 13: плита перпендикулярна оси вентилятора (сбоку 448,446 → 388,1137 пкс: 4,97°)
R_RING, R_DISC, T_SH = 0.748, 0.800, 0.004     # отверстие 706 пкс (Ø1,497), наружный край кольца 755 пкс
Y_SB, Y_STP = 1.432, 2.845                     # низ / верх короба (сзади 1163 / 497 пкс)
R_NET = 0.784                                  # 12 болтов сетки (370 пкс, шаг 30°)
_A = POSE.vec(-1, 0, 0)                         # ось двигателя вперёд
AXF = Vector(_A).normalized()
AXU = Vector((0.0, AXF.z, -AXF.y))             # «вверх» в плоскости вентилятора
XE_FAN, YE_FAN = -1.1446, 0.4877               # середина лопастей в осях двигателя (hd785_fan, engine_pose.md). 24.12.2026: стояло 0,433 при новой посадке двигателя — кожух выходил на 55 мм ниже вентилятора
FANC = Vector(POSE.pt(XE_FAN, YE_FAN, 0.0)) - SHIFT
Z_PL = 4.236                                   # плита кожуха на высоте оси (сбоку: прямая 448 → 388 пкс)
S_PL = (Z_PL - FANC.z) / AXF.z                 # расстояние от середины лопастей до задней грани плиты вдоль оси
RC = FANC + AXF * S_PL                         # центр кольца кожуха на задней грани плиты
# ---- охладители 4 (561-03-81660)
ZAE, RAE, TAE = 4.7275, 0.0515, 0.004          # ось колен по z (сбоку 160…213 пкс), колено Ø103
ZAC0, ZAC1 = ZAE - 0.038, ZAE + 0.038          # сердцевина 76 мм
XAI, XAC = 0.140, 0.861                        # сердцевина по x (спереди 653 пкс; 721 мм [И])
YAE1, YAE0 = 2.766, 1.305                      # оси горизонтальных участков колен
YA1, YA0 = 2.6705, 1.4005                      # сердцевина по y (1270 мм [И], середина между коленами)
ZAT0, ZAT1 = 4.676, 4.779
XAT0, XAT1, HAT0, HAT1 = 0.132, 0.868, 0.075, 0.125
XAV, RAB, LAS = 0.996, 0.065, 0.156            # ось вертикального патрубка (спереди 227…275 пкс, прорезь щитков сзади 131 пкс), гиб, конец от оси горизонтали
XB11, YB11, YB23 = (0.683, 0.498, 0.3175), 2.720, 1.347                       # болты 11 / 23 (спереди 397, 484, 569 пкс)
XB8 = (0.5915, 0.4110)                         # изоляторы 6 с болтами 8 (спереди 440, 525 пкс)
# ---- рама 22, кронштейны 3
ZB0, ZB1, ZBF, XB = 4.800, 4.806, 4.848, 0.923
YB0, YB1, YBM = 1.310, 2.695, 1.848
Y3 = ((2.383, 2.605, (2.4245, 2.4925, 2.562)), (1.508, 1.730, (1.549, 1.619, 1.687)))   # кронштейны 3: низ, верх, болты
XB3 = 0.902
# ---- пьедестал 1, тяга 13
X_PIN, Y_PIN, R_PT, X_PED = 0.9625, 1.4275, 0.0275, 0.945
Y_PB = 1.153                                   # низ основания (в машине 1,378 — площадка рамы, [С])
X_ROD, Y_ROD = 0.9745, 2.323
X_POST = 1.100                                 # внутренняя полка стойки рамы = hd785_frame.POST_XI (сзади 84 пкс)
Z_LUG, T_LUG, Z_BR12 = 4.505, 0.017, 4.265
# ---- щитки
ZBF0 = 4.620                                   # плоскость щитков (сбоку 237 пкс), лист 3 мм, вперёд
X_SEAL, YBS0 = 1.0760, 1.221                  # боковина облицовки изнутри (1,0765) без 0,5 мм; низ стального листа щитков 13 / 19 — на 49 мм выше резины (рис. 185: 12 пкс при 243 пкс/м)
XBS, XBO, YBO1, YBO0 = 1.015, 1.099, 3.166, 1.172                             # край листа, наружный край резины, верх (касание облицовки; свободная кромка по [М82] 3,188 — отгиб 22 мм не построен), низ
Y_LP, R_LP = 1.869, 0.058                      # нижняя труба наддува сквозь щитки (сзади 957 пкс)
PAD = ((2.580, 4.4475), (2.012, 4.4475))       # площадки кронштейнов труб 019007 на стенке опоры: 0,105 × 0,075, 4 болта M12 ±33 × ±21


def to_machine(objs):
    d = _bl(SHIFT)
    for o in objs:
        o.data.transform(Matrix.Translation(d)); o.data.update()


def ringp(r, t, s=0.0):
    """Точка в осях кольца кожуха: радиус, угол (0 — влево по машине, 90° — вверх), смещение вдоль оси вперёд."""
    return RC + EX * (r * math.cos(t)) + AXU * (r * math.sin(t)) + AXF * s


HOLES = {}                                     # имя детали → [(точка входа, ось внутрь, r, глубина)]


def hole(o, p, a, r, L):
    HOLES.setdefault(o.name, []).append((Vector(p), Vector(a).normalized(), r, L))


NUTS = {}                                      # имя детали → [(точка на грани листа, ось от листа, d)] — приварные гайки


def weld_nut(o, p, a, d):
    """Приварная гайка за тонкой полкой (лист ≤ 8 мм — резьбы мало, проверка резьбы точками 22.12.2026): шестигранник
    S = 1,6 d, высота 0,8 d (ОЦЕНКА); входит в деталь, резьба сверлится вместе с полкой."""
    NUTS.setdefault(o.name, []).append((Vector(p), Vector(a).normalized(), d))


def add_nuts(objs):
    by = {o.name: o for o in objs}
    for name, L in NUTS.items():
        o = by[name]; v0 = F._volume_of(o); rho = o["mass"] / v0
        bm = bmesh.new(); bm.from_mesh(o.data)
        for p, a, d in L:
            u = a.orthogonal().normalized(); w = a.cross(u); rc = 1.6 * d / math.sqrt(3.0)
            rs = [[bm.verts.new(_bl(p + a * h + (u * math.cos(k * math.pi / 3) + w * math.sin(k * math.pi / 3)) * rc)) for k in range(6)]
                  for h in (0.0, 0.8 * d)]
            bm.faces.new(rs[0][::-1]); bm.faces.new(rs[1])
            for k in range(6):
                bm.faces.new((rs[0][k], rs[0][(k + 1) % 6], rs[1][(k + 1) % 6], rs[1][k]))
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(o.data); bm.free()
        for poly in o.data.polygons:
            poly.use_smooth = True
        o["mass"] = float(F._volume_of(o) * rho)


# ================================================================ общие
def _o(coll, M, name, bm, mat, rho, smooth=True):
    return F._obj(coll, M, name, bm, mat, rho, smooth)


def plate(bm, o, eu, ev, poly, t, holes=()):
    """Лист в плоскости (o; eu, ev) толщиной t по нормали eu × ev."""
    _sheet(bm, o, eu, ev, poly, t, holes)


def _sheet(bm, o, eu, ev, poly, t, holes=()):
    """Лист с отверстиями: триангуляция Делоне с заданными рёбрами. Прежняя (triangle_fill) на контуре, у которого несколько кромок лежат на одной прямой,
    давала вырожденные треугольники; сверловка их выбрасывала — открытые рёбра у щитка 81741, кронштейна 81622, рамы 85510 (24.12.2026)."""
    from mathutils.geometry import delaunay_2d_cdt
    o, eu, ev = Vector(o), Vector(eu), Vector(ev); w = eu.cross(ev).normalized() * t
    area = lambda c: 0.5 * sum(c[i][0] * c[(i + 1) % len(c)][1] - c[(i + 1) % len(c)][0] * c[i][1] for i in range(len(c)))
    loops = []
    for k, c in enumerate([poly] + [list(h) for h in holes]):
        c = [tuple(p) for i, p in enumerate(c) if math.dist(p, c[i - 1]) > 1e-7]
        loops.append(c if (area(c) > 0) == (k == 0) else c[::-1])
    pts, es, rng = [], [], []
    for c in loops:
        n0 = len(pts); pts += [Vector(p) for p in c]; es += [(n0 + i, n0 + (i + 1) % len(c)) for i in range(len(c))]; rng.append((n0, len(c)))
    vs, _, fs, ov, _, _ = delaunay_2d_cdt(pts, es, [], 1, 1e-7)

    def inside(c, x, y):
        k = False
        for i in range(len(c)):
            (x0, y0), (x1, y1) = c[i - 1], c[i]
            if (y0 > y) != (y1 > y) and x < x0 + (y - y0) / (y1 - y0) * (x1 - x0):
                k = not k
        return k
    mid = [(sum(vs[i].x for i in f) / len(f), sum(vs[i].y for i in f) / len(f)) for f in fs]
    fs = [f for f, (x, y) in zip(fs, mid) if inside(loops[0], x, y) and not any(inside(c, x, y) for c in loops[1:])]      # режим «с дырами» самой функции отверстия заливал
    assert len(vs) == len(pts), "лист: контур пересекает сам себя (%d точек вместо %d)" % (len(vs), len(pts))
    want = sum(area(c) for c in loops); got = sum(area([vs[i] for i in f]) for f in fs)
    assert abs(want - got) < 1e-6 + 1e-5 * want, "лист: площадь %.6f вместо %.6f" % (got, want)
    new = {ov[i][0]: i for i in range(len(vs))}
    lo = [bm.verts.new(_bl(o + eu * p.x + ev * p.y)) for p in vs]; hi = [bm.verts.new(_bl(o + eu * p.x + ev * p.y + w)) for p in vs]
    for f in fs:
        bm.faces.new([hi[i] for i in f]); bm.faces.new([lo[i] for i in f][::-1])
    for n0, n in rng:
        for i in range(n):
            a, b = new[n0 + i], new[n0 + (i + 1) % n]; bm.faces.new((lo[a], lo[b], hi[b], hi[a]))


def bx(bm, x0, x1, y0, y1, z0, z1):
    F._box(bm, min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1))


def cyl(bm, p, a, r, L, n=24):
    """Сплошной цилиндр с плоскими торцами (резец отверстий). Через _rev с r 0,0001 оставалась «игла» по оси отверстия
    (ошибка 21.12.2026 у ступицы 561-22-72715)."""
    a = Vector(a).normalized(); p = Vector(p)
    u = a.orthogonal().normalized(); w = a.cross(u)
    r0, r1 = [], []
    for k in range(n):
        t = 2 * math.pi * k / n
        d = u * (r * math.cos(t)) + w * (r * math.sin(t))
        r0.append(bm.verts.new(_bl(p + d))); r1.append(bm.verts.new(_bl(p + a * L + d)))
    bm.faces.new(r0[::-1]); bm.faces.new(r1)
    for k in range(n):
        j = (k + 1) % n
        bm.faces.new((r0[k], r0[j], r1[j], r1[k]))


def pipe(bm, p, a, ro, ri, L, n=24):
    _rev(bm, Vector(p), Vector(a), [(ri, 0.0), (ro, 0.0), (ro, L), (ri, L)], n)


def washer(coll, M, fig, pn, d, p, a, t=0.003, ro=None):
    bm = bmesh.new(); FST.ring_washer(bm, Vector(p), Vector(a).normalized(), d / 2 + 0.001, ro or d, t, conv=_bl)
    return _o(coll, M, "washer@%s@%s" % (pn, fig), bm, "zinc", STEEL)


def bolt(coll, M, fig, bpn, wpn, d, L, p, a, wt=None, into=(), thru=()):
    """Болт с шайбой: p — опорная плоскость, a — наружу. into — детали с резьбой, thru — со сквозным отверстием."""
    a = Vector(a).normalized(); p = Vector(p); out = []
    wt = wt if wt is not None else (0.0016 if d <= 0.010 else 0.0025 if d <= 0.016 else 0.003)
    if wpn:
        out.append(washer(coll, M, fig, wpn, d, p, a, wt)); p2 = p + a * wt
    else:
        p2 = p
    bm = bmesh.new(); FST.bolt(bm, p2, a, d, L, conv=_bl)
    out.append(_o(coll, M, "bolt@%s@%s" % (bpn, fig), bm, "zinc", STEEL))
    for o in thru:
        hole(o, p + a * 0.002, -a, d / 2 + 0.0008, L + 0.004)
    for o in into:
        hole(o, p + a * 0.002, -a, d / 2 - 0.0009, L + 0.003)
    return out


def nut(coll, M, fig, npn, wpn, d, p, a, wt=0.003):
    a = Vector(a).normalized(); p = Vector(p); out = []
    if wpn:
        out.append(washer(coll, M, fig, wpn, d, p, a, wt)); p = p + a * wt
    bm = bmesh.new(); FST.nut(bm, p, a, d, conv=_bl)
    out.append(_o(coll, M, "nut@%s@%s" % (npn, fig), bm, "zinc", STEEL))
    return out


def _islands(bm):
    """Связные оболочки сетки: списки граней."""
    bm.faces.ensure_lookup_table()
    seen, out = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        st, comp = [f], []
        seen.add(f.index)
        while st:
            g = st.pop(); comp.append(g)
            for v in g.verts:
                for h in v.link_faces:
                    if h.index not in seen:
                        seen.add(h.index); st.append(h)
        out.append(comp)
    return out


def _cut(o, cutbm):
    """Вычитание резца из детали по оболочкам (деталь — набор перекрывающихся оболочек: булево по всей сетке сразу
    ломается, как у рамы 19.12.2026). Каждая оболочка, рамка которой задета резцом, режется отдельно (EXACT); объём каждой
    сверяется до и после; масса пересчитывается пропорционально."""
    from mathutils import Matrix
    bmesh.ops.recalc_face_normals(cutbm, faces=list(cutbm.faces))
    cme = bpy.data.meshes.new("cut"); cutbm.to_mesh(cme); cutbm.free()
    cut = bpy.data.objects.new("cut", cme); bpy.context.scene.collection.objects.link(cut)
    cl = [Vector(v.co) for v in cme.vertices]
    cmin = Vector((min(v.x for v in cl), min(v.y for v in cl), min(v.z for v in cl)))
    cmax = Vector((max(v.x for v in cl), max(v.y for v in cl), max(v.z for v in cl)))
    src = bmesh.new(); src.from_mesh(o.data)
    v0 = F._volume_of(o)
    out = bmesh.new()
    for comp in _islands(src):
        part = bmesh.new(); vm = {}
        for f in comp:
            vs = []
            for v in f.verts:
                if v.index not in vm:
                    vm[v.index] = part.verts.new(v.co)
                vs.append(vm[v.index])
            part.faces.new(vs)
        P = [v.co for v in part.verts]
        lo = Vector((min(q.x for q in P), min(q.y for q in P), min(q.z for q in P)))
        hi = Vector((max(q.x for q in P), max(q.y for q in P), max(q.z for q in P)))
        hit = all(lo[i] <= cmax[i] and hi[i] >= cmin[i] for i in range(3))
        me = bpy.data.meshes.new("isl"); part.to_mesh(me); part.free()
        if hit:
            t = bpy.data.objects.new("isl", me); bpy.context.scene.collection.objects.link(t)
            pv0 = F._volume_of(t)
            m = t.modifiers.new("cut", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = cut
            new = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            bpy.data.objects.remove(t, do_unlink=True); bpy.data.meshes.remove(me); me = new
            tmp = bpy.data.objects.new("chk", me)
            pv1 = F._volume_of(tmp); bpy.data.objects.remove(tmp)
            assert pv1 >= 0.3 * pv0 - 1e-12, ("булево срезало оболочку", o.name, pv0, pv1)
        out.from_mesh(me); bpy.data.meshes.remove(me)
    mats = list(o.data.materials)
    new = bpy.data.meshes.new(o.data.name); out.to_mesh(new); out.free()
    for mt in mats:
        new.materials.append(mt)
    for poly in new.polygons:
        poly.use_smooth = True
    new.set_sharp_from_angle(angle=math.radians(35.0))                     # после булевой операции острые кромки терялись: плоский лист затенялся «подушкой»
    old = o.data; o.data = new; bpy.data.meshes.remove(old)
    bpy.data.objects.remove(cut, do_unlink=True); bpy.data.meshes.remove(cme)
    v1 = F._volume_of(o)
    assert 0.5 * v0 < v1 <= v0 * 1.001 + 1e-9, ("булево срезало лишнее", o.name, v0, v1)
    o["mass"] = float(o["mass"] * v1 / v0)


def drill_all(objs):
    by = {o.name: o for o in objs}
    n = 0
    for name, L in HOLES.items():
        if name not in by:
            continue
        cut = bmesh.new()
        for p, a, r, d in L:
            cyl(cut, p, a, r, d, 16); n += 1
        _cut(by[name], cut)
    print("  отверстий под крепёж %d в %d деталях" % (n, len(HOLES)))


# ================================================================ 019002: сердцевины
SEAM3 = -0.4135
CORES = (("561-03-81644", 0.414, XP, 0.5215), ("561-03-81654", 0.055, 0.408, 0.2947),
         ("561-03-81634", SEAM3 + 0.003, 0.049, -0.0588), ("561-03-81634", -XP, SEAM3 - 0.003, -0.5243))   # номер, x0, x1, патрубок сверху


def core_bolts(i):
    """Болты 15 сердцевины i по x: у швов — в 30 мм от кромки, у опор — в 45 мм (между окнами полки 27 и крайними косынками)."""
    _, x0, x1, _ = CORES[i]
    return (x0 + (0.045 if x0 < -0.8 else 0.030), x1 - (0.045 if x1 > 0.8 else 0.030))


def core(coll, M, i):
    """Сердцевина: 5 рядов плоских алюминиевых трубок ([М83]) между литыми бачками; трубки — рёбрами на гранях с шагом 10 мм;
    спереди вверху — патрубок Ø55 под рукав 20, снизу — патрубок Ø62 в гнездо нижнего бака с двумя кольцами 7 (рис. 183)."""
    pn, x0, x1, xi = CORES[i]
    bm = bmesh.new(); xc = 0.5 * (x0 + x1); ya, yb = Y_H0 + H_H, Y_H1 - H_H
    for a, b in ((x0, x0 + 0.004), (x1 - 0.004, x1)):
        bx(bm, a, b, ya, yb, ZC0, ZC0 + DC)
    for y0, y1 in ((Y_H0, ya), (yb, Y_H1)):
        F._prism_xz(bm, rrect(xc, ZC0 + DC / 2, x1 - x0, DC + 0.016, 0.012), y0, y1)
    bx(bm, x0 + 0.004, x1 - 0.004, ya, yb, ZC0 + 0.003, ZC0 + DC - 0.003)
    n = int((x1 - x0 - 0.012) / 0.010)
    for k in range(n):
        x = xc + (k + 0.5 - n / 2) * 0.010
        for z0 in (ZC0, ZC0 + DC - 0.003):
            bx(bm, x - 0.0009, x + 0.0009, ya, yb, z0, z0 + 0.003)
    zf = ZC0 + DC + 0.008
    pipe(bm, (xi, Y_IN, zf - 0.006), EZ, R_IN, R_IN - 0.003, 4.680 - zf + 0.006, 32)
    _rev(bm, Vector((xi, Y_IN, 4.680 - 0.014)), EZ, [(R_IN - 0.003, 0.0), (R_IN + 0.002, 0.001), (R_IN + 0.002, 0.006), (R_IN - 0.003, 0.007)], 32)
    pipe(bm, (xc, Y_H0 + 0.006, ZC0 + DC / 2), -EY, 0.031, 0.026, 0.040, 32)
    return _o(coll, M, "core@%s@%s" % (pn, G2), bm, "grille", AL * 0.20, False)


def cores(coll, M, UT, LT, B27):
    """Сердцевины 1…3 с уплотнениями 4…6, подушками 8 и кольцами 7 снизу; подвеска сверху: кронштейны 11 на стенке 27 (болты 13),
    подушки 9 с втулками 10 сквозь полку, плиты 12, болты 15 в бачок, шимы 44 / 45 под втулками; колена 17 от верхнего бака."""
    out, CO = [], []
    zc = ZC0 + DC / 2
    for i in range(4):
        CO.append(core(coll, M, i)); out.append(CO[-1]); xc = 0.5 * (CORES[i][1] + CORES[i][2])
        for y in (Y_H0 - 0.012, Y_H0 - 0.024):                            # два кольца 7 на нижнем патрубке, в гнезде нижнего бака
            bm = bmesh.new(); FST.ring_washer(bm, Vector((xc, y, zc)), -EY, 0.0310, 0.0345, 0.0035, conv=_bl)
            out.append(_o(coll, M, "oring@426-03-31220@%s" % G2, bm, "rubber", RUB))
        bm = bmesh.new()                                                   # подушка 8: плита с отверстием под сердцевиной
        plate(bm, (xc - 0.10, Y_H0 - 0.004, zc + 0.055), EX, -EZ, [(0, 0), (0.20, 0), (0.20, 0.11), (0, 0.11)], 0.004,
              [_circ(0.10, 0.055, 0.0365, 32)[::-1]])
        out.append(_o(coll, M, "cushion@561-03-81550@%s" % G2, bm, "rubber", RUB))
        hole(LT, (xc, YTL + 0.001, zc), -EY, 0.0345, 0.045)
    for xs in (0.411, 0.052, SEAM3):                                       # уплотнения 5 по швам: спереди и сзади (рис. 183: 6 длинных полос)
        for z0 in (ZC0 - 0.002, ZC0 + DC):
            bm = bmesh.new(); bx(bm, xs - 0.006, xs + 0.006, Y_H0 + H_H + 0.004, Y_H1 - H_H - 0.004, z0, z0 + 0.002)
            out.append(_o(coll, M, "seal@561-03-81171@%s" % G2, bm, "rubber", RUB))
    for s in (1, -1):                                                     # уплотнения 6 по краям пакета
        bm = bmesh.new(); bx(bm, s * XP, s * (XP + 0.0018), Y_H0 + H_H, Y_H1 - H_H, ZC0 + 0.01, ZC0 + DC - 0.01)
        out.append(_o(coll, M, "seal@561-03-81180@%s" % G2, bm, "rubber", RUB))
    for z0 in (ZC0 - 0.011, ZC0 + DC + 0.008):                            # уплотнение 4 (×2): длинные полосы вдоль низа пакета
        bm = bmesh.new(); bx(bm, -XP + 0.004, XP - 0.004, Y_H0 + 0.010, Y_H0 + 0.030, z0, z0 + 0.003)
        out.append(_o(coll, M, "packing@561-03-81670@%s" % G2, bm, "rubber", RUB))
    shims = [0.0015] * 5 + [0.0005] * 10 + [0.0]                          # 44: 0,5 мм × 10, 45: 1,5 мм × 5 — на 16 болтов 15 (выверка высоты)
    n = 0
    for i in range(4):
        for xb in core_bolts(i):
            bm = bmesh.new(); t, w, y0b = 0.006, 0.022, Y_SH + 0.0015      # кронштейн 11: полка над полкой 27, стойка на стенке 27, косынка
            plate(bm, (xb - w, y0b, ZW0 - t), EX, EY, [(0, 0), (2 * w, 0), (2 * w, 0.036), (0, 0.036)], t)
            zr = Z15[0] - 0.022
            F._prism_xz(bm, [(xb - w, zr), (xb + w, zr), (xb + w, ZW0 - t), (xb - w, ZW0 - t)], y0b, y0b + t,
                        [_circ(xb, z, 0.0147, 24)[::-1] for z in Z15])
            F._prism_zy(bm, [(ZW0 - t, y0b + t), (ZW0 - t, y0b + 0.034), (Z15[1] + 0.026, y0b + t)], xb - 0.0025, xb + 0.0025)
            br = _o(coll, M, "bracket@561-03-81590@%s" % G2, bm, "black", STEEL); out.append(br)
            for dx in (-0.0125, 0.0125):
                p = Vector((xb + dx, y0b + 0.0245, ZW0 - t))
                out += bolt(coll, M, G2, "01010-81025", "01643-31032", 0.010, 0.025, p, -EZ, thru=[br], into=[B27])
                weld_nut(B27, (xb + dx, y0b + 0.0245, ZW1), EZ, 0.010)
            for z in Z15:
                sh = shims[n]; n += 1; y0 = Y_H1 + sh
                if sh:
                    bm = bmesh.new(); FST.ring_washer(bm, Vector((xb, Y_H1, z)), EY, 0.0055, 0.0140, sh, conv=_bl)
                    out.append(_o(coll, M, "shim@%s@%s" % ("561-03-82240" if sh < 0.001 else "561-03-82250", G2), bm, "zinc", STEEL))
                bm = bmesh.new(); pipe(bm, (xb, y0 + 0.001, z), EY, 0.0145, 0.0072, 0.032)
                out.append(_o(coll, M, "cushion@561-03-81560@%s" % G2, bm, "rubber", RUB))
                bm = bmesh.new(); pipe(bm, (xb, y0, z), EY, 0.0071, 0.0053, 0.034)
                out.append(_o(coll, M, "collar@561-03-81580@%s" % G2, bm, "zinc", STEEL))
                bm = bmesh.new(); FST.ring_washer(bm, Vector((xb, y0 + 0.034, z)), EY, 0.0053, 0.017, 0.0025, conv=_bl)
                out.append(_o(coll, M, "plate@207-03-75590@%s" % G2, bm, "zinc", STEEL))
                out += bolt(coll, M, G2, "01010-81060", "", 0.010, 0.060, Vector((xb, y0 + 0.0365, z)), EY, into=[CO[i]])
                hole(B27, (xb, Y_SH + 0.002, z), -EY, 0.0165, 0.016)
    # колено 17 (561-03-81540) под дном верхнего бака: фланец с прокладкой 16 и двумя болтами 18 (M10×25) вверх, гиб назад к патрубку
    # сердцевины; рукав 20 (561-03-81530) и по два хомута 21 на конец
    zt = 4.767
    for i in range(4):
        xc = CORES[i][3]; yb = YTU0
        bm = bmesh.new(); FST.ring_washer(bm, Vector((xc, yb, zt)), -EY, 0.026, 0.040, 0.0015, conv=_bl)
        out.append(_o(coll, M, "gasket@426-03-37380@%s" % G2, bm, "rubber", RUB))
        bm = bmesh.new()
        plate(bm, (xc - 0.055, yb - 0.0115, zt + 0.040), EX, -EZ, rrect(0.055, 0.040, 0.110, 0.080, 0.018), 0.010,
              [_circ(0.055, 0.040, R_IN - 0.003, 32)[::-1]])
        P = fillet([Vector((xc, yb - 0.004, zt)), Vector((xc, Y_IN, zt)), Vector((xc, Y_IN, 4.687))], 0.050, 14, 0.008)
        tube(bm, P, R_IN, R_IN - 0.003, 32)
        t17 = _o(coll, M, "tube@561-03-81540@%s" % G2, bm, "black", STEEL); out.append(t17)
        for dx in (-0.044, 0.044):
            out += bolt(coll, M, G2, "01010-81025", "01643-31032", 0.010, 0.025, Vector((xc + dx, yb - 0.0115, zt)), -EY, thru=[t17], into=[UT])
            weld_nut(UT, (xc + dx, yb + 0.005, zt), EY, 0.010)
        hole(UT, (xc, yb - 0.001, zt), EY, 0.026, 0.008)
        bm = bmesh.new(); pipe(bm, (xc, Y_IN, 4.656), EZ, R_IN + 0.0055, R_IN + 0.0003, 0.056, 40)
        out.append(_o(coll, M, "hose@561-03-81530@%s" % G2, bm, "hose", RUB))
        for z in (4.6615, 4.6725, 4.6955, 4.7065):
            bm = bmesh.new(); r = R_IN + 0.0057
            _rev(bm, Vector((xc, Y_IN, z - 0.004)), EZ, [(r, 0), (r + 0.0012, 0), (r + 0.0012, 0.008), (r, 0.008)], 40)
            bx(bm, xc + r + 0.0003, xc + r + 0.0110, Y_IN - 0.009, Y_IN + 0.009, z - 0.0045, z + 0.0045)
            FST.stud(bm, Vector((xc + r + 0.0060, Y_IN - 0.020, z)), EY, 0.005, 0.034, conv=_bl)
            FST.hex_body(bm, Vector((xc + r + 0.0060, Y_IN - 0.024, z)), EY, 0.0035, 0.004, conv=_bl)
            out.append(_o(coll, M, "clamp@07299-00070@%s" % G2, bm, "zinc", STEEL))
    return out


# ================================================================ 019001: опоры, верхний бак, кронштейн 27, нижний бак
Z_FEET = ((4.4145, 4.474), (4.5605, 4.6195))             # лапы опоры: задняя и передняя площадки под концы шарнира 2
Z_PB = (4.447, 4.5865)                                # болты 11 (сбоку 257 и 323 пкс)


def supports(coll, M):
    """Опоры 1 (561-03-81121, слева) и 2 (561-03-81131, справа): швеллер 260 × 51 (стенка снаружи), сверху плита под полку
    кронштейна 27, снаружи внизу — две лапы под концы шарнира пьедестала с косынками, на высоте тяги — ухо между двумя
    полками; на стенке — площадки 105 × 75 под кронштейны труб наддува 019007 (4 резьбы M12). Рис. 182, 184, 185, [М82]."""
    out = {}
    for s, pn in ((1, "561-03-81121"), (-1, "561-03-81131")):
        bm = bmesh.new()
        bx(bm, s * (XW - TW), s * XW, Y_S0, Y_ST2 - 0.010, ZR, ZF)
        for z0 in (ZR, ZF - TF):
            bx(bm, s * (XP + 0.002), s * (XW - TW), Y_S0, Y_ST2 - 0.010, z0, z0 + TF)
        bx(bm, s * (XP + 0.002), s * XSH, Y_ST2 - 0.010, Y_ST2, ZR, ZF)
        plate(bm, (0, 0, ZR), EX, EY, [(s * XW, 2.80), (s * XSH, Y_ST2 - 0.010), (s * XW, Y_ST2 - 0.010)][::s], TF)
        plate(bm, (0, 0, ZF - TF), EX, EY, [(s * XW, 2.80), (s * XSH, Y_ST2 - 0.010), (s * XW, Y_ST2 - 0.010)][::s], TF)
        # лапы под шарнир пьедестала и косынки над ними / под ними (сзади 133…163 пкс, y 1,25…1,65)
        for (za, zb), zg, zu in zip(Z_FEET, (Z_FEET[0][0], Z_FEET[1][0]), (Z_FEET[0][0], Z_FEET[1][1] - 0.008)):
            bx(bm, s * XW, s * 0.995, 1.435, 1.455, za, zb)
            plate(bm, (0, 0, zg), EX, EY, [(s * XW, 1.455), (s * 0.985, 1.455), (s * XW, 1.650)][::s], 0.008)
            plate(bm, (0, 0, zu), EX, EY, [(s * XW, 1.255), (s * 0.985, 1.435), (s * XW, 1.435)][::s], 0.008)
        # ухо тяги 13: вертикальный лист с выкружками, полки сверху и снизу на всю глубину опоры
        lug = [(XW, 2.255), (0.950, 2.2625), (0.985, 2.2675), (1.015, 2.285), (1.027, 2.323), (1.015, 2.361), (0.985, 2.3785), (0.950, 2.3835), (XW, 2.391)]
        plate(bm, (0, 0, Z_LUG), EX, EY, [(s * u, v) for u, v in lug][::s], T_LUG, [_circ(s * X_ROD, Y_ROD, 0.020, 24)[::-1]])
        for y0 in (2.2545, 2.3835):
            F._prism_xz(bm, [(s * XW, ZR), (s * 0.945, ZR), (s * 0.985, Z_LUG - 0.02), (s * 0.985, Z_LUG + T_LUG + 0.02), (s * 0.945, ZF), (s * XW, ZF)][::s],
                        y0, y0 + 0.008)
        for y, z in PAD:                                                   # площадки кронштейнов труб 019007
            F._prism_zy(bm, rrect(z, y, 0.075, 0.105, 0.004), *sorted((s * XW, s * (XW + 0.009))), [_circ(z, y, 0.025, 32)[::-1]])
        out[s] = _o(coll, M, "support@%s@%s" % (pn, G1), bm, "black", STEEL)
    return out


def _slotpoly(cx, cy, L, h, n=12):
    r = h / 2; a = L / 2 - r
    return [(cx + a + r * math.cos(t), cy + r * math.sin(t)) for t in [-math.pi / 2 + math.pi * k / n for k in range(n + 1)]] + \
           [(cx - a + r * math.cos(t), cy + r * math.sin(t)) for t in [math.pi / 2 + math.pi * k / n for k in range(n + 1)]]


OVW = ((0.5966, 0.403), (0.1485, 0.235), (-0.1505, 0.239), (-0.5955, 0.405))   # окна стенки 27 (сзади 225…415, 476…587, 616…729 пкс)
B30 = tuple((x, y) for x in (0.832, 0.352, 0.0, -0.362, -0.832) for y in (3.042, 2.987))   # болты 30: ряд y 3,042 — [М82] сзади, нижний — ОЦЕНКА
B_BAF = {1: (0.632, 0.404, 0.134), -1: (-0.130, -0.421, -0.634)}             # болты щитков 1 / 4 в язычках нижней кромки, рис. 185 (k 260 пкс/м); [М82] сзади: 0,630 / 0,376 / 0,124 и 0,130 / 0,382, третий справа закрыт выноской (был 0,588 — это другая деталь)
Y_BAF, Y_BAFE = 3.0885, (3.065, 2.973)                                        # верхний ряд; концевые болты щитков 1 / 4 на x 0,945 ([М82] 3,065; шаг 92 — рис. 185)
X_BAFE, X18, Y18R, Y18F = 0.945, 0.9025, (3.057, 3.010), (2.878, 2.833)      # болты 18 верхнего бака: сзади сквозь стенку 27, спереди в опору
Z_EAR, T_EAR = ZF, 0.008                                                       # концевая плита бака на передней полке опоры


def upper_tank(coll, M, SUP):
    """Верхний бак 561-03-81110 — сварная коробка перед стенкой 27, над охладителями (рис. 182, [М82], фото CPH13045 / 13055):
    сзади патрубки A ×2, подпитки и воздухоотвода, стойки под болты 30 и щитков, концевые плиты с «ухом» вниз (болты 18: сзади сквозь
    стенку 27 и спереди в передние полки опор); на крыше — две горловины с пробками 23 и бобышка датчика уровня. Кронштейн 27
    (561-03-81622): стенка с овальными окнами, полка на опорах (болты 28 × 18) с окнами, четыре косынки, задний отгиб вверх."""
    t = 0.005
    bm = bmesh.new()
    bx(bm, -XP, XP, YTU0, YTU0 + t, ZT0, ZT1 + 0.008)                      # дно с передним свесом 8 мм
    bx(bm, -XP, XP, YTU1 - t, YTU1, ZT0, ZT1)
    for z0 in (ZT0, ZT1 - t):
        bx(bm, -XP, XP, YTU0 + t, YTU1 - t, z0, z0 + t)
    ear = [(0.735, 2.947), (0.755, 2.930), (0.845, 2.825), (0.876, 2.815), (0.876, 2.712), (0.915, 2.712), (0.965, 2.900), (0.965, 3.085),
           (0.950, 3.100), (0.872, 3.100), (0.872, 2.947)]
    for s in (1, -1):
        bx(bm, s * (XP - t), s * XP, YTU0 + t, YTU1 - t, ZT0 + t, ZT1 - t)
        plate(bm, (0, 0, Z_EAR), EX, EY, [(s * u, v) for u, v in ear][::s], T_EAR)
        for y in Y18R:
            cyl(bm, (s * X18, y, ZW1), EZ, 0.013, Z_EAR - ZW1 + 0.002, 20)
        for y in Y_BAFE:
            cyl(bm, (s * X_BAFE, y, ZBF0 + 0.003), EZ, 0.012, Z_EAR - ZBF0 - 0.001, 20)
        for x in B_BAF[s]:
            cyl(bm, (x, Y_BAF, ZBF0 + 0.003), EZ, 0.011, ZT0 - ZBF0 - 0.001, 20)
    for x, y in B30:
        cyl(bm, (x, y, ZW1), EZ, 0.012, ZT0 - ZW1 + 0.002, 20)
    for (x, y), r, w in [(p, R_A, 0.0035) for p in PORT_A] + [(PORT_M, R_M, 0.003)]:
        pipe(bm, (x, y, ZT0 + 0.003), -EZ, r, r - w, ZT0 + 0.003 - Z_PE, 36)
        _rev(bm, Vector((x, y, Z_PE + 0.018)), -EZ, [(r - w, 0.0), (r + 0.0025, 0.001), (r + 0.0025, 0.006), (r - w, 0.007)], 36)
    for x, y in VENT:
        pipe(bm, (x, y, ZT0 + 0.003), -EZ, R_V, R_V - 0.002, ZT0 + 0.003 - Z_PE, 20)
    for x, dv in zip(CAPS, CAP_DIR):                                       # горловины с отводом к рукавам 019006 (рис. 189)
        dv = Vector(dv).normalized()
        pipe(bm, (x, YTU1 - 0.002, Z_TC), EY, 0.032, 0.028, 0.032, 36)
        pipe(bm, Vector((x, YTU1 + 0.018, Z_TC)) + dv * 0.029, dv, R_V, R_V - 0.002, 0.045, 20)
    pipe(bm, (X_LS, YTU1 - 0.002, Z_TC), EY, 0.050, 0.030, 0.014, 40)
    import hd785_reservoir as RS                                           # площадка тройника 81350 и две бобышки клипс рукава 15 на крыше бака (рис. 189)
    (xp_, zp_, yp_), bs = RS.PAD17, (RS.BOSS15,); bx(bm, xp_ - 0.022, xp_ + 0.022, YTU1 - 0.0005, yp_ - SHIFT.y, zp_ - SHIFT.z - 0.015, zp_ - SHIFT.z + 0.015)
    for bx_, bz_, by_ in bs:
        cyl(bm, (bx_, YTU1 - 0.0005, bz_ - SHIFT.z), EY, 0.010, by_ - SHIFT.y - YTU1 + 0.0005, 24)
    for bx_, bz_, by_ in RS.POST15:
        cyl(bm, (bx_, YTU1 - 0.0005, bz_ - SHIFT.z), EY, 0.014, by_ - SHIFT.y - YTU1 + 0.0005, 28)
    o = _o(coll, M, "tank_upper@561-03-81110@%s" % G1, bm, "black", STEEL)
    for (x, y), r, w in [(p, R_A, 0.0035) for p in PORT_A] + [(PORT_M, R_M, 0.003)] + [(v, R_V, 0.002) for v in VENT]:
        hole(o, (x, y, ZT0 - 0.0005), EZ, r - w, t + 0.004)
    for x, dv in zip(CAPS, CAP_DIR):
        dv = Vector(dv).normalized(); hole(o, (x, YTU1 + 0.0005, Z_TC), -EY, 0.028, t + 0.002)
        hole(o, Vector((x, YTU1 + 0.018, Z_TC)) + dv * 0.026, dv, R_V - 0.002, 0.010)
    hole(o, (X_LS, YTU1 + 0.0005, Z_TC), -EY, 0.030, t + 0.002)
    for bx_, bz_, by_ in ((xp_, zp_, yp_),) + bs:
        hole(o, (bx_, by_ - SHIFT.y + 0.0005, bz_ - SHIFT.z), -EY, 0.0044, 0.0145)
    out = [o]
    # ---- кронштейн 27
    bm = bmesh.new()
    wall = [(-0.930, Y_ST2), (0.930, Y_ST2), (0.930, Y_WT), (-0.930, Y_WT)]
    plate(bm, (0, 0, ZW0), EX, EY, wall, ZW1 - ZW0, [_slotpoly(xc, 3.005, L, 0.096)[::-1] for xc, L in OVW])
    F._prism_xz(bm, [(-XSH, ZR), (XSH, ZR), (XSH, ZW0), (-XSH, ZW0)], Y_ST2, Y_SH, [_slotpoly(xc, 4.510, L, 0.130)[::-1] for xc, L in OVS])
    lip = [(-XSH, Y_SH), (XSH, Y_SH), (XSH, 2.975)]                         # задний отгиб вверх с выемками под рукава A и подпитки
    for x, _ in PORT_A + (PORT_M,):
        lip += [(x + 0.085, 2.975), (x + 0.050, 2.952), (x - 0.050, 2.952), (x - 0.085, 2.975)] if x != PORT_M[0] else []
    lip += [(-XSH, 2.975)]
    plate(bm, (0, 0, ZR), EX, EY, lip, 0.010)
    for x in GUS:
        F._prism_zy(bm, [(ZW0 + 0.001, Y_SH - 0.001), (ZW0 + 0.001, 3.100), (ZR + 0.004, 2.972), (ZR + 0.004, Y_SH - 0.001)], x - 0.0045, x + 0.0045,
                    [_circ(4.535, 2.985, 0.015, 24)[::-1]])
    xt, yt, zt = RS.TAB15; xt, yt, zt = xt - SHIFT.x, yt - SHIFT.y, zt - SHIFT.z       # ушко с бобышкой M10 на косынке R.H. — вторая клипса рукава 15 (рис. 187, [М82]); форма ушка — ОЦЕНКА
    F._prism_zy(bm, [(zt - 0.022, 3.010), (zt + 0.022, 3.010), (zt + 0.016, yt + 0.008), (zt + 0.008, yt + 0.015), (zt - 0.008, yt + 0.015), (zt - 0.016, yt + 0.008)], GUS[3] - 0.0045, GUS[3] + 0.0045)
    cyl(bm, (GUS[3] - 0.004, yt, zt), -EX, 0.010, GUS[3] - 0.004 - xt, 24)
    b27 = _o(coll, M, "bracket@561-03-81622@%s" % G1, bm, "black", STEEL); out.append(b27); hole(b27, (xt - 0.0005, yt, zt), EX, 0.0044, 0.0400)
    for x in CAPS:                                                         # пробки 23 (17A-03-42990) с ушками
        yc = YTU1 + 0.018; bm = bmesh.new()
        _rev(bm, Vector((x, yc, Z_TC)), EY, [(0.0325, 0.012), (0.0325, 0.013), (0.0001, 0.013), (0.0001, 0.026), (0.034, 0.026), (0.039, 0.021), (0.039, 0.012)], 48)
        for k in (0.4, 0.4 + math.pi):
            d = Vector((math.cos(k), 0, math.sin(k)))
            _prism_uv(bm, Vector((x, yc + 0.012, Z_TC)) + d * 0.034, d, d.cross(EY), EY, [(0, -0.012), (0.014, -0.007), (0.014, 0.007), (0, 0.012)], 0.012)
        out.append(_o(coll, M, "cap@17A-03-42990@%s" % G1, bm, "steel_light", STEEL))
    for x, y in B30:                                                       # болты 30 / шайбы 31 (M10×25 ×10) сзади сквозь стенку в стойки бака
        out += bolt(coll, M, G1, "01010-81025", "01643-31032", 0.010, 0.025, Vector((x, y, ZW0)), -EZ, thru=[b27], into=[o])
    for s in (1, -1):                                                      # болты 28 / шайбы 29 (M12×25 ×18): полка 27 на верхние плиты опор
        for x, z in [(0.890, 4.412 + 0.043 * k) for k in range(5)] + [(0.9365, 4.4335 + 0.043 * k) for k in range(4)]:
            out += bolt(coll, M, G1, "01010-81225", "01643-31232", 0.012, 0.025, Vector((s * x, Y_SH, z)), EY, thru=[b27], into=[SUP[s]])
            if x > 0.93 or 4.42 < z < 4.61:
                weld_nut(SUP[s], (s * x, Y_ST2 - 0.010, z), -EY, 0.010 if x > 0.93 else 0.012)
        for y in Y18R:                                                    # болты 18: сзади сквозь стенку 27 в концевую плиту бака
            out += bolt(coll, M, G1, "01010-81230", "01643-31232", 0.012, 0.030, Vector((s * X18, y, ZW0)), -EZ, thru=[b27], into=[o])
        for y in Y18F:                                                    # болты 18: спереди сквозь «ухо» бака в переднюю полку опоры
            out += bolt(coll, M, G1, "01010-81230", "01643-31232", 0.012, 0.030, Vector((s * 0.902, y, Z_EAR + T_EAR)), EZ, thru=[o], into=[SUP[s]])
            weld_nut(SUP[s], (s * 0.902, y, ZF - TF), -EZ, 0.012)
    return out


def lower_tank(coll, M, SUP):
    """Нижний бак 561-03-81310 ([М82] сзади и сбоку, рис. 182 поз. 20): коллектор во всю ширину между стенками опор y 1,250…1,384 с
    гнёздами патрубков сердцевин, отстойник до y 0,898 (внутри маслоохладитель PTO-LS [М83]), карман под выход E до y 0,839; порты D, E
    назад, G — на коробках, F — квадратная площадка; пробки 21 с кольцами 22 снизу, кронштейн 24 под дном; болты 18 — сквозь стенки
    опор в торцы коллектора (4 на сторону: z 4,442 / 4,595, y 1,275 / 1,345 — [М82] сбоку)."""
    t = 0.006; XE = XW - TW; bm = bmesh.new()
    bx(bm, -XE, XE, YTL - 0.012, YTL, ZL0, ZL1)
    for z0 in (ZL0, ZL1 - t):
        bx(bm, -XE, XE, YLH, YTL - 0.012, z0, z0 + t)
    for s in (1, -1):
        bx(bm, s * XE, s * (XE - 0.012), YLH, YTL - 0.012, ZL0 + t, ZL1 - t)
        bx(bm, s * XL, s * (XE - 0.012), YLH, YLH + t, ZL0 + t, ZL1 - t)
        for z0 in (ZL0, ZL1 - t):                                          # выкружка R 0,06 между коллектором и отстойником
            a = [(XL - 0.001, YLH + 0.001)] + [(XL + 0.06 - 0.06 * math.sin(k * math.pi / 16), YLH - 0.06 + 0.06 * math.cos(k * math.pi / 16)) for k in range(9)]
            plate(bm, (0, 0, z0), EX, EY, [(s * u, v) for u, v in a][::-s], t)
    for z0 in (ZL0, ZL1 - t):
        bx(bm, -XL, XL, YLB, YLH, z0, z0 + t)
    for s in (1, -1):
        bx(bm, s * XL, s * (XL - t), YLB, YLH + t, ZL0 + t, ZL1 - t)
    ex = PORT_E[0]; w = 0.117                                              # дно с карманом: скосы ([М82] спереди 413, 447, 557 пкс)
    prof = [(-XL, YLB), (ex - w, YLB), (ex - w + 0.052, 0.839), (ex + w - 0.052, 0.839), (ex + w, YLB), (XL, YLB)]
    for (x0, y0), (x1, y1) in zip(prof, prof[1:]):
        _prism_uv(bm, (0, 0, ZL0), EX, EY, EZ, [(x0, y0), (x1, y1), (x1, y1 + t), (x0, y0 + t)], ZL1 - ZL0)
    for z0 in (ZL0, ZL1 - t):
        _prism_uv(bm, (0, 0, z0), EX, EY, EZ, [prof[2], prof[3], prof[4], prof[1]], t)
    for (x, y), s in zip(PORT_G, (1, -1)):                                 # коробки G 0,112 × 0,295 с крышкой (сзади 298…351 пкс)
        x0, x1 = sorted((s * 0.533, s * (XL - 0.004)))
        bx(bm, x0, x1, 0.947, 1.2415, 4.334, ZL0 + 0.002)
        pipe(bm, (x, y, 4.336), -EZ, R_A, R_A - 0.0035, 4.336 - Z_G, 36)
        _rev(bm, Vector((x, y, Z_G + 0.016)), -EZ, [(R_A - 0.0035, 0.0), (R_A + 0.0025, 0.001), (R_A + 0.0025, 0.006), (R_A - 0.0035, 0.007)], 36)
    bx(bm, -0.103, 0.103, 0.947, 1.2415, 4.312, ZL0 + 0.002)                # площадка F: коробка и квадратный фланец
    _prism_uv(bm, (0, PORT_F[1], Z_F), EX, EY, EZ, rrect(0, 0, 0.131, 0.146, 0.015), 0.024, [_circ(0, 0, 0.0445, 40)[::-1]])
    for (x, y), r, wl, ze in ((PORT_E, R_E, 0.0045, Z_E), (PORT_D, R_A, 0.0035, Z_E)):
        pipe(bm, (x, y, ZL0 + 0.003), -EZ, r, r - wl, ZL0 + 0.003 - ze, 48)
        _rev(bm, Vector((x, y, ze + 0.018)), -EZ, [(r - wl, 0.0), (r + 0.003, 0.001), (r + 0.003, 0.007), (r - wl, 0.008)], 48)
    o = _o(coll, M, "tank_lower@561-03-81310@%s" % G1, bm, "black", STEEL)
    for (x, y), r in ((PORT_E, R_E - 0.0045), (PORT_D, R_A - 0.0035)):
        hole(o, (x, y, ZL0 - 0.0005), EZ, r, t + 0.004)
    out = [o]
    for s in (1, -1):
        for z in (4.442, 4.595):
            for y in (1.275, 1.345):
                out += bolt(coll, M, G1, "01010-81230", "01643-31232", 0.012, 0.030, Vector((s * XW, y, z)), EX * s, thru=[SUP[s]], into=[o])
                weld_nut(o, (s * (XE - 0.012), y, z), -EX * s, 0.010)
    for x in (-0.19, 0.10, 0.40):
        bm = bmesh.new(); FST.hex_plug(bm, Vector((x, YLB + 0.0096, 4.513)), -EY, 0.009, 0.016, conv=_bl)
        out.append(_o(coll, M, "plug@07040-11007@%s" % G1, bm, "zinc", STEEL))
        bm = bmesh.new(); FST.ring_washer(bm, Vector((x, YLB - 0.0005, 4.513)), -EY, 0.0068, 0.0125, 0.0005, conv=_bl)
        out.append(_o(coll, M, "oring@07002-21023@%s" % G1, bm, "rubber", RUB))
        hole(o, (x, YLB - 0.001, 4.513), EY, 0.0062, 0.014)
        weld_nut(o, (x, YLB + t, 4.513), EY, 0.018)
    # кронштейн 24 (561-03-85190): небольшая пластина-ромб под дном у середины (рис. 182), 4 болта 25 (M12×30)
    bm = bmesh.new()
    F._prism_xz(bm, [(0.17, 4.44), (0.33, 4.44), (0.36, 4.47), (0.36, 4.57), (0.33, 4.60), (0.17, 4.60), (0.14, 4.57), (0.14, 4.47)], YLB - 0.008, YLB)
    b24 = _o(coll, M, "bracket@561-03-85190@%s" % G1, bm, "black", STEEL); out.append(b24)
    for x, z in ((0.19, 4.46), (0.31, 4.46), (0.19, 4.58), (0.31, 4.58)):
        out += bolt(coll, M, G1, "01010-81230", "01643-31232", 0.012, 0.030, Vector((x, YLB - 0.008, z)), -EY, thru=[b24], into=[o])
        weld_nut(o, (x, YLB + t, z), EY, 0.012)
    return out


# ================================================================ кожух 13, крестовина 17, уголки 37…40
Y5 = (2.700, 2.448, 2.187, 1.846, 1.593)       # болты 14 боковых фланцев кожуха (сзади x 176 пкс)
YST_T, YST_B = (2.848, 2.800, 2.750), (1.545, 1.4925, 1.4125)                 # болты 18 угловых плит крестовины
X41, Y41T, Y41B = (0.690, 0.4375), 2.865, 1.407                               # болты 41 полос кожуха (сзади 276, 395, 808, 927 пкс)
ZFL = ZR - 0.006                               # лист 6 мм на задних полках опор: фланцы кожуха, угловые плиты и полосы крестовины


def _solid(bm, outer, holes, f0, f1):
    """Лист между поверхностями f0 / f1 (функции (u, v) → точка машины) с контуром и отверстиями."""
    from mathutils.geometry import tessellate_polygon
    rings = [outer] + list(holes)
    pts = [p for r in rings for p in r]
    tris = tessellate_polygon([[Vector((p[0], p[1], 0.0)) for p in r] for r in rings])
    va = [bm.verts.new(_bl(f0(*p))) for p in pts]; vb = [bm.verts.new(_bl(f1(*p))) for p in pts]
    for t in tris:
        bm.faces.new([va[i] for i in t[::-1]]); bm.faces.new([vb[i] for i in t])
    off = 0
    for r in rings:
        n = len(r)
        for k in range(n):
            i, j = off + k, off + (k + 1) % n
            bm.faces.new((va[i], va[j], vb[j], vb[i]))
        off += n


def shroud(coll, M):
    """Кожух 561-03-81411 ([М82], рис. 182 поз. 13): плита 4 мм перпендикулярно оси вентилятора с отверстием Ø1496 (зазор до лопастей
    20 мм — [М1681]) и плоским кольцом до Ø1600, выступающим над коробом и под ним; короб y 1,432…2,845 до задних полок опор; боковые
    фланцы под болты 14, полосы сверху и снизу — под болты 41; на кольце 12 приварных гаек под сетку (R 0,784, шаг 30°)."""
    bm = bmesh.new(); c = AXU.y
    v0, v1 = (Y_SB - RC.y) / c, (Y_STP - RC.y) / c                          # низ / верх короба в плоскости плиты
    def arc(a0, a1, n):
        return [(R_DISC * math.cos(a0 + (a1 - a0) * k / n), R_DISC * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
    at, ab = math.asin(v1 / R_DISC), math.asin(-v0 / R_DISC)
    outer = [(-XP, v0)] + arc(-math.pi + ab, -ab, 32) + [(XP, v0), (XP, v1)] + arc(at, math.pi - at, 32) + [(-XP, v1)]
    N = 96
    ring = [(R_RING * math.cos(-2 * math.pi * k / N), R_RING * math.sin(-2 * math.pi * k / N)) for k in range(N)]
    P = lambda s: (lambda u, v: RC + EX * u + AXU * v + AXF * s)
    _solid(bm, outer, [ring], P(0.0), P(T_SH))
    zp = lambda y: RC.z - (y - RC.y) / AXF.z * AXF.y + T_SH * 0.5            # середина плиты на высоте y
    t = 0.0032
    for s in (1, -1):                                                      # боковые стенки, фланцы к опорам
        F._prism_zy(bm, [(zp(Y_SB), Y_SB), (ZFL, Y_SB), (ZFL, Y_STP), (zp(Y_STP), Y_STP)], *sorted((s * (XP - t), s * XP)))
        bx(bm, s * (XP - t), s * 0.9235, 1.574, 2.731, ZFL, ZR)
    for y0, y1, yb in ((Y_STP - t, Y_STP, 2.880), (Y_SB, Y_SB + t, 1.392)):   # крыша, дно и полосы под болты 41
        F._prism_xz(bm, [(-XP + t, zp(y0)), (XP - t, zp(y0)), (XP - t, ZFL), (-XP + t, ZFL)], y0, y1)
        bx(bm, -XP + 0.02, XP - 0.02, min(y0, yb) if yb < y0 else y0, max(y1, yb) if yb > y1 else y1, ZFL - 0.004, ZFL)
    for x in (-0.22, 0.212):                                               # рёбра на крыше ([М82] сверху)
        F._prism_zy(bm, [(zp(Y_STP) + 0.004, Y_STP - 0.001), (ZFL - 0.004, Y_STP - 0.001), (ZFL - 0.004, Y_STP + 0.020), (zp(Y_STP) + 0.012, Y_STP + 0.020)], x - 0.002, x + 0.002)
    import hd785_coolant_pipes as CP                                       # стойки под рукав подпитки и резьба под кронштейны труб — по партии 3
    back = -AXF; tp = [q - SHIFT for q in CP.post_ends()]
    for q in tp:
        cyl(bm, q - back * (CP.L_POST + 0.002), back, 0.0125, CP.L_POST + 0.002, 28)
    o = _o(coll, M, "shroud@561-03-81411@%s" % G1, bm, "black", STEEL)
    for q in tp:
        hole(o, q + back * 0.001, AXF, 0.0051, 0.030)
    for x, z in CP.roof_bolts():
        weld_nut(o, Vector((x, Y_STP - 0.0032, z)) - Vector((0, 0, SHIFT.z)), -EY, 0.012); hole(o, Vector((x, Y_STP + 0.001, z - SHIFT.z)), -EY, 0.0051, 0.016)
    for k in range(12):
        weld_nut(o, ringp(R_NET, math.radians(30 * k), T_SH), AXF, 0.012)
    return o


def cross_stay(coll, M):
    """Крестовина 561-03-81450 (рис. 182 поз. 17, [М82] сзади): верхняя и нижняя полосы-уголки между угловыми плитами на задних полках
    опор (болты 18, по 3 на угол), две тяги Ø28 по диагоналям под 40,3° с проушинами у плит и накладка 155 × 155 в середине."""
    bm = bmesh.new()
    for s in (1, -1):
        for y0, y1 in ((2.735, 2.880), (1.394, 1.570)):
            bx(bm, s * 0.838, s * 0.9235, y0, y1, ZFL, ZR)
    for y0, y1, yl in ((2.846, 2.886, 2.880), (1.388, 1.428, 1.388)):
        bx(bm, -XP - 0.004, XP + 0.004, y0, y1, ZFL, ZR)
        bx(bm, -XP + 0.004, XP - 0.004, yl, yl + 0.006, ZR, ZR + 0.036)
    y_m = 0.5 * (2.800 + 1.4925); Lx, Ly = 0.862, 0.6475
    for k, sg in enumerate((1, -1)):
        a = Vector((Lx, sg * Ly, 0.0)); d = a.normalized(); zc = ZFL - 0.004 - 0.014 - 0.0295 * k
        c = Vector((0.0, y_m, zc))
        cyl(bm, c - d * (a.length - 0.05), d, 0.014, 2 * (a.length - 0.05), 20)
        for e in (1, -1):                                                  # сплющенный конец тяги — на угловую плиту
            p = c + d * (e * a.length)
            n = Vector((-d.y, d.x, 0.0))
            hexa(bm, [tuple(q) for q in (p - d * (e * 0.075) - n * 0.012 + EZ * -0.010, p - n * 0.016 + EZ * (ZFL - zc - 0.006), p + n * 0.016 + EZ * (ZFL - zc - 0.006),
                                         p - d * (e * 0.075) + n * 0.012 + EZ * -0.010,
                                         p - d * (e * 0.075) - n * 0.012 + EZ * 0.010, p - n * 0.016 + EZ * (ZFL - zc), p + n * 0.016 + EZ * (ZFL - zc),
                                         p - d * (e * 0.075) + n * 0.012 + EZ * 0.010)])
    bx(bm, -0.0775, 0.0775, y_m - 0.0775, y_m + 0.0775, ZFL - 0.004 - 0.031, ZFL - 0.004 - 0.026)
    return _o(coll, M, "stay_cross@561-03-81450@%s" % G1, bm, "black", STEEL)


def corner_brackets(coll, M):
    """Уголки 37…40 (561-03-82760 / 70 / 80 / 90) в углах окна между сердцевинами и кожухом (рис. 183): Г-образный лист 3 мм с отгибом
    вперёд, на отгибе два уплотнения 43 (561-03-82750) к пакету; болты 41 (M12×50) — сквозь полосу кожуха и полосу крестовины."""
    out, BR = [], {}
    z0, z1 = ZR + 0.036, ZC0 - 0.012                                       # отгиб — до уплотнения перед пакетом
    for pn, s, top in (("561-03-82760", 1, False), ("561-03-82770", -1, False), ("561-03-82780", 1, True), ("561-03-82790", -1, True)):
        yh0, yh1 = (2.848, 2.8795) if top else (1.3945, 1.426)
        yv0, yv1 = (2.600, 2.848) if top else (1.426, 1.680)
        bm = bmesh.new(); t = 0.003
        bx(bm, s * 0.395, s * (XP - 0.002), yh0, yh1, ZR, ZR + t)
        bx(bm, s * (XP - 0.032), s * (XP - 0.002), yv0, yv1, ZR, ZR + t)
        ye = yh0 if top else yh1 - t                                      # отгибы вдоль внутренних кромок
        bx(bm, s * 0.395, s * (XP - 0.032), ye, ye + t, ZR + t, z1)
        bx(bm, s * (XP - 0.032), s * (XP - 0.032 + t), yv0, yv1 if top else yv1, ZR + t, z1)
        BR[(s, top)] = _o(coll, M, "bracket@%s@%s" % (pn, G2), bm, "black", STEEL); out.append(BR[(s, top)])
        bm = bmesh.new(); bx(bm, s * 0.395, s * (XP - 0.045), ye - 0.0045 if top else ye - 0.0045, ye + 0.0075, z1, ZC0 - 0.0085)
        out.append(_o(coll, M, "seal@561-03-82750@%s" % G2, bm, "rubber", RUB))
        bm = bmesh.new(); bx(bm, s * (XP - 0.0365), s * (XP - 0.0245), yv0, yv1, z1, ZC0 - 0.0085)
        out.append(_o(coll, M, "seal@561-03-82750@%s" % G2, bm, "rubber", RUB))
    return out, BR


def shroud_bolts(coll, M, SUP, SH, ST, BR):
    """Болты 14 (M12×25 ×10) боковых фланцев кожуха, 18 (M12×30 ×12) угловых плит крестовины, 41 (M12×50 ×8) полос с уголками 37…40."""
    out = []
    for s in (1, -1):
        for y in Y5:
            out += bolt(coll, M, G1, "01010-81225", "01643-31232", 0.012, 0.025, Vector((s * 0.902, y, ZFL)), -EZ, thru=[SH], into=[SUP[s]])
            weld_nut(SUP[s], (s * 0.902, y, ZR + TF), EZ, 0.010)
        for y in YST_T + YST_B:
            out += bolt(coll, M, G1, "01010-81230", "01643-31232", 0.012, 0.030, Vector((s * 0.902, y, ZFL)), -EZ, thru=[ST], into=[SUP[s]])
            weld_nut(SUP[s], (s * 0.902, y, ZR + TF), EZ, 0.010)
        for top, y in ((True, Y41T), (False, Y41B)):
            for x in X41:
                out += bolt(coll, M, G2, "01010-81250", "01643-31232", 0.012, 0.050, Vector((s * x, y, ZFL - 0.004)), -EZ, thru=[SH, ST], into=[BR[(s, top)]])
                weld_nut(BR[(s, top)], (s * x, y, ZR + 0.003), EZ, 0.012)
    return out


# ================================================================ охладители 4 (561-03-81660 ×2)
def _ac_map(s, top):
    """Узел охладителя строится для левого (+x) верхнего бака; низ — зеркально относительно середины сердцевины по y."""
    return lambda x, y, z: Vector((s * x, y if top else (YA0 + YA1) - y, z))


def _skin(bm, rings):
    """Сплошное тело по кольцам с одинаковым числом вершин; торцы закрыты."""
    for a, b in zip(rings, rings[1:]):
        N = len(a)
        for k in range(N):
            k2 = (k + 1) % N
            bm.faces.new((a[k], a[k2], b[k2], b[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])


def _ac_tank_sec(x):
    h = HAT0 + (x - XAT0) / (XAT1 - XAT0) * (HAT1 - HAT0)
    y0, y1 = YA1 - 0.004, YA1 + h
    return 0.5 * (y0 + y1), 0.5 * (ZAT0 + ZAT1), 0.5 * (y1 - y0), 0.5 * (ZAT1 - ZAT0), 5.0


def aftercooler(coll, M, s):
    """Охладитель наддува 561-03-81660 (фото детали [Фп], рис. 182, [М82]): сердцевина 721 × 1270 × 76 мм; литые баки сверху и снизу
    вдоль x сужаются к внутреннему концу; на наружном конце бак переходит в трубу Ø103, колена повёрнуты навстречу; спереди на каждом
    баке — три бобышки (верх — болты 11 кронштейна 10, низ — болты 23 рамы 22). Полость баков не построена — ОЦЕНКА массы."""
    bm = bmesh.new()
    bx(bm, s * XAI, s * XAC, YA0, YA1, ZAC0 + 0.003, ZAC1 - 0.003)
    n = int((XAC - XAI) / 0.016)
    for k in range(n):
        x = s * (XAI + (XAC - XAI) * (k + 0.5) / n)
        for z0 in (ZAC0, ZAC1 - 0.003):
            bx(bm, x - 0.0015, x + 0.0015, YA0, YA1, z0, z0 + 0.003)
    for xa in (XAI - 0.004, XAC):                                           # боковые пластины сердцевины
        bx(bm, s * xa, s * (xa + 0.004), YA0, YA1, ZAC0, ZAC1)
    for top in (True, False):
        mp = _ac_map(s, top)
        st = [(XAT0 + (XAT1 - XAT0) * k / 12, _ac_tank_sec(XAT0 + (XAT1 - XAT0) * k / 12)) for k in range(13)]
        yc0, zc0, ay0, az0, p0 = _ac_tank_sec(XAT1)
        for k in range(1, 5):                                               # переход бака в трубу колена
            t = k / 4.0
            st.append((XAT1 + 0.03 * t, (yc0 + (YAE1 - yc0) * t, zc0 + (ZAE - zc0) * t, ay0 + (RAE - ay0) * t, az0 + (RAE - az0) * t, p0 + (2.0 - p0) * t)))
        _skin(bm, [[bm.verts.new(_bl(mp(x, yc + v, zc + u))) for u, v in superell(az, ay, p, 48)] for x, (yc, zc, ay, az, p) in st])
        P = fillet([Vector((XAT1 + 0.025, YAE1, ZAE)), Vector((XAV, YAE1, ZAE)), Vector((XAV, YAE1 - LAS, ZAE))], RAB, 14, 0.01)
        tube(bm, [mp(*p) for p in P], RAE, RAE - TAE, 36)
        d = mp(0.0, -1.0, 0.0) - mp(0.0, 0.0, 0.0)                         # поясок под хомут рукава
        _rev(bm, mp(XAV, YAE1 - LAS + 0.022, ZAE), d, [(RAE - TAE, 0.0), (RAE + 0.003, 0.002), (RAE + 0.003, 0.006), (RAE - TAE, 0.008)], 36)
        yb = YB11 if top else (YA0 + YA1) - YB23
        for x in XB11:                                                      # три бобышки спереди бака
            cyl(bm, mp(x, yb, ZAT1 - 0.030), EZ, 0.015, (ZB0 - 0.002 if top else ZB0) - (ZAT1 - 0.030), 24)
    return _o(coll, M, "aftercooler@561-03-81660@%s" % G1, bm, "steel_light", AL * 0.20, False)


def frame_mounts(coll, M, SUP, FR):
    """Кронштейны 3 (561-03-81610 ×4) между передними полками опор и рамой 22: сварная рамка 222 × 45 × 155 (две полки, стенка, три
    перемычки — рис. 182 поз. 3, [М82] сбоку 160…225 пкс); болты 18 (M12×30) по 3 на каждую полку = 24."""
    out = []
    for s in (1, -1):
        for y0, y1, ys in Y3:
            bm = bmesh.new(); xa, xb = 0.8805, XB
            for z0 in (ZF, ZB0 - TF):
                bx(bm, s * xa, s * xb, y0, y1, z0, z0 + TF)
            bx(bm, s * xa, s * (xa + 0.006), y0, y1, ZF + TF, ZB0 - TF)
            for y in (y0, 0.5 * (ys[1] + ys[2]) - 0.004, y1 - 0.008):
                bx(bm, s * (xa + 0.006), s * xb, y, y + 0.008, ZF + TF, ZB0 - TF)
            br = _o(coll, M, "bracket@561-03-81610@%s" % G1, bm, "black", STEEL); out.append(br)
            for y in ys:
                out += bolt(coll, M, G1, "01010-81230", "01643-31232", 0.012, 0.030, Vector((s * XB3, y, ZF + TF)), EZ, thru=[br], into=[SUP[s]])
                weld_nut(SUP[s], (s * XB3, y, ZF - TF), -EZ, 0.010)
                out += bolt(coll, M, G1, "01010-81230", "01643-31232", 0.012, 0.030, Vector((s * XB3, y, ZB1)), EZ, thru=[FR], into=[br])
                weld_nut(br, (s * XB3, y, ZB0 - TF), -EZ, 0.010)
    return out


def cooler_tops(coll, M, AC, FR):
    """Кронштейн 10 (561-03-81922 ×2) на бобышках верхнего бака охладителя (болты 11 M12×30 ×3) с полкой вперёд; полка — на двух
    изоляторах 6 с проставками 5 на верхней балке рамы 22: болт 8 (M12×80) сверху с шайбами 9 и 7 в стойку рамы (рис. 182, [М82] спереди).
    Охладитель внизу закреплён жёстко (болты 23), вверху — через резину: свободное тепловое удлинение."""
    out = []
    for s in (1, -1):
        bm = bmesh.new()
        prof = [(0.298, 2.7025), (0.375, 2.7025), (0.375, 2.770), (0.448, 2.770), (0.448, 2.7025), (0.553, 2.7025), (0.553, 2.770), (0.630, 2.770), (0.630, 2.7025),
                (0.700, 2.7025), (0.700, 2.798), (0.692, 2.806), (0.306, 2.806), (0.298, 2.798)]
        plate(bm, (0, 0, ZB0 - 0.002), EX, EY, [(s * u, v) for u, v in prof][::s], 0.006)
        F._prism_xz(bm, [(s * 0.330, ZB0 + 0.003), (s * 0.670, ZB0 + 0.003), (s * 0.670, 4.862), (s * 0.330, 4.862)][::s], 2.776, 2.783)
        br = _o(coll, M, "bracket@561-03-81922@%s" % G1, bm, "black", STEEL); out.append(br)
        for x in XB11:
            out += bolt(coll, M, G1, "01010-81230", "01643-31232", 0.012, 0.030, Vector((s * x, YB11, ZB0 + 0.004)), EZ, thru=[br], into=[AC[s]])
        for x in XB8:
            c = Vector((s * x, 0.0, 4.833))
            bm = bmesh.new(); pipe(bm, c + EY * 2.7255, EY, 0.0275, 0.0106, 0.0505, 40)
            out.append(_o(coll, M, "isolator@198-03-22290@%s" % G1, bm, "rubber", RUB))
            bm = bmesh.new(); pipe(bm, c + EY * 2.7255, EY, 0.0105, 0.0066, 0.0580)
            out.append(_o(coll, M, "spacer@21N-03-37960@%s" % G1, bm, "zinc", STEEL))
            hole(br, c + EY * 2.785, -EY, 0.0115, 0.012)
            out.append(washer(coll, M, G1, "175-54-34170", 0.012, c + EY * 2.7835, EY, 0.004, 0.022))
            out += bolt(coll, M, G1, "01010-81280", "01643-31232", 0.012, 0.080, c + EY * 2.7875, EY, into=[FR])
    return out


# ================================================================ рама 22, конденсатор 31, маслоохладитель 25
def front_frame(coll, M, AC):
    """Рама 561-03-85510 (рис. 183 поз. 22, [М82] спереди): лист 6 мм x ±0,923, y 1,310…2,695 с пятью окнами со скруглением R 0,04, рёбра
    вперёд 42 мм вдоль окон и по наружному контуру; на верхней балке четыре стойки под болты 8 изоляторов, внизу у середины —
    выступ; болты 23 (M12×30 ×6) — сквозь нижнюю балку в бобышки нижних баков охладителей."""
    bm = bmesh.new()
    W = ((-0.858, -0.045, 1.892, 2.650), (0.032, 0.858, 1.892, 2.650), (-0.858, -0.455, 1.416, 1.836), (-0.375, 0.175, 1.416, 1.836), (0.255, 0.858, 1.416, 1.836))
    outl = [(-XB, YB0), (-0.140, YB0), (-0.120, 1.285), (0.150, 1.285), (0.170, YB0), (XB, YB0), (XB, YB1), (-XB, YB1)]
    plate(bm, (0, 0, ZB0), EX, EY, outl, ZB1 - ZB0, [rrect(0.5 * (a + b), 0.5 * (c + d), b - a, d - c, 0.04)[::-1] for a, b, c, d in W])
    z0, z1, t = ZB1 - 0.001, ZBF, 0.005
    for s in (1, -1):
        bx(bm, s * 0.878, s * (0.878 - t), 1.400, YB1, z0, z1)
    bx(bm, -XB, XB, YB1 - t, YB1, z0, z1)
    bx(bm, -0.878, 0.878, YBM, YBM + t, z0, z1)
    for a, b in ((-0.878, -0.4005), (-0.3405, 0.1395), (0.1995, 0.878)):    # нижнее ребро — с проходами под угольники 34 маслоохладителя
        bx(bm, a, b, 1.400, 1.400 + t, z0, z1)
    bx(bm, -XB, XB, YB0, YB0 + t, z0, ZB1 + 0.016)
    for x, y0, y1 in ((-0.0195, YBM, YB1), (-0.446, 1.400, YBM), (0.244, 1.400, YBM)):
        bx(bm, x - t / 2, x + t / 2, y0, y1, z0, z1)
    for x0, x1 in ((0.800, 0.862), (-0.012, 0.036)):                        # площадки под скобы 28 конденсатора
        bx(bm, x0, x1, 1.965, 2.145, ZB0, ZB1 + 0.004)
    for s in (1, -1):
        for x in XB8:
            cyl(bm, (s * x, YB1 - 0.004, 4.833), EY, 0.016, 2.7255 - YB1 + 0.004, 24)
    fr = _o(coll, M, "frame@561-03-85510@%s" % G2, bm, "black", STEEL)
    out = [fr]
    for s in (1, -1):
        for x in XB11:
            out += bolt(coll, M, G2, "01010-81230", "01643-31232", 0.012, 0.030, Vector((s * x, YB23, ZB1)), EZ, thru=[fr], into=[AC[s]])
    return out


def hx_bm(x0, x1, y0, y1, z0, z1, tank):
    """Теплообменник: пакет с горизонтальными трубками, боковые баки слева и справа."""
    bm = bmesh.new()
    bx(bm, x0 + tank, x1 - tank, y0, y1, z0 + 0.002, z1 - 0.002)
    for k in range(int((y1 - y0 - 0.01) / 0.009)):
        y = y0 + 0.005 + 0.009 * (k + 0.5)
        for za in (z0, z1 - 0.002):
            bx(bm, x0 + tank, x1 - tank, y - 0.001, y + 0.001, za, za + 0.002)
    for xa, xb in ((x0, x0 + tank), (x1 - tank, x1)):
        F._prism_xz(bm, [(0.5 * (xa + xb) + u, 0.5 * (z0 + z1) + v) for u, v in superell(0.5 * (xb - xa), 0.5 * (z1 - z0), 4.0, 24)], y0 - 0.008, y1 + 0.008)
    return bm


def condenser_cooler(coll, M, FR):
    """Конденсатор кондиционера 56E-07-21133 — в правом (на виде спереди) верхнем окне рамы 22, x 0,119…0,723, y 1,878…2,232, на двух
    скобах 28 (561-03-81242, болты 29 / 30 M10×40 ×4 к раме, 32 / 33 M8×20 ×4 к ушкам конденсатора); маслоохладитель гидросистемы
    561-03-81280 — в нижнем среднем окне, x −0,394…+0,193, y 1,42…1,81, ушками на стойки рамы (болты 26 / 27 M10×30 ×4), снизу на баках
    — угольники 34 с кольцами 35 / 36. Рис. 183, [М82] спереди."""
    out = []
    zc0, zc1 = 4.814, 4.850
    bm = hx_bm(0.119, 0.723, 1.886, 2.224, zc0, zc1, 0.030)
    Y32, X32 = (1.941, 2.174), (0.0975, 0.742)
    for xe, s in ((X32[0], 1), (X32[1], -1)):                              # ушки под болты 32
        for y in Y32:
            bx(bm, xe - 0.0115, xe + 0.0115, y - 0.0115, y + 0.0115, zc1 - 0.008, zc1 - 0.002)
            bx(bm, xe, xe + s * 0.030, y - 0.0115, y + 0.0115, zc1 - 0.008, zc1 - 0.002)
    con = _o(coll, M, "condenser@56E-07-21133@%s" % G2, bm, "grille", AL * 0.4, False); out.append(con)
    BR = {}
    for k, (xa, xe, s) in enumerate(((0.002, X32[0], 1), (0.835, X32[1], -1))):   # скоба 28: стойка у рамы и два плеча к ушкам
        bm = bmesh.new(); zb0 = ZB1 + 0.004; ztop = zc1 - 0.008
        P = [Vector((xe - s * 0.012, 1.941, ztop - 0.008)), Vector((xa + s * 0.012, 1.941, ztop - 0.008)), Vector((xa + s * 0.012, 2.174, ztop - 0.008)), Vector((xe - s * 0.012, 2.174, ztop - 0.008))]
        bx(bm, xa - 0.012, xa + 0.012, 1.975, 2.135, zb0, zb0 + 0.006)      # лапа на раме
        for y in Y32:
            bx(bm, min(xa, xe) - 0.0115, max(xa, xe) + 0.0115, y - 0.0115, y + 0.0115, ztop - 0.006, ztop)
        bx(bm, xa - 0.012, xa + 0.012, 1.941 - 0.0115, 1.980, zb0, ztop)
        bx(bm, xa - 0.012, xa + 0.012, 2.130, 2.174 + 0.0115, zb0, ztop)
        br = _o(coll, M, "bracket@561-03-81242@%s" % G2, bm, "black", STEEL); out.append(br)
        for y in (1.994, 2.115):
            out += bolt(coll, M, G2, "01010-81040", "01643-31032", 0.010, 0.040, Vector((xa, y, zb0 + 0.006)), EZ, thru=[br], into=[FR])
            weld_nut(FR, (xa, y, ZB0), -EZ, 0.010)
        for y in Y32:
            out += bolt(coll, M, G2, "01010-80820", "01643-30823", 0.008, 0.020, Vector((xe, y, zc1 - 0.002)), EZ, thru=[con], into=[br])
            weld_nut(br, (xe, y, ztop - 0.006), -EZ, 0.008)
    zh0, zh1 = 4.812, 4.858
    bm = hx_bm(-0.394, 0.193, 1.447, 1.798, zh0, zh1, 0.047)
    for x, s in ((-0.4155, 1), (0.214, -1)):
        for y in (1.507, 1.767):
            bx(bm, x - 0.017, x + s * 0.030 if s > 0 else x + 0.017, y - 0.022, y + 0.022, ZB1, ZB1 + 0.010) if s > 0 else \
                bx(bm, x - 0.030, x + 0.017, y - 0.022, y + 0.022, ZB1, ZB1 + 0.010)
    hc = _o(coll, M, "cooler_hyd@561-03-81280@%s" % G2, bm, "grille", AL * 0.4, False); out.append(hc)
    for x in (-0.4155, 0.214):
        for y in (1.507, 1.767):
            out += bolt(coll, M, G2, "01010-81030", "01643-51032", 0.010, 0.030, Vector((x, y, ZB1 + 0.010)), EZ, thru=[hc], into=[FR])
            weld_nut(FR, (x, y, ZB0), -EZ, 0.010)
    for x in (-0.3705, 0.1695):                                            # угольники 34: из нижнего торца бака вниз и назад
        yb = 1.439; zc = 0.5 * (zh0 + zh1)
        bm = bmesh.new(); r = 0.0135
        FST.hex_body(bm, Vector((x, yb - 0.003, zc)), -EY, 0.017, 0.012, conv=_bl)
        P = fillet([Vector((x, yb - 0.012, zc)), Vector((x, 1.385, zc)), Vector((x, 1.385, zc + 0.045))], 0.020, 10, 0.006)
        tube(bm, P, r, 0.0085, 24)
        FST.stud(bm, Vector((x, 1.385, zc + 0.030)), EZ, 2 * r, 0.018, conv=_bl)
        out.append(_o(coll, M, "elbow@02782-10628@%s" % G2, bm, "zinc", STEEL))
        bm = bmesh.new(); FST.ring_washer(bm, Vector((x, yb, zc)), -EY, 0.0125, 0.0165, 0.0029, conv=_bl)
        out.append(_o(coll, M, "oring@07002-22434@%s" % G2, bm, "rubber", RUB))
        bm = bmesh.new(); FST.ring_washer(bm, Vector((x, 1.385, zc + 0.048)), EZ, 0.0090, 0.0118, 0.0016, conv=_bl)
        out.append(_o(coll, M, "oring@02896-21018@%s" % G2, bm, "rubber", RUB))
    return out


# ================================================================ 019003A: пьедесталы и тяги
def pedestals(coll, M, SUP):
    """Пьедестал 561-03-81712 (рис. 184 деталь A): основание 118 × 184 на площадке рамы (4 болта 01010-81645, рис. 192 поз. 1 / 2), стойка с
    рёбрами, вверху труба вдоль машины; в трубе шарнир 2 (581-61-21520 — палец в резине), лыски пальца — под лапами опоры, болты 11 (M14×80)
    с шайбами 3 и гайками 4; шайбы 5 (561-03-81230) на торцах трубы."""
    out = []
    z0, z1 = 4.480, 4.555                                                  # труба пьедестала
    for s in (1, -1):
        xc, xp = s * X_PED, s * X_PIN
        bm = bmesh.new(); yb = Y_PB + 0.022
        base = [(0.886, 4.445), (0.908, 4.423), (0.982, 4.423), (1.004, 4.445), (1.004, 4.585), (0.982, 4.607), (0.908, 4.607), (0.886, 4.585)]     # 118 × 184, фаски 22: [М82] 83 × 130 пкс по 1,413 мм (600 dpi), рис. 184; было 120 × 190
        F._prism_xz(bm, [(s * u, v) for u, v in base][::s], Y_PB, yb)
        pipe(bm, (xp, Y_PIN, z0), EZ, R_PT, R_PT - 0.0055, z1 - z0, 40)
        F._prism_zy(bm, [(4.465, yb - 0.001), (4.565, yb - 0.001), (4.548, Y_PIN - 0.0245), (4.487, Y_PIN - 0.0245)], *sorted((xp - 0.005, xp + 0.005)))
        w = [(0.895, yb - 0.001), (0.997, yb - 0.001), (0.985, Y_PIN - 0.0240), (0.940, Y_PIN - 0.0240), (0.9335, 1.244), (0.895, 1.225)]   # ребро ниже нижней кромки стенки опоры (y 1,250) на 6…9 мм; было (0,9335; 1,262) — резало стенку на 4 мм
        plate(bm, (0, 0, 4.512), EX, EY, [(s * u, v) for u, v in w][::s], 0.011)
        ped = _o(coll, M, "pedestal@561-03-81712@%s" % G3, bm, "black", STEEL); out.append(ped)
        bm = bmesh.new()                                                    # шарнир 2: резина в трубе, палец Ø28, концы — лыски под лапы опоры
        pipe(bm, (xp, Y_PIN, z0 + 0.003), EZ, R_PT - 0.0057, 0.0140, z1 - z0 - 0.006, 40)
        cyl(bm, (xp, Y_PIN, z0 - 0.004), EZ, 0.0141, z1 - z0 + 0.008, 32)
        for a, b in ((4.424, z0 - 0.002), (z1 + 0.002, 4.609)):
            bx(bm, xp - 0.014, xp + 0.014, 1.4175, 1.435, a, b)
        cush = _o(coll, M, "cushion@581-61-21520@%s" % G3, bm, "rubber", 0.5 * (RUB + STEEL)); out.append(cush)
        for za, d in ((z0, -1), (z1, 1)):
            bm = bmesh.new(); FST.ring_washer(bm, Vector((xp, Y_PIN, za)), EZ * d, 0.0146, 0.0265, 0.002, conv=_bl)
            out.append(_o(coll, M, "washer@561-03-81230@%s" % G3, bm, "zinc", STEEL))
        for z in Z_PB:
            out += bolt(coll, M, G3, "01010-81480", "01643-31445", 0.014, 0.080, Vector((xp, 1.455, z)), EY, thru=[SUP[s], cush])
            out += nut(coll, M, G3, "01596-01413", "01643-31445", 0.014, (xp, 1.4175, z), -EY, 0.0025)
        for x in (0.913, 0.977):                                            # шаг 64 × 141 — [М82] и рис. 184 (отношение 2,3); было 80 × 150
            for z in (4.4445, 4.5855):
                out += bolt(coll, M, G11, "01010-81645", "01643-31645", 0.016, 0.045, Vector((s * x, yb, z)), EY, thru=[ped])
    return out


def rods(coll, M):
    """Тяга 582-03-13180 (M20, рис. 184): от уха опоры радиатора назад к кронштейну 12 (561-03-81722 — гнутый уголок с рёбрами) на
    внутренней полке стойки рамы; на каждом ухе — втулка 7, подушки 6 с двух сторон, плиты 8, шайбы 9, гайки 10 (3 + 3 на тягу).
    Кронштейн 12 — двумя болтами 01010-81235 (M12×35) с шайбами (рис. 192 поз. 3 / 4) в резьбу полки стойки."""
    out = []; zb, tb = Z_BR12, 0.012
    for s in (1, -1):
        x = s * X_ROD
        bm = bmesh.new()
        F._prism_zy(bm, rrect(0.5 * (zb + 4.353), Y_ROD, 4.353 - zb, 0.102, 0.012), *sorted((s * (X_POST - 0.012), s * X_POST)))
        ear = [(X_POST - 0.012, Y_ROD - 0.051), (0.985, Y_ROD - 0.051), (0.945, Y_ROD - 0.040), (0.930, Y_ROD), (0.945, Y_ROD + 0.040), (0.985, Y_ROD + 0.051), (X_POST - 0.012, Y_ROD + 0.051)]
        plate(bm, (0, 0, zb), EX, EY, [(s * u, v) for u, v in ear][::-s], tb, [_circ(x, Y_ROD, 0.020, 24)[::-1]])
        for y in (Y_ROD - 0.051, Y_ROD + 0.043):                          # рёбра сверху и снизу
            F._prism_xz(bm, [(s * (X_POST - 0.012), zb + tb), (s * 1.030, zb + tb), (s * (X_POST - 0.012), 4.345)][::-s], y, y + 0.008)
        br = _o(coll, M, "bracket@561-03-81722@%s" % G3, bm, "black", STEEL); out.append(br)
        for dy in (-0.030, 0.030):
            out += bolt(coll, M, G11, "01010-81235", "01643-31232", 0.012, 0.035, Vector((s * (X_POST - 0.012), Y_ROD + dy, 4.325)), -EX * s, thru=[br])
        ze0, ze1 = 4.140, 4.590
        bm = bmesh.new(); FST.stud(bm, Vector((x, Y_ROD, ze0)), EZ, 0.020, ze1 - ze0, conv=_bl)
        out.append(_o(coll, M, "rod@582-03-13180@%s" % G3, bm, "zinc", STEEL))
        for ze, te, nb, na in ((Z_LUG, T_LUG, 1, 1), (zb, tb, 2, 2)):      # гаек сзади / спереди уха (всего 6)
            bm = bmesh.new(); pipe(bm, (x, Y_ROD, ze - 0.0145), EZ, 0.0195, 0.0105, te + 0.029, 24)
            out.append(_o(coll, M, "bushing@566-54-21910@%s" % G3, bm, "zinc", STEEL))
            for zc, a, n in ((ze + te + 0.0005, 1, na), (ze - 0.0005, -1, nb)):
                bm = bmesh.new(); pipe(bm, (x, Y_ROD, zc), EZ * a, 0.036, 0.0200, 0.0140, 32)
                out.append(_o(coll, M, "cushion@566-54-12212@%s" % G3, bm, "rubber", RUB))
                bm = bmesh.new(); FST.ring_washer(bm, Vector((x, Y_ROD, zc + a * 0.0145)), EZ * a, 0.0106, 0.034, 0.004, conv=_bl)
                out.append(_o(coll, M, "plate@566-54-21920@%s" % G3, bm, "zinc", STEEL))
                p = zc + a * 0.0190
                out += nut(coll, M, G3, "01582-12016", "01643-32060", 0.020, (x, Y_ROD, p), EZ * a)
                if n == 2:
                    out += nut(coll, M, G3, "01582-12016", "", 0.020, (x, Y_ROD, p + a * 0.0192), EZ * a)
    return out


# ================================================================ 019004: щитки с резиновыми кромками
BAFFLE_BOLT = {"561-03-81813": ("01010-81225", "01643-31232", 0.012, 0.025), "561-03-81741": ("01010-81225", "01643-31232", 0.012, 0.025),
               "561-03-81843": ("01010-81225", "01643-31232", 0.012, 0.025), "561-03-81853": ("01010-81225", "01643-31232", 0.012, 0.025),
               "561-03-81861": ("01010-81220", "01643-31232", 0.012, 0.020), "561-03-81871": ("01010-81220", "01643-31232", 0.012, 0.020),
               "561-03-81884": ("01010-81220", "01643-31232", 0.012, 0.020), "561-03-81894": ("01010-81220", "01643-31232", 0.012, 0.020),
               "561-03-81761": ("01010-81016", "01643-31032", 0.010, 0.016), "561-03-81751": ("01010-81016", "01643-31032", 0.010, 0.016),
               "561-03-81771": ("01010-81016", "01643-31032", 0.010, 0.016)}
TB, TRB, Z_LEG = 0.003, 0.004, 4.587           # лист, резина, болты полки щитка на стенке опоры


def _lip_r():
    """Радиус дуги отогнутой резиновой кромки: длина XBO − XBS сохраняется, край приходит на X_SEAL."""
    L, D = XBO - XBS, X_SEAL - XBS; lo, hi = 0.05, math.pi
    for _ in range(60):                                                 # sin θ / θ = D / L
        th = 0.5 * (lo + hi); lo, hi = (th, hi) if math.sin(th) / th > D / L else (lo, th)
    return L / th


def _lip(bm, rub, s):
    """Кромка резины шире облицовки (свободный край 1,099 по [М82], боковина изнутри 1,0765): за краем листа она отогнута дугой постоянной длины вперёд и ложится
    на боковину. Сторона отгиба — ОЦЕНКА (резина стоит перед листом). До 24.12.2026 резина проходила сквозь боковину на 19 мм."""
    L, z0 = XBO - XBS, ZBF0 + TB; Rb = _lip_r(); n = 12; geo = set(rub)
    for k in range(n):
        g = [f for f in geo if f.is_valid]; r = bmesh.ops.bisect_plane(bm, geom=g + list({e for f in g for e in f.edges}) + list({v for f in g for v in f.verts}), dist=1e-7,
                                                                      plane_co=_bl((s * (XBS + L * k / n), 0, 0)), plane_no=_bl((1, 0, 0)))
        geo = {e for e in r["geom"] if isinstance(e, bmesh.types.BMFace)}
    for v in {v for f in geo if f.is_valid for v in f.verts}:
        a = s * v.co.x - XBS
        if a <= 1e-7:
            continue
        t = -v.co.y - z0; q = a / Rb
        v.co = _bl((s * (XBS + (Rb - t) * math.sin(q)), v.co.z, z0 + Rb - (Rb - t) * math.cos(q)))


def _baffle(coll, M, pn, s, steel, rubber, rivets, legs=(), zl=4.563):
    """Щиток: стальной лист 3 мм в плоскости z 4,620…4,623 (steel — многоугольники для s = +1), полки на стенку опоры (legs — y0, y1),
    резиновая кромка 4 мм спереди (второй материал) на заклёпках."""
    bm = bmesh.new()
    for poly in steel:
        plate(bm, (0, 0, ZBF0), EX, EY, [(s * u, v) for u, v in poly][::s], TB)
    for y0, y1 in legs:
        bx(bm, s * XW, s * (XW + TB), y0, y1, zl, ZBF0)
    nf = len(bm.faces)
    for poly in rubber:
        plate(bm, (0, 0, ZBF0 + TB), EX, EY, [(s * u, v) for u, v in poly][::s], TRB)
    bm.faces.ensure_lookup_table()
    rub = list(bm.faces)[nf:]
    for f in rub:
        f.material_index = 1
    _lip(bm, rub, s)
    for x, y in rivets:
        _rev(bm, Vector((s * x, y, ZBF0 + TB + TRB)), EZ, [(0.0001, 0.0), (0.006, 0.0), (0.005, 0.002), (0.0001, 0.0028)], 12)
    o = _o(coll, M, "baffle@%s@%s" % (pn, G4), bm, "black", STEEL)
    o.data.materials.append(M["rubber"])
    return o


def baffles(coll, M, SUP, UT):
    """Щитки между радиатором и облицовкой (рис. 185): 1 / 4 — над стенкой кронштейна 27 (по 3 болта в стойки верхнего бака, по 2 — в его
    концевые плиты), боковые 7 / 10, 25 / 31, 13 / 19 — на стенках опор; прорезь у нижней трубы наддува закрывают накладки 28 / 16 (слева)
    и 34 / 22 (справа) с полукруглым вырезом, болты M10×16. Наружный край — резина до |x| 1,099 (облицовка ±1,108)."""
    out = []
    riv = lambda x, y0, y1, n: [(x, y0 + (y1 - y0) * (k + 0.5) / n) for k in range(n)]
    XR = 1.0075
    # поз. 1 561-03-81813 — ПРАВЫЙ (вид рис. 185 сзади, стрелка FWD влево-вверх), поз. 4 561-03-81741 — левый; до 24.12.2026 стояли наоборот. Нижняя кромка листа — язычки и вырезы под рёбра бака 27 (y 3,0725 / 3,103),
    # в резине правого щитка вырез x 0,8805…0,923 до y 3,131 (± 3 мм) под рукав 15 (рис. 185; [М82] сзади и спереди те же 0,881…0,923)
    for s, pn in ((-1, "561-03-81813"), (1, "561-03-81741")):
        tabs = ([(0.030, 0.074), (0.1165, 0.286)] if s > 0 else [(0.012, 0.286)]) + [(0.318, 0.344), (0.384, 0.438), (0.468, 0.571), (0.600, 0.809), (0.883, 0.9235)]
        low = []
        for a, b in tabs:
            low += [(a, 3.103)] + [(a + 0.008 - 0.008 * math.cos(q), 3.0805 - 0.008 * math.sin(q)) for q in (0.0, 0.52, 1.05, 1.571)]
            low += [(b - 0.008 + 0.008 * math.sin(q), 3.0805 - 0.008 * math.cos(q)) for q in (0.0, 0.52, 1.05, 1.571)] + [(b, 3.103)] if b < 0.92 else []
        steel = [[(0.002, 3.125), (0.002, 3.103)] + low + [(0.9235, 3.0725), (0.9235, 2.953), (0.9635, 2.953), (0.9635, 2.916), (XBS, 2.910), (XBS, 3.125)]]
        rc = 0.0359; cx, cy = X_SEAL + 0.0005 - 0.0365, YBO1 + 0.0005 - 0.0365; Rb = _lip_r()      # угол резины — по внутреннему гибу верха облицовки (R 36,5), в развёртке отогнутой кромки; был R 50 до отгиба и заходил в гиб на 1,7 мм
        cr = [(XBS + Rb * math.asin(min(math.sin((XBO - XBS) / Rb), (cx + rc * math.sin(k * math.pi / 20) - XBS) / Rb)), cy + rc * math.cos(k * math.pi / 20)) for k in range(11)][::-1]
        cut = [(0.923, YBO1), (0.923, 3.131), (0.8805, 3.131), (0.8805, YBO1)] if s < 0 else []
        rub = [[(0.002, 3.105), (1.000, 3.105), (1.000, 2.910), (XBO, 2.910)] + cr + cut + [(0.002, YBO1)]]
        o = _baffle(coll, M, pn, s, steel, rub, [(0.08 * k + 0.05, 3.115) for k in range(12)] + riv(XR, 2.92, 3.09, 2)); out.append(o)
        b, w, d, L = BAFFLE_BOLT[pn]
        for x, y in [(abs(x), Y_BAF) for x in B_BAF[s]] + [(X_BAFE, y) for y in Y_BAFE]:
            out += bolt(coll, M, G4, b, w, d, L, Vector((s * x, y, ZBF0)), -EZ, thru=[o], into=[UT])
    side = {1: (("561-03-81843", "7"), ("561-03-81884", "25"), ("561-03-81861", "13"), ("561-03-81771", "u"), ("561-03-81761", "l")),
            -1: (("561-03-81853", "7"), ("561-03-81894", "25"), ("561-03-81871", "13"), ("561-03-81761", "u"), ("561-03-81751", "l"))}
    for s, L_ in side.items():
        B = {}
        for pn, k in L_:
            b, w, d, L = BAFFLE_BOLT[pn]
            if k == "7":
                arc = [(XW + 0.0465 * (1 - math.cos(a)), 2.527 + 0.031 * math.sin(a)) for a in [math.pi / 2 * j / 8 for j in range(9)]]
                st = [arc[::1] + [(XBS, 2.558), (XBS, 2.907), (0.965, 2.907), (0.965, 2.8955), (XW, 2.8955)]]
                st = [[(x, y) for x, y in st[0]]]
                ru = [[(1.000, 2.558), (XBO, 2.558), (XBO, 2.907), (1.000, 2.907)]]
                ys, leg, rv = (2.610, 2.840), ((2.540, 2.790),), riv(XR, 2.565, 2.90, 4)
            elif k == "25":
                st = [[(XW, 1.960), (XBS, 1.960), (XBS, 2.412), (XW, 2.412), (XW, 2.3935), (0.992, 2.3935), (0.992, 2.2525), (XW, 2.2525)]]
                ru = [[(1.000, 1.960), (XBO, 1.960), (XBO, 2.412), (1.000, 2.412)]]
                ys = (1.990, 2.110, 2.225) if s > 0 else (1.985, 2.065, 2.145, 2.225)
                leg, rv = ((1.962, 2.250),), riv(XR, 2.10, 2.41, 4)
            elif k == "13":
                st = [[(XW, 1.248), (0.900, 1.248), (0.900, YBS0), (XBS, YBS0), (XBS, 1.778), (XW, 1.778)]]
                ru = [[(1.000, YBO0), (XBO, YBO0), (XBO, 1.778), (1.000, 1.778)]]
                ys, leg, rv = (1.500, 1.610, 1.740), ((1.458, 1.776),), riv(XR, 1.211, 1.785, 7)     # 7 заклёпок через 82 мм — рис. 185
            else:
                cx = XAV; up = k == "u"
                y0, y1 = (Y_LP + 0.0005, 2.095) if up else (1.680, Y_LP - 0.0005)
                hc = [(cx + R_LP * math.cos(a), Y_LP + R_LP * math.sin(a)) for a in [math.pi * j / 20 for j in range(21)]]
                if up:
                    poly = [(0.9335, y1), (0.9335, y0)] + [(x, max(y, y0)) for x, y in hc[::-1]] + [(1.075, y0), (1.075, y1)]
                else:
                    poly = [(1.075, y0), (1.075, y1)] + [(x, min(2 * Y_LP - y, y1)) for x, y in hc] + [(0.9335, y1), (0.9335, y0)]
                    poly = poly[::1]
                bm = bmesh.new()
                if _area(poly) < 0:
                    poly = poly[::-1]
                plate(bm, (0, 0, ZBF0 - 0.010), EX, EY, [(s * u, v) for u, v in poly][::s], 0.010)
                o = _o(coll, M, "baffle@%s@%s" % (pn, G4), bm, "black", 2500.0); out.append(o)
                tgt = B["25"] if up else B["13"]
                for x, y in (((1.000, 2.080), (1.000, 2.005)) if up else ((0.972, 1.750), (0.972, 1.700))):
                    out += bolt(coll, M, G4, b, w, d, L, Vector((s * x, y, ZBF0 - 0.010)), -EZ, thru=[o], into=[tgt])
                    weld_nut(tgt, (s * x, y, ZBF0 + TB), EZ, 0.010)
                continue
            st = [p if _area(p) > 0 else p[::-1] for p in st]
            o = _baffle(coll, M, pn, s, st, ru, rv, leg, 4.5695 if k == "13" else 4.563); out.append(o); B[k] = o
            for y in ys:
                out += bolt(coll, M, G4, b, w, d, L, Vector((s * (XW + TB), min(y, leg[0][1] - 0.018), Z_LEG)), EX * s, thru=[o], into=[SUP[s]])
                weld_nut(SUP[s], (s * (XW - TW), min(y, leg[0][1] - 0.018), Z_LEG), -EX * s, 0.012)
    return out


def _area(P):
    return 0.5 * sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))


# ================================================================ 019011: сетка вентилятора 5…7, крышки 10 / 11 / 14, пластина 17
R_BD, S_BD, S_NET, R_IN5 = 0.766, 0.145, 0.240, 0.270                         # полоса обечайки (от плиты назад), плоскость сетки, внутренний край
XC6 = 0.245                                     # вертикальный край сектора 6 (u — влево), рис. 192
LN7 = ((-0.330, 0.020), (-0.597, -0.475))       # наклонный край сектора 7 — мимо натяжного шкива ремня вентилятора


def _net_pt(u, v, s):
    return RC + EX * u + AXU * v - AXF * s


def _clip(poly, inside, cut):
    """Отрезок ломаной внутри области (по одной непрерывной части на входе / выходе)."""
    out, cur = [], []
    for a, b in zip(poly, poly[1:]):
        ia, ib = inside(*a), inside(*b)
        if ia and not cur:
            cur = [a]
        if ia and ib:
            cur.append(b)
        elif ia != ib:
            lo, hi = (a, b) if ia else (b, a)
            for _ in range(24):
                m = (0.5 * (lo[0] + hi[0]), 0.5 * (lo[1] + hi[1]))
                lo, hi = (m, hi) if inside(*m) else (lo, m)
            if ia:
                cur.append(lo); out.append(cur); cur = []
            else:
                cur = [lo, b]
    if len(cur) > 1:
        out.append(cur)
    return out


def fan_net(coll, M, SH):
    """Сетка вентилятора (рис. 192): секторы 5 (561-03-84111 ×2, верхние четверти), 6 (84121, слева внизу), 7 (84131, справа внизу) — полоса
    обечайки за плитой кожуха, за ней проволочная сетка Ø4 по образующей и по торцу до R 0,27, радиальные полосы-спицы; лапки к кольцу
    кожуха (12 болтов 8), фланцы стыков секторов (8) и стыки внутренних полос (3) = 23 болта M12×30. Низ между 6 и 7 — под ремни —
    закрывают листы 10 и 11 (болты 12 ×16), лючок натяжного шкива 14 (болты 15 ×2). Радиусы и ширина полосы — по [С]
    (z 4,26…4,16 — гладкая полоса, 4,16…4,04 — сетка), форма листов 10 / 11 — ОЦЕНКА по рис. 192."""
    out, NET = [], {}
    nx, ny = LN7[1][1] - LN7[0][1], -(LN7[1][0] - LN7[0][0])                 # нормаль края сектора 7 — наружу от ремней (−u)
    d7 = nx * LN7[0][0] + ny * LN7[0][1]
    side7 = lambda u, v: nx * u + ny * v - d7
    sg7 = 1.0 if side7(-0.76, 0.0) > 0 else -1.0
    SEC = {"5a": ("561-03-84111", 0.0, 90.0, 0.0, 90.0, (30, 60, 90)), "5b": ("561-03-84111", 90.0, 180.0, 90.0, 180.0, (120, 150, 180)),
           "6": ("561-03-84121", -64.0, 0.0, -80.0, 0.0, (-60, -30, 0)), "7": ("561-03-84131", 180.0, 296.0, 180.0, 232.0, (210, 240, 270))}
    g = 0.0022
    for key, (pn, a0, a1, m0, m1, feet) in SEC.items():
        bm = bmesh.new(); n = max(8, int((a1 - a0) / 3))
        A = [math.radians(a0 + g / R_BD * 57.3 + (a1 - a0 - 2 * g / R_BD * 57.3) * k / n) for k in range(n + 1)]
        inside = (lambda u, v: u >= XC6 + 0.002) if key == "6" else (lambda u, v: sg7 * side7(u, v) >= 0.002) if key == "7" else (lambda u, v: True)
        rib = [[(R_BD, 0.0004), (R_BD + 0.002, 0.0004), (R_BD + 0.002, S_BD), (R_BD, S_BD)]]
        for prof in rib:                                                   # полоса обечайки
            R0 = [[bm.verts.new(_bl(_net_pt(r * math.cos(t), r * math.sin(t), s))) for r, s in prof] for t in A]
            for a, b in zip(R0, R0[1:]):
                for k in range(4):
                    bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
            bm.faces.new(R0[0][::-1]); bm.faces.new(R0[-1])
        for deg in feet:                                                    # лапки под болты 8 к кольцу кожуха
            t = math.radians(deg if abs(deg % 90) > 1 else deg + (-1.3 if deg in (90, 180) else -1.3 if deg == 0 else 0))
            tt = math.radians(deg); c = _net_pt(R_NET * math.cos(tt), R_NET * math.sin(tt), 0.0)
            er = EX * math.cos(tt) + AXU * math.sin(tt); et = AXF.cross(er)
            plate(bm, c - AXF * 0.004, er, et, [(R_BD - R_NET, -0.016), (0.014, -0.016), (0.014, 0.016), (R_BD - R_NET, 0.016)], 0.0038, [_circ(0, 0, 0.0068, 16)[::-1]])
        for deg, sd in ((a0, 1), (a1, -1)):                                 # фланцы стыков: пластины 30 × ширину полосы наружу
            t = math.radians(deg); er = EX * math.cos(t) + AXU * math.sin(t); et = AXF.cross(er)
            if key == "6" and sd > 0 or key == "7" and sd < 0:
                pass
            o0 = _net_pt(0, 0, 0) + er * (R_BD + 0.001) + et * (sd * 0.0008)
            poly = [(0.0, -S_BD), (0.030, -S_BD), (0.030, -0.030), (0.0, -0.030)]
            plate(bm, o0, er, AXF, poly if sd < 0 else poly, 0.003 * (-1 if sd > 0 else 1),
                  [_circ(0.016, -h, 0.0068, 16)[::-1] for h in (0.052, 0.116)])
        M0, M1 = math.radians(m0) + 0.004, math.radians(m1) - 0.004
        rings = [(R_BD - 0.002, S_BD + 0.012 + 0.0145 * k) for k in range(6)]
        rr = [R_IN5 + (R_BD - 0.020 - R_IN5) * k / 26 for k in range(27)]
        rings += [(r, S_NET + 0.002) for r in rr]
        for r, s in rings:                                                  # проволока Ø4 по окружностям
            nn = max(6, int((M1 - M0) * r / 0.03))
            arc = [(r * math.cos(M0 + (M1 - M0) * k / nn), r * math.sin(M0 + (M1 - M0) * k / nn)) for k in range(nn + 1)]
            for part in _clip(arc, inside, None):
                if len(part) > 2:
                    sweep_solid(bm, [_net_pt(u, v, s) for u, v in part], circle(0.002, 6))
        ns = {"5a": (3.2, 30, 60, 86.8), "5b": (93.2, 120, 150, 176.8), "6": (-60, -30, -3.2), "7": (183.2, 205, 225)}[key]
        for deg in ns:                                                      # спицы — полоса 20 × 3 от полосы обечайки по образующей и торцу
            t = math.radians(deg); er = (math.cos(t), math.sin(t))
            seg = _clip([(r * er[0], r * er[1]) for r in [R_BD - 0.012 - (R_BD - 0.012 - R_IN5) * k / 30 for k in range(31)]], inside, None)
            if not seg:
                continue
            E = EX * er[0] + AXU * er[1]; T = AXF.cross(E)
            r1, r0 = math.hypot(*seg[0][0]), math.hypot(*seg[0][-1])
            plate(bm, _net_pt(0, 0, S_NET + 0.0068), E, T, [(r0, -0.010), (r1, -0.010), (r1, 0.010), (r0, 0.010)], 0.0028)       # по торцу
            if r1 > R_BD - 0.014:                                          # по образующей: от полосы обечайки до торца
                plate(bm, _net_pt((R_BD - 0.0002) * er[0], (R_BD - 0.0002) * er[1], 0.0), AXF, T, [(-S_NET - 0.0068, -0.010), (-S_BD + 0.02, -0.010), (-S_BD + 0.02, 0.010), (-S_NET - 0.0068, 0.010)], -0.0028 if False else 0.0028)
                plate(bm, _net_pt(0, 0, S_NET + 0.0068), E, T, [(R_BD - 0.016, -0.010), (R_BD + 0.0024, -0.010), (R_BD + 0.0024, 0.010), (R_BD - 0.016, 0.010)], 0.0028)
        # окантовка краёв у ремней — полоса 25 × 3 в плоскости листов 10 / 11
        if key == "6":
            vb = -math.sqrt((R_BD - 0.02) ** 2 - XC6 ** 2)
            plate(bm, _net_pt(0, 0, S_NET + 0.0098), EX, AXU, [(XC6 + 0.001, vb), (XC6 + 0.026, vb), (XC6 + 0.026, -0.115), (XC6 + 0.001, -0.115)], 0.003,
                  [_circ(XC6 + 0.0135, v, 0.0068, 16)[::-1] for v in (-0.150, -0.300, -0.450, -0.600)])
        if key == "7":
            a, b = Vector((LN7[0][0], LN7[0][1])), Vector((LN7[1][0], LN7[1][1])); dl = (b - a).normalized(); nl = Vector((-dl.y, dl.x))
            if sg7 * side7(*(a + nl * 0.05)) < 0:
                nl = -nl
            q = [a + nl * 0.001, a + nl * 0.026, b + nl * 0.026 - dl * 0.02, b + nl * 0.001 - dl * 0.02]
            poly = [(p.x, p.y) for p in q]; poly = poly if _area(poly) > 0 else poly[::-1]
            H7 = [a + nl * 0.0135 + dl * h for h in (0.06, 0.20, 0.34, 0.48)]
            plate(bm, _net_pt(0, 0, S_NET + 0.0098), EX, AXU, poly, 0.003, [_circ(p.x, p.y, 0.0068, 16)[::-1] for p in H7])
        NET[key] = _o(coll, M, "net@%s@%s" % (pn, G11), bm, "black", STEEL); out.append(NET[key])
        for deg in feet:
            tt = math.radians(deg)
            out += bolt(coll, M, G11, "01010-81230", "01643-31232", 0.012, 0.030, _net_pt(R_NET * math.cos(tt), R_NET * math.sin(tt), 0.0040), -AXF, into=[SH])
    # стыки секторов: болты 8 поперёк фланцев (без гаек в каталоге — приварная гайка на втором фланце)
    for deg, ka, kb in ((90.0, "5a", "5b"), (180.0, "5b", "7"), (0.0, "6", "5a"), (-64.0, "7", "6")):
        t = math.radians(deg); er = EX * math.cos(t) + AXU * math.sin(t); et = AXF.cross(er)
        for h in (0.052, 0.116):
            p = _net_pt(0, 0, 0) + er * (R_BD + 0.017) - AXF * h - et * 0.0038
            out += bolt(coll, M, G11, "01010-81230", "01643-31232", 0.012, 0.030, p, -et, thru=[NET[ka]], into=[NET[kb]])
            weld_nut(NET[kb], p + et * 0.0076, et, 0.012)
    for deg, ka, kb in ((90.0, "5a", "5b"), (180.0, "5b", "7"), (0.0, "6", "5a")):      # внутренние концы спиц: накладка на соседнем секторе
        t = math.radians(deg); er = EX * math.cos(t) + AXU * math.sin(t); et = AXF.cross(er)
        r0 = 0.500; c = _net_pt(0, 0, S_NET + 0.0128) + er * r0 + et * 0.0135      # стык — на стороне второго сектора: гайка не на чужой проволоке
        bm2 = bmesh.new(); bm2.from_mesh(NET[ka].data)
        plate(bm2, c, er, et, [(-0.018, -0.046), (0.018, -0.046), (0.018, 0.012), (-0.018, 0.012)], 0.003, [_circ(0, 0.0, 0.0068, 16)[::-1]])
        bm2.to_mesh(NET[ka].data); bm2.free()
        bm2 = bmesh.new(); bm2.from_mesh(NET[kb].data)
        plate(bm2, c + AXF * 0.0031, er, et, [(-0.018, -0.0115), (0.018, -0.0115), (0.018, 0.026), (-0.018, 0.026)], 0.003)
        bm2.to_mesh(NET[kb].data); bm2.free()
        out += bolt(coll, M, G11, "01010-81230", "01643-31232", 0.012, 0.030, c, -AXF, thru=[NET[ka]], into=[NET[kb]])
        weld_nut(NET[kb], c + AXF * 0.0061, AXF, 0.012)
    out += belt_covers(coll, M, NET, H7)
    return out


def belt_covers(coll, M, NET, H7):
    """Листы 10 (561-03-84140, левый), 11 (84152, правый) и лючок 14 (84170): закрывают низ между секторами 6 и 7 за плоскостью сетки;
    вырез R 0,235 вокруг шкива вентилятора. Болты 12 (M12×30 ×16): 4 к сектору 6, 4 к сектору 7, 4 в стыке 10–11, по 2 к внутренним
    концам верхних секторов; болты 15 (M12×25 ×2) — лючок. Контуры — ОЦЕНКА по рис. 192."""
    out = []; s0 = S_NET + 0.0100; t = 0.0025                               # листы — сзади окантовки секторов
    zp = lambda u, v, d=0.0: _net_pt(u, v, s0 + d)
    ang = lambda a: (0.235 * math.cos(math.radians(a)), 0.235 * math.sin(math.radians(a)))
    R_O = R_BD - 0.022
    xj = 0.080
    p10 = [(xj + 0.001, -math.sqrt(0.235 ** 2 - (xj + 0.001) ** 2))] + [ang(a) for a in range(-65, -7, 6)] + [(0.300, -0.030), (0.300, -0.100), (XC6 + 0.026, -0.112)] + \
          [(XC6 + 0.026, -math.sqrt(R_O ** 2 - (XC6 + 0.026) ** 2)), (0.18, -math.sqrt(R_O ** 2 - 0.18 ** 2)), (xj + 0.001, -math.sqrt(R_O ** 2 - xj ** 2))]
    a, b = Vector(LN7[0]), Vector(LN7[1]); dl = (b - a).normalized(); nl = (H7[0] - a - dl * 0.06).normalized()
    e0, e1 = a + nl * 0.026, b + nl * 0.026 - dl * 0.02
    p11 = [(xj - 0.001, -math.sqrt(R_O ** 2 - xj ** 2))]
    p11 = [(e0.x, e0.y), (e1.x, e1.y)] + [(R_O * math.cos(math.radians(q)), R_O * math.sin(math.radians(q))) for q in range(222, 276, 6)] + p11 + \
          [(xj - 0.001, -math.sqrt(0.235 ** 2 - (xj - 0.001) ** 2))] + [ang(q) for q in range(-74, -188, -6)] + [(-0.300, 0.030)]
    tc = (-0.328, -0.233)                                                   # ось натяжного шкива (hd785_tensioner) — лючок 14
    BM = {}
    HP = {"10": [], "11": []}
    j_v = (-0.290, -0.420, -0.550, -0.680)
    lug10 = [(XC6 + 0.0135, v) for v in (-0.150, -0.300, -0.450, -0.600)]
    lug11 = [(p.x, p.y) for p in H7]
    in10, in11 = [(0.283, -0.055)], [(-0.283, 0.012)]
    for key, pn, poly in (("10", "561-03-84140", p10), ("11", "561-03-84152", p11)):
        poly = poly if _area(poly) > 0 else poly[::-1]
        holes = [_circ(u, v, 0.0068, 16)[::-1] for u, v in (lug10 if key == "10" else lug11)]
        if key == "11":
            holes.append(rrect(tc[0], tc[1], 0.110, 0.110, 0.015)[::-1])
        bm = bmesh.new(); plate(bm, zp(0, 0, t), EX, AXU, poly, t, holes)
        sj = 1 if key == "10" else -1                                      # отбортовка стыка 10–11 назад 32 мм
        F._prism_uv(bm, zp(xj + sj * 0.001, 0, t), AXU, -AXF, EX * sj, [(-0.735, 0.0), (-0.735, 0.032), (-0.235, 0.032), (-0.235, 0.0)] if sj > 0 else
                    [(-0.735, 0.0), (-0.235, 0.0), (-0.235, 0.032), (-0.735, 0.032)], t)
        BM[key] = _o(coll, M, "cover@%s@%s" % (pn, G11), bm, "black", STEEL); out.append(BM[key])
    for (u, v), k, nk in [(p, "10", "6") for p in lug10] + [(p, "11", "7") for p in lug11]:
        out += bolt(coll, M, G11, "01010-81230", "01643-31232", 0.012, 0.030, zp(u, v, t), -AXF, into=[NET[nk]])
        weld_nut(NET[nk], zp(u, v, -0.0031), AXF, 0.012)
    for v in j_v:
        p = zp(xj - 0.001 - t, v, t + 0.018)
        out += bolt(coll, M, G11, "01010-81230", "01643-31232", 0.012, 0.030, p, -EX, thru=[BM["11"]], into=[BM["10"]])
        weld_nut(BM["10"], zp(xj + 0.001 + t, v, t + 0.018), EX, 0.012)
    for (u, v), k, nk, sg in [((0.283, -0.055), "10", "5a", 1), ((0.283, -0.085), "10", "5a", 1), ((-0.262, 0.004), "11", "5b", -1), ((-0.290, 0.004), "11", "5b", -1)]:
        pass
    # четыре болта к внутренним концам верхних секторов: лапки на спицах у θ 2° и 178°
    for sg, k, nk in ((1, "10", "5a"), (-1, "11", "5b")):
        for r in (0.300, 0.350):
            u, v = sg * r, 0.012
            bm2 = bmesh.new(); bm2.from_mesh(BM[k].data)
            if r == 0.300:
                q = [(sg * 0.262, -0.034), (sg * 0.368, -0.034), (sg * 0.368, 0.028), (sg * 0.262, 0.028)]
                plate(bm2, zp(0, 0, 2 * t), EX, AXU, q if sg > 0 else q[::-1], t, [_circ(sg * rr, 0.012, 0.0068, 16)[::-1] for rr in (0.300, 0.350)])
            bm2.to_mesh(BM[k].data); bm2.free()
            if r == 0.300:
                bm2 = bmesh.new(); bm2.from_mesh(NET[nk].data)
                q = [(sg * 0.275, 0.000), (sg * 0.368, 0.000), (sg * 0.368, 0.028), (sg * 0.275, 0.028)]
                plate(bm2, zp(0, 0, t), EX, AXU, q if sg > 0 else q[::-1], t)
                bm2.to_mesh(NET[nk].data); bm2.free()
            out += bolt(coll, M, G11, "01010-81230", "01643-31232", 0.012, 0.030, zp(u, v, 2 * t), -AXF, into=[NET[nk]])
            weld_nut(NET[nk], zp(u, v, 0.0), AXF, 0.012)
    bm = bmesh.new()
    plate(bm, zp(0, 0, 2 * t), EX, AXU, rrect(tc[0], tc[1], 0.170, 0.135, 0.015), t, [_circ(tc[0] + d, tc[1], 0.0068, 16)[::-1] for d in (-0.070, 0.070)])
    c14 = _o(coll, M, "cover@561-03-84170@%s" % G11, bm, "black", STEEL); out.append(c14)
    for d in (-0.070, 0.070):
        out += bolt(coll, M, G11, "01010-81225", "01643-31232", 0.012, 0.025, zp(tc[0] + d, tc[1], 2 * t), -AXF, thru=[c14], into=[BM["11"]])
        weld_nut(BM["11"], zp(tc[0] + d, tc[1], 0.0), AXF, 0.012)
    return out


X17 = (0.807, 0.4855, 0.161)                    # болты 18 пластины 17 (спереди 353, 490, 643 пкс)


def windbreak(coll, M):
    """Пластина 17 (561-03-81832, [М82] сбоку 165…240 пкс, рис. 192): лист 3 мм во всю ширину от передней стенки нижнего бака наклонно вниз к
    верху бампера, резиновая кромка у бака; 6 болтов 18 (M12×20) с шайбами 19 — в бобышки на верхнем листе бампера (hd785_frame)."""
    bm = bmesh.new(); t = 0.003; w = 0.990
    prof = [(4.640, 1.2275), (4.722, 1.1395), (4.778, 1.1395), (4.778, 1.1323), (4.775, 1.1323), (4.775, 1.1365), (4.7205, 1.1365), (4.6378, 1.2255)]
    F._prism_zy(bm, prof, -w, w)
    nf = len(bm.faces)
    F._prism_zy(bm, [(ZL1 + 0.0005, 1.2375), (4.6415, 1.2305), (4.6505, 1.2205), (4.6475, 1.2180), (4.6378, 1.2275), (ZL1 + 0.0005, 1.2335)][::1], -XL, XL)
    bm.faces.ensure_lookup_table()
    for f in bm.faces[nf:]:
        f.material_index = 1
    o = _o(coll, M, "baffle@561-03-81832@%s" % G11, bm, "black", STEEL); o.data.materials.append(M["rubber"])
    out = [o]
    for x in X17:
        for s in (1, -1):
            out += bolt(coll, M, G11, "01010-81220", "01643-31232", 0.012, 0.020, Vector((s * x, 1.1395, 4.753)), EY, thru=[o])
    return out


def build_radiator(coll, M, chargeair=True):
    HOLES.clear(); NUTS.clear()
    objs = []
    SUP = supports(coll, M); objs += list(SUP.values())
    ut = upper_tank(coll, M, SUP); objs += ut; UT = ut[0]
    B27 = [o for o in ut if o.name.startswith("bracket@561-03-81622")][0]
    lt = lower_tank(coll, M, SUP); objs += lt; LT = lt[0]
    SH = shroud(coll, M); ST = cross_stay(coll, M); objs += [SH, ST]
    cb, BR = corner_brackets(coll, M); objs += cb
    objs += shroud_bolts(coll, M, SUP, SH, ST, BR)
    objs += cores(coll, M, UT, LT, B27)
    AC = {s: aftercooler(coll, M, s) for s in (1, -1)}; objs += list(AC.values())
    fr = front_frame(coll, M, AC); objs += fr; FR = fr[0]
    objs += frame_mounts(coll, M, SUP, FR)
    objs += cooler_tops(coll, M, AC, FR)
    objs += condenser_cooler(coll, M, FR)
    objs += pedestals(coll, M, SUP)
    objs += rods(coll, M)
    objs += baffles(coll, M, SUP, UT)
    objs += fan_net(coll, M, SH)
    objs += windbreak(coll, M)
    add_nuts(objs)
    if chargeair:                                                          # трубы наддува 019007 / C0120-009003 — сразу в машинных осях
        import hd785_chargeair as CA
        for s in (1, -1):                                                   # резьба площадок под кронштейны труб (4 × M12 на площадку)
            for y, z in PAD:
                for dy in (-0.033, 0.033):
                    for dz in (-0.021, 0.021):
                        hole(SUP[s], (s * (XW + 0.010), y + dy, z + dz), -EX * s, 0.0051, 0.022)
    drill_all(objs)
    to_machine(objs)
    if chargeair:
        objs += CA.build_machine(coll, M)
    print("RADIATOR %d деталей, %.0f кг" % (len(objs), sum(o.get("mass", 0.0) for o in objs)))
    return objs


if __name__ == "__main__":
    from mlib import std_mats
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    K = bpy.data.collections.new("cooling"); bpy.context.scene.collection.children.link(K)
    objs = build_radiator(K, std_mats(), chargeair=os.environ.get("CA", "1") == "1")
    import numpy as np
    for key in ("core@", "tank_upper", "tank_lower", "support@", "shroud", "aftercooler@", "pedestal", "frame@", "net@", "rod@", "baffle@", "cover@"):
        P = np.array([tuple(o.matrix_world @ v.co) for o in objs if key in o.name for v in o.data.vertices])
        if len(P):
            print("%-20s x %.3f…%.3f  y %.3f…%.3f  z %.3f…%.3f" % (key, P[:, 0].min(), P[:, 0].max(), P[:, 2].min(), P[:, 2].max(), -P[:, 1].max(), -P[:, 1].min()))
    if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 1:
        bpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index("--") + 1])
