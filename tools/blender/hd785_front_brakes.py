"""Передняя ступица и тормоза HD785-7 (узел front_brakes) — каталог LinkOne, рисунки F4400-029001…029027.

Состав (tools/hd785_catalog/nodes/front_brakes.json, сверка check_node.py):
  029001 / 029014 — ступица правая / левая (561-27-71212, шпильки, крышка, пробки, штифты);
  029002–029004 / 029015–029017 — тормоз правый / левый, рисунки 1/3–3/3 (цилиндры, поршни, пружины,
      диски и пластины, шестерня, пробки и штуцеры, крепёж на торце);
  029011 / 029024 — трубки тормозов 1/2, 2/2; сторона: 029011 — правый, 029024 — левый (НЕТ ДАННЫХ, по порядку рисунков);
  029012A / 029025A — трубки охладителя тормоза 1/2, 2/2 (сторона — как у трубок тормозов, НЕТ ДАННЫХ);
  029013 / 029026 — транспортные пробки правая / левая; 029027 — клипсы (сторона не указана, размещено у левого борта).
Правило объектов: каждая строка каталога с номером — отдельные объекты «метка@номер@рисунок», их число равно
количеству строки. Строки-потомки без номера — «метка@(без номера) Название@рисунок». Строки-варианты (пустая позиция
после основной строки, другой номер детали, например 561-61-85652 вместо 561-61-8A740) не монтируются вместе
с основным вариантом и в узел не входят (skip в узле). Варианты ступицы 050001 / 050014 (561-27-71213 вместо 561-27-71212)
отдельным рисунком не моделируются: геометрия та же, отличается только номер детали.

Рамка: начало — центр ступицы (ось колеса совпадает с осью X Godot). u — наружу от машины вдоль оси колеса,
x = s·u, s = +1 левый борт, s = −1 правый. y — вверх, z — вперёд (как в hd785_wheel.py). В сцене: перенос на
(s·FX, R, Z), FX = 4,325/2, R = 1,345, Z = 2,85 (hd785.py), поворотов нет.

Источники размеров:
  каталог (zdata.json, рисунки 321–346): состав, номера, количества, расположение позиций на рисунке;
  мануал SRU05900-01, разборка ступицы и тормоза, стр. 1807–1836: «Ступица переднего колеса в сборе: 160 кг»,
    «Тормоз в сборе: 760 кг», «Стояночный тормоз в сборе: 400 кг», «Крышка стояночного тормоза: 190 кг»,
    «Поршень стояночного тормоза: 70 кг», «Поршень рабочего тормоза: 55 кг», «Внутренний барабан: 160 кг»,
    «Внешний барабан: 160 кг». Массы относятся к сборкам и деталям без однозначного соответствия номеру
    каталога, поэтому вес каждой детали — объём × плотность (сталь 7850, резина 1150 кг/м³); сумма узла сверяется
    с мануалом в ответе;
  геометрия корпуса тормоза (торец u = −0,26; корпус r 0,30…0,44; места крепежа на торце 0,41/0,37/0,33 м)
    — tools/blender/hd785_wheel.py (FACE_X, FACE_RINGS, RADIAL_R) и радиусы обода (RSEAT, XT, XB) — ОЦЕНКА;
  остальное — ОЦЕНКА по рисунку каталога. Число зубьев шестерни 561-32-75210 / 561-32-71210 — ОЦЕНКА 60
    (источника нет). Положение бачка, крышки, кронштейна, трасс трубок — НЕТ ДАННЫХ (размещено у корпуса).

Кинематика для игры: вращаются вокруг оси колеса ступица, подшипники 561-27-61940 и 561-27-71960 (один объект
на подшипник, ролики не моделируются — в каталоге их нет), диски 585-33-21240 и 561-32-71260, пластины
561-33-61230 и 569-33-71760, шестерня, распорка, демпфер; неподвижны корпус, цилиндры, поршни, пружины, крышки,
трубки и клипсы. Шлицы шестерни — кинематически (передаточное число не задано источником: НЕТ ДАННЫХ).

Крепёж: болты и шпильки — в отверстиях корпусов; отверстия в деталях узла не моделируются (детали сплошные),
поэтому тела крепежа входят в деталь на длину посадки — это отмечено в ответе, а не скрыто.
"""
import sys, os, math
import bpy
import bmesh
from mathutils import Vector, Matrix

sys.path.insert(0, "/home/user/my-project/tools/blender")
import mlib
from mlib import reset, std_mats, collection, revolve, tube, box, profile, write_parts, cut, cyl

STEEL, RUBBER = 7850.0, 1150.0
FX, R_HUB, Z_HUB = 4.325 / 2, 1.345, 2.85

FIG_HUB = {+1: "F4400-029014", -1: "F4400-029001"}
FIG_BRK = {+1: ("F4400-029015", "F4400-029016", "F4400-029017"),
           -1: ("F4400-029002", "F4400-029003", "F4400-029004")}
PN_SIDE = {+1: {"cyl_a": "561-32-71115", "cyl_b": "561-34-72114", "gear": "561-32-71210"},
           -1: {"cyl_a": "561-32-75110", "cyl_b": "561-34-76112", "gear": "561-32-75210"}}

FACE_U = -0.26                                        # торец корпуса тормоза к подвеске (ОЦЕНКА, FACE_X)
FACE_RINGS = ((0.41, 60), (0.37, 55), (0.33, 50))     # места крепежа на торце: (радиус, мест)
# 18.12.2026 — посадка на подвеску по рисунку F4400-029001 (LinkOne JM001222):
FL_T = 0.030          # толщина фланца корпуса подвески 561-50-8A110 под корпус тормоза (u −0,29…−0,26) — ОЦЕНКА
SHIM_SUM = 0.00335    # пакет прокладок 561-27-71200: 2×0,2 + 3×0,3 + 2×1,0 + 0,05 мм
SP_END = 0.060 - SHIM_SUM   # торец цапфы (u от центра ступицы): под торцевой шайбой 561-27-71141 лежат прокладки
END_BOLT_R, END_BOLT_N = 0.060, 8     # 8 болтов 01011-62405 (M24×105) в торец цапфы — радиус ОЦЕНКА
END_DOWEL_R = 0.030                   # 2 штифта 04020-01842 между шайбой и торцом цапфы — радиус ОЦЕНКА
END_HOLES = ([(END_BOLT_R, 2 * math.pi * k / END_BOLT_N, 0.0125) for k in range(END_BOLT_N)]
             + [(END_DOWEL_R, a, 0.0047) for a in (math.pi / 8, math.pi + math.pi / 8)])
RAD_R = 0.445                                         # наружный радиус корпуса тормоза (RADIAL_R)
RAD_U = (-0.245, -0.225, -0.205, -0.185, -0.175, -0.165)   # осевые места штуцеров на наружной поверхности
# Ступица 561-27-71212 — по разрезу и виду спереди мануала SRU05909-00 стр. 2 (9JY03184; 300 dpi, 652 пкс/м по закраине обода Ø1448)
# и рисунку F4400-029001; таблица — docs/measure/front_hub_561-27-71212.md (раздел 21.12.2026). Порядок стыка изнутри наружу: фланец
# ступицы, диск обода (hd785_wheel XB…XT = 0,062…0,094), шайба, гайка. 21.12.2026 (заказчик IMG_2624 «на фото более скруглённые»):
# было наоборот — фланец ступицы СНАРУЖИ обода (u 0,094…0,130) с волнистым краем (площадки R 0,55, впадины R 0,47); по разрезу,
# виду спереди, рис. 321 (обод с «ушками» вокруг пар) и фото IMG_2238 волнистый край — у диска обода, фланец ступицы — круглый.
# Профиль (r, u): u — от центра ступицы, наружу +.
U_FL_IN, U_FL_STEP, U_FL_OUT = 0.0099, 0.0313, 0.062   # фланец: грань к тормозу | уступ наружного края | грань под диском обода [Р x 769/783/803]
R_FL, R_FL_IN = 0.560, 0.552                          # наружный край фланца: у диска обода | у тормоза (уступ) [Р 0,546; 0,552 — ОЦЕНКА +6 мм: стенка 4 мм за окном вентиля]
U_FACE = 0.1755                          # наружный торец центра ступицы (под крышку 14) [Р x 877]; было 0,238 (высокий «стакан», ОЦЕНКА 18.12)
HUB_OUT = [(R_FL, U_FL_STEP), (R_FL, U_FL_OUT), (0.486, U_FL_OUT), (0.464, 0.071), (0.448, 0.082), (0.436, 0.094), (0.423, 0.110),
           (0.408, 0.128), (0.389, 0.140), (0.365, 0.153), (0.331, 0.165), (0.308, 0.168)]     # тарелка снаружи — трассировка разреза [Р]
HUB_POLY = HUB_OUT + [(0.305, U_FACE),                                      # цилиндр r 0,308 до торца [Р]
            (0.14, U_FACE),                                                   # наружный торец центра (сидение крышки)
            (0.14, -0.10), (0.20, -0.10), (0.20, 0.125), (0.27, 0.125),       # расточка под подшипники, втулка, свод полости над тормозом
            (0.31, 0.118),                                                    # (свод на 15 мм ниже дна глухих отверстий болтов крышки — ОЦЕНКА)
            (0.356, 0.097), (0.365, 0.094), (0.380, 0.088), (0.396, 0.073), (0.411, 0.054), (0.430, 0.039), (0.454, 0.027),   # тарелка изнутри [Р]
            (0.479, U_FL_IN), (R_FL_IN, U_FL_IN), (R_FL_IN, U_FL_STEP)]
HUB_CB_R = 0.024                          # цековка под головку шпильки Ø47 (головка со стороны тормоза, [Р] x 770…783) — зазор 0,5 мм ОЦЕНКА
HUB_SLOT = (0.53375, 0.01425, 0.062)      # окно вентиля во фланце: середина r, полуширина, полудлина (r 0,5195…0,548 × 0,124 по осям линий) [В]
HUB_PROF = HUB_POLY
HUB_FLANGE_HOLE_R = 0.0155                # отверстия под шпильки колеса 561-27-71861 (М27, в модели Ø25,6 из-за многоугольника отверстий; отверстие Ø31: гайка 1519–1850 Н·м по мануалу)
HUB_FLANGE_HOLE_N = 20                    # 10 пар, места — hd785_wheel._stud_pts(front=True): R 0,519, шаг пары 0,0646 [М 9JY03184 вид спереди]
HUB_BOLT_HOLE_R, HUB_BOLT_HOLE_N, HUB_BOLT_PCD, HUB_BOLT_DEPTH = 0.0085, 6, 0.21, 0.035   # глухие под болты М16 (01010-61635) крышки 14
HUB_U_OUT, HUB_U_IN = U_FACE, U_FL_IN     # (для совместимости имён)
D_FACE = U_FACE - 0.094                   # сдвиг крышки, пробки, колец и болтов крышки с прежнего торца (u 0,094) на новый


def hub_holed(coll, s, st):
    """Ступица 561-27-71212: литая тарелка (профиль HUB_POLY) как сетка с готовыми отверстиями: 20 сквозных Ø31 под шпильки во фланце
    с цековками Ø48 под головки со стороны тормоза (места — hd785_wheel._stud_pts(front=True)), окно вентиля HUB_SLOT во впадине
    между парами (угол — как у вентиля переднего колеса; правое колесо развёрнуто на 180°, поэтому угол со знаком s) и 6 глухих
    под болты крышки в наружном торце центра. Без булевых операций: контуры отверстий триангулируются вместе с плоскими гранями."""
    from mathutils.geometry import tessellate_polygon
    import hd785_wheel as HWL
    bm = bmesh.new()
    SEG = 180
    def ring(r, x):
        return [bm.verts.new(Vector((x, -r * math.sin(2 * math.pi * k / SEG), r * math.cos(2 * math.pi * k / SEG))))
                for k in range(SEG)]
    prof = [(r, s * u) for r, u in HUB_POLY]
    R = [ring(r, x) for r, x in prof]
    n = len(R)
    def quads(A, Bv):
        for k in range(len(A)):
            k1 = (k + 1) % len(A)
            bm.faces.new((A[k], A[k1], Bv[k1], Bv[k]))
    def hole_pts(cy, cz, rh, nh, x):
        return [bm.verts.new(Vector((x, -(cz + rh * math.sin(2 * math.pi * k / nh)), cy + rh * math.cos(2 * math.pi * k / nh))))
                for k in range(nh)]
    NH = 16
    stud_c = HWL._stud_pts(front=True)                              # [(y, z)] — 20 мест в осях колеса = осях ступицы
    bolt_c = [(HUB_BOLT_PCD * math.cos(2 * math.pi * k / HUB_BOLT_HOLE_N), HUB_BOLT_PCD * math.sin(2 * math.pi * k / HUB_BOLT_HOLE_N))
              for k in range(HUB_BOLT_HOLE_N)]
    x_in, x_step, x_out = s * U_FL_IN, s * U_FL_STEP, s * U_FL_OUT
    x_face, x_blind = s * U_FACE, s * (U_FACE - HUB_BOLT_DEPTH)
    f_top, c_bot = [], []
    for cy, cz in stud_c:                                           # отверстие Ø31 (грань под диском обода → уступ), кольцо уступа, цековка
        t = hole_pts(cy, cz, HUB_FLANGE_HOLE_R, NH, x_out); m = hole_pts(cy, cz, HUB_FLANGE_HOLE_R, NH, x_step)
        cm = hole_pts(cy, cz, HUB_CB_R, NH, x_step); cb = hole_pts(cy, cz, HUB_CB_R, NH, x_in)
        quads(t, m); quads(m, cm); quads(cm, cb)
        f_top.append(t); c_bot.append(cb)
    rc, w, h = HUB_SLOT                                             # окно вентиля: продолговатое, скруглённые концы
    a_sl = s * HWL.VALVE_A
    sl = []
    for k in range(13):
        t_ = math.pi / 2 - math.pi * k / 12; sl.append((h - w + w * math.cos(t_), w * math.sin(t_)))
    for k in range(13):
        t_ = -math.pi / 2 - math.pi * k / 12; sl.append((-(h - w) + w * math.cos(t_), w * math.sin(t_)))
    def slot_loop(x):
        return [bm.verts.new(Vector((x, -(rc + rr) * math.sin(a_sl + tt / rc), (rc + rr) * math.cos(a_sl + tt / rc)))) for tt, rr in sl]
    s_top, s_bot = slot_loop(x_out), slot_loop(x_in)
    quads(s_top, s_bot)
    b_top = [hole_pts(cy, cz, HUB_BOLT_HOLE_R, NH, x_face) for cy, cz in bolt_c]
    b_bot = [hole_pts(cy, cz, HUB_BOLT_HOLE_R, NH, x_blind) for cy, cz in bolt_c]
    for hh in range(HUB_BOLT_HOLE_N):
        quads(b_top[hh], b_bot[hh])
        cen = bm.verts.new(Vector((x_blind, -bolt_c[hh][1], bolt_c[hh][0])))
        for k in range(NH):
            bm.faces.new((b_bot[hh][k], b_bot[hh][(k + 1) % NH], cen))

    def tri_face(loops):
        polys = [[Vector((v.co.z, -v.co.y)) for v in loop] for loop in loops]
        tris = tessellate_polygon(polys)
        flat = [v for loop in loops for v in loop]
        for t in tris:
            a_, b_, c_ = (flat[i] for i in t)
            if a_ is b_ or b_ is c_ or a_ is c_:
                continue
            bm.faces.new((a_, b_, c_))
    # рёбра профиля: плоские кольца с отверстиями — триангуляцией, остальные — полосами
    i_face = next(i for i in range(n - 1) if HUB_POLY[i] == (0.305, U_FACE) and HUB_POLY[i + 1] == (0.14, U_FACE))
    i_in = next(i for i in range(n - 1) if HUB_POLY[i] == (0.479, U_FL_IN) and HUB_POLY[i + 1] == (R_FL_IN, U_FL_IN))
    assert HUB_POLY[1] == (R_FL, U_FL_OUT) and HUB_POLY[2][1] == U_FL_OUT
    for i in range(n):
        j = (i + 1) % n
        if i == 1:
            tri_face([R[i], R[j]] + f_top + [s_top])                # грань фланца под диском обода, r 0,560 → 0,486
        elif i == i_face:
            tri_face([R[i], R[j]] + b_top)                          # наружный торец центра (под крышку), r 0,305 → 0,14
        elif i == i_in:
            tri_face([R[i], R[j]] + c_bot + [s_bot])                # грань фланца со стороны тормоза, r 0,479 → 0,552
        else:
            quads(R[i], R[j])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mlib._mesh_obj("ступица", bm)
    return mlib._finish(obj, coll, st, 0, smooth_angle=40.0)


class Slots:
    def __init__(self, items):
        self.items = items
        self.k = 0

    def take(self):
        if self.k >= len(self.items):
            raise RuntimeError("мест на узле не хватает: %d" % len(self.items))
        v = self.items[self.k]
        self.k += 1
        return v


def basis_z(dv):
    z = Vector(dv).normalized()
    ref = Vector((1, 0, 0)) if abs(z.x) < 0.9 else Vector((0, 1, 0))
    x = ref.cross(z).normalized()
    y = z.cross(x)
    return Matrix((x, y, z)).transposed().to_4x4()


def perp(d):
    d = Vector(d).normalized()
    w = Vector((1, 0, 0)) if abs(d.x) < 0.9 else Vector((0, 1, 0))
    e1 = d.cross(w).normalized()
    return e1, d.cross(e1)


def mass_of(o, rho):
    me = o.data
    me.calc_loop_triangles()
    V = 0.0
    for t in me.loop_triangles:
        a, b, c = (me.vertices[i].co for i in t.vertices)
        V += a.dot(b.cross(c))
    return abs(V) / 6.0 * rho


def put(o, tag, pn, fig, rho=STEEL):
    o.name = "%s@%s@%s" % (tag, pn, fig)
    o["mass"] = round(mass_of(o, rho), 4)
    return o


def cones(coll, pieces, mat):
    """Цилиндры и шестигранники в одну деталь: r, L, seg, c — центр, d — ось (координаты Godot)."""
    bm = bmesh.new()
    for p in pieces:
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=p["seg"], radius1=p["r"], radius2=p["r"], depth=p["L"])
        Mx = Matrix.Translation(mlib.B(*p["c"])) @ basis_z(mlib.B(*p["d"]))
        bmesh.ops.transform(bm, matrix=Mx, verts=res["verts"])
    return mlib._finish(mlib._mesh_obj("tmp", bm), coll, mat, 0.0, 2, smooth_angle=35.0)


def torus(coll, c, d, R, rc, mat, n=None, m=8):
    """Кольцо круглого сечения — замкнутая сетка без швов."""
    n = n or max(24, min(120, int(2 * math.pi * R / 0.01)))
    e1, e2 = perp(d); dv = Vector(d).normalized(); cv = Vector(c)
    bm = bmesh.new(); V = []
    for i in range(n):
        a = 2 * math.pi * i / n; rad = e1 * math.cos(a) + e2 * math.sin(a)
        V.append([bm.verts.new(mlib.B(*(cv + rad * (R + rc * math.cos(2 * math.pi * j / m)) + dv * (rc * math.sin(2 * math.pi * j / m)))))
                  for j in range(m)])
    for i in range(n):
        for j in range(m):
            bm.faces.new((V[i][j], V[(i + 1) % n][j], V[(i + 1) % n][(j + 1) % m], V[i][(j + 1) % m]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return mlib._finish(mlib._mesh_obj("tmp", bm), coll, mat, 0.0, 2, smooth_angle=60.0)


def helix(coll, c, d, rad, length, turns, wire, mat):
    """Пружина сжатия: винтовая линия вокруг оси d, центр c, радиус витка rad, длина length, проволока wire."""
    e1, e2 = perp(d)
    dv = Vector(d).normalized()
    cv = Vector(c)
    N = int(turns * 12)
    pts = []
    for k in range(N + 1):
        t = k / N
        th = 2 * math.pi * turns * t
        pts.append(tuple(cv + dv * (length * (t - 0.5)) + rad * (math.cos(th) * e1 + math.sin(th) * e2)))
    return tube(coll, "tmp", pts, wire, mat, seg=6)


def ring(coll, s, r0, r1, u0, u1, mat, seg=40):
    """Кольцо вокруг оси колеса: радиусы r0..r1, осевые координаты u0..u1 (u — наружу, x = s·u)."""
    pts = [(r, s * u) for r, u in [(r0, u0), (r1, u0), (r1, u1), (r0, u1), (r0, u0)]]
    return clean(revolve(coll, "tmp", pts, (0.0, 0.0, 0.0), mat, seg=seg, smooth=40.0))


def box_oriented(coll, name, sz, base, d, mat, bevel=0.002):
    """Брусок sz = (X, толщина по нормали, Z) с основанием на плоскости base и нормалью d.
    Размер sz[1] откладывается вдоль d (наружу), стороны sz[0] и sz[2] — по касательным.
    Ориентация обязательна: без неё брусок стоит по осям сцены и пересекает кольцо и соседей."""
    dv = Vector(d).normalized()
    c = Vector(base) + dv * (sz[1] / 2)
    tmp = Vector((1, 0, 0)) if abs(dv.x) < 0.9 else Vector((0, 0, 1))
    zv = tmp.cross(dv).normalized()
    xv = dv.cross(zv).normalized()
    Mg = Matrix((xv, dv, zv)).transposed()                   # локальные оси Godot -> мировые
    C = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))           # Godot -> Blender: (x, y, z) -> (x, -z, y)
    o = box(coll, name, sz, tuple(c), mat, bevel=bevel)
    o.matrix_world = Matrix.Translation(mlib.B(*tuple(c))) @ (C @ Mg @ C.inverted()).to_4x4()
    return o


def run_group(coll, s, M, fig, slots, n, elements):
    """n позиций рисунка: на каждой позиции — набор деталей (болт с шайбой, пробка с кольцом) на одном месте."""
    for _ in range(n):
        base, d, _slot = slots(s)
        for pn, tag, kind, p, rho, mat in elements:
            if kind == "bolt":
                hb = Vector(base) + Vector(d) * (2 * 0.1 * p["dia"] if p.get("wash") else 0.0)
                hh = 0.65 * p["dia"]
                pieces = [{"r": 0.92 * p["dia"], "L": hh, "seg": 6, "c": tuple(hb + Vector(d) * (hh / 2)), "d": d},
                          {"r": 0.5 * p["dia"], "L": p["L"], "seg": 12, "c": tuple(hb - Vector(d) * (p["L"] / 2)), "d": d}]
                put(cones(coll, pieces, mat), tag, pn, fig, rho)
            elif kind == "washer":
                put(torus(coll, tuple(Vector(base) + Vector(d) * (0.1 * p["dia"])), d, 0.7 * p["dia"], 0.1 * p["dia"], mat),
                    tag, pn, fig, rho)
            elif kind == "cone":
                put(cones(coll, [{"r": p["r"], "L": p["L"], "seg": p.get("seg", 12),
                                  "c": tuple(Vector(base) + Vector(d) * (p["L"] / 2)), "d": d}], mat), tag, pn, fig, rho)
            elif kind == "tube":
                put(tube(coll, "tmp", [tuple(base), tuple(Vector(base) + Vector(d) * p["L"])], p["r"], mat, seg=8),
                    tag, pn, fig, rho)
            elif kind == "oring":
                put(torus(coll, base, d, p["R"], p["rc"], mat), tag, pn, fig, rho)
            elif kind == "box":
                put(box_oriented(coll, "tmp", p["sz"], base, d, mat, 0.002), tag, pn, fig, rho)
            else:
                raise ValueError(kind)


def slots_plane(items, u_face, sign):
    """Места на плоском торце (радиус, угол); торец в осевом положении u_face, наружная нормаль sign·(1,0,0)·s."""
    S = Slots(items)

    def f(s):
        R, a = S.take()
        return ((s * u_face, R * math.cos(a), R * math.sin(a)), (s * sign, 0.0, 0.0), (R, a))
    return f


def ring_through_holes(coll, s, r0, r1, u0, u1, mat, holes, seg=72):
    """Кольцо вокруг оси колеса (как ring) со сквозными осевыми отверстиями holes = [(R, угол, радиус)].
    Сетка строится сразу с отверстиями (тот же приём, что у ступицы): торцы триангулируются с дырами."""
    from mathutils.geometry import tessellate_polygon
    bm = bmesh.new()
    def circ(r, x):
        return [bm.verts.new(Vector((x, -r * math.sin(2 * math.pi * k / seg), r * math.cos(2 * math.pi * k / seg))))
                for k in range(seg)]
    xa, xb = s * u0, s * u1
    O0, O1 = circ(r1, xa), circ(r1, xb)
    I0, I1 = circ(r0, xa), circ(r0, xb)
    def strip(A, Bv):
        for k in range(seg):
            k1 = (k + 1) % seg
            bm.faces.new((A[k], A[k1], Bv[k1], Bv[k]))
    strip(O0, O1)                                          # наружная поверхность
    strip(I1, I0)                                          # внутренняя поверхность
    NH = 16
    def hole_loop(R, a, rh, x):
        cy, cz = R * math.cos(a), R * math.sin(a)
        return [bm.verts.new(Vector((x, -(cz + rh * math.sin(2 * math.pi * k / NH)),
                                     cy + rh * math.cos(2 * math.pi * k / NH)))) for k in range(NH)]
    HA = [(hole_loop(R, a, rh, xa), hole_loop(R, a, rh, xb)) for R, a, rh in holes]
    for ha, hb in HA:
        for k in range(NH):
            k1 = (k + 1) % NH
            bm.faces.new((ha[k], ha[k1], hb[k1], hb[k]))
    def cap(outer, inner, hole_verts):
        loops = [outer, inner] + hole_verts
        polys = [[Vector((v.co.z, -v.co.y)) for v in loop] for loop in loops]
        tris = tessellate_polygon(polys)
        flat = [v for loop in loops for v in loop]
        for t in tris:
            a, b, c = (flat[i] for i in t)
            if a is b or b is c or a is c:
                continue
            bm.faces.new((a, b, c))
    cap(O0, I0, [ha for ha, _ in HA])                      # торец u0
    cap(O1, I1, [hb for _, hb in HA])                      # торец u1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mlib._mesh_obj("cilindr_holed", bm)
    return mlib._finish(obj, coll, mat, 0, smooth_angle=40.0)


def slots_radial(items, r_base):
    """Места на наружной цилиндрической поверхности (u, угол); направление — радиально наружу."""
    S = Slots(items)

    def f(s):
        u, a = S.take()
        return ((s * u, r_base * math.cos(a), r_base * math.sin(a)), (0.0, math.cos(a), math.sin(a)), (u, a))
    return f


def face_items():
    return [(R, 2 * math.pi * k / N) for R, N in FACE_RINGS for k in range(N)]


A_OFF = 0.011         # сдвиг угловой разметки болтов от меридианов сетки (0,63°): вершины отверстий не попадают на рёбра тел вращения
FLANGE_R = 0.27       # наружный радиус фланца корпуса подвески под тормоз (рис. 029002: фланец меньше цилиндра 1) — ОЦЕНКА


def face_holes(n=38, r=0.0105):
    """Отверстия Ø21 во фланце подвески под 8 болтов 5 и 30 болтов 20 (M20) — ряд R 0,235: [(R, угол, радиус)]."""
    return [(0.235, A_OFF + 2 * math.pi * k / n, r) for k in range(n)]


def radial_items(n_angles=24):
    return [(u, 2 * math.pi * k / n_angles) for k in range(n_angles) for u in RAD_U]


def build_hub(coll, s, M, fig):
    st, rb = M["steel"], M["rubber"]
    yl = M["yellow"]                                                                        # ступица и крышка окрашены в жёлтый (фото IMG_2238, заказчик 18.12.2026)
    hub_o = put(hub_holed(coll, s, yl),
                "ступица", "561-27-71212", fig)                                                     # поз. 1
    put(ring(coll, s, 0.10, 0.14, -0.112, -0.102, st), "обойма", "561-27-71130", fig)       # поз. 2
    put(ring(coll, s, 0.10, 0.14, -0.100, -0.060, st), "подшипник", "561-27-61940", fig)    # поз. 3
    # 18.12.2026: порядок по рисунку F4400-029001 — на цапфе корпуса подвески изнутри наружу: обойма 2, подшипник 3,
    # (ступица), подшипник 4, обойма 5; на торце цапфы — пакет прокладок 6 и торцевая шайба 7 на 8 болтах 8 с шайбами 9
    # и 2 штифтах 10; снаружи ступицу закрывает крышка 14 (6 болтов 15) с пробкой 18. Раньше прокладки стояли между
    # подшипником 3 и обоймой 5, шайба 7 была кольцом, а болты 8 держали колпак снаружи крышки — ступицу ничто не держало.
    put(ring(coll, s, 0.10, 0.14, 0.0, 0.050, st), "подшипник", "561-27-71960", fig)          # поз. 4
    put(ring(coll, s, 0.10, 0.14, 0.050, 0.060, st), "обойма", "561-27-71151", fig)           # поз. 5 (выступает за торец цапфы)
    cur = SP_END
    for label, t_mm, cnt in (("0.2", 0.2, 2), ("0.3", 0.3, 3), ("1.0", 1.0, 2), ("0.05", 0.05, 1)):   # поз. 6 (8 шт.)
        for _ in range(cnt):
            t = t_mm / 1000.0
            put(ring_through_holes(coll, s, 0.020, 0.098, cur, cur + t, st, END_HOLES, seg=40), "шайба регулировочная",
                "(без номера) Shim,T=%smm" % label, fig)
            cur += t
    # поз. 7: торцевая шайба — прижимает обойму 5 и подшипник 4 (преднатяг подбирается прокладками)
    put(ring_through_holes(coll, s, 0.004, 0.14, 0.060, 0.072, st, END_HOLES), "обойма", "561-27-71141", fig)
    # поз. 8 и 9: болт 01011-62405 (M24×105) с шайбой, 8 мест, в торец цапфы
    run_group(coll, s, M, fig, slots_plane([(END_BOLT_R, 2 * math.pi * k / END_BOLT_N) for k in range(END_BOLT_N)], 0.072, +1), 8,
              [("01011-62405", "болт", "bolt", dict(dia=0.024, L=0.105, wash=True), STEEL, st),
               ("01643-32460", "шайба", "washer", dict(dia=0.024), STEEL, st)])
    # поз. 10: штифты 2 шт. между торцевой шайбой и торцом цапфы
    for a in (math.pi / 8, math.pi + math.pi / 8):
        put(cones(coll, [{"r": 0.0045, "L": 0.032, "seg": 12,
                          "c": (s * 0.054, END_DOWEL_R * math.cos(a), END_DOWEL_R * math.sin(a)), "d": (s, 0, 0)}], st),
            "штифт", "04020-01842", fig)
    # поз. 14: крышка 561-27-71220 — по фото IMG_2238 и рисунку 321 (docs/measure/front_hub_561-27-71212.md): фланец R 0,232 толщиной 12 мм
    # с 6 ушками R 0,0235 вокруг болтов (R 0,21, углы 0°, 60°, …) и отверстием под пробку поз. 18 (угол 90°, R 0,205); купол ⌀≈0,35 м, стенка 8 мм
    UB = U_FACE + 0.0058                                              # низ фланца крышки: над торцом ступицы на высоту сжатого кольца 17
    # купол — по разрезу 9JY03184 [Р]: наружная поверхность (r; u) (0,186; 0,195) (0,152; 0,226) (0,124; 0,249) (0,101; 0,257) (0,075; 0,2645)
    # (0,045; 0,272) (0; 0,277), стенка ≈ 9 мм. 21.12.2026: было — пологий купол 45 мм на торце u 0,238 (верх 0,289)
    cp = [(0.232, UB), (0.232, UB + 0.012), (0.19, UB + 0.012), (0.186, 0.195), (0.152, 0.226), (0.124, 0.249), (0.101, 0.257),
          (0.075, 0.2645), (0.045, 0.272), (0.0, 0.277),
          (0.0, 0.268), (0.045, 0.2635), (0.075, 0.2555), (0.098, 0.248), (0.118, 0.240), (0.143, 0.219), (0.168, 0.193),
          (0.172, UB), (0.232, UB)]
    cov = clean(revolve(coll, "tmp", [(r, s * u) for r, u in cp], (0.0, 0.0, 0.0), yl, seg=96, smooth=40.0))
    for k in range(6):                                                # ушки вокруг болтов
        a = 2 * math.pi * k / 6
        ear = cyl(coll, "tmp", 0.0235, 0.012, (s * (UB + 0.006), 0.21 * math.cos(a), 0.21 * math.sin(a)), yl, 'x', 34, 0.0)
        cov = union(cov, ear)
    for k in range(6):                                                # отверстия под болты M16 (Ø17) и под пробку (Ø24)
        a = 2 * math.pi * k / 6
        cut(cov, cyl(coll, "tmp", 0.0085, 0.05, (s * (UB + 0.006), 0.21 * math.cos(a), 0.21 * math.sin(a)), st, 'x', 26, 0.0))
    cut(cov, cyl(coll, "tmp", 0.012, 0.05, (s * (UB + 0.006), 0.205 * math.cos(math.pi / 2), 0.205 * math.sin(math.pi / 2)), st, 'x', 24, 0.0))
    put(clean(cov), "крышка", "561-27-71220", fig)
    put(torus(coll, (s * (U_FACE + 0.00287), 0.0, 0.0), (s, 0, 0), 0.1901, 0.00285, rb), "кольцо уплотнительное",
        "07000-55375", fig, RUBBER)                                                            # поз. 17: Ø внутр. ≈ 375 (ОЦЕНКА по серии)
    ap = math.pi / 2                                                  # поз. 18: пробка во фланце крышки (угол 90°), поз. 19 — кольцо под головкой
    put(cones(coll, [{"r": 0.0202, "L": 0.010, "seg": 6, "c": (s * (UB + 0.012 + 0.0027 + 0.005), 0.205 * math.cos(ap), 0.205 * math.sin(ap)), "d": (s, 0, 0)},
                     {"r": 0.0105, "L": 0.0147, "seg": 16, "c": (s * (UB + 0.00735), 0.205 * math.cos(ap), 0.205 * math.sin(ap)), "d": (s, 0, 0)}], st),
        "пробка", "07044-12412", fig)
    put(torus(coll, (s * (UB + 0.012 + 0.0014), 0.205 * math.cos(ap), 0.205 * math.sin(ap)), (s, 0, 0), 0.0142, 0.0013, rb),
        "кольцо уплотнительное", "07002-52434", fig, RUBBER)
    build_plugs(coll, s, M, fig)
    # поз. 12, 13: колпак и кольцо — на рисунке между ступицей и тормозом; поставлены на внутренний торец втулки ступицы
    # (ОЦЕНКА места, НЕТ ДАННЫХ о посадке)
    put(ring(coll, s, 0.141, 0.199, -0.110, -0.100, st), "колпак", "561-27-71160", fig)       # поз. 12
    put(torus(coll, (s * -0.1125, 0.0, 0.0), (s, 0, 0), 0.170, 0.0025, rb), "кольцо уплотнительное",
        "07000-52090", fig, RUBBER)                                                            # поз. 13
    # поз. 15 и 16: болт M16 с шайбой, 6 мест на наружной грани крышки 561-27-71220 (u 0,102); шанк через крышку и фланец
    run_group(coll, s, M, fig, slots_plane([(0.21, 2 * math.pi * k / 6) for k in range(6)], UB + 0.012, +1), 6,
              [("01010-61635", "болт", "bolt", dict(dia=0.016, L=0.035, wash=True), STEEL, st),
               ("01643-31645", "шайба", "washer", dict(dia=0.016), STEEL, st)])
    # поз. 11 (шпильки колеса 561-27-71861 ×20) — build_studs: 20 мест R 0,506 под гайки обода, сквозь фланец ступицы и фланец обода


# ---------------------------------------------------------------- тормоз: рисунки F4400-029002…004 (R) / 029015…017 (L)
BR_R = RAD_R                    # наружный радиус корпуса тормоза
R_IN, N_IN = 0.235, 38          # внутренний ряд: 8 болтов 5 + 30 болтов 20 (M20) — фланец подвески → цилиндр 1
R_LONG, N_LONG = 0.425, 38      # наружный ряд: 38 болтов 17 (M20×160) — цилиндр 1 → цилиндр 3 → шестерня 9
U_P1, U_C3, U_G9, U_WALL = -0.225, -0.135, -0.095, -0.005   # стыки: цилиндр 1 | цилиндр 3 | фланец шестерни | стенка шестерни
TANK_A = math.radians(225.0)    # бачок 561-32-71921 — снизу-сзади (ОЦЕНКА: на рисунке 029004 он в нижней части цилиндра 1)
TANK_R0, TANK_R1, TANK_U0 = 0.28, 0.345, -0.32


def pos(s, u, R, a):
    return (s * u, R * math.cos(a), R * math.sin(a))


def rad_dir(a):
    return (0.0, math.cos(a), math.sin(a))


def rev(coll, s, prof, mat, seg=96):
    pts = [(r, s * u) for r, u in prof] + [(prof[0][0], s * prof[0][1])]
    return clean(revolve(coll, "tmp", pts, (0.0, 0.0, 0.0), mat, seg=seg, smooth=40.0))


def sector(coll, s, r0, r1, u0, u1, a0, a1, mat, n=24):
    """Сектор кольца (бачок, крышка, окна): радиусы r0…r1, осевые u0…u1, углы a0…a1 (рад). Замкнутая сетка."""
    bm = bmesh.new(); st = []
    for k in range(n + 1):
        a = a0 + (a1 - a0) * k / n
        st.append([bm.verts.new(mlib.B(*pos(s, u, r, a))) for r, u in ((r0, u0), (r1, u0), (r1, u1), (r0, u1))])
    for k in range(n):
        for j in range(4):
            bm.faces.new((st[k][j], st[k][(j + 1) % 4], st[k + 1][(j + 1) % 4], st[k + 1][j]))
    bm.faces.new(st[0]); bm.faces.new(st[n])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return mlib._finish(mlib._mesh_obj("tmp", bm), coll, mat, 0.0, 2, smooth_angle=35.0)


def star(coll, s, lo, hi, N, u0, u1, mat):
    """Призма с зубчатым контуром (шлицы): N зубьев, впадина lo, вершина hi, осевые u0…u1."""
    pts = []
    for k in range(4 * N):
        t = 2 * math.pi * k / (4 * N)
        R = hi if k % 4 in (0, 1) else lo
        pts.append((R * math.sin(t), R * math.cos(t)))
    return profile(coll, "tmp", pts, abs(u1 - u0), s * (u0 + u1) / 2, mat, bevel=0.0, seg=2)


def clean(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    loose = [e for e in bm.edges if not e.link_faces]                        # остатки булевых вырезов: рёбра без граней
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='EDGES')
    lv = [v for v in bm.verts if not v.link_edges]
    if lv:
        bmesh.ops.delete(bm, geom=lv, context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data); bm.free()
    return o


def union(a, b):
    m = a.modifiers.new("u", 'BOOLEAN'); m.operation = 'UNION'; m.object = b; m.solver = 'EXACT'
    bpy.context.view_layer.objects.active = a; a.select_set(True)
    bpy.ops.object.modifier_apply(modifier=m.name); a.select_set(False)
    bpy.data.objects.remove(b, do_unlink=True)
    return a


class Cuts:
    """Накопитель вырезов по деталям: все отверстия одной детали режутся одной булевой операцией."""
    def __init__(self, coll, mat):
        self.coll, self.mat, self.d = coll, mat, {}

    def hole(self, host, c0, d, r, t0, t1, seg=16):
        """Цилиндрический вырез радиуса r вдоль d от c0 + d·t0 до c0 + d·t1."""
        c = Vector(c0) + Vector(d).normalized() * ((t0 + t1) / 2)
        self.d.setdefault(host, []).append({"r": r, "L": abs(t1 - t0), "seg": seg, "c": tuple(c), "d": tuple(d)})

    def apply(self, objs):
        for host, pieces in self.d.items():
            # соосные вырезы (гнездо + карман кольца) пересекаются между собой: режутся разными заходами,
            # иначе режущая сетка самопересекается и точный решатель портит деталь
            batches = []
            for p in pieces:
                rb = math.hypot(p["r"], p["L"] / 2); c = Vector(p["c"])
                for bt in batches:
                    if all((c - Vector(q["c"])).length > rb + math.hypot(q["r"], q["L"] / 2) + 1e-4 for q in bt):
                        bt.append(p); break
                else:
                    batches.append([p])
            for bt in batches:
                cut(objs[host], cones(self.coll, bt, self.mat))
            clean(objs[host])


def bolt_w(coll, fig, pn, pnw, base, d, dia, L, st, CT=None, hosts=(), depth=None):
    """Болт с плоской шайбой: шайба на плоскости base, головка над ней, стержень длиной L под головкой (сквозь шайбу).
    hosts — детали, в которых режется отверстие под стержень (через Cuts)."""
    dv = Vector(d).normalized(); b = Vector(base)
    wt = max(0.002, 0.17 * dia)
    hh = 0.65 * dia
    if pnw:
        put(annular_prism(coll, "tmp", tuple(b), tuple(dv), 0.95 * dia, 0.53 * dia, wt, 36, st), "шайба", pnw, fig)
    else:
        wt = 0.0
    put(cones(coll, [{"r": 0.92 * dia, "L": hh, "seg": 6, "c": tuple(b + dv * (wt + hh / 2)), "d": tuple(dv)},
                     {"r": 0.5 * dia, "L": L, "seg": 16, "c": tuple(b + dv * (wt - L / 2)), "d": tuple(dv)}], st),
        "болт", pn, fig)
    if CT is not None:
        for h in hosts:
            CT.hole(h, b, dv, 0.5 * dia + 0.0005, -(depth or (L - wt + 0.003)), 0.001)


def plug_o(coll, fig, CT, host, base, d, pn, pno, thr, thr_L, st, rb, tag="пробка", head_h=None, head_seg=6):
    """Пробка (штуцер) с кольцом: резьбовое гнездо и фаска-карман под кольцо режутся в детали host; кольцо лежит
    в кармане ПОД головкой и снаружи не видно."""
    dv = Vector(d).normalized(); b = Vector(base)
    r = thr / 2
    hex_r = (r + 0.0055) / 0.866
    hh = head_h or 0.6 * thr
    CT.hole(host, b, dv, r + 0.0003, -(thr_L + 0.002), 0.001)
    CT.hole(host, b, dv, r + 0.0042, -0.003, 0.001, 24)
    o = put(cones(coll, [{"r": hex_r, "L": hh, "seg": head_seg, "c": tuple(b + dv * (hh / 2)), "d": tuple(dv)},
                         {"r": r, "L": thr_L, "seg": 16, "c": tuple(b - dv * (thr_L / 2)), "d": tuple(dv)}], st), tag, pn, fig)
    if pno:
        put(torus(coll, tuple(b - dv * 0.0015), tuple(dv), r + 0.0022, 0.0013, rb), "кольцо уплотнительное", pno, fig, RUBBER)
    return o, b + dv * hh


def vent_start(s):
    """Точка начала трубки 07822-00608 (над втулкой 07831-00612) в рамке ступицы (x, y, z) и направление штуцера."""
    a = TANK_A - math.radians(19.0)
    p = Vector(pos(s, TANK_U0 - 0.006 - 0.009, 0.3125, a)) + Vector((0, 0, -1)) * 0.022
    return p


# ---------------- то, что стоит на цилиндре 1 из рисунков трубок (029011/024 и 029012A/025A)
SA_A, SA_R = math.radians(280.0), 0.318        # регулятор зазора 561-43-86160: сзади, на высоте оси — место ОЦЕНКА
SA_FL, SA_L = 0.016, 0.085                     # фланец 90×90×16 и цилиндрический корпус Ø70 (кольцо MY566-8090-30, D = 70 мм) длиной 85
EL16_A, EL16_R = math.radians(303.0), 0.356    # колено 16 (трубка 14) — прямо в цилиндре 1, отдельно от регулятора (рис., вид C)
CP_A, CP_R, CP_T = (math.radians(67.5), math.radians(112.5)), 0.308, 0.016   # порты охлаждения: спереди; толщина фланца
FIG_PIPE = {+1: "F4400-029024", -1: "F4400-029011"}
FIG_COOL = {+1: "F4400-029025A", -1: "F4400-029012A"}


def tang(a):
    return (0.0, -math.sin(a), math.cos(a))


def prism(coll, pts, vec, mat):
    """Призма: многоугольник pts (точки Godot, обход в одну сторону) вытянут на вектор vec. Замкнутая сетка."""
    bm = bmesh.new(); v = Vector(vec)
    lo = [bm.verts.new(mlib.B(*p)) for p in pts]
    hi = [bm.verts.new(mlib.B(*(Vector(p) + v))) for p in pts]
    n = len(pts)
    for k in range(n):
        bm.faces.new((lo[k], lo[(k + 1) % n], hi[(k + 1) % n], hi[k]))
    bm.faces.new(lo); bm.faces.new(hi)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return mlib._finish(mlib._mesh_obj("tmp", bm), coll, mat, 0.0, 2, smooth_angle=35.0)


def obox(coll, c, e1, e2, e3, a, b, d, mat):
    """Брусок с центром c и осями e1, e2, e3 (единичные, взаимно перпендикулярные), размеры a × b × d."""
    c, e1, e2, e3 = Vector(c), Vector(e1) * (a / 2), Vector(e2) * (b / 2), Vector(e3)
    return prism(coll, [c - e1 - e2 - e3 * (d / 2), c + e1 - e2 - e3 * (d / 2), c + e1 + e2 - e3 * (d / 2), c - e1 + e2 - e3 * (d / 2)],
                 e3 * d, mat)


def join(objs):
    """Сшивка сеток в одну деталь без булевых операций (оболочки касаются торцами). Материал каждой части сохраняется
    (резиновый рукав со стальными штуцерами, оцинкованная трубка с гайками)."""
    bm = bmesh.new(); mats = []
    for o in objs:
        m = o.data.materials[0] if o.data.materials else None
        if m not in mats:
            mats.append(m)
        n0 = len(bm.faces)
        t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world); me = bpy.data.meshes.new("t"); t.to_mesh(me); t.free()
        bm.from_mesh(me); bpy.data.meshes.remove(me)
        bm.faces.ensure_lookup_table()
        for f in bm.faces[n0:]:
            f.material_index = mats.index(m)
    a = objs[0]; a.matrix_world = Matrix.Identity(4)
    bm.to_mesh(a.data); bm.free()
    a.data.materials.clear()
    for m in mats:
        a.data.materials.append(m)
    for o in objs[1:]:
        bpy.data.objects.remove(o, do_unlink=True)
    return a


def elbow_bases(s):
    """Привалочные точки колен: 11 — торец корпуса регулятора, 16 — торец цилиндра 1; вылет колена от плоскости."""
    return [(Vector(pos(s, FACE_U - SA_FL - SA_L, SA_R, SA_A)), 0.022), (Vector(pos(s, FACE_U, EL16_R, EL16_A)), 0.030)]


def port_points(s):
    """Точки стыка трубок с тормозом в рамке ступицы: 'el' — торцы колен 11, 16 (трубки 9, 14 идут вверх),
    'cool' — центры портов охлаждения на торце цилиндра 1 (центр, радиальный и касательный орты)."""
    up = Vector((0.0, 1.0, 0.0)); dv = Vector((-s, 0.0, 0.0))
    el = [b + dv * L + up * 0.030 for b, L in elbow_bases(s)]
    cool = [(Vector(pos(s, FACE_U, CP_R, a)), Vector(rad_dir(a)), Vector(tang(a))) for a in CP_A]
    return {"el": el, "cool": cool}


def build_ports(coll, s, M, CT, O):
    """На торце цилиндра 1 (к подвеске) — по рисунку каталога 029011, вид C:
      6 регулятор зазора 561-43-86160: цилиндрический корпус с квадратным фланцем, 4 болта 7 01010-81245 (M12×45) с шайбами 8
        по углам фланца в цилиндр 1; 11 колено 02782-10422 в торце корпуса (кольцо 13 07002-62034 под шестигранником),
        кольцо 12 02896-61012 на торце колена под гайкой трубки 9;
      16 колено 02782-10423 — отдельно, прямо в цилиндре 1 (кольцо 18 07002-62034, кольцо 17 02896-61012), к нему трубка 14;
      рис. 029012A/025A: порты трубок охлаждения — кольца 7 07000-B3048 в выточках, болты 5 07372-21240 (R, M12×40) /
        4, 10 07372-21245 (L, M12×45) с шайбами 01643-51232; у R фланцы трубок разъёмные — 4 полуфланца 07371-31465.
    ОЦЕНКА: места на торце по окружности, размеры регулятора (узел в каталоге без деталировки и размеров)."""
    st, rb = M["steel"], M["rubber"]
    fp, fc = FIG_PIPE[s], FIG_COOL[s]
    dv = Vector((-s, 0.0, 0.0)); ax_in = tuple(dv); up = Vector((0.0, 1.0, 0.0)); zf = Vector((0.0, 0.0, 1.0))
    dr, tg = Vector(rad_dir(SA_A)), Vector(tang(SA_A))
    c0 = Vector(pos(s, FACE_U, SA_R, SA_A))
    sa = obox(coll, c0 + dv * (SA_FL / 2), dr, tg, dv, 0.090, 0.090, SA_FL, st)
    sa = union(sa, cones(coll, [{"r": 0.035, "L": SA_L + 0.002, "seg": 40, "c": tuple(c0 + dv * (SA_FL - 0.002 + (SA_L + 0.002) / 2)), "d": ax_in}], st))
    O["sa"] = clean(sa)
    for i in (-1, 1):
        for j in (-1, 1):
            bolt_w(coll, fp, "01010-81245", "01643-31232", tuple(c0 + dv * SA_FL + dr * (0.033 * i) + tg * (0.033 * j)), ax_in,
                   0.012, 0.045, st, CT, ("sa", "c1"))
    for (b, L), pn, host in zip(elbow_bases(s), ("02782-10422", "02782-10423"), ("sa", "c1")):
        kn = b + dv * L
        CT.hole(host, b, dv, 0.0103, -0.014, 0.001); CT.hole(host, b, dv, 0.0142, -0.003, 0.001, 24)
        e = join([cones(coll, [{"r": 0.010, "L": 0.012, "seg": 16, "c": tuple(b - dv * 0.006), "d": ax_in},
                               {"r": 0.0155, "L": 0.008, "seg": 6, "c": tuple(b + dv * 0.004), "d": ax_in},
                               {"r": 0.008, "L": L - 0.017, "seg": 16, "c": tuple(b + dv * (0.008 + (L - 0.017) / 2)), "d": ax_in},
                               {"r": 0.008, "L": 0.021, "seg": 16, "c": tuple(kn + up * 0.0195), "d": tuple(up)}], st),
                  obox(coll, kn, zf, up, dv, 0.018, 0.018, 0.018, st)])
        put(e, "колено", pn, fp)
        put(torus(coll, tuple(b - dv * 0.0015), ax_in, 0.0122, 0.0013, rb), "кольцо уплотнительное", "07002-62034", fp, RUBBER)
        put(torus(coll, tuple(kn + up * 0.031), tuple(up), 0.0045, 0.001, rb), "кольцо уплотнительное", "02896-61012", fp, RUBBER)
    CT.hole("c1", pos(s, FACE_U, 0.462, math.radians(330.0)), dv, 0.0065, -0.020, 0.001, 12)   # резьба болта 30 (рис. 3/3) в приливе обода
    for b, rr, tt in port_points(s)["cool"]:
        CT.hole("c1", b, dv, 0.014, -0.030, 0.001, 24); CT.hole("c1", b, dv, 0.0265, -0.003, 0.001, 32)
        put(torus(coll, tuple(b - dv * 0.0015), ax_in, 0.0245, 0.0014, rb), "кольцо уплотнительное", "07000-B3048", fc, RUBBER)
        for i in (-1, 1):
            for j in (-1, 1):
                bolt_w(coll, fc, "07372-21240" if s < 0 else "07372-21245", "01643-51232",
                       tuple(b + dv * CP_T + rr * (0.025 * i) + tt * (0.025 * j)), ax_in, 0.012, 0.040 if s < 0 else 0.045, st, CT, ("c1",))
        if s < 0:                                                   # разъёмные фланцы: две половины вокруг буртика трубки
            for i in (-1, 1):
                h = obox(coll, b + dv * (CP_T / 2) + tt * (0.0185 * i), rr, tt, dv, 0.072, 0.035, CP_T, st)
                cut(h, cones(coll, [{"r": 0.0195, "L": 0.05, "seg": 32, "c": tuple(b), "d": ax_in}] +
                             [{"r": 0.0066, "L": 0.05, "seg": 12, "c": tuple(b + rr * (0.025 * j) + tt * (0.025 * i)), "d": ax_in} for j in (-1, 1)], st))
                cut(h, cones(coll, [{"r": 0.0250, "L": 0.014, "seg": 32, "c": tuple(b), "d": ax_in}], st))
                put(clean(h), "полуфланец", "07371-31465", fc)


def build_brake(coll, s, M, figs, pn):
    """Тормоз передний — рисунки LinkOne F4400-029002/003/004 (R), 029015/016/017 (L). Изнутри (от подвески) наружу:
      цилиндр 1 (плита с центральной гильзой) — на фланце корпуса подвески: 8 болтов 5 и 30 болтов 20 (M20) сквозь фланец;
      поршень 7 с 31 + 31 пружинами 11, 12 (в гнёздах поршня, упор в цилиндр 1) и поршень 8 — в цилиндре 3;
      пакет: демпфер 14, 7 дисков 11 (шлицы ступицы) и 7 пластин 12 (зубья шестерни 9), диск 13, проставка 10;
      шестерня 9 — наружный корпус с внутренними зубьями и торцевой стенкой; 38 болтов 17 (M20×160) стягивают 1–3–9;
      плавающее уплотнение (2 кольца + 2 кольца круглого сечения) между стенкой шестерни 9 и обоймой 5 на ступице (12 болтов 8).
    Все пробки стоят в резьбовых гнёздах с кольцами под головкой; кольца стыков — в канавках.
    ОЦЕНКА: все размеры (в каталоге и мануале сечения тормоза с размерами нет), число зубьев, места пробок по окружности."""
    st, rb = M["steel"], M["rubber"]
    f1, f2, f3 = figs
    CT = Cuts(coll, st)
    ax_in, ax_out = (-s, 0.0, 0.0), (s, 0.0, 0.0)
    O = {}
    # ---------------- корпусные детали
    O["c1"] = rev(coll, s, [(0.172, FACE_U), (0.179, FACE_U), (0.179, FACE_U + 0.0056), (0.186, FACE_U + 0.0056), (0.186, FACE_U), (BR_R, FACE_U), (BR_R, U_P1), (0.255, U_P1), (0.255, -0.14), (0.172, -0.14)], st)
    for ad in (30, 150, 210, 330):                                          # приливы-уши на ободе (рис. 029002, поз. 1)
        a = math.radians(ad)
        O["c1"] = union(O["c1"], sector(coll, s, 0.43, 0.475, FACE_U, U_P1, a - 0.105, a + 0.105, st, 6))
    for ad in (0, 45, 90, 135, 315):                                        # облегчающие окна-карманы с внутренней стороны
        a = math.radians(ad)
        cut(O["c1"], sector(coll, s, 0.275, 0.335, FACE_U - 0.002, FACE_U + 0.015, a - 0.218, a + 0.218, st, 8))
    O["c3"] = rev(coll, s, [(0.345, U_P1), (0.385, U_P1), (0.385, U_P1 + 0.0042), (0.391, U_P1 + 0.0042), (0.391, U_P1), (BR_R, U_P1), (BR_R, U_C3), (0.395, U_C3), (0.395, -0.165), (0.345, -0.165)], st)
    O["g9"] = rev(coll, s, [(BR_R, U_C3), (BR_R, U_G9), (0.432, U_G9), (0.432, 0.02), (0.262, 0.02),
                            (0.262, 0.034), (0.254, 0.034), (0.254, 0.0195), (0.225, 0.0195), (0.225, U_WALL), (0.390, U_WALL), (0.390, U_C3), (0.4375, U_C3), (0.4375, U_C3 + 0.0038), (0.4425, U_C3 + 0.0038), (0.4425, U_C3)], st)
    cut(O["g9"], star(coll, s, 0.399, 0.406, 71, U_C3 - 0.002, U_WALL - 0.0005, st))                        # внутренние зубья
    # ---------------- крепёж корпуса
    fl_u = FACE_U - FL_T
    k5 = {0, 5, 10, 14, 19, 24, 29, 33}
    for k in range(N_IN):
        a = A_OFF + 2 * math.pi * k / N_IN
        if k in k5:
            bolt_w(coll, f1, "01010-62075", "708-8F-11260", pos(s, fl_u, R_IN, a), ax_in, 0.020, 0.075, st, CT, ("c1",))
        else:
            bolt_w(coll, f2, "01010-62070", "708-8F-11260", pos(s, fl_u, R_IN, a), ax_in, 0.020, 0.070, st, CT, ("c1",))
    amid = lambda k: A_OFF + 2 * math.pi * k / N_LONG                              # углы МЕЖДУ длинными болтами
    for k in range(N_LONG):
        a = A_OFF + 2 * math.pi * (k + 0.5) / N_LONG
        bolt_w(coll, f2, "01011-62060", "01643-32060", pos(s, FACE_U, R_LONG, a), ax_in, 0.020, 0.160, st, CT,
               ("c1", "c3", "g9"), depth=0.161)
    # ---------------- рисунок 1/3: кольца стыков, штифт, пробки, поршни, пружины, уплотнения
    put(torus(coll, (s * (FACE_U + 0.0028), 0, 0), (s, 0, 0), 0.1825, 0.0027, rb), "кольцо уплотнительное", "07000-55360", f1, RUBBER)  # 17
    put(torus(coll, (s * (U_P1 + 0.0021), 0, 0), (s, 0, 0), 0.388, 0.0019, rb), "кольцо уплотнительное", "428-22-11920", f1, RUBBER)    # 4
    for k in (3, 10, 18, 25, 33):                                           # 2: кольца масляных каналов в стыке 1–3
        b = pos(s, U_P1, R_LONG, amid(k))
        CT.hole("c3", b, ax_out, 0.0145, -0.001, 0.003, 24)
        CT.hole("c3", b, ax_out, 0.006, 0.0, 0.03)
        CT.hole("c1", b, ax_out, 0.006, -0.02, 0.001)
        put(torus(coll, pos(s, U_P1 + 0.0015, R_LONG, amid(k)), (s, 0, 0), 0.0125, 0.0014, rb), "кольцо уплотнительное", "07000-52025", f1, RUBBER)
    b = pos(s, U_P1, R_LONG, amid(7))                                       # 18: штифт между цилиндрами 1 и 3
    CT.hole("c1", b, ax_out, 0.004, -0.0205, 0.001, 12); CT.hole("c3", b, ax_out, 0.004, -0.001, 0.0205, 12)
    put(cones(coll, [{"r": 0.004, "L": 0.040, "seg": 12, "c": b, "d": ax_out}], st), "штифт", "569-33-71980", f1)
    for k in range(8):                                                      # 13, 14: пробки M20 на внутреннем торце цилиндра 1
        a = math.radians(22.5 + 45 * k)
        plug_o(coll, f1, CT, "c1", pos(s, FACE_U, 0.365, a), ax_in, "07040-12012", "07002-52034", 0.020, 0.012, st, rb)
    for ad in (30, 210):                                                    # 15, 16: пробки M12 в приливах обода
        a = math.radians(ad)
        plug_o(coll, f1, CT, "c1", pos(s, (FACE_U + U_P1) / 2, 0.475, a), rad_dir(a), "07040-11209", "07002-51223", 0.012, 0.012, st, rb)
    for kk in (6, 25):                                                      # 9, 10: пробки M8 на цилиндре 3 (между болтами 17)
        a = amid(kk)
        plug_o(coll, f1, CT, "c3", pos(s, -0.195, BR_R, a), rad_dir(a), "07040-10807", "07002-50823", 0.008, 0.010, st, rb)
    for kk in (13, 32):                                                     # 19, 20: пробки M14 на цилиндре 3 (между болтами 17)
        a = amid(kk)
        plug_o(coll, f1, CT, "c3", pos(s, -0.150, BR_R, a), rad_dir(a), "07040-11409", "07002-51423", 0.014, 0.012, st, rb)
    p7 = rev(coll, s, [(0.255, -0.205), (0.345, -0.205), (0.345, -0.189), (0.339, -0.189), (0.339, -0.181), (0.345, -0.181),
                       (0.345, -0.165), (0.255, -0.165), (0.255, -0.181), (0.261, -0.181), (0.261, -0.189), (0.255, -0.189)], st)
    pk = []
    for R, pns in ((0.325, "561-34-72230"), (0.285, "561-34-72210")):       # 11, 12: пружины в гнёздах поршня 7
        for k in range(31):
            a = 2 * math.pi * (k + (0.5 if R < 0.3 else 0.0)) / 31
            pk.append({"r": 0.0095, "L": 0.022, "seg": 16, "c": pos(s, -0.195, R, a), "d": ax_out})
            put(helix(coll, pos(s, -0.205, R, a), (s, 0, 0), 0.0065, 0.040, 6, 0.0015, st), "пружина", pns, f1)
    cut(p7, cones(coll, pk, st)); clean(p7)
    put(p7, "поршень", "561-34-72124", f1)                                                               # 7
    put(ring(coll, s, 0.339, 0.345, -0.189, -0.185, rb, seg=96), "уплотнение", "561-34-71610", f1, RUBBER)   # 21
    put(ring(coll, s, 0.339, 0.345, -0.185, -0.181, st, seg=96), "кольцо", "561-34-71661", f1)              # 23
    put(ring(coll, s, 0.255, 0.261, -0.189, -0.185, rb, seg=96), "уплотнение", "561-34-71530", f1, RUBBER)   # 22
    put(ring(coll, s, 0.255, 0.261, -0.185, -0.181, st, seg=96), "кольцо", "561-34-71580", f1)              # 24
    put(rev(coll, s, [(0.255, -0.165), (0.395, -0.165), (0.395, -0.150), (0.389, -0.150), (0.389, -0.142), (0.395, -0.142),
                      (0.395, -0.125), (0.390, -0.125), (0.390, -0.084), (0.300, -0.084), (0.300, -0.125), (0.255, -0.125),
                      (0.255, -0.152), (0.261, -0.152), (0.261, -0.160), (0.255, -0.160)], st), "поршень", "561-32-71123", f1)   # 8
    put(ring(coll, s, 0.389, 0.395, -0.150, -0.146, rb, seg=96), "уплотнение", "561-33-71430", f1, RUBBER)   # 25
    put(ring(coll, s, 0.389, 0.395, -0.146, -0.142, st, seg=96), "кольцо", "561-33-71471", f1)              # 27
    put(ring(coll, s, 0.255, 0.261, -0.160, -0.156, rb, seg=96), "уплотнение", "561-33-71440", f1, RUBBER)   # 26
    put(ring(coll, s, 0.255, 0.261, -0.156, -0.152, st, seg=96), "кольцо", "561-33-71480", f1)              # 28
    # ---------------- рисунок 2/3: пакет дисков, шлицы ступицы, плавающее уплотнение, обойма
    hub = [o for o in coll.objects if o.name.startswith("ступица@561-27-71212@")][0]
    sp = star(coll, s, 0.2075, 0.2145, 61, -0.095, -0.004, st)
    cut(sp, cyl(coll, "tmp", 0.190, 0.12, (s * -0.05, 0.0, 0.0), st, 'x', 64, 0.0))
    hub = union(hub, sp)
    put(ring(coll, s, 0.300, 0.390, -0.084, -0.072, st, seg=96), "демпфер", "561-33-62260", f2)             # 14
    u = -0.072
    for j in range(8):
        d = profile(coll, "tmp", [(0.392 * math.sin(2 * math.pi * k / 96), 0.392 * math.cos(2 * math.pi * k / 96)) for k in range(96)],
                    0.005, s * (u + 0.0025), st, bevel=0.0, seg=2)
        cut(d, star(coll, s, 0.2075 * 1.004, 0.2145 * 1.004, 61, u - 0.002, u + 0.007, st)); clean(d)
        put(d, "диск", "585-33-21240" if j < 7 else "561-32-71260", f2)                                     # 11 ×7, 13
        u += 0.005
        if j < 7:
            p = star(coll, s, 0.399 * 0.9985, 0.406 * 0.9985, 71, u, u + 0.003, st)
            cut(p, cyl(coll, "tmp", 0.225, 0.02, (s * (u + 0.0015), 0.0, 0.0), st, 'x', 96, 0.0)); clean(p)
            put(p, "пластина", "561-33-61230", f2)                                                          # 12 ×7
            u += 0.003
    put(ring(coll, s, 0.262, 0.390, u, U_WALL, st, seg=96), "распорка", "569-33-71280", f2)                 # 10
    put(ring(coll, s, 0.228, 0.246, 0.0205, 0.035, st, seg=96), "уплотнение", "(без номера) Seal", f2)      # 1 (стальные кольца)
    put(ring(coll, s, 0.228, 0.246, 0.035, 0.0495, st, seg=96), "уплотнение", "(без номера) Seal", f2)
    for uu in (0.027, 0.042):                                                                               # 2
        put(torus(coll, (s * uu, 0, 0), (s, 0, 0), 0.250, 0.0037, rb), "кольцо уплотнительное", "(без номера) O-ring", f2, RUBBER)
    O["ret"] = rev(coll, s, [(0.205, 0.0495), (0.254, 0.0495), (0.254, 0.035), (0.262, 0.035), (0.262, 0.047), (0.300, 0.047),
                             (0.300, 0.062), (0.205, 0.062)], st)
    O["hub"] = hub
    for k in range(12):                                                                                     # 7, 8
        bolt_w(coll, f2, "01010-61230", "01643-31232", pos(s, 0.047, 0.282, 2 * math.pi * k / 12), ax_in, 0.012, 0.030, st, CT, ("ret", "hub"))
    put(ring(coll, s, 0.2003, 0.205, 0.050, 0.062, rb, seg=96), "уплотнение", "428-33-11970", f2, RUBBER)   # 4
    put(torus(coll, (s * 0.042, 0, 0), (s, 0, 0), 0.2026, 0.0022, rb), "кольцо уплотнительное", "568-22-19810", f2, RUBBER)   # 6
    put(torus(coll, (s * (U_C3 + 0.0019), 0, 0), (s, 0, 0), 0.440, 0.0017, rb), "кольцо уплотнительное", "428-22-11920", f2, RUBBER)  # 19
    for ad in (45, 135, 225, 315):                                          # 22, 23: пробки M12 на шестерне
        a = math.radians(ad)
        plug_o(coll, f2, CT, "g9", pos(s, -0.045, 0.432, a), rad_dir(a), "07040-11209", "07002-51223", 0.012, 0.012, st, rb)
    a = math.radians(180.0)                                                 # 24, 25: сливная пробка M16 снизу
    plug_o(coll, f2, CT, "g9", pos(s, -0.045, 0.432, a), rad_dir(a), "07040-11612", "07002-51623", 0.016, 0.014, st, rb)
    for ad in (0.0, 160.0):                                                 # 15, 16, 3: крышки смотровых окон на шестерне
        a = math.radians(ad); dr = Vector(rad_dir(a)); tg = Vector((0.0, -math.sin(a), math.cos(a)))
        b = Vector(pos(s, -0.045, 0.4318, a))
        pl = prism(coll, [b + tg * i * 0.030 + Vector((s * j * 0.015, 0, 0)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], dr * 0.004, st)
        cut(pl, cones(coll, [{"r": 0.0045, "L": 0.02, "seg": 12, "c": tuple(b + tg * (sg * 0.021)), "d": tuple(dr)} for sg in (1, -1)], st))
        put(clean(pl), "пластина", "569-33-71760", f2)
        CT.hole("g9", b, dr, 0.0125, -0.003, 0.001, 24); CT.hole("g9", b, dr, 0.006, -0.03, 0.0)
        put(torus(coll, tuple(b - dr * 0.0014), tuple(dr), 0.0105, 0.0013, rb), "кольцо уплотнительное", "07000-52020", f2, RUBBER)
        for sg in (1, -1):
            bolt_w(coll, f2, "01010-60820", None, tuple(b + tg * (sg * 0.021) + dr * 0.004), tuple(dr), 0.008, 0.020, st, CT, ("g9",))
    b = pos(s, U_C3, R_LONG, amid(20))                                      # 3: третье кольцо — канал в стыке 3–9
    CT.hole("g9", b, ax_out, 0.0118, -0.001, 0.003, 24); CT.hole("g9", b, ax_out, 0.005, 0.0, 0.02); CT.hole("c3", b, ax_out, 0.005, -0.02, 0.001)
    put(torus(coll, pos(s, U_C3 + 0.0015, R_LONG, amid(20)), (s, 0, 0), 0.0100, 0.0013, rb), "кольцо уплотнительное", "07000-52020", f2, RUBBER)
    # ---------------- рисунок 3/3: прокачка, указатель износа, бачок с крышкой
    for ad in (-10.0, 10.0):                                                # 3, 4, 2, 1
        a = math.radians(ad)
        _, tip = plug_o(coll, f3, CT, "c1", pos(s, FACE_U, 0.365, a), ax_in, "569-33-72140", "07002-51223", 0.012, 0.012, st, rb,
                        tag="штуцер", head_h=0.020)
        CT.hole("c1", pos(s, FACE_U, 0.365, a), ax_in, 0.003, -0.04, 0.0, 12)
        dv = Vector(ax_in)
        put(cones(coll, [{"r": 0.006, "L": 0.008, "seg": 6, "c": tuple(tip + dv * 0.004), "d": ax_in},
                         {"r": 0.0035, "L": 0.014, "seg": 12, "c": tuple(tip + dv * 0.013), "d": ax_in}], st), "клапан прокачки", "566-32-11431", f3)
        cp = cones(coll, [{"r": 0.0065, "L": 0.014, "seg": 16, "c": tuple(tip + dv * 0.017), "d": ax_in}], rb)
        cut(cp, cones(coll, [{"r": 0.0036, "L": 0.012, "seg": 12, "c": tuple(tip + dv * 0.0139), "d": ax_in}], rb))
        put(cp, "колпак", "232-32-11350", f3, RUBBER)
    a = math.radians(165.0)                                                 # 5–9: указатель износа (стержень до поршня 7)
    gb = Vector(pos(s, FACE_U, 0.300, a)); dv = Vector(ax_in)
    g, tip = plug_o(coll, f3, CT, "c1", tuple(gb), ax_in, "569-33-71720", "07002-52434", 0.024, 0.016, st, rb, tag="направляющая", head_h=0.018)
    bpy.data.objects.remove(g, do_unlink=True)                              # направляющая — полая с самого начала (без булевых вырезов)
    g = join([annular_prism(coll, "tmp", tuple(gb - dv * 0.016), ax_in, 0.012, 0.0048, 0.016, 36, st, 16),
              annular_prism(coll, "tmp", tuple(gb), ax_in, (0.012 + 0.0055) / 0.866, 0.0048, 0.018, 6, st, 16)])
    put(g, "направляющая", "569-33-71720", f3)
    CT.hole("c1", gb, ax_in, 0.0048, -0.04, 0.0, 16)
    put(cones(coll, [{"r": 0.0038, "L": 0.065, "seg": 12, "c": tuple(gb + dv * (0.065 / 2 - 0.055)), "d": ax_in}], st), "датчик", "561-32-71742", f3)  # 6: до поршня 7
    put(torus(coll, tuple(tip + dv * 0.0013), ax_in, 0.0057, 0.0013, rb), "кольцо уплотнительное", "07000-51005", f3, RUBBER)   # 7: на торце направляющей, под колпаком
    cp = cones(coll, [{"r": 0.016, "L": 0.022, "seg": 6, "c": tuple(tip + dv * 0.011), "d": ax_in}], st)
    cut(cp, cones(coll, [{"r": 0.008, "L": 0.016, "seg": 16, "c": tuple(tip + dv * 0.007), "d": ax_in}], st))
    put(cp, "колпак", "569-33-71730", f3)                                                                   # 8
    TA = TANK_A; U0 = TANK_U0
    O["tank"] = sector(coll, s, TANK_R0, TANK_R1, U0, FACE_U, TA - 0.75, TA + 0.75, st, 32)
    cut(O["tank"], sector(coll, s, 0.303, 0.322, U0 - 0.002, U0 + 0.045, TA - 0.314, TA + 0.314, st, 16))  # полость бачка
    O["cov"] = sector(coll, s, 0.285, 0.340, U0 - 0.006, U0, TA - 0.436, TA + 0.436, st, 24)
    for da in (-38, -31, 31, 38):                                           # 11, 12: болты M20×90 бачка
        bolt_w(coll, f3, "01010-62090", "01643-32060", pos(s, U0, 0.3125, TA + math.radians(da)), ax_in, 0.020, 0.090, st, CT, ("tank", "c1"))
    cb = [(0.3325, d_) for d_ in (-20, -10, 0, 10, 20)] + [(0.2935, d_) for d_ in (-20, -10, 0, 10, 20)] + [(0.3125, -23), (0.3125, 23)]
    for R, da in cb:                                                        # 19, 20: болты M10×35 крышки
        bolt_w(coll, f3, "01010-61035", "01643-31032", pos(s, U0 - 0.006, R, TA + math.radians(da)), ax_in, 0.010, 0.035, st, CT, ("cov", "tank"))
    ab = Vector(pos(s, FACE_U, 0.3125, TA))                                 # 13–15: переходник между бачком и цилиндром 1
    CT.hole("tank", ab, ax_in, 0.013, -0.001, 0.0105, 24); CT.hole("c1", ab, ax_in, 0.013, -0.0105, 0.001, 24)
    CT.hole("tank", ab, ax_in, 0.006, 0.0, 0.02); CT.hole("c1", ab, ax_in, 0.006, -0.03, 0.0)
    put(annular_prism(coll, "tmp", tuple(ab - dv * 0.010), ax_in, 0.010, 0.006, 0.020, 36, st), "переходник", "569-33-81242", f3)
    put(torus(coll, tuple(ab + dv * 0.006), ax_in, 0.0115, 0.0013, rb), "кольцо уплотнительное", "07002-52034", f3, RUBBER)
    put(torus(coll, tuple(ab - dv * 0.006), ax_in, 0.0115, 0.0013, rb), "кольцо уплотнительное", "07000-52018", f3, RUBBER)
    plug_o(coll, f3, CT, "tank", pos(s, U0 + 0.025, TANK_R1, TA + math.radians(5)), rad_dir(TA + math.radians(5)), "07040-11209", "07002-51223", 0.012, 0.012, st, rb)   # 16, 17
    plug_o(coll, f3, CT, "cov", pos(s, U0 - 0.006, 0.3125, TA - math.radians(5)), ax_in, "07040-11209", "07002-51223", 0.012, 0.006, st, rb)  # 21, 22
    ae = TA - math.radians(19.0)                                             # 23–25: угольник, гайка и втулка трубки 26 (отвод назад, под плитой рычага)
    eb = Vector(pos(s, U0 - 0.006, 0.3125, ae)); up = Vector((0.0, 0.0, -1.0))
    CT.hole("cov", eb, ax_in, 0.0052, -0.007, 0.001, 12)
    kn = eb + dv * 0.009
    put(cones(coll, [{"r": 0.005, "L": 0.006, "seg": 12, "c": tuple(eb - dv * 0.003), "d": ax_in},
                     {"r": 0.009, "L": 0.016, "seg": 6, "c": tuple(eb + dv * 0.008), "d": ax_in},
                     {"r": 0.005, "L": 0.016, "seg": 12, "c": tuple(kn + up * 0.014), "d": tuple(up)}], st), "колено", "07834-00617", f3)
    put(annular_prism(coll, "tmp", tuple(kn + up * 0.016), tuple(up), 0.0085, 0.0056, 0.016, 6, st), "гайка муфты", "07832-00614", f3)
    put(annular_prism(coll, "tmp", tuple(kn + up * 0.022), tuple(up), 0.0054, 0.0032, 0.008, 24, st), "муфта", "07831-00612", f3)
    build_ports(coll, s, M, CT, O)
    # ---------------- вырезы и сдача корпусных деталей
    CT.apply(O)
    put(O["sa"], "регулятор зазора", "561-43-86160", FIG_PIPE[s])
    put(O["c1"], "цилиндр", pn["cyl_a"], f1)                                                                # 1
    put(O["c3"], "цилиндр", pn["cyl_b"], f1)                                                                # 3
    put(O["g9"], "шестерня", pn["gear"], f2)                                                                # 9
    put(O["ret"], "обойма", "561-32-71320", f2)                                                             # 5
    put(O["tank"], "бачок", "561-32-71921", f3)                                                             # 10
    put(O["cov"], "крышка", "561-32-71251", f3)                                                             # 18
    put(O["hub"], "ступица", "561-27-71212", hub.name.split("@")[2])


def annular_prism(coll, name, base, d, r_out, r_in, L, n_out, mat, n_in=24):
    """Кольцо-призма: наружный контур — n_out сторон (6 — гайка, 36 — круг), отверстие r_in, высота L вдоль d.
    base — нижний торец (Godot), d — наружная нормаль. Отверстие сразу в сетке (как у ступицы), без булевых операций."""
    from mathutils.geometry import tessellate_polygon
    dv = Vector(d).normalized(); bv = Vector(base)
    tmp = Vector((1, 0, 0)) if abs(dv.x) < 0.9 else Vector((0, 0, 1))
    e1 = tmp.cross(dv).normalized(); e2 = dv.cross(e1)
    def loop(n, r):
        return [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    out2, in2 = loop(n_out, r_out), loop(n_in, r_in)
    def world(p, h):
        g = bv + dv * h + e1 * p[0] + e2 * p[1]
        return mlib.B(g.x, g.y, g.z)
    bm = bmesh.new()
    ob = [bm.verts.new(world(p, 0.0)) for p in out2]; ot = [bm.verts.new(world(p, L)) for p in out2]
    ib = [bm.verts.new(world(p, 0.0)) for p in in2];  it = [bm.verts.new(world(p, L)) for p in in2]
    no, ni = len(out2), len(in2)
    for k in range(no):
        bm.faces.new((ob[k], ob[(k + 1) % no], ot[(k + 1) % no], ot[k]))
    for k in range(ni):
        bm.faces.new((ib[k], ib[(k + 1) % ni], it[(k + 1) % ni], it[k]))
    polys = [[Vector(p) for p in out2], [Vector(p) for p in in2]]
    tris = tessellate_polygon(polys)
    for loopv in ((ob + ib), (ot + it)):
        for t in tris:
            bm.faces.new((loopv[t[0]], loopv[t[1]], loopv[t[2]]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return mlib._finish(mlib._mesh_obj(name, bm), coll, mat, 0.0, 2, smooth_angle=35.0)


def hub_out_u(r):
    """u наружной поверхности тарелки ступицы на радиусе r (по HUB_OUT, участок r 0,308…0,486)."""
    pts = sorted((rr, uu) for rr, uu in HUB_OUT[2:])
    for (r0, u0), (r1, u1) in zip(pts, pts[1:]):
        if r0 <= r <= r1:
            return u0 + (u1 - u0) * (r - r0) / (r1 - r0)
    raise ValueError(r)


def build_plugs(coll, s, M, fig):
    """6 заглушек-бобышек с отверстием Ø13 на лицевой стороне ступицы (фото IMG_2238 и вид спереди 9JY03184: R 0,347, углы 0°, 60°, …).
    В каталоге номера нет (ОЦЕНКА формы). Основание — по наружной поверхности тарелки: бобышка режется кольцевым телом того же
    профиля (180 сегментов, как у ступицы), поэтому лежит на ней без врезания. Верх — на 6 мм выше поверхности у внутреннего края."""
    st = M["steel"]
    RP, RB_ = 0.35, 0.017
    top = hub_out_u(RP - RB_) + 0.006
    body = [(0.28, 0.0), (0.486, 0.0)] + list(HUB_OUT[2:]) + [(0.28, HUB_OUT[-1][1])]      # тело под наружной поверхностью тарелки
    seat = revolve(coll, "tmp", [(r, s * u) for r, u in body], (0.0, 0.0, 0.0), st, seg=180, smooth=40.0)
    for k in range(6):
        a = 2 * math.pi * k / 6
        bs = cones(coll, [{"r": RB_, "L": 0.030, "seg": 28, "c": (s * (top - 0.015), RP * math.cos(a), RP * math.sin(a)), "d": (s, 0, 0)}], st)
        sd = seat.copy(); sd.data = seat.data.copy(); coll.objects.link(sd)
        cut(bs, sd)
        cut(bs, cyl(coll, "tmp", 0.0065, 0.012, (s * (top - 0.006), RP * math.cos(a), RP * math.sin(a)), st, 'x', 18, 0.0))
        put(clean(bs), "заглушка (НЕТ номера, по фото)", "(без номера)", fig)
    bpy.data.objects.remove(seat, do_unlink=True)


def build_studs(coll, s, M, fig):
    """Шпильки колеса 561-27-71861 ×20 (М27) по разрезу 9JY03184: головка Ø46 × 21 — в цековке фланца ступицы со стороны тормоза
    (u 0,0103…0,0313, рис. 321 поз. 11 — головкой к тормозу), шпилька проходит фланец ступицы (0,031…0,062), диск обода
    (0,062…0,094), шайбу и гайку обода (0,094…0,138, их строит hd785_wheel) и выступает на 12 мм (до u 0,150). Места —
    hd785_wheel._stud_pts(front=True). 21.12.2026: было — головка снаружи фланца обода, шпилька до u 0,186 (обод стоял внутри ступицы).
    Шайбы и гайки 569-22-72840 / 569-22-72870 — деталь колеса S0110-008003, в узле ступицы их нет."""
    import hd785_wheel as HWL
    st = M["steel"]
    u_end = HWL.XT + 0.044 + 0.012
    for y, z in HWL._stud_pts(front=True):
        put(cones(coll, [{"r": 0.0128, "L": u_end - U_FL_STEP, "seg": 16, "c": (s * (U_FL_STEP + u_end) / 2, y, z), "d": (s, 0, 0)},
                         {"r": 0.0230, "L": 0.021, "seg": 24, "c": (s * (U_FL_STEP - 0.0105), y, z), "d": (s, 0, 0)}], st),
            "шпилька", "561-27-71861", fig)


def build_all(M):
    """Строит оба борта: коллекция «front_brakes_L» — левый (s = +1), «front_brakes_R» — правый (s = −1).
    Возвращает {s: коллекция}. Геометрия — в локальной рамке (начало — центр ступицы)."""
    side = {+1: collection("front_brakes_L"), -1: collection("front_brakes_R")}
    for s in (+1, -1):
        c = side[s]
        build_hub(c, s, M, FIG_HUB[s])
        build_studs(c, s, M, FIG_HUB[s])                              # шпильки, шайбы, гайки колеса
        build_brake(c, s, M, FIG_BRK[s], PN_SIDE[s])
    return side


def export_parts(side, OUT):
    """Ведомость для сверки и игры: <OUT>/front_brakes.glb.parts.json (имя, габариты, положение, вес)."""
    objs = [o for s in (+1, -1) for o in side[s].objects if o.type == "MESH"]
    os.makedirs(OUT, exist_ok=True)
    write_parts(objs, os.path.join(OUT, "front_brakes.glb.parts.json"))
    tot = {}
    for o in objs:
        f = o.name.split("@")[2].split(".")[0]
        tot[f] = tot.get(f, 0) + 1
    print("ОБЪЕКТОВ:", len(objs))
    print("ПО РИСУНКАМ (без суффиксов повтора):", tot)
    for s in (+1, -1):
        print("МАССА борт %+d, кг: %.1f" % (s, sum(o["mass"] for o in side[s].objects if o.type == "MESH")))
    return objs


if __name__ == "__main__":
    OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(os.path.dirname(__file__), "out")
    reset()
    M = std_mats()
    side = build_all(M)
    export_parts(side, OUT)
