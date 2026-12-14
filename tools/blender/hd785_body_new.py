"""Кузов самосвала HD785-7 по каталогу T3110-098001 (Body, Steel Liners, Auto-greasing System) — узел body_t3110.

Запуск (из папки проекта):
  PYTHONPATH=<bpy_site>:<mp_site> python3 tools/blender/hd785_body_new.py -- <папка_вывода>
Выход: hd785_body_t3110.glb и hd785_body_t3110.glb.parts.json (сверка: tools/hd785_catalog/check_node.py).
Импорт из hd785.py: build_body(coll, M) — M = std_mats(). Объекты: «метка@номер@рисунок», масса в o["mass"] (кг).

Система координат Godot: x — левый борт (+), y — вверх, z — вперёд; y = 0 — грунт. Ось заднего моста z = −2,10.

ИСТОЧНИКИ (каждый размер сверяется числом):
  • брошюра Komatsu HD785-7, стр. 13 («Body (general purpose body)»): внутренние 7070 × 5150 мм; толщина: днище 19 мм,
    перед 12 мм, борта 9 мм; V-образный кузов с V-днищем; наклон 48°; габарит по высоте 5050; 4295 — верх борта;
  • чертёж габаритов Komatsu (docs/reference/hd785_dimensions_komatsu.png): ширина 5480, задний свес 3190, база 4950;
  • фото заказчика (замеры агентов, задача body_t3110, см. ниже): верх борта 4,29; козырёк 5,05–5,10; нижняя кромка борта
    2,60 спереди (z=1,00), 3,83 сзади (z=−5,15); задний разрез — уши (±2,6; y≈4,31), нижние углы (±1,49), центр провал 3,75;
  • каталог T3110-098001 (рисунок 689, 45 позиций): tools/hd785_catalog/nodes/body_t3110.json.

ОЦЕНКИ (помечены в коде): z-положения рёбер бортов (из прежней модели, по фото не сняты); днище в хвосте y=3,03 (фото
не даёт: низ скрыт рамой, проушина оси опрокидывания рамы верхом y=3,01 — днище не должно её пересекать); толщина
футеровки 16 мм; размеры крепёжа и гнёзд; положение позиций по рисунку 689 (перевод px рисунка в координаты — по
четырёхугольнику пола, рисунок без масштаба).

КОНФЛИКТ ИСТОЧНИКОВ (записано для оператора): задний разрез даёт низ кромки/днища 2,42–2,51 м, но фото сзади
(«частично скрыт рамой») и рама (проушина оси, верх 3,01; опоры, верх 2,81) не допускают такого днища — принято 3,03.
Наклон боковых стенок в хвосте по фото ≈38°, при днище 3,03 получается ≈54°: нужен второй кадр сзади.

НЕТ ДАННЫХ (детали не ставятся, в ведомости «skip»): см. SKIP_NODATA ниже и узел body_t3110.json.
Внутренние балки, кронштейны и центральный узел хвоста (z не определён по фото), гидроцилиндр и шарнир опрокидывания
(не относятся к T3110-098001), двигатель (его геометрии в этом модуле нет).
"""
import sys, os, math, json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mlib as ML  # noqa: E402
from mlib import *  # noqa: F401,F403,E402
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402

FIG = "T3110-098001"
RHO_ST = 7850.0                  # сталь, кг/м³ (объём × плотность, без источника массы по деталям)

# ---------------- размеры ----------------
W_IN = 5.150                     # внутренняя ширина, брошюра Komatsu
XIN = W_IN / 2                   # 2,575 — внутренняя грань бортов
T_SIDE = 0.009                   # борт 9 мм (брошюра)
T_FLOOR = 0.019                  # днище 19 мм (брошюра)
T_FRONT = 0.012                  # передний борт 12 мм (брошюра)
T_CANOPY = 0.008                 # козырёк — ОЦЕНКА
XS = XIN + T_SIDE                # 2,584 — наружная грань бортов
XEAR = 5.480 / 2                 # 2,74 — наружная ширина по рёбрам/ушам (чертёж 5480); фото сзади: ушам 2,74/−2,46
XF = 1.49                        # полуширина днища по нижним углам: фото сзади 1,43 и 1,55 (среднее)
TOP = 4.295                      # верх борта: брошюра 4295; фото 4,28–4,31
CANOPY_MAX = 5.050               # габарит по высоте 5050 (брошюра); фото 5,05–5,10
TAIL_OUT = -5.25                 # наружная задняя кромка: чертёж 3190 от z=−2,10 → −5,29; фото −5,05…−5,20 → принято −5,25 (ОЦЕНКА)
TAIL_IN = -5.17                  # внутренняя кромка (толщина заднего пояса 80 мм — ОЦЕНКА)
F_FZ, F_FY = 0.78, 2.19          # днище спереди (прежняя модель: 0,781 / 2,19)
F_BZ = -2.90                     # конец наклона днища: проушина рамы у оси опрокидывания (z −3,49…−2,99, верх y 3,01)
F_TY = 3.03                      # днище в хвосте (ОЦЕНКА, см. конфликт источников)
RIB_HANG = 0.45                  # рёбра ниже кромки борта на 0,3–0,6 м по фото (середина)
RIB_T = 0.012                    # толщина рёбер — ОЦЕНКА
LINER_T = 0.016                  # толщина футеровки — ОЦЕНКА (в каталоге не указана)

# Боковой силуэт (фото, замер side_silhouette): нижняя кромка гладкого борта (z, y), от переднего угла к заднему
E_PTS = [(1.00, 2.60), (-1.50, 3.06), (-2.30, 3.23), (-3.00, 3.39), (-3.60, 3.50), (-4.10, 3.60), (-4.90, 3.71), (-5.15, 3.83)]
# Передний борт (головная стенка), контур бокового силуэта у кабины: (z, y)
HEAD_SIDE = [(1.995, TOP), (1.768, 3.897), (1.596, 3.598), (1.400, 3.258), (1.146, 2.817), (1.00, 2.60)]
# Передний борт (поперечный контур): (z, y, полуширина); ограничен z ≤ 2,15 (кабина начинается с z=2,165)
HEAD = [(F_FZ, F_FY, XF), (0.975, 2.521, 2.00), (1.146, 2.817, XS), (1.436, 3.272, XS), (1.916, 4.104, XS), (2.150, 4.660, XS)]
# Козырёк (верх) по боковому силуэту: (z, y); фото 5,05–5,10, брошюра 5050 — верх принят 5,05
CANOPY_PTS = [(1.10, TOP), (1.40, 4.61), (1.70, 4.88), (1.90, 5.00), (2.50, CANOPY_MAX), (4.20, CANOPY_MAX)]
# Рёбра боковых стенок (z от, z до) — ОЦЕНКА по прежней модели (z по фото не сняты)
SIDE_RIBS = [(0.45, 0.07), (-0.017, -0.342), (-0.789, -1.115), (-1.43, -1.755), (-2.095, -2.361), (-2.413, -2.74),
             (-2.84, -3.106), (-3.343, -3.704), (-3.745, -4.07), (-4.116, -4.422), (-4.485, -4.765), (-4.823, -5.077)]
# Фронтальные рёбра переднего борта (x)
FRONT_RIB_X = [-1.6, -0.725, 0.0, 0.7, 1.575]
# Задний контур (x, y) — задний разрез по фото: уши (верх), излом у внутренних углов, провал по центру, нижние углы (F_TY)
TAIL_OUTLINE = [(2.74, 4.31), (2.66, 3.97), (XF, F_TY), (-XF, F_TY), (-2.66, 3.97), (-2.74, 4.31),
                (-2.20, 3.95), (0.00, 3.75), (2.20, 3.95)]
TAIL_RIM_W = 0.06                # ширина пояса заднего контура — ОЦЕНКА

# Пол (вид A рисунка 689): четыре угла на px рисунка: передний левый, передний правый, задний левый, задний правый
QA_FL, QA_FR, QA_RL, QA_RR = (372.0, 258.0), (795.0, 428.0), (838.0, 40.0), (1085.0, 185.0)

# Футеровка и листы с видом A: (номер детали, [точки выносок px], ширина по x, длина по z, тип)
LINERS_A = [
    ("561-83-81E80", [(762, 15), (1118, 221)], 0.12, 0.60, "edge"),
    ("561-83-8BJ80", [(889, 19), (1030, 310)], 0.30, 0.80, "liner"),
    ("561-83-81J50", [(940, 31), (996, 338)], 0.30, 0.80, "liner"),
    ("561-83-8BE70", [(643, 51), (1074, 259)], 0.10, 0.18, "tab"),
    ("561-83-81J60", [(608, 71), (1048, 72)], 0.30, 0.80, "liner"),
    ("561-83-8BJ90", [(1111, 107), (504, 130)], 0.30, 0.80, "liner"),
    ("561-83-81J40", [(564, 91)], 0.30, 0.80, "liner"),
    ("561-83-8BE60", [(470, 149), (967, 374)], 0.30, 0.80, "liner"),
    ("561-83-8BE50", [(386, 168), (872, 421)], 0.30, 0.80, "liner"),
    ("561-83-8BK10", [(336, 197), (540, 455)], 0.30, 0.80, "liner"),
    ("561-83-8BG60", [(275, 232)], 0.12, 0.60, "strip"),
    ("561-83-8BG10", [(257, 289), (504, 434)], 0.30, 0.80, "liner"),
    ("561-83-8BE30", [(367, 353), (833, 454)], 0.30, 0.80, "liner"),
    ("561-83-8BF20", [(412, 383)], 0.30, 0.80, "liner"),
    ("561-83-8BG80", [(461, 409), (669, 445)], 0.30, 0.80, "liner"),
    ("561-83-8BF40", [(713, 458)], 0.30, 0.80, "liner"),
    ("561-83-8BF50", [(627, 460)], 0.30, 0.80, "liner"),
    ("561-83-8BG50", [(574, 483)], 0.30, 0.80, "liner"),
    ("561-83-8BF30", [(755, 472)], 0.30, 0.80, "liner"),
    ("561-83-81E90", [(933, 406)], 0.12, 0.60, "strip"),
]
# Вид Z (рисунок 689, нижний правый): px по горизонтали ↔ z вдоль борта (передний конец px 520 — z 1,00; задний px 1040 — TAIL_IN)
PX_Z0, PX_Z1 = 520.0, 1040.0
Z_FRONT_SIDE = 1.00
B_ARROWS_Z_PX = [545, 680, 800, 965]     # четыре стрелки B на виде Z → четыре комплекта крепежа (правый борт)
LUGS_38_PX = [580, 652, 710]             # три восьмиугольные проушины (левая группа, 561-74-8BU20)
LUGS_41_PX = [768, 838]                  # две восьмиугольные проушины (561-74-8BU10)
PAIR_39_PX = 920                         # пара круглых элементов (561-74-8BU30)

# Непризнанные по месту (НЕТ ДАННЫХ): номер детали → причина (в узел body_t3110.json как skip)
SKIP_NODATA = {
    "01571-01016": "Seat,Welded, 9 шт.: на рисунке 689 две выноски (правый верх, передний низ у стрелки Y), 7 без выноски — место не подтверждено, НЕТ ДАННЫХ",
    "01573-20205": "Seat,Welded (овальное гнездо на полу, изометрия без масштаба и координат) — НЕТ ДАННЫХ",
    "561-83-8BE40": "Plate,Welded, qty 2, одна выноска (315,326) — количество по рисунку не подтверждено, НЕТ ДАННЫХ",
    "561-83-6AU10": "Bar,Welded, qty 4, одна выноска (993,53) — место четырёх полос не подтверждено, НЕТ ДАННЫХ",
    "561-83-8BG20": "деталь A (увеличено, зубчатые планки): положение на кузове по стрелке A не определено — НЕТ ДАННЫХ",
    "561-83-8BG30": "деталь A (увеличено, зубчатые планки): положение на кузове по стрелке A не определено — НЕТ ДАННЫХ",
    "561-83-8BK30": "деталь A (увеличено, зубчатые планки): положение на кузове по стрелке A не определено — НЕТ ДАННЫХ",
    "561-83-8BG40": "деталь A (увеличено, зубчатая планка): положение на кузове по стрелке A не определено — НЕТ ДАННЫХ",
    "561-83-8BK40": "деталь A (увеличено, зубчатые планки): положение на кузове по стрелке A не определено — НЕТ ДАННЫХ",
    "561-83-8BG70": "деталь A (увеличено, зубчатые планки): положение на кузове по стрелке A не определено — НЕТ ДАННЫХ",
    "561-83-8BK50": "деталь A (увеличено, зубчатая планка): положение на кузове по стрелке A не определено — НЕТ ДАННЫХ",
    "561-83-8BY10": "деталь A (увеличено, зубчатые планки): положение на кузове по стрелке A не определено — НЕТ ДАННЫХ",
    "561-83-8BY20": "деталь A (увеличено, зубчатые планки): положение на кузове по стрелке A не определено — НЕТ ДАННЫХ",
}


# ---------------- вспомогательные функции геометрии ----------------
def E_of(z):
    """Нижняя кромка гладкого борта по замеру (кусочно-линейно; за пределами — по крайним отрезкам)."""
    p = E_PTS
    for (za, ya), (zb, yb) in zip(p[:-1], p[1:]):
        if zb <= z <= za:
            return ya + (z - za) * (yb - ya) / (zb - za)
    if z > p[0][0]:
        (za, ya), (zb, yb) = p[0], p[1]
    else:
        (za, ya), (zb, yb) = p[-2], p[-1]
    return ya + (z - za) * (yb - ya) / (zb - za)


def F_of(z):
    """Днище: наклон от переднего угла к точке F_BZ, дальше — горизонтально до хвоста."""
    if z >= F_FZ:
        return F_FY
    if z >= F_BZ:
        return F_FY + (F_FZ - z) * (F_TY - F_FY) / (F_FZ - F_BZ)
    return F_TY


def dF_dz(z):
    return -(F_TY - F_FY) / (F_FZ - F_BZ) if F_BZ <= z < F_FZ else 0.0


def canopy_y(z):
    p = CANOPY_PTS
    if z <= p[0][0]:
        return p[0][1]
    for (za, ya), (zb, yb) in zip(p[:-1], p[1:]):
        if za <= z <= zb:
            return ya + (z - za) * (yb - ya) / (zb - za)
    return p[-1][1]


def _isect(a, da, b, db):
    """Пересечение прямых a + s·da и b + u·db (2D)."""
    den = da[0] * db[1] - da[1] * db[0]
    s = ((b[0] - a[0]) * db[1] - (b[1] - a[1]) * db[0]) / den
    return (a[0] + s * da[0], a[1] + s * da[1])


def _unit(dx, dy):
    L = math.hypot(dx, dy)
    return dx / L, dy / L


def band_ring(z):
    """Сечение V-днища на станции z: внешний контур из 4 точек (−XS,E)–(−XF,F)–(XF,F)–(XS,E) и внутренний — смещением
    на толщину листа (9 мм стенки, 19 мм днище). Возвращает кольцо из 8 точек (x, y, z) в координатах Godot."""
    e, f = E_of(z), F_of(z)
    P = [(-XS, e), (-XF, f), (XF, f), (XS, e)]
    ts = [T_SIDE, T_FLOOR, T_SIDE]
    lines = []
    for (a, b), t in zip(zip(P[:-1], P[1:]), ts):
        dx, dy = _unit(b[0] - a[0], b[1] - a[1])
        nx, ny = -dy, dx                       # внутренняя нормаль (слева по ходу обхода)
        lines.append(((a[0] + nx * t, a[1] + ny * t), (dx, dy)))
    # внутренние вершины: верхние — на высоте e, нижние — пересечение смещённых прямых
    def at_height(line):
        A, D = line
        s = (e - A[1]) / D[1]
        return (A[0] + s * D[0], e)
    Qa = at_height(lines[0])
    Qb = _isect(lines[0][0], lines[0][1], lines[1][0], lines[1][1])
    Qc = _isect(lines[1][0], lines[1][1], lines[2][0], lines[2][1])
    Qd = at_height(lines[2])
    ring2d = P + [Qd, Qc, Qb, Qa]
    return [(x, y, z) for (x, y) in ring2d]


def loft_rings(coll, name, rings, mat):
    """Замкнутая оболочка по станциям: rings — список колец одинаковой длины (x, y, z) Godot; торцы закрываются."""
    bm = bmesh.new()
    V = [[bm.verts.new(B(*p)) for p in ring] for ring in rings]
    n = len(rings[0])
    for k in range(len(V) - 1):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((V[k][i], V[k][j], V[k + 1][j], V[k + 1][i]))
    bm.faces.new(list(reversed(V[0])))
    bm.faces.new(V[-1])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    obj = ML._mesh_obj(name, bm)
    return ML._finish(obj, coll, mat, bevel=0.0, seg=2, smooth_angle=35.0)


def ring_prism(coll, name, outer2d, inner2d, z0, z1, mat):
    """Призма с кольцевым сечением (контур заднего борта): внешний и внутренний контуры (x, y) между z0 и z1."""
    bm = bmesh.new()
    n = len(outer2d)
    O0 = [bm.verts.new(B(x, y, z0)) for x, y in outer2d]
    I0 = [bm.verts.new(B(x, y, z0)) for x, y in inner2d]
    O1 = [bm.verts.new(B(x, y, z1)) for x, y in outer2d]
    I1 = [bm.verts.new(B(x, y, z1)) for x, y in inner2d]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((O0[i], O0[j], I0[j], I0[i]))
        bm.faces.new((O1[i], I1[i], I1[j], O1[j]))
        bm.faces.new((O0[i], O1[i], O1[j], O0[j]))
        bm.faces.new((I0[i], I0[j], I1[j], I1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    obj = ML._mesh_obj(name, bm)
    return ML._finish(obj, coll, mat, bevel=0.0, seg=2, smooth_angle=35.0)


def mass_of(o, rho=RHO_ST):
    """Объём закрытой сетки (мировые координаты) × плотность, кг."""
    me = o.data; Mx = o.matrix_world; vol = 0.0
    for p in me.polygons:
        vs = [Mx @ me.vertices[i].co for i in p.vertices]
        for k in range(1, len(vs) - 1):
            vol += vs[0].dot(vs[k].cross(vs[k + 1])) / 6.0
    return float(abs(vol) * rho)


def tag(o, label, pn, rho=RHO_ST):
    """Имя «метка@номер@рисунок» и масса в o["mass"] (кг)."""
    o.name = "%s@%s@%s" % (label, pn, FIG)
    o["mass"] = round(mass_of(o, rho), 4)
    return o


def inv_bilinear(p, A4, A3, A1, A2):
    """Обратное билинейное отображение: точка px → (s, t); s: 0 перед, 1 зад; t: 0 левый, 1 правый (клампы)."""
    def P(s, t):
        return ((1 - s) * (1 - t) * A4[0] + (1 - s) * t * A3[0] + s * (1 - t) * A1[0] + s * t * A2[0],
                (1 - s) * (1 - t) * A4[1] + (1 - s) * t * A3[1] + s * (1 - t) * A1[1] + s * t * A2[1])
    s, t = 0.5, 0.5
    for _ in range(40):
        x, y = P(s, t)
        ex, ey = x - p[0], y - p[1]
        h = 1e-4
        xs, ys = P(s + h, t); xt, yt = P(s, t + h)
        j11, j21 = (xs - x) / h, (ys - y) / h
        j12, j22 = (xt - x) / h, (yt - y) / h
        det = j11 * j22 - j12 * j21
        if abs(det) < 1e-12:
            break
        ds = (j22 * ex - j12 * ey) / det
        dt = (-j21 * ex + j11 * ey) / det
        s, t = s - ds, t - dt
        if abs(ds) + abs(dt) < 1e-7:
            break
    return min(1.0, max(0.0, s)), min(1.0, max(0.0, t))


def z_of_side_px(px):
    return Z_FRONT_SIDE - (px - PX_Z0) * (Z_FRONT_SIDE - TAIL_IN) / (PX_Z1 - PX_Z0)


# ---------------- сборка ----------------
def build_struct(coll, M):
    """Корпус 561-74-8B101 (Body Subassembly, 1 шт.): V-днище, боковые листы, задний контур, передний борт,
    козырёк, рёбра, верхние фланцы. Одна позиция каталога — один объект."""
    st = M["steel"]
    parts = []
    # V-днище (станции по замеру и по точкам днища)
    Z = sorted(set([TAIL_IN, -4.90, -4.10, -3.60, -3.00, F_BZ, -2.30, -1.50, F_FZ, 1.00]))
    parts.append(loft_rings(coll, "band", [band_ring(z) for z in Z], st))
    # боковые листы: профиль (z, y) по силуэту, толщина 9 мм
    # контур борта: верх (4,295) → головной борт по силуэту → нижняя кромка по замеру → задний край
    side_pts = ([(TAIL_IN, TOP)] + [(HEAD_SIDE[0][0], TOP)] + HEAD_SIDE[1:] +
                [(z, E_of(z)) for z in (-1.50, -2.30, -3.00, -3.60, -4.10, -4.90)] + [(TAIL_IN, E_of(TAIL_IN))])
    for sx in (-1, 1):
        parts.append(ML.profile(coll, "side", side_pts, T_SIDE, sx * (XIN + T_SIDE / 2), st, bevel=0.0))
    # задний контур: пояс 60 мм, высота по z от TAIL_OUT до TAIL_IN
    inner = inset_outline(TAIL_OUTLINE, TAIL_RIM_W)
    parts.append(ring_prism(coll, "tail_rim", TAIL_OUTLINE, inner, TAIL_OUT, TAIL_IN, st))
    # передний борт
    rows = [[(-x, y, z), (x, y, z)] for (z, y, x) in HEAD]
    parts.append(ML.loft(coll, "front", rows, st, thickness=T_FRONT, bevel=0.0))
    for x in FRONT_RIB_X:
        parts.append(ML.profile(coll, "front_rib", [(1.436, 3.272), (2.09, 4.42), (2.15, 4.42), (1.496, 3.272)], 0.06, x, st, bevel=0.0))
    # козырёк: плоский лист по верху, ширина 5480
    rows = [[(-XEAR, canopy_y(z), z), (XEAR, canopy_y(z), z)] for z in (1.10, 1.40, 1.70, 1.90, 2.50, 3.50, 4.20)]
    parts.append(ML.loft(coll, "canopy", rows, st, thickness=T_CANOPY, bevel=0.0))
    # рёбра боковых стенок: отходят ниже кромки борта на 0,45 м (фото: 0,3–0,6 м)
    for sx in (-1, 1):
        for a, b in SIDE_RIBS:
            a2, b2 = max(a, TAIL_IN), max(b, TAIL_IN)
            pts = [(a2, E_of(a2) + 0.03), (b2, E_of(b2) + 0.03), (b2, E_of(b2) - RIB_HANG), (a2, E_of(a2) - RIB_HANG)]
            parts.append(ML.profile(coll, "side_rib", pts, RIB_T, sx * (XS + RIB_T / 2), st, bevel=0.0))
    # верхние фланцы (ушки 5480): от наружной грани борта до 2,74
    for sx in (-1, 1):
        parts.append(ML.box(coll, "rim_flange", (XEAR - XS, 0.02, 1.10 - TAIL_OUT),
                            (sx * (XS + XEAR) / 2, TOP - 0.01, (TAIL_OUT + 1.10) / 2), st, bevel=0.0))
    masses = [mass_of(p) for p in parts]
    # один объект 561-74-8B101
    body = ML.join(coll, "body_struct", parts)
    tag(body, "body_struct", "561-74-8B101")
    body["mass"] = round(sum(masses), 4)                 # сумма объёмов частей (ОЦЕНКА, пересечения не вычитаются)
    return body


def inset_outline(pts, d):
    """Внутренний контур пояса: смещение многоугольника на d внутрь (ML.inset_poly)."""
    return ML.inset_poly(pts, d)


def z_ok(z, L):
    """Центр листа по z: не выходит за пол и не пересекает излом днища (z = F_BZ), иначе наклон листа неверен."""
    z = min(F_FZ - L / 2 - 0.02, max(TAIL_IN + L / 2 + 0.02, z))
    lo, hi = F_BZ - L / 2 - 0.03, F_BZ + L / 2 + 0.03
    if lo < z < hi:
        z = hi if z >= F_BZ else lo
    return z


def build_liners(coll, M):
    """Футеровка и листы (вид A рисунка 689): положение — по выноске, смещённой к центру пола (ОЦЕНКА)."""
    C = ((QA_FL[0] + QA_FR[0] + QA_RL[0] + QA_RR[0]) / 4, (QA_FL[1] + QA_FR[1] + QA_RL[1] + QA_RR[1]) / 4)
    items = []
    for pn, labels, w, L, kind in LINERS_A:
        for (px, py) in labels:
            qx, qy = px + 0.35 * (C[0] - px), py + 0.35 * (C[1] - py)
            s, t = inv_bilinear((qx, qy), QA_FL, QA_FR, QA_RL, QA_RR)
            x = (1 - 2 * t) * (XF - w / 2 - 0.01)
            z = F_FZ + s * (TAIL_IN - F_FZ)
            z = z_ok(z, L)
            items.append({"pn": pn, "w": w, "L": L, "kind": kind, "x": x, "z": z})
    # разведение перекрывающихся листов одной детали/соседних — сдвиг по z (AABB в плане)
    for i, a in enumerate(items):
        for _ in range(60):
            clash = False
            for b in items[:i]:
                if abs(a["x"] - b["x"]) < (a["w"] + b["w"]) / 2 + 0.01 and abs(a["z"] - b["z"]) < (a["L"] + b["L"]) / 2 + 0.01:
                    clash = True
                    break
            if not clash:
                break
            a["z"] = z_ok(a["z"] + 0.03, a["L"])
    objs = []
    for it in items:
        z = it["z"]
        th = math.atan(-dF_dz(z)) if dF_dz(z) != 0.0 else 0.0
        yc = F_of(z) + T_FLOOR + LINER_T / 2 + 0.0005
        o = ML.box(coll, "liner", (it["w"], LINER_T, it["L"]), (it["x"], yc, z), M["steel"], rot=(th, 0, 0), bevel=0.0)
        tag(o, "liner" if it["kind"] == "liner" else it["kind"], it["pn"])
        objs.append(o)
    return objs


def build_side_fittings(coll, M):
    """Вид Z (правый борт, −x): проушины, пара элементов, концевые пластины; вид Y (левый борт, +x, хвост): проушины."""
    st, zn = M["steel"], M["zinc"]
    out = []
    xo = -(XS + 0.022)
    for px in LUGS_38_PX:
        z = z_of_side_px(px)
        o = ML.cyl(coll, "lug", 0.10, 0.02, (xo, E_of(z) - 0.10, z), st, 'x', 8, bevel=0.0)
        out.append(tag(o, "lug", "561-74-8BU20"))
    for px in LUGS_41_PX:
        z = z_of_side_px(px)
        o = ML.cyl(coll, "lug", 0.10, 0.02, (xo, E_of(z) - 0.10, z), st, 'x', 8, bevel=0.0)
        out.append(tag(o, "lug", "561-74-8BU10"))
    z = z_of_side_px(PAIR_39_PX)
    c1 = ML.cyl(coll, "pair", 0.05, 0.03, (-(XS + 0.03), E_of(z) - 0.14, z), st, 'x', 16, bevel=0.0)
    c2 = ML.cyl(coll, "pair", 0.05, 0.03, (-(XS + 0.03), E_of(z) - 0.24, z), st, 'x', 16, bevel=0.0)
    out.append(tag(ML.join(coll, "pair", [c1, c2]), "pair", "561-74-8BU30"))
    zc = TAIL_OUT - 0.04
    e1 = ML.box(coll, "end_plate", (0.04, 0.35, 0.12), (-(XS + 0.03), E_of(TAIL_IN) - 0.10, zc), st, bevel=0.0)
    out.append(tag(e1, "end_plate", "561-83-84N90"))
    e2 = ML.box(coll, "end_low", (0.04, 0.10, 0.08), (-(XS + 0.03), 3.35, zc), st, bevel=0.0)
    out.append(tag(e2, "end_low", "561-83-69481"))
    # вид Y: два шестигранных (восьмиугольных) элемента внизу и одна проушина вверху, у заднего торца, левый борт (+x)
    zy = TAIL_OUT - 0.05
    xy = XS + 0.022
    for y in (3.16, 2.12):
        o = ML.cyl(coll, "lug", 0.10, 0.02, (xy, y, zy), st, 'x', 8, bevel=0.0)
        out.append(tag(o, "lug", "561-83-69450"))
    o = ML.cyl(coll, "lug", 0.10, 0.02, (xy, 3.68, zy), st, 'x', 8, bevel=0.0)
    out.append(tag(o, "lug", "561-74-8BU40"))
    return out


def bolt_set(coll, M, x0, sgn, y, z):
    """Комплект крепления 42–45 (трубка, шайба, гайка, болт) у наружной грани ребра: ось x, направление sgn."""
    st, zn = M["steel"], M["zinc"]

    def xa(d):
        return x0 + sgn * d
    out = []
    nut = ML.cyl(coll, "nut_hex", 0.0139, 0.016, (xa(0.008), y, z), zn, 'x', 6, bevel=0.0)
    ML.cut(nut, ML.cyl(coll, "cut_nut", 0.0082, 0.05, (xa(0.008), y, z), zn, 'x', 16, bevel=0.0))
    out.append(tag(nut, "nut", "01580-12016"))
    wsh = ML.cyl(coll, "washer", 0.017, 0.004, (xa(0.018), y, z), zn, 'x', 24, bevel=0.0)
    ML.cut(wsh, ML.cyl(coll, "cut_w", 0.0085, 0.03, (xa(0.018), y, z), zn, 'x', 16, bevel=0.0))
    out.append(tag(wsh, "washer", "01643-32060"))
    tb = ML.cyl(coll, "tube", 0.020, 0.060, (xa(0.050), y, z), st, 'x', 24, bevel=0.0)
    ML.cut(tb, ML.cyl(coll, "cut_t", 0.009, 0.08, (xa(0.050), y, z), st, 'x', 16, bevel=0.0))
    out.append(tag(tb, "tube", "581-74-11630"))
    head = ML.cyl(coll, "bolt_head", 0.0139, 0.010, (xa(0.085), y, z), zn, 'x', 6, bevel=0.0)
    shank = ML.cyl(coll, "bolt_shank", 0.008, 0.080, (xa(0.040), y, z), zn, 'x', 16, bevel=0.0)
    bolt = ML.join(coll, "bolt", [head, shank])
    out.append(tag(bolt, "bolt", "01011-82010"))
    return out


def build_bolt_sets(coll, M):
    out = []
    for px in B_ARROWS_Z_PX:                       # четыре комплекта — правый борт (−x)
        z = z_of_side_px(px)
        out += bolt_set(coll, M, -(XS + RIB_T), -1, E_of(z) - 0.25, z)
    out += bolt_set(coll, M, XS + RIB_T, 1, 2.69, -5.00)   # пятый — вид Y, левый борт (+x), нижний задний угол
    return out


def build_body(coll, M):
    """Строит узел body_t3110 в коллекцию coll. Возвращает (список объектов, словарь с данными проверки)."""
    objs = []
    body = build_struct(coll, M)
    objs.append(body)
    liners = build_liners(coll, M)
    objs += liners
    objs += build_side_fittings(coll, M)
    objs += build_bolt_sets(coll, M)
    return objs


# ---------------- проверка проникновений (грубые препятствия из прежней модели шасси) ----------------
RAIL_POLY = [(-3.45, 1.95), (-1.45, 1.90), (-0.60, 1.05), (1.20, 1.00), (4.50, 1.00), (4.50, 1.95), (1.20, 2.05), (-0.60, 2.20), (-3.45, 2.55)]


def _pip(pt, poly):
    x, y = pt; inside = False; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def obstacles():
    """Препятствия (Godot): (имя, функция inside(x, y, z))."""
    obs = []
    for sx in (-1, 1):
        obs.append(("frame_rail", lambda x, y, z, sx=sx: 0.67 < sx * x < 0.89 and -3.45 <= z <= 4.5 and _pip((z, y), RAIL_POLY)))
    for zc in (-3.25, -0.9, -0.05, 2.0, 3.9):
        yc = {-3.25: 2.25, -0.9: 1.75, -0.05: 1.30, 2.0: 1.11, 3.9: 1.6}[zc]
        obs.append(("frame_cross", lambda x, y, z, zc=zc, yc=yc: abs(x) <= 0.72 and abs(z - zc) <= 0.18 and abs(y - yc) <= 0.19))
    for sx in (-1, 1):
        obs.append(("frame_lug", lambda x, y, z, sx=sx: abs(x) >= 0.63 and abs(x) <= 0.93 and abs(y - 2.709) <= 0.30 and abs(z + 3.235) <= 0.25))
        obs.append(("pivot_boss", lambda x, y, z: 0.93 <= abs(x) <= 0.99 and (y - 2.709) ** 2 + (z + 3.235) ** 2 < 0.10 ** 2))
        obs.append(("pivot_pin", lambda x, y, z: 0.97 <= abs(x) <= 1.07 and (y - 2.709) ** 2 + (z + 3.235) ** 2 < 0.035 ** 2))
    obs.append(("axle_housing", lambda x, y, z: abs(x) <= 1.0 and (y - 1.345) ** 2 + (z + 2.10) ** 2 < 0.42 ** 2))
    for c in (1.304, 2.196):
        for sx in (-1, 1):
            obs.append(("rear_wheel", lambda x, y, z, c=c, sx=sx: abs(abs(x) - c) <= 0.3745 and (y - 1.345) ** 2 + (z + 2.10) ** 2 < 1.345 ** 2))
    obs.append(("front_wheel", lambda x, y, z: abs(abs(x) - 2.1625) <= 0.3745 and (y - 1.345) ** 2 + (z - 2.85) ** 2 < 1.345 ** 2))
    obs.append(("cab", lambda x, y, z: 1.14 <= x <= 2.71 and 3.20 <= y <= 4.689 and 2.165 <= z <= 4.36))
    return obs


def check_penetration(objs):
    """Вершины деталей внутри препятствий (зазор 3 мм). Возвращает список (деталь, препятствие)."""
    eps = 0.003
    res = []
    obs = obstacles()
    for o in objs:
        Mx = o.matrix_world
        hits = set()
        for v in o.data.vertices:
            w = Mx @ v.co
            gx, gy, gz = w.x, w.z, -w.y        # Blender → Godot
            for name, f in obs:
                if name in hits:
                    continue
                if f(gx, gy, gz):
                    hits.add(name)
        if hits:
            res.append((o.name, sorted(hits)))
    return res


def export_all(coll, out_dir):
    path = os.path.join(out_dir, "hd785_body_t3110.glb")
    ML.export_glb(coll, path)
    return path


if __name__ == "__main__":
    OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/hd785_body_t3110'
    os.makedirs(OUT, exist_ok=True)
    reset()
    M = std_mats()
    C = collection("body_t3110")
    objs = build_body(C, M)
    pen = check_penetration(objs)
    print("ОБЪЕКТОВ:", len(objs))
    for o in objs:
        print("%-52s %9.3f кг" % (o.name, float(o.get("mass", 0.0))))
    print("МАССА УЗЛА, кг: %.1f" % sum(float(o.get("mass", 0.0)) for o in objs))
    print("ПРОНИКНОВЕНИЯ:", len(pen))
    for nm, hs in pen:
        print("  ", nm, "->", ", ".join(hs))
    print("ФАЙЛ:", export_all(C, OUT))
