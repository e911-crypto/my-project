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
RAD_R = 0.44                                          # наружный радиус корпуса тормоза (RADIAL_R)
RAD_U = (-0.245, -0.225, -0.205, -0.185, -0.175, -0.165)   # осевые места штуцеров на наружной поверхности
PIPE_R = 0.50                                         # наружная поверхность монтажного кольца трассы (ОЦЕНКА)
PIPE_U = (-0.25, -0.20, -0.15)                        # места на кольце: шаг 0,05 м (Ø элементов ≤ 0,04 м)
MOUNT_R0, MOUNT_R1 = 0.49, 0.50                      # монтажное кольцо: над датчиком (вылет до r 0,49) и штуцерами, наружный 0,50
MOUNT_U0, MOUNT_U1 = -0.27, -0.14                    # осевой диапазон кольца
MOUNT_ANGLES = [math.radians(7.5 + 60 * j) for j in range(6)]   # стойки между штуцерами (штуцеры на 15°)
HUB_PROF = [(0.14, 0.094), (0.455, 0.094), (0.455, 0.062), (0.20, 0.062), (0.20, -0.10), (0.14, -0.10), (0.14, 0.094)]


HUB_FLANGE_HOLE_R, HUB_FLANGE_HOLE_N, HUB_STUD_PCD = 0.0155, 20, 0.44   # отверстия под шпильки колеса 561-27-71861 (М30: диаметр шпильки 0,028 по каталогу колеса, момент гайки 1519–1852 Н·м по мануалу); ПКД 440 мм — ОЦЕНКА
HUB_BOLT_HOLE_R, HUB_BOLT_HOLE_N, HUB_BOLT_PCD, HUB_BOLT_DEPTH = 0.0085, 6, 0.15, 0.035   # глухие под болты М16 (01010-61635)
HUB_U_OUT, HUB_U_IN = 0.094, 0.062       # наружная и внутренняя грани фланца (от центра ступицы)


def hub_holed(coll, s, st):
    """Ступица 561-27-71212 как сетка с готовыми отверстиями: сквозные под шпильки в фланце и глухие под болты
    в стенке. Без булевых операций: окружности отверстий триангулируются вместе с контуром граней (tessellate)."""
    from mathutils.geometry import tessellate_polygon
    bm = bmesh.new()
    SEG = 64
    prof = [(r, s * u) for r, u in HUB_PROF[:-1]]           # A B C D E F (замыкание по F→A)
    def ring(r, x):
        return [bm.verts.new(Vector((x, -r * math.sin(2 * math.pi * k / SEG), r * math.cos(2 * math.pi * k / SEG))))
                for k in range(SEG)]
    R = [ring(r, x) for r, x in prof]
    def quads(A, Bv):
        for k in range(SEG):
            k1 = (k + 1) % SEG
            bm.faces.new((A[k], A[k1], Bv[k1], Bv[k]))
    for i in (1, 3, 4):                                     # боковые стенки: B-C, D-E, E-F
        quads(R[i], R[i + 1] if i + 1 < len(R) else R[0])
    quads(R[5], R[0])                                       # F-A: внутренняя стенка ступицы (r 0,14)

    def hole_pts(cx, cz, rh, n, x):
        # центры в координатах Годо (y, z); вершины на плоскости x
        out = []
        for k in range(n):
            t = 2 * math.pi * k / n
            out.append((x, cx + rh * math.cos(t), cz + rh * math.sin(t)))
        return out
    def to_bl(p):
        x, y, z = p
        return Vector((x, -z, y))
    flange_centres = [(HUB_STUD_PCD / 2 * math.cos(2 * math.pi * k / HUB_FLANGE_HOLE_N),
                       HUB_STUD_PCD / 2 * math.sin(2 * math.pi * k / HUB_FLANGE_HOLE_N)) for k in range(HUB_FLANGE_HOLE_N)]
    bolt_centres = [(HUB_BOLT_PCD * math.cos(2 * math.pi * k / HUB_BOLT_HOLE_N),
                     HUB_BOLT_PCD * math.sin(2 * math.pi * k / HUB_BOLT_HOLE_N)) for k in range(HUB_BOLT_HOLE_N)]
    NH = 12
    x_top, x_bot, x_blind = s * HUB_U_OUT, s * HUB_U_IN, s * (HUB_U_OUT - HUB_BOLT_DEPTH)
    f_top = [[bm.verts.new(to_bl(p)) for p in hole_pts(cy, cz, HUB_FLANGE_HOLE_R, NH, x_top)] for cy, cz in flange_centres]
    f_bot = [[bm.verts.new(to_bl(p)) for p in hole_pts(cy, cz, HUB_FLANGE_HOLE_R, NH, x_bot)] for cy, cz in flange_centres]
    b_top = [[bm.verts.new(to_bl(p)) for p in hole_pts(cy, cz, HUB_BOLT_HOLE_R, NH, x_top)] for cy, cz in bolt_centres]
    b_bot = [[bm.verts.new(to_bl(p)) for p in hole_pts(cy, cz, HUB_BOLT_HOLE_R, NH, x_blind)] for cy, cz in bolt_centres]
    for h in range(HUB_FLANGE_HOLE_N):
        for k in range(NH):
            k1 = (k + 1) % NH
            bm.faces.new((f_top[h][k], f_top[h][k1], f_bot[h][k1], f_bot[h][k]))
    for h in range(HUB_BOLT_HOLE_N):
        for k in range(NH):
            k1 = (k + 1) % NH
            bm.faces.new((b_top[h][k], b_top[h][k1], b_bot[h][k1], b_bot[h][k]))
        cen = bm.verts.new(to_bl((x_blind, bolt_centres[h][0], bolt_centres[h][1])))
        for k in range(NH):
            bm.faces.new((b_bot[h][k], b_bot[h][(k + 1) % NH], cen))

    def tri_face(loops):
        """Грань в плоскости x = const: контур + внутренние окружности (отверстия) — триангуляция с дырами."""
        polys = [[Vector((v.co.z, -v.co.y)) for v in loop] for loop in loops]   # 2D: (y, z) Годо
        tris = tessellate_polygon(polys)
        flat = [v for loop in loops for v in loop]
        offs = [0]
        for loop in loops[:-1]:
            offs.append(offs[-1] + len(loop))
        for t in tris:
            a, b, c = (flat[i] for i in t)
            if a is b or b is c or a is c:
                continue
            bm.faces.new((a, b, c))
    tri_face([R[1], R[0]] + f_top + b_top)
    tri_face([R[2], R[3]] + f_bot)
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


def torus(coll, c, d, R, rc, mat, n=None):
    """Кольцо круглого сечения (уплотнительное, шайба): ось d, радиус R, сечение rc.
    Число сегментов по окружности подбирается по радиусу (шаг ≈ 10 мм, не больше 120): иначе многогранник
    «проваливается» внутрь цилиндра на несколько мм (для R 0,44 м при 20 сегментах — на 5 мм)."""
    if n is None:
        n = max(24, min(120, int(2 * math.pi * R / 0.01)))
    e1, e2 = perp(d)
    cv = Vector(c)
    pts = [tuple(cv + R * (math.cos(2 * math.pi * k / n) * e1 + math.sin(2 * math.pi * k / n) * e2)) for k in range(n + 1)]
    return tube(coll, "tmp", pts, rc, mat, seg=8)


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
    return revolve(coll, "tmp", pts, (0.0, 0.0, 0.0), mat, seg=seg, smooth=40.0)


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


def radial_items(n_angles=24):
    return [(u, 2 * math.pi * k / n_angles) for k in range(n_angles) for u in RAD_U]


def pipe_items():
    return [(u, 2 * math.pi * k / 36) for k in range(36) for u in PIPE_U]


def build_hub(coll, s, M, fig):
    st, rb = M["steel"], M["rubber"]
    put(hub_holed(coll, s, st),
        "ступица", "561-27-71212", fig)                                                     # поз. 1
    put(ring(coll, s, 0.10, 0.14, -0.112, -0.102, st), "обойма", "561-27-71130", fig)       # поз. 2
    put(ring(coll, s, 0.10, 0.14, -0.100, -0.060, st), "подшипник", "561-27-61940", fig)    # поз. 3
    cur = -0.060
    for label, t_mm, cnt in (("0.2", 0.2, 2), ("0.3", 0.3, 3), ("1.0", 1.0, 2), ("0.05", 0.05, 1)):   # поз. 6 (8 шт.)
        for _ in range(cnt):
            t = t_mm / 1000.0
            put(ring(coll, s, 0.10, 0.14, cur, cur + t, st), "шайба регулировочная",
                "(без номера) Shim,T=%smm" % label, fig)
            cur += t
    put(ring(coll, s, 0.10, 0.14, cur, cur + 0.010, st), "обойма", "561-27-71151", fig)       # поз. 5
    put(ring(coll, s, 0.10, 0.14, 0.0, 0.050, st), "подшипник", "561-27-71960", fig)          # поз. 4
    put(ring(coll, s, 0.10, 0.14, 0.050, 0.060, st), "обойма", "561-27-71141", fig)           # поз. 7
    # поз. 14: крышка на торце ступицы (u 0,094…0,102); 6 сквозных отверстий под болты M16 на R 0,15 (те же углы, что и болты)
    put(ring_through_holes(coll, s, 0.004, 0.165, 0.0963, 0.102, st,
                           [(0.15, 2 * math.pi * k / 6, 0.0085) for k in range(6)]),
        "крышка", "561-27-71220", fig)
    put(ring(coll, s, 0.004, 0.12, 0.102, 0.112, st), "колпак", "561-27-71160", fig)          # поз. 12
    put(torus(coll, (s * 0.1045, 0.0, 0.0), (s, 0, 0), 0.13, 0.0025, rb), "кольцо уплотнительное",
        "07000-52090", fig, RUBBER)                                                            # поз. 13 (на грани крышки u 0,102)
    put(torus(coll, (s * 0.0941, 0.0, 0.0), (s, 0, 0), 0.128, 0.0022, rb), "кольцо уплотнительное",
        "07000-55375", fig, RUBBER)                                                            # поз. 17
    put(cones(coll, [{"r": 0.011, "L": 0.013, "seg": 6, "c": (s * 0.1185, 0.0, 0.0), "d": (s, 0, 0)}], st),
        "пробка", "07044-12412", fig)                                                          # поз. 18
    put(torus(coll, (s * 0.112, 0.0, 0.0), (s, 0, 0), 0.0095, 0.0015, rb), "кольцо уплотнительное",
        "07002-52434", fig, RUBBER)                                                            # поз. 19
    # поз. 8 и 9: болт M12 с шайбой, 8 мест на колпаке
    run_group(coll, s, M, fig, slots_plane([(0.09, 2 * math.pi * k / 8) for k in range(8)], 0.112, +1), 8,
              [("01011-62405", "болт", "bolt", dict(dia=0.012, L=0.030, wash=True), STEEL, st),
               ("01643-32460", "шайба", "washer", dict(dia=0.012), STEEL, st)])
    # поз. 15 и 16: болт M16 с шайбой, 6 мест на наружной грани крышки 561-27-71220 (u 0,102); шанк через крышку и фланец
    run_group(coll, s, M, fig, slots_plane([(0.15, 2 * math.pi * k / 6) for k in range(6)], 0.102, +1), 6,
              [("01010-61635", "болт", "bolt", dict(dia=0.016, L=0.035, wash=True), STEEL, st),
               ("01643-31645", "шайба", "washer", dict(dia=0.016), STEEL, st)])
    # поз. 11: шпильки колеса M16, 20 мест, R 0,42; головка с внутренней стороны фланца
    run_group(coll, s, M, fig, slots_plane([(0.42, 2 * math.pi * k / 20) for k in range(20)], 0.062, -1), 20,
              [("561-27-71861", "шпилька", "bolt", dict(dia=0.016, L=0.092, wash=False), STEEL, st)])
    # поз. 10: штифты 2 шт. в фланце (углы 0 и π, r 0,20)
    for a in (0.0, math.pi):
        put(cones(coll, [{"r": 0.0045, "L": 0.032, "seg": 12, "c": (s * 0.078, 0.20 * math.cos(a), 0.20 * math.sin(a)),
                          "d": (s, 0, 0)}], st), "штифт", "04020-01842", fig)


def build_brake(coll, s, M, figs, pn):
    st, rb = M["steel"], M["rubber"]
    f1, f2, f3 = figs
    face = slots_plane(face_items(), FACE_U, -1)                 # крепёж на торце со стороны подвески
    rad = slots_radial(radial_items(), RAD_R)                    # штуцеры и пробки на корпусе
    gear = slots_plane([(0.235, 2 * math.pi * k / 12) for k in range(12)], -0.066, +1)
    dstk = slots_plane([(0.26, 2 * math.pi * k / 4) for k in range(4)], -0.089, +1)

    # ---------- рисунок 1/3: корпус, поршни, уплотнения, пружины ----------
    put(ring(coll, s, 0.300, 0.440, -0.22, -0.17, st), "цилиндр", pn["cyl_a"], f1)                       # поз. 1
    # крепёж на торце (поз. 5, 6): 8 болтов M12 на R 0,41 (места первые 8 из FACE_RINGS), шаг угла 2π/60;
    # через всю толщину кольца поз. 3 (u −0,26…−0,22) проходят 8 отверстий радиусом 6,5 мм
    # сквозные отверстия под все крепёжные места корпуса: M11 (38 шт., R 0,41), M10 (22 шт., R 0,41 и 8 шт., R 0,37)
    BOLT_HOLES = ([(0.41, 2 * math.pi * k / 60, 0.0062) for k in range(38)]
                  + [(0.41, 2 * math.pi * k / 60, 0.0056) for k in range(38, 60)]
                  + [(0.37, 2 * math.pi * k / 55, 0.0056) for k in range(8)])
    put(ring_through_holes(coll, s, 0.300, 0.440, -0.26, -0.22, st, BOLT_HOLES), "цилиндр", pn["cyl_b"], f1)  # поз. 3
    for u in (-0.250, -0.235, -0.205, -0.185, -0.172):                                                   # поз. 2 (5)
        put(torus(coll, (s * u, 0.0, 0.0), (s, 0, 0), 0.4425, 0.0025, rb), "кольцо уплотнительное", "07000-52025", f1, RUBBER)
    put(torus(coll, (s * -0.22, 0.0, 0.0), (s, 0, 0), 0.30, 0.002, rb), "кольцо уплотнительное", "428-22-11920", f1, RUBBER)  # поз. 4
    put(ring(coll, s, 0.20, 0.29, -0.215, -0.195, st), "поршень", "561-34-72124", f1)                   # поз. 7
    put(ring(coll, s, 0.20, 0.29, -0.195, -0.175, st), "поршень", "561-32-71123", f1)                   # поз. 8
    put(torus(coll, (s * -0.175, 0.0, 0.0), (s, 0, 0), 0.18, 0.0025, rb), "кольцо уплотнительное", "07000-55360", f1, RUBBER)  # поз. 17
    for k in range(31):                                                                                  # поз. 11 (31)
        a = 2 * math.pi * k / 31
        put(helix(coll, (s * -0.225, 0.262 * math.cos(a), 0.262 * math.sin(a)), (s, 0, 0), 0.007, 0.020, 4, 0.0012, st),
            "пружина", "561-34-72230", f1)
    for k in range(31):                                                                                  # поз. 12 (31)
        a = 2 * math.pi * k / 31
        put(helix(coll, (s * -0.225, 0.232 * math.cos(a), 0.232 * math.sin(a)), (s, 0, 0), 0.007, 0.020, 4, 0.0012, st),
            "пружина", "561-34-72210", f1)
    put(ring(coll, s, 0.290, 0.297, -0.215, -0.195, rb), "уплотнение", "561-34-71610", f1, RUBBER)     # поз. 21
    put(ring(coll, s, 0.290, 0.297, -0.195, -0.175, rb), "уплотнение", "561-34-71530", f1, RUBBER)     # поз. 22
    put(ring(coll, s, 0.190, 0.198, -0.215, -0.195, st), "кольцо", "561-34-71661", f1)                  # поз. 23
    put(ring(coll, s, 0.190, 0.198, -0.195, -0.175, st), "кольцо", "561-34-71580", f1)                  # поз. 24
    put(ring(coll, s, 0.185, 0.193, -0.170, -0.160, rb), "уплотнение", "561-33-71430", f1, RUBBER)     # поз. 25
    put(ring(coll, s, 0.185, 0.193, -0.160, -0.150, rb), "уплотнение", "561-33-71440", f1, RUBBER)     # поз. 26
    put(ring(coll, s, 0.185, 0.193, -0.150, -0.140, st), "кольцо", "561-33-71471", f1)                  # поз. 27 (стык с 26 по торцу)
    put(ring(coll, s, 0.185, 0.193, -0.140, -0.130, st), "кольцо", "561-33-71480", f1)                  # поз. 28
    run_group(coll, s, M, f1, face, 8, [("01010-62075", "болт", "bolt", dict(dia=0.012, L=0.040, wash=True), STEEL, st),
                                        ("708-8F-11260", "шайба", "washer", dict(dia=0.012), STEEL, st)])       # поз. 5, 6
    run_group(coll, s, M, f1, rad, 2, [("07040-10807", "пробка", "cone", dict(r=0.008, L=0.020, seg=6), STEEL, st)])   # поз. 9
    run_group(coll, s, M, f1, rad, 2, [("07002-50823", "кольцо уплотнительное", "oring", dict(R=0.008, rc=0.0015), RUBBER, rb)])  # поз. 10
    run_group(coll, s, M, f1, rad, 8, [("07040-12012", "пробка", "cone", dict(r=0.008, L=0.015, seg=6), STEEL, st)])  # поз. 13
    run_group(coll, s, M, f1, rad, 8, [("07002-52034", "кольцо уплотнительное", "oring", dict(R=0.008, rc=0.0015), RUBBER, rb)])  # поз. 14
    run_group(coll, s, M, f1, rad, 2, [("07040-11209", "пробка", "cone", dict(r=0.008, L=0.012, seg=6), STEEL, st)])   # поз. 15
    run_group(coll, s, M, f1, rad, 2, [("07002-51223", "кольцо уплотнительное", "oring", dict(R=0.008, rc=0.0015), RUBBER, rb)])  # поз. 16
    run_group(coll, s, M, f1, rad, 1, [("569-33-71980", "штифт", "cone", dict(r=0.004, L=0.040, seg=12), STEEL, st)])  # поз. 18
    run_group(coll, s, M, f1, rad, 2, [("07040-11409", "пробка", "cone", dict(r=0.008, L=0.012, seg=6), STEEL, st)])   # поз. 19
    run_group(coll, s, M, f1, rad, 2, [("07002-51423", "кольцо уплотнительное", "oring", dict(R=0.008, rc=0.0015), RUBBER, rb)])  # поз. 20

    # ---------- рисунок 2/3: плавающее уплотнение, шестерня, диски, пластины, демпфер, крепёж ----------
    for k in range(2):                                                                                   # FSA: 2 уплотнения
        put(ring(coll, s, 0.200, 0.212, -0.066 + 0.0005 * k, -0.0655 + 0.0005 * k, rb), "уплотнение",
            "(без номера) Seal", f2, RUBBER)
    for k in range(2):                                                                                   # FSA: 2 кольца
        put(torus(coll, (s * (-0.0595 - 0.0005 * k), 0.0, 0.0), (s, 0, 0), 0.206, 0.0013, rb), "кольцо уплотнительное",
            "(без номера) O-ring", f2, RUBBER)
    for u in (-0.080, -0.0765, -0.073):                                                                  # поз. 3 (3)
        put(torus(coll, (s * u, 0.0, 0.0), (s, 0, 0), 0.250, 0.0015, rb), "кольцо уплотнительное", "07000-52020", f2, RUBBER)
    put(ring(coll, s, 0.200, 0.215, -0.063, -0.060, rb), "уплотнение", "428-33-11970", f2, RUBBER)       # поз. 4
    put(ring(coll, s, 0.220, 0.250, -0.070, -0.066, st), "обойма", "561-32-71320", f2)                    # поз. 5
    put(torus(coll, (s * -0.0715, 0.0, 0.0), (s, 0, 0), 0.240, 0.0015, rb), "кольцо уплотнительное", "568-22-19810", f2, RUBBER)  # поз. 6 (садится на торец обоймы u −0,070; канавки НЕТ ДАННЫХ)
    # поз. 9: шестерня — профиль зубьев (ОЦЕНКА: 60 зубьев, головка 0,220, впадина 0,205)
    N = 60
    tooth = [((0.220 if k % 2 == 0 else 0.205) * math.cos(math.pi * k / N),
              (0.220 if k % 2 == 0 else 0.205) * math.sin(math.pi * k / N)) for k in range(2 * N)]
    gear_obj = profile(coll, "tmp", tooth, 0.012, s * -0.076, st, bevel=0.0, seg=2)
    cut(gear_obj, cyl(coll, "tmp", 0.200, 0.02, (s * -0.076, 0.0, 0.0), st, 'x', 48, 0.0))         # посадка на втулку ступицы r 0,20
    put(gear_obj, "шестерня", pn["gear"], f2)
    put(ring(coll, s, 0.200, 0.220, -0.089, -0.082, st), "распорка", "569-33-71280", f2)                # поз. 10
    for j in range(7):                                                                                   # поз. 11, 12 (по 7)
        put(ring(coll, s, 0.225, 0.400, -0.168 + 0.008 * j, -0.165 + 0.008 * j, st), "диск", "585-33-21240", f2)
        put(ring(coll, s, 0.225, 0.400, -0.164 + 0.008 * j, -0.161 + 0.008 * j, st), "пластина", "561-33-61230", f2)
    put(ring(coll, s, 0.225, 0.400, -0.112, -0.109, st), "диск", "561-32-71260", f2)                    # поз. 13
    put(ring(coll, s, 0.200, 0.300, -0.101, -0.089, st), "демпфер", "561-33-62260", f2)                  # поз. 14
    put(ring(coll, s, 0.225, 0.400, -0.108, -0.105, st), "пластина", "569-33-71760", f2)                  # поз. 15
    put(ring(coll, s, 0.225, 0.400, -0.104, -0.101, st), "пластина", "569-33-71760", f2)
    run_group(coll, s, M, f2, gear, 12, [("01643-31232", "шайба", "washer", dict(dia=0.010), STEEL, st),
                                         ("01010-61230", "болт", "bolt", dict(dia=0.010, L=0.024, wash=True), STEEL, st)])  # поз. 7, 8
    run_group(coll, s, M, f2, dstk, 4, [("01010-60820", "болт", "bolt", dict(dia=0.010, L=0.020, wash=False), STEEL, st)])  # поз. 16
    run_group(coll, s, M, f2, face, 38, [("01011-62060", "болт", "bolt", dict(dia=0.011, L=0.035, wash=True), STEEL, st),
                                         ("01643-32060", "шайба", "washer", dict(dia=0.011), STEEL, st)])  # поз. 17, 18
    put(torus(coll, (s * -0.170, 0.0, 0.0), (s, 0, 0), 0.355, 0.002, rb), "кольцо уплотнительное", "428-22-11920", f2, RUBBER)  # поз. 19
    run_group(coll, s, M, f2, face, 30, [("01010-62070", "болт", "bolt", dict(dia=0.010, L=0.030, wash=True), STEEL, st),
                                         ("708-8F-11260", "шайба", "washer", dict(dia=0.010), STEEL, st)])  # поз. 20, 21
    run_group(coll, s, M, f2, rad, 4, [("07040-11209", "пробка", "cone", dict(r=0.008, L=0.012, seg=6), STEEL, st)])  # поз. 22
    run_group(coll, s, M, f2, rad, 4, [("07002-51223", "кольцо уплотнительное", "oring", dict(R=0.008, rc=0.0015), RUBBER, rb)])  # поз. 23
    run_group(coll, s, M, f2, rad, 1, [("07040-11612", "пробка", "cone", dict(r=0.010, L=0.014, seg=6), STEEL, st)])  # поз. 24
    run_group(coll, s, M, f2, rad, 1, [("07002-51623", "кольцо уплотнительное", "oring", dict(R=0.010, rc=0.0015), RUBBER, rb)])  # поз. 25

    # ---------- рисунок 3/3: колпаки, штуцеры, бачок, кронштейн, трубка ----------
    run_group(coll, s, M, f3, rad, 2, [("232-32-11350", "колпак", "cone", dict(r=0.010, L=0.010, seg=6), STEEL, st)])        # поз. 1
    run_group(coll, s, M, f3, rad, 2, [("566-32-11431", "клапан прокачки", "cone", dict(r=0.006, L=0.015, seg=8), STEEL, st)])  # поз. 2
    run_group(coll, s, M, f3, rad, 2, [("569-33-72140", "штуцер", "cone", dict(r=0.010, L=0.030, seg=12), STEEL, st)])     # поз. 3
    run_group(coll, s, M, f3, rad, 2, [("07002-51223", "кольцо уплотнительное", "oring", dict(R=0.008, rc=0.0015), RUBBER, rb)])  # поз. 4
    run_group(coll, s, M, f3, rad, 1, [("569-33-71720", "направляющая", "cone", dict(r=0.020, L=0.040, seg=12), STEEL, st)])  # поз. 5
    run_group(coll, s, M, f3, rad, 1, [("561-32-71742", "датчик", "cone", dict(r=0.015, L=0.050, seg=12), STEEL, st)])     # поз. 6
    run_group(coll, s, M, f3, rad, 1, [("07000-51005", "кольцо уплотнительное", "oring", dict(R=0.012, rc=0.0015), RUBBER, rb)])  # поз. 7
    run_group(coll, s, M, f3, rad, 1, [("569-33-71730", "колпак", "cone", dict(r=0.020, L=0.020, seg=12), STEEL, st)])     # поз. 8
    run_group(coll, s, M, f3, rad, 1, [("07002-52434", "кольцо уплотнительное", "oring", dict(R=0.010, rc=0.0015), RUBBER, rb)])  # поз. 9
    TA = math.radians(135.0) if s < 0 else math.radians(150.0)   # бачок/кронштейн: правый 135°, левый 150° (обход трубки 561-61-8A710 на 130°); НЕТ ДАННЫХ
    put(box_oriented(coll, "tmp", (0.16, 0.10, 0.10), (s * -0.19, 0.60 * math.cos(TA), 0.60 * math.sin(TA)), (0, math.cos(TA), math.sin(TA)), st, 0.005), "бачок", "561-32-71921", f3)  # поз. 10 (НЕТ ДАННЫХ — положение; стоит на кольце трассы, низ 0,50)
    run_group(coll, s, M, f3, rad, 4, [("01010-62090", "болт", "bolt", dict(dia=0.012, L=0.030, wash=True), STEEL, st),
                                       ("01643-32060", "шайба", "washer", dict(dia=0.012), STEEL, st)])                     # поз. 11, 12
    run_group(coll, s, M, f3, rad, 1, [("569-33-81242", "переходник", "cone", dict(r=0.020, L=0.040, seg=12), STEEL, st)])   # поз. 13
    run_group(coll, s, M, f3, rad, 1, [("07002-52034", "кольцо уплотнительное", "oring", dict(R=0.010, rc=0.0015), RUBBER, rb)])  # поз. 14
    run_group(coll, s, M, f3, rad, 1, [("07000-52018", "кольцо уплотнительное", "oring", dict(R=0.010, rc=0.0015), RUBBER, rb)])  # поз. 15
    run_group(coll, s, M, f3, rad, 1, [("07040-11209", "пробка", "cone", dict(r=0.008, L=0.012, seg=6), STEEL, st)])      # поз. 16
    run_group(coll, s, M, f3, rad, 1, [("07002-51223", "кольцо уплотнительное", "oring", dict(R=0.008, rc=0.0015), RUBBER, rb)])  # поз. 17
    put(box_oriented(coll, "tmp", (0.20, 0.02, 0.20), (s * -0.18, 0.70 * math.cos(TA), 0.70 * math.sin(TA)), (0, math.cos(TA), math.sin(TA)), st, 0.002), "крышка", "561-32-71251", f3)    # поз. 18 (НЕТ ДАННЫХ — положение)
    run_group(coll, s, M, f3, rad, 12, [("01010-61035", "болт", "bolt", dict(dia=0.010, L=0.025, wash=True), STEEL, st),
                                        ("01643-31032", "шайба", "washer", dict(dia=0.010), STEEL, st)])                    # поз. 19, 20
    run_group(coll, s, M, f3, rad, 1, [("07040-11209", "пробка", "cone", dict(r=0.008, L=0.012, seg=6), STEEL, st)])      # поз. 21
    run_group(coll, s, M, f3, rad, 1, [("07002-51223", "кольцо уплотнительное", "oring", dict(R=0.008, rc=0.0015), RUBBER, rb)])  # поз. 22
    run_group(coll, s, M, f3, rad, 1, [("07834-00617", "колено", "cone", dict(r=0.012, L=0.030, seg=8), STEEL, st)])      # поз. 23
    run_group(coll, s, M, f3, rad, 1, [("07832-00614", "гайка муфты", "cone", dict(r=0.010, L=0.012, seg=6), STEEL, st)])  # поз. 24
    run_group(coll, s, M, f3, rad, 1, [("07831-00612", "муфта", "cone", dict(r=0.009, L=0.020, seg=12), STEEL, st)])      # поз. 25
    run_group(coll, s, M, f3, rad, 1, [("07822-00608", "трубка", "tube", dict(r=0.006, L=0.08), STEEL, st)])            # поз. 26 (трасса НЕТ ДАННЫХ)
    put(box_oriented(coll, "tmp", (0.04, 0.10, 0.10), (s * -0.20, 0.50 * math.cos(TA), 0.50 * math.sin(TA)), (0, math.cos(TA), math.sin(TA)), st, 0.003), "кронштейн", "195-49-37150", f3)  # поз. 27 (НЕТ ДАННЫХ — положение: под бачком и пластиной трубок)
    run_group(coll, s, M, f3, rad, 1, [("04434-51012", "клипса", "cone", dict(r=0.006, L=0.020, seg=8), STEEL, st)])      # поз. 28
    run_group(coll, s, M, f3, rad, 1, [("01643-31232", "шайба", "washer", dict(dia=0.010), STEEL, st)])                    # поз. 29
    run_group(coll, s, M, f3, rad, 1, [("01010-81225", "болт", "bolt", dict(dia=0.012, L=0.025, wash=False), STEEL, st)])  # поз. 30


def EL(pn, tag, kind, rb=False, **p):
    return (pn, tag, kind, p, rb, None)


def pipes_rows(spiral, tube9, tube14, plate, side):
    """Трубки тормозов 029011 (правый) / 029024 (левый): строки (количество, элементы)."""
    P = [
        (2, [EL("02765-00412", "шланг", "tube", True, r=0.011, L=0.06)]),
        (2, [EL(spiral, "трубка спиральная", "tube", False, r=0.006, L=0.06)]),
        (1, [EL(plate, "пластина", "box", False, sz=(0.02, 0.10, 0.08))]),
        (2, [EL("01010-81230", "болт", "bolt", False, dia=0.012, L=0.025, wash=True),
             EL("01643-31232", "шайба", "washer", False, dia=0.012)]),
        (1, [EL("MY566-8090-30", "кольцо уплотнительное", "oring", True, R=0.035, rc=0.0025)]),
        (4, [EL("01010-81245", "болт", "bolt", False, dia=0.012, L=0.025, wash=True),
             EL("01643-31232", "шайба", "washer", False, dia=0.012)]),
        (1, [EL(tube9, "трубка", "tube", False, r=0.008, L=0.05)]),
        (1, [EL("02896-61012", "кольцо уплотнительное", "oring", True, R=0.009, rc=0.0015)]),
        (1, [EL("02782-10422", "колено", "cone", False, r=0.012, L=0.03, seg=8)]),
        (1, [EL("02896-61012", "кольцо уплотнительное", "oring", True, R=0.009, rc=0.0015)]),
        (1, [EL("07002-62034", "кольцо уплотнительное", "oring", True, R=0.009, rc=0.0015)]),
        (1, [EL(tube14, "трубка", "tube", False, r=0.008, L=0.05)]),
        (1, [EL("02896-61012", "кольцо уплотнительное", "oring", True, R=0.009, rc=0.0015)]),
        (1, [EL("02782-10423", "колено", "cone", False, r=0.012, L=0.03, seg=8)]),
        (1, [EL("02896-61012", "кольцо уплотнительное", "oring", True, R=0.009, rc=0.0015)]),
        (1, [EL("07002-62034", "кольцо уплотнительное", "oring", True, R=0.009, rc=0.0015)]),
        (4, [EL("07094-30417", "хомут", "box", False, sz=(0.03, 0.012, 0.03))]),
        (4, [EL("07095-10421", "подушка", "box", True, sz=(0.03, 0.01, 0.03))]),
        (1, [EL("01010-81260", "болт", "bolt", False, dia=0.010, L=0.02, wash=True),
             EL("01643-31232", "шайба", "washer", False, dia=0.010)]),
        (1, [EL("01010-81270", "болт", "bolt", False, dia=0.010, L=0.02, wash=True),
             EL("01643-31232", "шайба", "washer", False, dia=0.010)]),
    ]
    if side < 0:                                  # 1/2: кронштейн, U-болт, гайки и шайбы крепления
        P += [(1, [EL("561-43-84810", "кронштейн", "box", False, sz=(0.12, 0.02, 0.10))]),
              (1, [EL("07283-34346", "U-болт", "tube", False, r=0.006, L=0.05)]),
              (2, [EL("01597-01009", "гайка", "cone", False, r=0.009, L=0.008, seg=6)]),
              (2, [EL("01643-31032", "шайба", "washer", False, dia=0.010)])]
    return P


def cooler_rows(side):
    if side < 0:                                  # 029012A
        return [
            (1, [EL("561-61-8A740", "трубка", "tube", False, r=0.012, L=0.06)]),
            (1, [EL("07002-61023", "кольцо уплотнительное", "oring", True, R=0.012, rc=0.0015)]),
            (1, [EL("07040-11007", "пробка", "cone", False, r=0.010, L=0.012, seg=6)]),
            (2, [EL("07371-31465", "фланец", "box", False, sz=(0.03, 0.008, 0.05))]),
            (4, [EL("07372-21240", "болт", "bolt", False, dia=0.012, L=0.03, wash=True),
                 EL("01643-51232", "шайба", "washer", False, dia=0.012)]),
            (1, [EL("07000-B3048", "кольцо уплотнительное", "oring", True, R=0.015, rc=0.0015)]),
            (1, [EL("561-61-8A730", "трубка", "tube", False, r=0.012, L=0.06)]),
            (1, [EL("07002-61023", "кольцо уплотнительное", "oring", True, R=0.012, rc=0.0015)]),
            (1, [EL("07040-11007", "пробка", "cone", False, r=0.010, L=0.012, seg=6)]),
            (2, [EL("07371-31465", "фланец", "box", False, sz=(0.03, 0.008, 0.05))]),
            (4, [EL("07372-21240", "болт", "bolt", False, dia=0.012, L=0.03, wash=True),
                 EL("01643-51232", "шайба", "washer", False, dia=0.012)]),
            (1, [EL("07000-B3048", "кольцо уплотнительное", "oring", True, R=0.015, rc=0.0015)]),
            (1, [EL("561-61-8A780", "кронштейн", "box", False, sz=(0.12, 0.02, 0.10))]),
            (2, [EL("01010-81235", "болт", "bolt", False, dia=0.010, L=0.02, wash=True),
                 EL("01643-31232", "шайба", "washer", False, dia=0.010)]),
            (2, [EL("07283-34346", "U-болт", "tube", False, r=0.006, L=0.05)]),
            (4, [EL("01643-31032", "шайба", "washer", False, dia=0.010),
                 EL("01597-01009", "гайка", "cone", False, r=0.009, L=0.008, seg=6)]),
            (1, [EL("561-54-8A830", "рукоятка", "box", True, sz=(0.12, 0.02, 0.03))]),
            (4, [EL("01010-81030", "болт", "bolt", False, dia=0.010, L=0.02, wash=True),
                 EL("01643-31032", "шайба", "washer", False, dia=0.010)]),
        ]
    return [                                      # 029025A
        (1, [EL("561-61-8A720", "трубка", "tube", False, r=0.012, L=0.06)]),
        (1, [EL("07002-61023", "кольцо уплотнительное", "oring", True, R=0.012, rc=0.0015)]),
        (1, [EL("07040-11007", "пробка", "cone", False, r=0.010, L=0.012, seg=6)]),
        (4, [EL("07372-21245", "болт", "bolt", False, dia=0.012, L=0.03, wash=True),
             EL("01643-51232", "шайба", "washer", False, dia=0.012)]),
        (1, [EL("07000-B3048", "кольцо уплотнительное", "oring", True, R=0.015, rc=0.0015)]),
        (1, [EL("561-61-8A710", "трубка", "tube", False, r=0.012, L=0.06)]),
        (1, [EL("07002-61023", "кольцо уплотнительное", "oring", True, R=0.012, rc=0.0015)]),
        (1, [EL("07040-11007", "пробка", "cone", False, r=0.010, L=0.012, seg=6)]),
        (4, [EL("07372-21245", "болт", "bolt", False, dia=0.012, L=0.03, wash=True),
             EL("01643-51232", "шайба", "washer", False, dia=0.012)]),
        (1, [EL("07000-B3048", "кольцо уплотнительное", "oring", True, R=0.015, rc=0.0015)]),
        (1, [EL("561-61-8A770", "кронштейн", "box", False, sz=(0.12, 0.02, 0.10))]),
        (2, [EL("01010-81235", "болт", "bolt", False, dia=0.010, L=0.02, wash=True),
             EL("01643-31232", "шайба", "washer", False, dia=0.010)]),
        (2, [EL("07283-34949", "скоба", "cone", False, r=0.006, L=0.02, seg=8)]),
        (4, [EL("01643-31032", "шайба", "washer", False, dia=0.010),
             EL("01597-01009", "гайка", "cone", False, r=0.009, L=0.008, seg=6)]),
        (1, [EL("561-54-8A830", "рукоятка", "box", True, sz=(0.12, 0.02, 0.03))]),
        (4, [EL("01010-81030", "болт", "bolt", False, dia=0.010, L=0.02, wash=True),
             EL("01643-31032", "шайба", "washer", False, dia=0.010)]),
    ]


def build_rows(coll, s, M, fig, rows, sl):
    for n, els in rows:
        elements = []
        for pn, tag, kind, p, rb, _ in els:
            elements.append((pn, tag, kind, p, RUBBER if rb else STEEL, M["rubber"] if rb else M["steel"]))
        run_group(coll, s, M, fig, sl, n, elements)


def build_transport(coll, s, M, fig, sl):
    rows = [
        (2, [EL("07376-70422", "пробка", "cone", False, r=0.012, L=0.020, seg=6)]),
        (2, [EL("02896-61012", "кольцо уплотнительное", "oring", True, R=0.010, rc=0.0015)]),
        (2, [EL("07378-11200", "головка", "cone", False, r=0.014, L=0.018, seg=8)]),
        (4, [EL("07371-31255", "фланец разъёмный", "box", False, sz=(0.030, 0.010, 0.040))]),
        (8, [EL("07372-21035", "болт", "bolt", False, dia=0.012, L=0.025, wash=True),
             EL("01643-51032", "шайба", "washer", False, dia=0.010)]),
        (2, [EL("07000-B3038", "кольцо уплотнительное", "oring", True, R=0.010, rc=0.0015)]),
    ]
    build_rows(coll, s, M, fig, rows, sl)


def build_clips(coll, s, M, fig, sl):
    rows = [
        (2, [EL("01010-81020", "болт", "bolt", False, dia=0.010, L=0.020, wash=True),
             EL("01643-31032", "шайба", "washer", False, dia=0.010)]),
        (1, [EL("01010-81016", "болт", "bolt", False, dia=0.010, L=0.016, wash=True),
             EL("01643-31032", "шайба", "washer", False, dia=0.010)]),
        (3, [EL("04434-50810", "клипса", "cone", False, r=0.008, L=0.020, seg=8)]),
    ]
    build_rows(coll, s, M, fig, rows, sl)


def build_mount(coll, s, M, fig):
    """Монтажное кольцо трассы (ОЦЕНКА, НЕТ ДАННЫХ в каталоге): кольцо r 0,49…0,50 вокруг корпуса тормоза,
    опирается на корпус шестью стойками (Ø 16 мм, от r 0,44 до r 0,49) между штуцерами. Стойки стоят в 7,5° от
    штуцеров, поэтому с ними не пересекаются. Все элементы трассы крепятся к этому кольцу."""
    st = M["steel"]
    put(ring(coll, s, MOUNT_R0, MOUNT_R1, MOUNT_U0, MOUNT_U1, st), "кольцо трассы",
        "(без номера) Кольцо монтажное ОЦЕНКА", fig)
    for th in MOUNT_ANGLES:
        u_m = -0.255
        a = (s * u_m, 0.44 * math.cos(th), 0.44 * math.sin(th))
        b = (s * u_m, MOUNT_R0 * math.cos(th), MOUNT_R0 * math.sin(th))
        put(tube(coll, "tmp", [a, b], 0.008, st, seg=12), "стойка",
            "(без номера) Стойка кольца ОЦЕНКА", fig)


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


def build_studs(coll, s, M, fig):
    """Шпильки колеса 561-27-71861 (20 шт., М30, ОЦЕНКА: выступ 0,050 м над торцом фланца), гайки 569-22-72870
    (шестигранные, 20 шт.), шайбы 569-22-72840 (20 шт.). Все — на фланце ступицы в отверстиях ПКД."""
    st = M["steel"]
    R = HUB_STUD_PCD / 2
    for k in range(HUB_FLANGE_HOLE_N):
        a = 2 * math.pi * k / HUB_FLANGE_HOLE_N
        y, z = R * math.cos(a), R * math.sin(a)
        put(cyl(coll, "tmp", 0.014, 0.082, (s * 0.103, y, z), st, axis="x", seg=16, bevel=0.0),
            "шпилька", "561-27-71861", fig)                                   # u 0,062…0,144
        put(annular_prism(coll, "tmp", (s * 0.094, y, z), (s, 0, 0), 0.037, 0.0155, 0.008, 36, st),
            "шайба", "569-22-72840", fig)                                     # u 0,094…0,102 (на фланце)
        put(annular_prism(coll, "tmp", (s * 0.102, y, z), (s, 0, 0), 0.029, 0.0145, 0.036, 6, st),
            "гайка", "569-22-72870", fig)                                     # u 0,102…0,138 (на шайбе)


def build_all(M):
    """Строит оба борта: коллекция «front_brakes_L» — левый (s = +1), «front_brakes_R» — правый (s = −1).
    Возвращает {s: коллекция}. Геометрия — в локальной рамке (начало — центр ступицы)."""
    side = {+1: collection("front_brakes_L"), -1: collection("front_brakes_R")}
    slots = {}
    for s in (+1, -1):
        c = side[s]
        slots[s] = slots_radial(pipe_items(), PIPE_R)                # один набор мест на борт: трубки не делят места
        build_hub(c, s, M, FIG_HUB[s])
        build_studs(c, s, M, FIG_HUB[s])                              # шпильки, шайбы, гайки колеса
        build_brake(c, s, M, FIG_BRK[s], PN_SIDE[s])
        build_mount(c, s, M, FIG_BRK[s][0])                           # монтажное кольцо и стойки — опора трассы
        if s < 0:
            build_rows(c, s, M, "F4400-029011", pipes_rows("08210-02905", "561-43-84822", "561-43-84832", "561-44-84660", s), slots[s])
            build_rows(c, s, M, "F4400-029012A", cooler_rows(s), slots[s])
        else:
            build_rows(c, s, M, "F4400-029024", pipes_rows("08210-02903", "561-43-84843", "561-43-84852", "561-44-84670", s), slots[s])
            build_rows(c, s, M, "F4400-029025A", cooler_rows(s), slots[s])
        build_transport(c, s, M, "F4400-029013" if s < 0 else "F4400-029026", slots[s])
    build_clips(side[+1], +1, M, "F4400-029027", slots[+1])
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
