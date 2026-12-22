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
  разрез мануала SRU05909-00 стр. 2 (9JY03184, 800 dpi; масштаб 1738,84 пкс/м проверен длинами пяти болтов и штифта) — профили и осевые
    места всех деталей ступицы и тормоза; таблица «было → по источнику» — docs/measure/front_brake_9JY03184.md;
  рисунки каталога 321–324, 331, 333, 335–337 (zdata.json) — состав, количества, углы отверстий (аффинное снятие ±1°);
  наружная тарелка ступицы, шпильки, крышка — docs/measure/front_hub_561-27-71212.md;
  фланец и цапфа стойки — tools/blender/hd785_strut.py (30 болтов M20 на R 207, посадка u −0,240, торец цапфы u 0,184);
  ОЦЕНКА: числа зубьев и роликов, глубина литых окон, рёбра шестерни, карманы ступицы, места части пробок (в коде помечено).

Кинематика для игры: вращаются вокруг оси колеса ступица, подшипники (внутренние кольца стоят на цапфе), пластины 561-33-61230
(внутренние зубья на шлицах ступицы), обойма 561-32-71320, правое кольцо плавающего уплотнения; неподвижны цилиндры, поршни, пружины,
шестерня (корпус с внутренними зубьями), диски 585-33-21240 и 561-32-71260 (наружные зубья — в шестерне), демпфер, распорка, бачок.

Крепёж — болты и пробки с настоящей резьбой (hd785_fastener), отверстия под них прорезаны во всех деталях узла.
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

SHIM_SUM = 0.00335    # пакет прокладок 561-27-71200: 2×0,2 + 3×0,3 + 2×1,0 + 0,05 мм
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
            (0.180, U_FACE), (0.180, 0.088), (0.155, 0.088), (0.155, 0.056),       # гнездо подшипника 4 и плечо [Р 22.12.2026; было: сквозная расточка r 0,14]
            (0.161, 0.050), (0.158, -0.020), (0.150, -0.043), (0.150, -0.0815),   # литая полость у цапфы (по рёбрам; карманы — HUB_PKT), плечо подшипника 3
            (0.170, -0.0815), (0.170, -0.1475), (0.1975, -0.1475), (0.201, -0.146), (0.2025, -0.1425), (0.2025, -0.1065), (0.204, -0.103), (0.2075, -0.1015),
            (0.240, -0.1015), (0.240, -0.0055), (0.238, -0.0055), (0.238, 0.023),       # впадины шлицев (зубья до r 0,2535 — _hub_bm), канавка плавающего уплотнения
            (0.242, 0.0335), (0.2455, 0.045), (0.2505, 0.055), (0.2535, 0.0575), (0.2555, 0.068), (0.258, 0.077), (0.263, 0.085), (0.268, 0.090),
            (0.275, 0.093), (0.285, 0.095), (0.362, 0.095),                          # торец под обойму 5
            (0.366, 0.0935), (0.372, 0.090), (0.380, 0.085), (0.396, 0.070), (0.411, 0.0515), (0.430, 0.037), (0.454, 0.028),   # тарелка изнутри [Р]
            (0.479, U_FL_IN), (R_FL_IN, U_FL_IN), (R_FL_IN, U_FL_STEP)]
HUB_CB_R = 0.024                          # цековка под головку шпильки Ø47 (головка со стороны тормоза, [Р] x 770…783) — зазор 0,5 мм ОЦЕНКА
HUB_SLOT = (0.53375, 0.01425, 0.062)      # окно вентиля во фланце: середина r, полуширина, полудлина (r 0,5195…0,548 × 0,124 по осям линий) [В]
HUB_PROF = HUB_POLY
HUB_FLANGE_HOLE_R = 0.0155                # отверстия под шпильки колеса 561-27-71861 (М27, в модели Ø25,6 из-за многоугольника отверстий; отверстие Ø31: гайка 1519–1850 Н·м по мануалу)
HUB_FLANGE_HOLE_N = 20                    # 10 пар, места — hd785_wheel._stud_pts(front=True): R 0,519, шаг пары 0,0646 [М 9JY03184 вид спереди]
HUB_BOLT_HOLE_R, HUB_BOLT_HOLE_N, HUB_BOLT_PCD, HUB_BOLT_DEPTH = 0.00817, 6, 0.21, 0.035   # глухие под болты М16 (01010-61635) крышки 14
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
    i_face = next(i for i in range(n - 1) if HUB_POLY[i] == (0.305, U_FACE) and HUB_POLY[i + 1] == (0.180, U_FACE))
    i_in = next(i for i in range(n - 1) if HUB_POLY[i] == (0.479, U_FL_IN) and HUB_POLY[i + 1] == (R_FL_IN, U_FL_IN))
    assert HUB_POLY[1] == (R_FL, U_FL_OUT) and HUB_POLY[2][1] == U_FL_OUT
    for i in range(n):
        j = (i + 1) % n
        if i == 1:
            tri_face([R[i], R[j]] + f_top + [s_top])                # грань фланца под диском обода, r 0,560 → 0,486
        elif i == i_face:
            tri_face([R[i], R[j]] + b_top)                          # наружный торец центра (под крышку), r 0,305 → 0,180
        elif i == i_in:
            tri_face([R[i], R[j]] + c_bot + [s_bot])                # грань фланца со стороны тормоза, r 0,479 → 0,552
        else:
            quads(R[i], R[j])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mlib._mesh_obj("ступица", bm)
    return mlib._finish(obj, coll, st, 0, smooth_angle=40.0)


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


def ring(coll, s, r0, r1, u0, u1, mat, seg=40):
    """Кольцо вокруг оси колеса: радиусы r0..r1, осевые координаты u0..u1 (u — наружу, x = s·u)."""
    pts = [(r, s * u) for r, u in [(r0, u0), (r1, u0), (r1, u1), (r0, u1), (r0, u0)]]
    return clean(revolve(coll, "tmp", pts, (0.0, 0.0, 0.0), mat, seg=seg, smooth=40.0))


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


def build_hub(coll, s, M, fig):
    st, rb = M["steel"], M["rubber"]
    yl = M["yellow"]                                                                        # ступица и крышка окрашены в жёлтый (фото IMG_2238, заказчик 18.12.2026)
    place(coll, s, M, ("hub",), {"hub": fig})                                                # поз. 1–10, 12, 13, 15, 16 (kit_hub)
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
    cut(cov, cyl(coll, "tmp", 0.01205, 0.05, (s * (UB + 0.006), 0.205 * math.cos(math.pi / 2), 0.205 * math.sin(math.pi / 2)), st, 'x', 48, 0.0))
    put(clean(cov), "крышка", "561-27-71220", fig)
    put(torus(coll, (s * (U_FACE + 0.00287), 0.0, 0.0), (s, 0, 0), 0.1901, 0.00285, rb), "кольцо уплотнительное",
        "07000-55375", fig, RUBBER)                                                            # поз. 17: Ø внутр. ≈ 375 (ОЦЕНКА по серии)
    ap = math.pi / 2                                                  # поз. 18: пробка во фланце крышки (угол 90°), поз. 19 — кольцо под головкой
    import hd785_fastener as FS
    pb = bmesh.new(); p0 = Vector((s * (UB + 0.012 + 0.0027), 0.205 * math.cos(ap), 0.205 * math.sin(ap))); cv = lambda p: mlib.B(*p)
    FS.hex_body(pb, p0, (s, 0, 0), 0.0233, 0.010, True, False, conv=cv); FS.stud(pb, p0 + Vector((s * 0.0003, 0, 0)), (-s, 0, 0), 0.0238, 0.015, conv=cv)
    put(mlib._finish(mlib._mesh_obj("tmp", pb), coll, st, 0.0, 2, smooth_angle=35.0), "пробка", "07044-12412", fig)
    put(torus(coll, (s * (UB + 0.012 + 0.0014), 0.205 * math.cos(ap), 0.205 * math.sin(ap)), (s, 0, 0), 0.0142, 0.0013, rb),
        "кольцо уплотнительное", "07002-52434", fig, RUBBER)
    build_plugs(coll, s, M, fig)
    # поз. 11 (шпильки колеса 561-27-71861 ×20) — build_studs: 20 мест R 0,506 под гайки обода, сквозь фланец ступицы и фланец обода


# ================================================================ тормоз и внутренние детали ступицы — по разрезу 9JY03184
# Размеры ниже в мм: u — от центра ступицы наружу, R — от оси колеса, a — угол в градусах правого борта (0 — вверх, 90 — вперёд).
# Таблица источников — docs/measure/front_brake_9JY03184.md. Левый борт = правый, повёрнутый на 180° вокруг вертикали: на рис. 335–337
# те же номера углов с обратным знаком (a_L = −a_R, снято числом с рис. 337: 271, 337, 295, 247, 63, 33, 354, 189, 174, 72 — те же ±2°).
U_SEAT, U_CF = -240.0, -249.0                                # посадка на фланец стойки | торец цилиндра 1 под крепёж и порты
A46 = (0, 9, 15, 21, 27, 39, 48, 57, 64, 78, 84, 90, 96, 102, 108, 116, 123, 132, 141, 150, 157, 163, 169, 180, 195, 201, 207, 213, 219, 228,
       237, 244, 252, 258, 266, 274, 282, 288, 296, 303, 312, 321, 330, 337, 343, 349)          # наружный ряд R 426: 38 болтов 17 + 8 болтов 5
A5 = (21, 64, 116, 157, 201, 244, 296, 337)                  # болты 5: на этих местах в шестерне 9 отверстий нет (рис. 323)
A_SPR = (7, 17, 30, 40, 60, 70, 80, 90, 100, 110, 120, 140, 150, 163, 173, 186, 196, 209, 219, 229, 239, 252, 262, 278, 288, 301, 311, 321,
         331, 344, 354)                                      # 31 гнездо пружин R 361 (рис. 322, поршень 7)
A_CAGE = (23.5, 65, 115, 156.5, 202.5, 245.5, 294.5, 337.5)  # 8 пробок 13 R 328, против них — 8 резьбовых отверстий поршня 7
A_PORT = (33, 72, 174, 189, 354)                             # 5 каналов на ряду R 426 (кольца 2)
A_THR = (174, 189, 354)                                      # из них 3 идут дальше в шестерню 9 (кольца 3)
A_EAR = (36.5, 143.3, 216.6, 323.4)                          # уши цилиндра 1, по 2 отверстия R 485 ±3,55°
R_O, R_I, R_EAR = 426.0, 207.0, 485.0
CPORT = ((50.0, 335.0), (130.0, 353.0))                      # порты охлаждения: угол, радиус (рис. 324)
CP_DR, CP_DT = 17.85, 34.95                                  # болты фланца SAE 1½″: 35,7 × 69,9
SA_C, SA_B, SA_P = 309.0, 37.5, 289.0                        # регулятор зазора: центр квадрата, полушаг болтов, радиус порта (a = 90°)
SA_FL, SA_L = 0.022, 0.088                                   # фланец и корпус регулятора — ОЦЕНКА
PK0, PK_D, PK_P, PK_T = -90.9, 3.0, 4.7, 7.7                 # пакет: начало, диск 11, пластина 12, шаг
N_GEAR, N_HUB = 134, 82                                      # числа зубьев — ОЦЕНКА (по рисункам не считаются)
TANK_BOLTS = ((200, -433), (120, -450), (42, -464), (-42, -464), (-120, -450), (-200, -433), (200, -516), (121, -554), (41, -566), (-41, -566),
              (-121, -554), (-200, -516))                    # болты 19 крышки бачка: (z, y), рис. 324


def P_(u, R, a):
    """Точка правого борта в осях Blender, м: (−u, −z, y)."""
    a = math.radians(a)
    return Vector((-u, -R * math.sin(a), R * math.cos(a))) * 1e-3


def Q_(u, z, y):
    return Vector((-u, -z, y)) * 1e-3


def RD(a):
    a = math.radians(a)
    return Vector((0.0, -math.sin(a), math.cos(a)))


IN_, OUT_ = Vector((1.0, 0.0, 0.0)), Vector((-1.0, 0.0, 0.0))        # к подвеске | к колесу (правый борт)


def _vol(bm):
    bm.verts.ensure_lookup_table()
    c = bm.verts[0].co.copy(); V = 0.0
    for l in bm.calc_loop_triangles():
        p, q, r = (x.vert.co - c for x in l); V += p.dot(q.cross(r))
    return V / 6.0


def _fix(bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if _vol(bm) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return bm


def _join_bm(L):
    bm = bmesh.new()
    for b in L:
        me = bpy.data.meshes.new("t"); b.to_mesh(me); bm.from_mesh(me); bpy.data.meshes.remove(me)
    return bm


def _boolean(bm, L, op, name):
    import hd785_sdf as SD
    b = _join_bm(L) if len(L) > 1 else L[0]
    _fix(b); _fix(bm); va, vt = _vol(bm), _vol(b)
    SD.bool_bm(bm, b, op, False); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:]); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); _fix(bm); vb = _vol(bm)
    e = 1e-4 * va                                                        # допуск на переразбивку неплоских многоугольников
    ok = (va - vt * 1.02 - e <= vb < va) if op == 'DIFFERENCE' else (max(va, vt) - e <= vb <= va + vt + e)
    assert ok, (op, name, va, vt, vb)
    op_ = [x for x in bm.edges if len(x.link_faces) == 1]                 # щель в доли микрона после слияния точек
    if op_:
        bmesh.ops.holes_fill(bm, edges=op_, sides=4); _fix(bm)
    return bm


def lathe(prof, seg=180):
    """Тело вращения вокруг оси колеса: замкнутый контур [(r, u)], мм; r = 0 — точка на оси."""
    bm = bmesh.new(); L = []
    for r, u in prof:
        L.append([bm.verts.new(P_(u, 0, 0))] if r < 1e-9 else [bm.verts.new(P_(u, r, 360.0 * k / seg)) for k in range(seg)])
    for A, B in zip(L, L[1:] + L[:1]):
        if len(A) == 1 and len(B) == 1:
            continue
        for k in range(seg):
            g = list(dict.fromkeys((A[k % len(A)], A[(k + 1) % seg % len(A)], B[(k + 1) % seg % len(B)], B[k % len(B)])))
            if len(g) > 2:
                bm.faces.new(g)
    return _fix(bm)


def turn(c, ax, prof, n=24):
    """Точёная деталь или сверло: ось из точки c вдоль ax, контур [(t, r)], мм; концы закрыты кругами или сходятся на оси."""
    ax = Vector(ax).normalized(); e1 = ax.cross(Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))).normalized(); e2 = ax.cross(e1)
    bm = bmesh.new(); L = []; closed, n = n < 0, abs(n)                      # n < 0 — кольцевая канавка: контур замкнут, без торцевых кругов
    for t, r in prof:
        o = Vector(c) + ax * (t * 1e-3)
        L.append([bm.verts.new(o)] if r < 1e-9 else [bm.verts.new(o + (e1 * math.cos(2 * math.pi * k / n) + e2 * math.sin(2 * math.pi * k / n)) * (r * 1e-3)) for k in range(n)])
    for A, B in zip(L, L[1:] + L[:1]) if closed else zip(L[:-1], L[1:]):
        for k in range(n):
            g = list(dict.fromkeys((A[k % len(A)], A[(k + 1) % n % len(A)], B[(k + 1) % n % len(B)], B[k % len(B)])))
            if len(g) > 2:
                bm.faces.new(g)
    for e in () if closed else (L[0], L[-1]):
        if len(e) > 1:
            bm.faces.new(e)
    return _fix(bm)


def tube_r(c, ax, t0, t1, ri, ro, n=32):
    """Кольцо-втулка по оси ax от t0 до t1."""
    ax = Vector(ax).normalized(); e1 = ax.cross(Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))).normalized(); e2 = ax.cross(e1)
    bm = bmesh.new()
    L = [[bm.verts.new(Vector(c) + ax * (t * 1e-3) + (e1 * math.cos(2 * math.pi * k / n) + e2 * math.sin(2 * math.pi * k / n)) * (r * 1e-3)) for k in range(n)]
         for t, r in ((t0, ri), (t0, ro), (t1, ro), (t1, ri))]
    for A, B in zip(L, L[1:] + L[:1]):
        for k in range(n):
            bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]))
    return _fix(bm)


def oring(c, ax, R, hr, ht, n=48, m=10):
    """Сжатое резиновое кольцо: средний радиус R, полуоси сечения hr (по радиусу) и ht (вдоль оси)."""
    ax = Vector(ax).normalized(); e1 = ax.cross(Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))).normalized(); e2 = ax.cross(e1)
    bm = bmesh.new(); V = []
    for i in range(n):
        q = e1 * math.cos(2 * math.pi * i / n) + e2 * math.sin(2 * math.pi * i / n)
        V.append([bm.verts.new(Vector(c) + (q * (R + hr * math.cos(2 * math.pi * j / m)) + ax * (ht * math.sin(2 * math.pi * j / m))) * 1e-3) for j in range(m)])
    for i in range(n):
        for j in range(m):
            bm.faces.new((V[i][j], V[(i + 1) % n][j], V[(i + 1) % n][(j + 1) % m], V[i][(j + 1) % m]))
    return _fix(bm)


def plate(outer, holes, u0, u1):
    """Плоская деталь: контур и отверстия [(z, y)], мм, толщина u0…u1."""
    from mathutils.geometry import tessellate_polygon
    bm = bmesh.new(); lp = [outer] + list(holes)
    A = [[bm.verts.new(Q_(u0, *p)) for p in l] for l in lp]; B = [[bm.verts.new(Q_(u1, *p)) for p in l] for l in lp]
    fa, fb = [v for l in A for v in l], [v for l in B for v in l]
    for t in tessellate_polygon([[Vector((p[0], p[1], 0)) for p in l] for l in lp]):
        if len(set(t)) == 3:
            bm.faces.new([fa[i] for i in t]); bm.faces.new([fb[i] for i in t])
    for a, b in zip(A, B):
        for k in range(len(a)):
            bm.faces.new((a[k], a[(k + 1) % len(a)], b[(k + 1) % len(a)], b[k]))
    return _fix(bm)


def loft(secs):
    """Тело по сечениям [(u, [(z, y)])] с одинаковым числом точек."""
    from mathutils.geometry import tessellate_polygon
    bm = bmesh.new(); L = [[bm.verts.new(Q_(u, *p)) for p in pl] for u, pl in secs]; n = len(L[0])
    for A, B in zip(L[:-1], L[1:]):
        for k in range(n):
            bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]))
    for l, (u, pl) in ((L[0], secs[0]), (L[-1], secs[-1])):
        for t in tessellate_polygon([[Vector((p[0], p[1], 0)) for p in pl]]):
            bm.faces.new([l[i] for i in t])
    return _fix(bm)


def pol(R, a):
    a = math.radians(a)
    return (R * math.sin(a), R * math.cos(a))


def circ(R, n=180, c=(0.0, 0.0)):
    return [(c[0] + R * math.sin(2 * math.pi * k / n), c[1] + R * math.cos(2 * math.pi * k / n)) for k in range(n)]


def spl(N, lo, hi, wlo, whi):
    """Контур шлицев: N зубьев, впадина lo, вершина hi, ширина зуба у впадины и вершины — доли шага."""
    out = []
    for k in range(N):
        for d, r in ((-wlo / 2, lo), (-whi / 2, hi), (whi / 2, hi), (wlo / 2, lo)):
            out.append(pol(r, 360.0 * (k + d) / N))
    return out


def rnd(poly, r, n=4):
    """Скругление углов многоугольника (квадратичная кривая между точками на расстоянии r от угла)."""
    out = []; m = len(poly)
    for i in range(m):
        p, q, w = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % m]); a, b = p - q, w - q
        ra, rb = min(r, a.length * 0.45), min(r, b.length * 0.45); A, B = q + a.normalized() * ra, q + b.normalized() * rb
        for k in range(n + 1):
            t = k / n; x = A * (1 - t) ** 2 + q * 2 * t * (1 - t) + B * t * t; out.append((x.x, x.y))
    return out


def win(r0, r1, a0, a1, r=9.0):
    """Контур литого окна: сектор r0…r1, a0…a1 со скруглёнными углами."""
    q = [pol(r0, a0), pol(r1, a0)] + [pol(r1, a0 + (a1 - a0) * k / 4) for k in (1, 2, 3)] + [pol(r1, a1), pol(r0, a1)] + [pol(r0, a1 + (a0 - a1) * k / 3) for k in (1, 2)]
    return rnd(q, r)


def hull(circles, pts=(), n=28):
    P = sorted(set([(round(c[0] + r * math.cos(2 * math.pi * k / n), 5), round(c[1] + r * math.sin(2 * math.pi * k / n), 5)) for c, r in circles for k in range(n)] + list(pts)))
    def half(Z):
        h = []
        for p in Z:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        return h
    a, b = half(P), half(P[::-1])
    return a[:-1] + b[:-1]


def spring_bm(OD, w, L, turns, hand=1, nt=18, m=8):
    """Пружина сжатия вдоль +z от 0 до L: поджатые крайние витки, проволока w."""
    bm = bmesh.new(); R = (OD - w) / 2; N = int(turns * nt); V = []; e = 1.0
    h = lambda t: w * 1.02 * min(t, e) + (L - w - 2 * w * 1.02 * e) * min(max(t - e, 0) / (turns - 2 * e), 1.0) + w * 1.02 * max(t - (turns - e), 0)
    for i in range(N + 1):
        t = turns * i / N; q = hand * 2 * math.pi * t; o = Vector((math.cos(q), math.sin(q), 0))
        c = o * R + Vector((0, 0, w / 2 + h(t)))
        V.append([bm.verts.new((c + (o * math.cos(2 * math.pi * j / m) + Vector((0, 0, 1)) * math.sin(2 * math.pi * j / m)) * (w * 0.4999)) * 1e-3) for j in range(m)])
    for i in range(N):
        for j in range(m):
            bm.faces.new((V[i][j], V[i][(j + 1) % m], V[i + 1][(j + 1) % m], V[i + 1][j]))
    bm.faces.new(V[0]); bm.faces.new(V[-1])
    return _fix(bm)


class Kit:
    """Набор деталей правого борта: (группа рисунка, метка, номер, вершины, грани, материал, плотность, угол сглаживания)."""

    def __init__(self):
        self.L, self.cut, self.tpl = [], {}, {}

    def add(self, g, tag, pn, bm, mat="steel", rho=STEEL, ang=40.0):
        _fix(bm); bm.verts.index_update()
        self.L.append((g, tag, pn, [tuple(v.co) for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], mat, rho, ang, None)); bm.free()

    def inst(self, key, fn, base, ax):
        """Готовая сетка key (строится fn() вдоль +z от нуля), поставленная в base осью ax."""
        if key not in self.tpl:
            b = fn(); _fix(b); b.verts.index_update(); self.tpl[key] = ([v.co.copy() for v in b.verts], [[v.index for v in f.verts] for f in b.faces]); b.free()
        V, F = self.tpl[key]; M4 = basis_z(ax); M4.translation = Vector(base)
        return [tuple(M4 @ v) for v in V], F

    def put(self, g, tag, pn, key, fn, base, ax, mat="steel", rho=STEEL, ang=35.0):
        V, F = self.inst(key, fn, base, ax); self.L.append((g, tag, pn, V, F, mat, rho, ang, (Vector(base), Vector(ax).normalized())))      # ось — чтобы у левого борта резьба и навивка остались правыми

    def hole(self, host, base, ax, prof, n=24):
        """Сверление host из base вдоль ax: контур [(t, r)], мм."""
        ax = Vector(ax).normalized(); b = Vector(base)
        self.cut.setdefault(host, []).append((b, ax, prof, n))

    def drill(self, host, base, ax, r, t0, t1, n=24):
        """Глухое (конус 118° за t1) или сквозное отверстие радиуса r от t0 до t1 вдоль ax."""
        self.hole(host, base, ax, [(t0, r), (t1, r)], n)

    def blind(self, host, base, ax, r, t0, t1, n=24):
        self.hole(host, base, ax, [(t0, r), (t1, r), (t1 + (0.6 * r if t1 > t0 else -0.6 * r), 0.0)], n)

    def apply(self, host, bm):
        """Все сверления host: непересекающиеся — одним вычитанием."""
        def near(p, q):
            A, B = [], []
            for (b, ax, prof, _), O in ((p, A), (q, B)):
                t0, t1 = min(t for t, _r in prof), max(t for t, _r in prof); O += [b + ax * ((t0 + (t1 - t0) * k / 14) * 1e-3) for k in range(15)] + [(t1 - t0) / 28]
            r = max(x[1] for x in p[2]) + max(x[1] for x in q[2]) + 0.4 + A.pop() + B.pop()
            return min((x - y).length for x in A for y in B) < r * 1e-3
        bt = []
        for c in self.cut.get(host, []):
            for g in bt:
                if not any(near(c, q) for q in g):
                    g.append(c); break
            else:
                bt.append([c])
        for i, g in enumerate(bt):
            _boolean(bm, [turn(b, ax, prof, n) for b, ax, prof, n in g], 'DIFFERENCE', '%s/%d' % (host, i))
        return bm

    def bolt(self, g, pn, pnw, base, ax, d, L, tw, od, thru=(), thr=None):
        """Болт с настоящей резьбой и шайбой: base — плоскость под шайбой, ax — к головке. thru = [(деталь, t0, t1)] — гладкие отверстия,
        thr = (деталь, t0, t1) — резьбовое; t — мм от base внутрь."""
        import hd785_fastener as FS
        def fb():
            b = bmesh.new(); FS.bolt(b, (0, 0, 0), (0, 0, 1), d * 1e-3, L * 1e-3); return b
        def fw():
            b = bmesh.new(); FS.ring_washer(b, (0, 0, 0), (0, 0, 1), (d / 2 + 0.6) * 1e-3, od / 2 * 1e-3, tw * 1e-3, 40); return b
        ax = Vector(ax).normalized(); base = Vector(base)
        self.put(g, "болт", pn, ("b", d, L), fb, base + ax * (tw * 1e-3), ax)
        if pnw:
            self.put(g, "шайба", pnw, ("w", d, od, tw), fw, base, ax)
        for h, t0, t1 in thru:
            self.drill(h, base, -ax, d / 2 + 1.0, t0 - 1.0, t1 + 1.0)
        if thr:
            self.blind(thr[0], base, -ax, d / 2 + 0.05, thr[1] - (1.0 if not thru else 0.0), thr[2])

    def plug(self, g, pn, pno, host, base, ax, d, L, S, hh, tag="пробка", bore=0.0, fig_o=None):
        """Пробка: шестигранник S × hh, резьба d × L, кольцо под головкой в выточке детали host."""
        import hd785_fastener as FS
        def fp():
            b = bmesh.new(); FS.hex_body(b, (0, 0, 0), (0, 0, 1), S / 1.5 * 1e-3, hh * 1e-3, True, False)
            FS.stud(b, (0, 0, 0.0003), (0, 0, -1), d * 1e-3, (L + 0.3) * 1e-3); return b
        ax = Vector(ax).normalized(); base = Vector(base)
        if bore:
            b = _boolean(turn(base, ax, [(0, S * 0.577), (hh, S * 0.577)], 6), [turn(base, ax, [(-L, d / 2), (0.3, d / 2)], 24)], 'UNION', pn)
            b = _boolean(b, [turn(base, ax, [(-L - 1, bore), (hh + 1, bore)], 16)], 'DIFFERENCE', pn); self.add(g, tag, pn, b, ang=35.0)
        else:
            self.put(g, tag, pn, ("p", d, L, S, hh), fp, base, ax)
        ro = d / 2 + 3.4
        self.hole(host, base, -ax, [(-1.0, ro), (2.6, ro), (2.6, d / 2 + 0.05), (L + 2.0, d / 2 + 0.05), (L + 2.0 + 0.3 * d, 0.0)])
        if pno:
            self.put(fig_o or g, "кольцо уплотнительное", pno, ("o", d), lambda: oring((0, 0, 0), (0, 0, 1), d / 2 + 1.75, 1.35, 1.25), base - ax * 1.3e-3, ax, "rubber", RUBBER, 60.0)


def _tank_poly(dt, db, sz):
    """Контур бачка (z, y): dt — сдвиг верха вниз, db — низа вверх, sz — боковых сторон внутрь (от контура фланца R 456/577)."""
    half_t = [(456 * math.sin(math.radians(q)), -456 * math.cos(math.radians(q))) for q in (0, 5, 10, 15.2)] + [(150, -431), (175, -425), (192, -422.5), (203, -425), (209.5, -431), (211, -438)]
    half_b = [(211, -508), (208, -519), (200, -528), (165, -549)] + [(577 * math.sin(math.radians(q)), -577 * math.cos(math.radians(q))) for q in (12.8, 8.5, 4.2, 0)]
    f = lambda z: z - sz * min(1.0, abs(z) / 190.0)
    R = [(f(z), y - dt) for z, y in half_t] + [(f(z), y + db) for z, y in half_b]
    return R + [(-z, y) for z, y in R[-2:0:-1]]


def _cav_poly(top, bot):
    """Полость бачка: верх R 478 (dt = top), низ R 555 (db = bot)."""
    half_t = [(478 * math.sin(math.radians(q)), -478 * math.cos(math.radians(q))) for q in (0, 5, 10, 14.3)] + [(150, -455), (175, -448), (186, -448), (189.5, -453)]
    half_b = [(189.5, -499), (186, -506), (160, -523)] + [(555 * math.sin(math.radians(q)), -555 * math.cos(math.radians(q))) for q in (12.7, 8.5, 4.2, 0)]
    R = [(z, min(y - top, -470 if top else 0)) for z, y in half_t] + [(z, y + bot) for z, y in half_b]
    return R + [(-z, y) for z, y in R[-2:0:-1]]


HUB_PKT = [(0.150, 0.0575), (0.158, 0.060), (0.175, 0.0575), (0.183, 0.050), (0.184, 0.020), (0.178, -0.010), (0.165, -0.030), (0.150, -0.045), (0.147, -0.045), (0.147, 0.0575)]
HUB_PKT_N = 5                             # карманы полости ступицы: в верхнем сечении — ребро, в нижнем — карман → число нечётное; 5 — ОЦЕНКА


def _hub_bm(K):
    """Ступица правого борта: сетка hub_holed + шлицы, карманы полости, 12 резьбовых отверстий под болты 8 обоймы 5."""
    tmp = bpy.data.collections.new("t")
    o = hub_holed(tmp, -1, None); bm = bmesh.new(); bm.from_mesh(o.data)
    me = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me); bpy.data.collections.remove(tmp)
    _boolean(bm, [plate(spl(N_HUB, 240.4, 253.5, 0.62, 0.36), [circ(236.0)], -100.9, -8.5)], 'UNION', 'шлицы')
    pk = []
    for k in range(HUB_PKT_N):                                        # карман — сектор 48° между рёбрами
        c = 180.0 + 360.0 * k / HUB_PKT_N; b = bmesh.new(); L = [[b.verts.new(P_(u * 1e3, r * 1e3, c - 23.3 + 3.9 * j)) for r, u in HUB_PKT] for j in range(13)]; n = len(HUB_PKT)
        for A, B in zip(L[:-1], L[1:]):
            for i in range(n):
                b.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
        b.faces.new(L[0]); b.faces.new(L[-1]); bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4]); pk.append(_fix(b))
    _boolean(bm, pk, 'DIFFERENCE', 'карманы')
    return K.apply("hub", bm)


def _bearing(K, pn, cone, cup, cages, r0, r1, N):
    """Подшипник роликовый конический одним объектом: внутреннее и наружное кольца, кольца сепаратора, N роликов от r0 до r1 = (u, R оси, r ролика)."""
    L = [lathe(cone), lathe(cup)] + [lathe(c) for c in cages]
    for k in range(N):
        a = 360.0 * (k + 0.5) / N; p, q = P_(r0[0], r0[1], a), P_(r1[0], r1[1], a); d = q - p; ln = d.length * 1e3
        L.append(turn(p, d, [(0, r0[2] - 1), (1, r0[2]), (ln - 1, r1[2]), (ln, r1[2] - 1)], 24))
    K.add("hub", "подшипник", pn, _join_bm(L))


def kit_hub(K):
    """Рис. F4400-029001: детали 1–10, 12, 13 (крышка 14, пробки и шпильки — build_hub, build_studs)."""
    K.add("hub", "обойма", "561-27-71130", lathe([(147.5, -240), (169.8, -240), (169.8, -216.5), (139.5, -159.5), (110.2, -159.5), (110.2, -190)]))      # 2
    _bearing(K, "561-27-61940", [(110.2, -159.4), (139.5, -159.4), (139.5, -141.5), (128.6, -141.0), (120.9, -87.0), (124, -86.5), (124, -81.5), (110.2, -81.5)],
             [(169.9, -147.5), (166.2, -147.5), (149.4, -81.5), (169.9, -81.5)], [[(143, -155), (160, -152.5), (160, -149.5), (143, -151)], [(130, -86), (140, -84.5), (140, -82.5), (130, -84)]],
             (-138.0, 145.9, 17.2), (-89.0, 136.2, 14.5), 24)                                                                                           # 3
    _bearing(K, "561-27-71960", [(119.7, 86.5), (125, 86.5), (125, 93.5), (126.4, 94.5), (139.4, 156.5), (149, 156.8), (149, 165), (119.7, 165)],
             [(179.9, 88), (156.7, 88), (172.4, 146.5), (179.9, 146.5)], [[(151, 160.5), (169.5, 156), (169.5, 159.5), (151, 164)], [(132, 88.5), (146, 88.5), (146, 91), (132, 91)]],
             (96.0, 142.9, 15.3), (154.5, 156.9, 17.0), 26)                                                                                              # 4
    end = [pol(65, 45 * k) for k in range(8)]; pins = (0, 180); u6 = 184.0; u7 = u6 + SHIM_SUM * 1e3
    sl = lathe([(90.2, 86.5), (115, 86.5), (119.6, 91), (119.6, 165.1), (135.5, 165.1), (135.5, u7), (90.2, u7)])
    p7 = lathe([(0, u7), (137, u7), (140, u7 + 3), (140, 211.5), (137, 214.5), (0, 214.5)])
    for a in pins:                                                                                                                                        # 10
        K.blind("sl", P_(u7, 105.5, a), IN_, 9.05, -1, u7 - 160.0); K.drill("pl7", P_(214.5, 105.5, a), IN_, 9.05, -1, 30)
        K.put("hub", "штифт", "04020-01842", "pin18", lambda: turn((0, 0, 0), (0, 0, 1), [(0, 8), (1, 9), (41, 9), (42, 8)], 28), P_(204.5, 105.5, a), IN_)
    cur = u6
    for label, t, cnt in (("0.2", 0.2, 2), ("0.3", 0.3, 3), ("1.0", 1.0, 2), ("0.05", 0.05, 1)):                                                         # 6
        for _ in range(cnt):
            K.add("hub", "шайба регулировочная", "(без номера) Shim,T=%smm" % label, plate(circ(88, 90), [circ(52, 60)] + [circ(12.6, 24, c) for c in end], cur, cur + t)); cur += t
    for k in range(8):                                                                                                                                   # 8, 9
        K.bolt("hub", "01011-62405", "01643-32460", P_(214.5, 65, 45 * k), OUT_, 24, 105, 6.0, 44, [("pl7", 0, 27.15)])
    K.add("hub", "обойма", "561-27-71151", K.apply("sl", sl)); K.add("hub", "обойма", "561-27-71141", K.apply("pl7", p7))                                   # 5, 7
    for k in range(6):                                                                                                                                   # 15, 16: болты крышки 14
        K.bolt("hub", "01010-61635", "01643-31645", P_(U_FACE * 1e3 + 17.8, 210, 60 * k), OUT_, 16, 35, 3.2, 32)
    K.add("hub", "колпак", "561-27-71160", lathe([(0, 172), (40, 172), (40, 164.5), (48.5, 164.5), (50, 166), (50, 169.8), (45.2, 169.8), (45.2, 177.2), (50, 177.2), (50, 181), (49, 182), (0, 182)], 96))   # 12
    K.add("hub", "кольцо уплотнительное", "07000-52090", oring(P_(173.5, 0, 0), OUT_, 47.65, 2.4, 3.2, 96), "rubber", RUBBER, 60.0)                         # 13


def kit_brake(K):
    ring_ = lambda g, tag, pn, r0, r1, u0, u1, m="steel": K.add(g, tag, pn, lathe([(r0, u0), (r1, u0), (r1, u1), (r0, u1)]), m, RUBBER if m == "rubber" else STEEL)
    # ------------------------------------------------------------ рис. 1/3: цилиндр 1
    c1 = lathe([(171.5, -240), (176.5, -240), (176.5, -234.5), (184, -234.5), (184, -240), (240.5, -240), (240.5, -249), (447.5, -249), (447.5, -212.5), (404.8, -212.5),
                (404.8, -206), (400, -206), (400, -198), (404.8, -198), (404.8, -194), (403.8, -193), (314.5, -193), (314.5, -119.5), (284.5, -119.5), (284.5, -154.5), (291, -154.5),
                (291, -160.5), (272.5, -160.5), (272.5, -206), (270, -207), (263, -211.5), (239, -211.5), (231, -207), (227.5, -200.5), (220.5, -192), (213.5, -187.5), (204.5, -187.5),
                (197, -190), (189, -200), (184, -210), (182, -210.5), (171.5, -210.5)])
    ears = [plate(hull([(pol(R_EAR, a + d), 27.0) for d in (-3.55, 3.55)], [pol(436, a + d) for d in (-9.5, 0, 9.5)]), [], -249.0, -212.5) for a in A_EAR]
    ears.append(plate(rnd([pol(436, 81), pol(473, 83), pol(473, 90), pol(473, 97), pol(436, 99)], 10), [], -249.0, -212.5))                    # пятое ухо, без отверстий
    _boolean(c1, ears, 'UNION', 'уши')
    W = [win(246, 383, *q) for q in ((250, 289), (299.5, 332), (341.5, 355.5), (4.5, 18.5), (28.5, 40.5), (208, 240.5), (184.5, 197), (161.5, 174.5))]
    W += [win(250, 318, 121, 149.5), win(324, 383, 140, 150), win(262, 380, 70.5, 77.3), win(262, 380, 102.7, 109.5)]
    W[-4] = rnd([pol(250, 121), pol(312, 121), pol(312, 127), pol(312, 134), pol(330, 139.5), pol(382, 140), pol(382, 145), pol(382, 150), pol(250, 149.5), pol(250, 140), pol(250, 130)], 9)
    del W[-3]
    _boolean(c1, [plate(w, [], -252.0, -231.0) for w in W], 'DIFFERENCE', 'окна')                                                             # литые окна (глубина 18 — ОЦЕНКА)
    _boolean(c1, [turn(P_(-229, 325, 271), IN_, [(0, 19), (20, 19)], 36)], 'UNION', 'бобышка указателя')
    # ------------------------------------------------------------ цилиндр 3, шестерня 9
    c3 = lathe([(405, -212.5), (447.5, -212.5), (447.5, -209.5), (452, -205), (452, -132), (447.5, -127.5), (447.5, -125), (404.8, -125), (404.8, -119), (400, -119), (400, -109.5), (404.8, -109.5),
                (404.8, -105.5), (403.8, -104.5), (391, -104.5), (391, -148), (405, -148)])
    g9 = lathe([(405, -125), (448, -125), (448, -95), (447, -92.5), (442, -85), (433, -78), (428, -70), (420, -60), (410, -50), (400, -45), (390, -40), (385, -30), (382, -15), (379, 0), (373, 10),
                (364.5, 20), (363.5, 26), (363.5, 35.5), (335.5, 35.5), (335.5, 29.5), (327.5, 29.5), (327.5, 66.5), (320.5, 66.5), (320.5, 35.5), (313.5, 35.5), (313.5, 20.5), (281, 20.5), (278, 17.5),
                (277.8, -9.3), (257, -9.3), (257, -21), (283.5, -20), (290, -15.5), (302, -5.5), (313, -14.5), (319, -20), (345, -21), (345, -28.5), (335, -28.5), (335, -101.5), (405, -101.5)])
    ribs = []
    for k in range(12):                                                                                                                       # наружные рёбра (рис. 336; число 12 и форма — ОЦЕНКА)
        a = 15 + 30 * k; t, n = 5.0, RD(a); w = Vector((0, -math.cos(math.radians(a)), -math.sin(math.radians(a)))); b = bmesh.new()
        L = [[b.verts.new(P_(u, r, a) + w * (sg * t * 1e-3)) for r, u in ((416, -66), (431, -72), (425, -52), (411, -34), (398, -14), (391, 6), (371, 16), (374, 2), (380, -30))] for sg in (-1, 1)]
        b.faces.new(L[0]); b.faces.new(L[1]); m = len(L[0])
        for i in range(m):
            b.faces.new((L[0][i], L[0][(i + 1) % m], L[1][(i + 1) % m], L[1][i]))
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4]); ribs.append(_fix(b))
    _boolean(g9, ribs, 'UNION', 'рёбра')
    _boolean(g9, [turn(P_(35.5, 357, 0), IN_, [(0, 22), (36, 22), (52, 8)], 36)], 'UNION', 'бобышка')                                        # прилив верхнего резьбового отверстия [Р]
    _boolean(g9, [plate(spl(N_GEAR, 335.0, 340.0, 0.62, 0.50), [circ(333.0)], -102.5, -28.0)], 'DIFFERENCE', 'зубья')
    # ------------------------------------------------------------ крепёж корпуса
    for a in A46:
        if a in A5:                                                                                                                           # 5, 6
            K.bolt("b1", "01010-62075", "708-8F-11260", P_(-249, R_O, a), IN_, 20, 75, 6.4, 37, [("c1", 0, 36.5)], ("c3", 36.0, 76.0))
        else:                                                                                                                                 # 17, 18
            K.bolt("b2", "01011-62060", "01643-32060", P_(-249, R_O, a), IN_, 20, 160, 6.5, 37, [("c1", 0, 36.5), ("c3", 36.5, 124)], ("g9", 123.0, 162.0))
    for k in range(30):                                                                                                                       # 20, 21: сквозь фланец стойки 32,6 мм
        b = P_(-272.6, R_I, 6 + 12 * k); K.bolt("b2", "01010-62070", "708-8F-11260", b, IN_, 20, 70, 6.4, 37); K.blind("c1", b, OUT_, 10.05, 32.0, 72.0)
    # ------------------------------------------------------------ кольца стыков, штифт, каналы, пробки
    K.add("b1", "кольцо уплотнительное", "07000-55360", oring(P_(-237.3, 0, 0), IN_, 180.2, 3.3, 2.7, 180), "rubber", RUBBER, 60.0)                 # 17
    K.add("b1", "кольцо уплотнительное", "428-22-11920", oring(P_(-202, 0, 0), IN_, 402.5, 2.45, 3.4, 180), "rubber", RUBBER, 60.0)                 # 4
    K.add("b2", "кольцо уплотнительное", "428-22-11920", oring(P_(-114.3, 0, 0), IN_, 402.5, 2.45, 3.4, 180), "rubber", RUBBER, 60.0)               # 19
    for a in A_PORT:                                                                                                                          # 2: каналы в стыке 1–3
        K.drill("c1", P_(-249, R_O, a), OUT_, 5.0, 8, 38); K.hole("c3", P_(-212.5, R_O, a), OUT_, [(-1, 16.4), (2.8, 16.4), (2.8, 5.0), (88.5 if a in A_THR else 64.0, 5.0)], 32)
        K.put("b1", "кольцо уплотнительное", "07000-52025", "p25", lambda: oring((0, 0, 0), (0, 0, 1), 14.2, 2.1, 1.4), P_(-211.1, R_O, a), IN_, "rubber", RUBBER, 60.0)
    for a in A_THR:                                                                                                                           # 3: каналы в стыке 3–9
        K.hole("g9", P_(-125, R_O, a), OUT_, [(-1, 12.6), (1.9, 12.6), (1.9, 5.0), (22, 5.0), (25, 0)], 32)
        K.put("b2", "кольцо уплотнительное", "07000-52020", "p20", lambda: oring((0, 0, 0), (0, 0, 1), 11.1, 1.4, 0.95), P_(-124.05, R_O, a), IN_, "rubber", RUBBER, 60.0)
    K.put("b1", "штифт", "569-33-71980", "pin79", lambda: turn((0, 0, 0), (0, 0, 1), [(0, 8), (1, 9), (78, 9), (79, 8)], 28), P_(-157, 329, 0.5), IN_)         # 18
    K.drill("c1", P_(-193, 329, 0.5), IN_, 9.05, -1, 43.5); K.blind("p7", P_(-177.5, 329, 0.5), OUT_, 9.3, -1, 34)
    for a in A_CAGE:                                                                                                                          # 13, 14 + стяжные отверстия к поршню 7
        b = P_(-249, 328, a); K.plug("b1", "07040-12012", "07002-52034", "c1", b, IN_, 20, 14, 30, 11); K.drill("c1", b, OUT_, 8.5, 13, 58); K.blind("p7", P_(-177.5, 328, a), OUT_, 6.05, -1, 24)
    for a in (354, 174):                                                                                                                      # 15, 16: пробки каналов на торце цилиндра 1
        K.plug("b1", "07040-11209", "07002-51223", "c1", P_(-249, R_O, a), IN_, 12, 12, 19, 8)
        K.plug("b1", "07040-10807", "07002-50823", "c3", P_(-180, 452, a), RD(a), 8, 10, 14, 6); K.drill("c3", P_(-180, 452, a), -RD(a), 2.5, 11, 24)      # 9, 10 (место — ОЦЕНКА)
    for a in (33, 72):                                                                                                                        # 19, 20: сверления к камере поршня 7 (место — ОЦЕНКА)
        K.plug("b1", "07040-11409", "07002-51423", "c3", P_(-154, 452, a), RD(a), 14, 12, 22, 9); K.drill("c3", P_(-154, 452, a), -RD(a), 4.0, 13, 50)
    # ------------------------------------------------------------ поршень 7, пружины, поршень 8, уплотнения
    p7 = lathe([(315.0, -177.5), (402.5, -177.5), (404, -176), (404, -175.5), (397, -175.5), (397, -167.5), (404, -167.5), (404, -163.5), (397, -163.5), (397, -154.5), (404, -154.5), (404, -152.5),
                (390.5, -152.5), (390.5, -144), (382.5, -144), (382.5, -131.5), (390.5, -131.5), (390.5, -128.5), (382.5, -128.5), (382.5, -117), (390.5, -117), (390.5, -113), (389.5, -112), (332, -112), (332, -119.5), (315.0, -119.5)])
    for a in A_SPR:                                                                                                                           # 11, 12
        K.hole("p7", P_(-177.5, 361, a), OUT_, [(-1, 23), (50.5, 23)], 40); K.hole("c1", P_(-193, 361, a), IN_, [(-1, 23), (7, 23), (10, 20)], 40)
        K.put("b1", "пружина", "561-34-72230", "spr1", lambda: spring_bm(43, 7.0, 75.9, 7.5, 1), P_(-202.95, 361, a), OUT_, ang=60.0)
        K.put("b1", "пружина", "561-34-72210", "spr2", lambda: spring_bm(27.5, 4.5, 75.9, 10.5, -1), P_(-202.95, 361, a), OUT_, ang=60.0)
    K.add("b1", "поршень", "561-34-72124", K.apply("p7", p7))                                                                                  # 7
    K.add("b1", "поршень", "561-32-71123", lathe([(254.5, -205.5), (270.5, -205.5), (271.5, -204.5), (271.5, -195.5), (265, -195.5), (265, -183.5), (271.5, -183.5), (271.5, -180.5), (265, -180.5), (265, -168.5),
          (271.5, -168.5), (271.5, -158), (284, -158), (284, -154), (276.5, -154), (276.5, -142.5), (284, -142.5), (284, -139), (276.5, -139), (276.5, -127), (284, -127), (284, -119.5), (331, -119.5),
          (331, -104), (254, -104), (254, -125), (238.5, -139.5), (238.5, -188.5)]))                                                            # 8
    for pn, r0, r1, u0, u1, m in (("561-34-71610", 397, 405, -175.4, -167.6, "rubber"), ("561-34-71530", 382.5, 391, -143.8, -131.7, "rubber"), ("561-34-71661", 397.2, 405, -163.3, -154.7, "steel"),
                                  ("561-34-71580", 382.7, 391, -128.3, -117.2, "steel"), ("561-33-71430", 276.5, 284.5, -153.8, -142.7, "rubber"), ("561-33-71440", 265, 272.5, -195.3, -183.7, "rubber"),
                                  ("561-33-71471", 276.7, 284.5, -138.8, -127.2, "steel"), ("561-33-71480", 265.2, 272.5, -180.3, -168.7, "steel")):      # 21, 22, 23, 24, 25, 26, 27, 28
        ring_("b1", "уплотнение" if m == "rubber" else "кольцо", pn, r0, r1, u0, u1, m)
    # ------------------------------------------------------------ рис. 2/3: пакет дисков
    ring_("b2", "демпфер", "561-33-62260", 254.5, 331, -99.5, -91.5)                                                                            # 14
    dsc, hbi = spl(N_GEAR, 334.2, 339.2, 0.56, 0.44), spl(N_HUB, 240.8, 254.3, 0.68, 0.42)
    for j in range(7):
        u = PK0 + PK_T * j
        K.add("b2", "диск", "585-33-21240", plate(dsc, [circ(257)], u, u + PK_D)); K.add("b2", "пластина", "561-33-61230", plate(circ(331), [hbi], u + PK_D, u + PK_D + PK_P))   # 11, 12
    K.add("b2", "диск", "561-32-71260", plate(dsc, [circ(257)], PK0 + 7 * PK_T, -29.0))                                                         # 13
    ring_("b2", "распорка", "569-33-71280", 257, 334, -28.5, -21.2)                                                                             # 10
    # ------------------------------------------------------------ плавающее уплотнение, обойма 5, уплотнение 4
    st_ = [(253.5, -5.5), (257.8, -5.5), (258.2, 8), (261, 14.8), (266, 17.4), (276.5, 18), (276.5, 22.5), (253.5, 22.5)]
    K.add("b2", "уплотнение", "(без номера) Seal", lathe(st_)); K.add("b2", "уплотнение", "(без номера) Seal", lathe([(r, 45.0 - u) for r, u in st_]))                # 1
    for uu in (4.2, 40.8):                                                                                                                    # 2
        K.add("b2", "кольцо уплотнительное", "(без номера) O-ring", oring(P_(uu, 0, 0), IN_, 268, 9.6, 12.7, 180, 20), "rubber", RUBBER, 60.0)
    ret = lathe([(277.8, 22), (285, 22), (290, 36), (290, 74), (330.8, 74), (330.8, 84), (357, 84), (357, 95), (300.5, 95), (300.5, 89.5), (290.5, 89.5), (290.5, 95), (285, 95), (277, 93), (270, 90),
                 (264.5, 85), (259.5, 77), (257, 68), (254.8, 58), (254.8, 54.2), (277.8, 54.2)])                                                                    # 5
    K.add("b2", "кольцо уплотнительное", "568-22-19810", oring(P_(92.25, 0, 0), IN_, 295.5, 3.7, 2.75, 180), "rubber", RUBBER, 60.0)                                 # 6
    for k in range(12):                                                                                                                       # 7, 8
        K.bolt("b2", "01010-61230", "01643-31232", P_(84, 343, 15 + 30 * k), IN_, 12, 30, 3.5, 24, [("ret", 0, 11)], ("hub", 10.5, 44.5))
    K.add("b2", "уплотнение", "428-33-11970", lathe([(320.4, 36), (320.4, 63.5), (313, 63.5), (311, 60), (300, 60), (290.1, 64), (290.1, 57), (298, 54), (298, 48), (290.1, 45), (290.1, 41), (302, 39.5), (312, 36)]), "rubber", RUBBER)   # 4
    # ------------------------------------------------------------ пробки и пластины шестерни 9
    for a in (0, 90, 270, 120):                                                                                                               # 22, 23 (углы, кроме верхней, — ОЦЕНКА)
        b = P_(-20, 383.5, a); _spot(K, "g9", b, RD(a), 15, 383.5 - 380); K.plug("b2", "07040-11209", "07002-51223", "g9", P_(-20, 380, a), RD(a), 12, 12, 19, 8); K.drill("g9", P_(-20, 380, a), -RD(a), 4.0, 13, 50)
    _spot(K, "g9", P_(-20, 383.5, 180), RD(180), 18, 3.5); K.plug("b2", "07040-11612", "07002-51623", "g9", P_(-20, 380, 180), RD(180), 16, 14, 24, 9); K.drill("g9", P_(-20, 380, 180), -RD(180), 5.0, 15, 50)      # 24, 25
    for a in (0, 180):                                                                                                                        # 15, 16; резьбовые отверстия торца
        zc = [pol(350, a + d) for d in (-2.9, 2.9)]; K.blind("g9", P_(35.5, 350, a), IN_, 7.75, -1, 34.5)
        K.add("b2", "пластина", "569-33-71760", plate(rnd([pol(333.5, a - 5), pol(359, a - 5), pol(359, a + 5), pol(333.5, a + 5)], 4), [circ(4.6, 20, c) for c in zc], -104.5, -101.5))
        for d in (-2.9, 2.9):
            K.bolt("b2", "01010-60820", None, P_(-104.5, 350, a + d), IN_, 8, 20, 0.0, 0, [], ("g9", 2.0, 21.0))
    # ------------------------------------------------------------ рис. 3/3
    kit_tank(K); kit_ports(K)
    K.add("b1", "цилиндр", "@cyl_a", K.apply("c1", c1)); K.add("b1", "цилиндр", "@cyl_b", K.apply("c3", c3)); K.add("b2", "шестерня", "@gear", K.apply("g9", g9)); K.add("b2", "обойма", "561-32-71320", K.apply("ret", ret))


def _spot(K, host, b, ax, r, h):
    """Цековка под головку пробки на наклонной или рифлёной поверхности."""
    K.hole(host, b, ax, [(-h, r), (25.0, r)], 32)


def kit_tank(K):
    """Рис. 3/3: прокачка 1–4, указатель износа 5–9, бачок 10–12, переходник 13–15, пробки 16, 17, 21, 22, крышка 18–20, угольник 23–25."""
    for R, a in ((R_O, 33), (283.5, 0)):                                       # стояночный (R 426, 33°) и рабочий (R 283,5, 0°) тормоза
        b = P_(-249, R, a); K.plug("b3", "569-33-72140", "07002-51223", "c1", b, IN_, 12, 12, 19, 16, "штуцер", 3.0)
        K.put("b3", "клапан прокачки", "566-32-11431", "bleed", lambda: _join_bm([turn((0, 0, 0), (0, 0, 1), [(-14, 0), (-10, 2.9), (0.2, 2.9)], 16), turn((0, 0, 0), (0, 0, 1), [(0, 5.8), (8, 5.8)], 6), turn((0, 0, 0), (0, 0, 1), [(7.8, 3.5), (20, 3.5), (22, 2.5)], 16)]), b + IN_ * 0.016, IN_)
        K.put("b3", "колпак", "232-32-11350", "bcap", lambda: _cap(3.6, 6.5, 14, 17), b + IN_ * 0.0245, IN_, "rubber", RUBBER)
    K.drill("c1", P_(-249, 283.5, 0), OUT_, 5.75, 13, 90.0)
    g = P_(-249, 325, 271)                                                    # 5–9: указатель износа, стержень упирается в поршень 7
    K.plug("b3", "569-33-71720", "07002-52434", "c1", g, IN_, 24, 16, 36, 18, "направляющая", 4.8); K.drill("c1", g, OUT_, 4.8, 15, 58)
    K.add("b3", "датчик", "561-32-71742", turn(g, IN_, [(-71.3, 3), (-70.5, 3.8), (29, 3.8), (30, 3)], 20))                                                 # 6
    K.add("b3", "кольцо уплотнительное", "07000-51005", oring(g + IN_ * 0.01925, IN_, 6.0, 1.2, 1.2), "rubber", RUBBER, 60.0)                               # 7
    K.add("b3", "колпак", "569-33-71730", _boolean(turn(g + IN_ * 0.018, IN_, [(0, 17), (26, 17)], 6), [turn(g + IN_ * 0.018, IN_, [(-1, 8), (16, 8), (19, 0)], 24)], 'DIFFERENCE', 'колпак'))   # 8 на торце направляющей
    # бачок 10
    A, Bp, Cp = _tank_poly(0, 0, 0), _tank_poly(14, 15, 6), _tank_poly(16, 40, 14)
    tk = loft([(-324.5, A), (-267, A), (-255, Bp), (-143, Bp), (-116, Cp), (-114.5, _tank_poly(18, 42, 16))])
    lugs = []
    for sg, a in ((1, 143.3), (-1, 216.6)):
        c = [pol(R_EAR, a + d) for d in (-3.55, 3.55)]
        lugs.append(plate(hull([(q, 26.0) for q in c], [(sg * 172, -442), (sg * 150, -500), (sg * 203, -500)]), [], -303.0, -249.0))
        for q in c:
            K.bolt("b3", "01010-62090", "01643-32060", Q_(-303, *q), IN_, 20, 90, 4.0, 37, [("tank", 0, 54)], ("c1", 53.5, 89.5))                         # 11, 12
    _boolean(tk, lugs, 'UNION', 'лапы'); zb, yb = pol(R_O, 189)
    _boolean(tk, [plate(rnd([(zb - 21, -404), (zb + 21, -404), (zb + 24, -472), (zb - 24, -472)], 5), [], -308.0, -252.0)], 'UNION', 'прилив пробки 16')
    _boolean(tk, [turn(Q_(-128, 0, -484.5), OUT_, [(0, 12.5), (18, 12.5)], 32)], 'UNION', 'прилив торца')
    cv = [(u, _cav_poly(t, b)) for u, t, b in ((-326, 0, 0), (-161, 0, 0), (-147, 16, 1), (-130, 19, 10), (-122.5, 25, 19))]
    _boolean(tk, [loft(cv)], 'DIFFERENCE', 'полость')
    K.blind("tank", Q_(-110, 0, -484.5), IN_, 5.75, -1, 34)
    ab = P_(-252, R_O, 189)                                                   # 13–15: переходник бачок — цилиндр 1
    K.hole("tank", ab, IN_, [(-1, 12.6), (10.6, 12.6), (10.6, 5), (43, 5), (46, 0)], 32); K.hole("c1", P_(-249, R_O, 189), OUT_, [(-1, 12.6), (10.6, 12.6), (10.6, 5.4), (12, 5.4)], 32)
    ad = turn(P_(-262.4, R_O, 189), OUT_, [(0, 11.8), (0.7, 12.5), (4, 12.5), (4, 10.2), (7, 10.2), (7, 12.5), (17, 12.5), (17, 10.2), (20, 10.2), (20, 12.5), (23.3, 12.5), (24, 11.8)], 40)
    K.add("b3", "переходник", "569-33-81242", _boolean(ad, [turn(P_(-262.4, R_O, 189), OUT_, [(-1, 6), (25, 6)], 24)], 'DIFFERENCE', 'переходник'))
    for pn, u in (("07002-52034", -256.9), ("07000-52018", -243.9)):
        K.add("b3", "кольцо уплотнительное", pn, oring(P_(u, R_O, 189), IN_, 11.4, 1.17, 1.35), "rubber", RUBBER, 60.0)
    up = Vector((0, 0, 1)); K.plug("b3", "07040-11209", "07002-51223", "tank", Q_(-290, zb, -404), up, 12, 11, 19, 8); K.drill("tank", Q_(-290, zb, -404), -up, 4.0, 12, 80)       # 16, 17
    # крышка 18
    cov = plate(A, [], -331.0, -324.5)
    _boolean(cov, [turn(Q_(-326, 0, y), OUT_, [(0, r), (11.5, r)], 28) for y, r in ((-487, 8.8), (-545, 9.5))], 'UNION', 'бобышки крышки')
    for z, y in TANK_BOLTS:                                                   # 19, 20
        K.bolt("b3", "01010-61035", "01643-31032", Q_(-331, z, y), IN_, 10, 35, 2.5, 21, [("cov", 0, 6.5)], ("tank", 6.0, 36.0))
    K.plug("b3", "07040-11209", "07002-51223", "cov", Q_(-331, 0, -545), IN_, 12, 12, 19, 8)                                                                # 21, 22
    e = Q_(-331, 0, -487); K.drill("cov", e, OUT_, 5.05, -1, 18, 20); vd = Vector(VENT_D); kn = e + IN_ * 0.013
    el = _boolean(turn(e, OUT_, [(-6, 5), (14, 5)], 20), [turn(e, IN_, [(0, 9.2), (19, 9.2)], 6)], 'UNION', 'угольник')
    K.add("b3", "колено", "07834-00617", _boolean(el, [turn(kn, vd, [(0, 5.0), (26, 5.0)], 20)], 'UNION', 'угольник'))                                       # 23
    K.add("b3", "гайка муфты", "07832-00614", tube_r(kn, vd, 16, 32, 5.9, 8.8, 6)); K.add("b3", "муфта", "07831-00612", tube_r(kn, vd, 26.2, 31.8, 3.1, 4.95, 24))    # 24, 25
    K.add("b3", "бачок", "561-32-71921", K.apply("tank", tk)); K.add("b3", "крышка", "561-32-71251", K.apply("cov", cov))


def _cap(ri, ro, d, L):
    """Колпачок вдоль +z: глухое отверстие ri × d, наружный ro × L."""
    bm = bmesh.new(); n = 20; q = [(0, d), (ri, d), (ri, 0), (ro, 0), (ro, L - 2), (ro - 2, L), (0, L)]
    R = [[bm.verts.new(Vector((0, 0, t)) * 1e-3)] if r == 0 else [bm.verts.new(Vector((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), t)) * 1e-3) for k in range(n)] for r, t in q]
    for A, B in zip(R[:-1], R[1:]):
        for k in range(n):
            bm.faces.new(list(dict.fromkeys((A[k % len(A)], A[(k + 1) % n % len(A)], B[(k + 1) % n % len(B)], B[k % len(B)]))))
    return _fix(bm)


def kit_ports(K):
    """На торце цилиндра 1 — рис. 029011 (вид C) и 029012A: регулятор зазора 6 с болтами 7, 8, колено 11 (кольца 12, 13), колено 16 (кольца 17, 18),
    порты охлаждения: кольца 7, болты с шайбами, у правого борта — 4 полуфланца 07371-31465 (у левого фланцы целые, на трубках)."""
    up = Vector((0, 0, 1)); fl, ln = SA_FL * 1e3, SA_L * 1e3; c = P_(U_CF, SA_C, 90)
    q = lambda z, y: (SA_C + z, y)
    sa = plate(rnd([q(-50, -50), q(50, -50), q(50, 50), q(-50, 50)], 12), [], U_CF - fl, U_CF)
    _boolean(sa, [turn(c, IN_, [(fl - 4, 37), (fl + ln - 2, 37), (fl + ln, 35)], 48)], 'UNION', 'регулятор'); _boolean(sa, [turn(c + IN_ * ((fl + 34) * 1e-3), up, [(20, 15), (56, 15)], 28)], 'UNION', 'клапан регулятора')
    for i in (-1, 1):
        for j in (-1, 1):
            K.bolt("pipe", "01010-81245", "01643-31232", Q_(U_CF - fl, SA_C + SA_B * i, SA_B * j), IN_, 12, 45, 2.5, 24, [("sa", 0, fl)], ("c1", fl - 0.5, fl + 25))
    K.drill("c1", P_(U_CF, SA_P, 90), OUT_, 5.75, -1, 90.0)                                                                                                 # порт рабочего тормоза
    for host, (b, L), pn in (("sa", (Vector(P_(U_CF - fl - ln, SA_C, 90)), EL_L[0]), "02782-10422"), ("c1", (Vector(P_(U_CF, R_O, 72)), EL_L[1]), "02782-10423")):
        K.hole(host, b, OUT_, [(-1, 14.4), (2.6, 14.4), (2.6, 9.6), (15, 9.6), (18, 0)], 32); kn = b + IN_ * L
        e = _boolean(turn(b, IN_, [(-13, 8.5), (-12, 9.5), (0.3, 9.5)], 24), [turn(b, IN_, [(0, 15.6), (9, 15.6)], 6)], 'UNION', 'колено'); _boolean(e, [turn(b, IN_, [(8, 8), (L * 1e3 + 8.5, 8)], 24)], 'UNION', 'колено')
        K.add("pipe", "колено", pn, _boolean(e, [turn(kn, up, [(-8.3, 7.5), (30, 7.5)], 24)], 'UNION', 'колено'))
        K.add("pipe", "кольцо уплотнительное", "07002-62034", oring(b - IN_ * 0.0013, IN_, 11.95, 1.35, 1.25), "rubber", RUBBER, 60.0)
        K.add("pipe", "кольцо уплотнительное", "02896-61012", oring(kn + up * 0.031, up, 4.5, 1.0, 1.0, 32, 8), "rubber", RUBBER, 60.0)
    for a, R in CPORT:
        b = P_(U_CF, R, a); rr, tt = RD(a), Vector((0, -math.cos(math.radians(a)), -math.sin(math.radians(a))))
        K.hole("c1", b, OUT_, [(-1, 19), (35, 19)], 40); K.hole("c1", b, OUT_, [(-1, 28), (2.7, 28), (2.7, 23.2), (-1, 23.2)], -40)                          # расточка и кольцевая канавка
        K.drill("c1", P_(-220.5, R, a), -rr, 8.5, 0, R - 252); K.drill("c1", P_(-220.5, 255, a), OUT_, 8.5, 0, 25)                                                 # ход масла внутрь — ОЦЕНКА
        K.add("cool", "кольцо уплотнительное", "07000-B3048", oring(b - IN_ * 0.00135, IN_, 25.6, 1.85, 1.35, 64), "rubber", RUBBER, 60.0)
        for i in (-1, 1):
            for j in (-1, 1):
                p = b + rr * (CP_DR * i * 1e-3) + tt * (CP_DT * j * 1e-3) + IN_ * CP_T
                K.bolt("coolR", "07372-21240", "01643-51232", p, IN_, 12, 40, 2.5, 24); K.bolt("coolL", "07372-21245", "01643-51232", p, IN_, 12, 45, 2.5, 24)
                K.blind("c1", p, OUT_, 6.05, CP_T * 1e3 - 1, 46)
        for i in (-1, 1):                                                     # полуфланцы правого борта: разъём вдоль длинной стороны
            h = bmesh.new(); e = [(0.4, -47), (41.5, -47), (41.5, 47), (0.4, 47)]; e = rnd(e, 12); L = [[h.verts.new(b + rr * (i * x * 1e-3) + tt * (y * 1e-3) + IN_ * t) for x, y in e] for t in (0.0, CP_T)]
            h.faces.new(L[0]); h.faces.new(L[1]); m = len(e)
            for k in range(m):
                h.faces.new((L[0][k], L[0][(k + 1) % m], L[1][(k + 1) % m], L[1][k]))
            bmesh.ops.triangulate(h, faces=[f for f in h.faces if len(f.verts) > 4])
            _boolean(h, [turn(b, IN_, [(-1, 30.5), (8.2, 30.5), (8.2, 25.3), (30, 25.3)], 40)] + [turn(b + rr * (CP_DR * i * 1e-3) + tt * (CP_DT * j * 1e-3), IN_, [(-1, 6.6), (30, 6.6)], 20) for j in (-1, 1)], 'DIFFERENCE', 'полуфланец')
            K.add("coolR", "полуфланец", "07371-31465", h)
    K.add("pipe", "регулятор зазора", "561-43-86160", K.apply("sa", sa))


_KIT = {}


def kit():
    """Все детали правого борта (строятся один раз)."""
    if "k" not in _KIT:
        K = Kit(); kit_hub(K); kit_brake(K); K.add("hub", "ступица", "561-27-71212", _hub_bm(K), "yellow"); _KIT["k"] = K
    return _KIT["k"]


ROT_PN = {("hub", "561-27-71212"), ("hub", "01010-61635"), ("hub", "01643-31645"), ("b2", "561-33-61230"), ("b2", "561-32-71320"), ("b2", "01010-61230"),
          ("b2", "01643-31232"), ("b2", "568-22-19810")}            # вращаются со ступицей — наклон стойки их угол не меняет


def tilt(s):
    """Поворот фланца стойки вокруг оси колеса (рад, + вперёд): продольный наклон шкворня. Всё, что привинчено к фланцу и цапфе, стоит под этим углом."""
    if s not in _KIT:
        import hd785_susp_front as F_, hd785_strut as ST_
        side = "L" if s > 0 else "R"; t = F_._strut_matrix(side, False).to_3x3() @ Vector((s * ST_._SA, 0.0, ST_._CA)); _KIT[s] = math.atan2(-t.y, t.z)
    return _KIT[s]


def _turn_side(s, p, fixed=True, turn180=False):
    """Точка правого борта (Blender) → борт s: левый — зеркально (порты трубок у обоих бортов спереди, рычаги 81311 сзади: рис. 324 / 337, 331 / 343, вид Z);
    turn180 — поворот на 180° вокруг вертикали для ступицы 561-27-71212 (одна и та же деталь на оба борта); fixed — ещё и наклон стойки."""
    x, y, z = (p[0], p[1], p[2]) if s < 0 else (-p[0], -p[1], p[2]) if turn180 else (-p[0], p[1], p[2])
    if fixed:
        c, d = math.cos(tilt(s)), math.sin(tilt(s)); y, z = y * c - z * d, z * c + y * d
    return (x, y, z)


def place(coll, s, M, groups, figs, pn=None):
    """Детали набора на борт s; неподвижные — с наклоном стойки tilt(s)."""
    for g, tag, no, V, F, mat, rho, ang, axis in kit().L:
        if g not in groups:
            continue
        fx = (g, no) not in ROT_PN
        me = bpy.data.meshes.new("tmp"); mir = s > 0 and g != "hub"
        if mir and axis:                                                    # резьба, навивка: сначала отразить деталь в плоскости через её ось — вместе с зеркалом борта выходит поворот
            b0, ax = axis; n = ax.cross(Vector((0.0, 0.0, 1.0)) if abs(ax.z) < 0.9 else Vector((1.0, 0.0, 0.0))).normalized(); V = [Vector(p) - n * (2.0 * (Vector(p) - b0).dot(n)) for p in V]
        me.from_pydata([_turn_side(s, p, fx, g == "hub") for p in V], [], [q[::-1] for q in F] if mir and not axis else F); me.update()
        o = mlib._finish(bpy.data.objects.new("tmp", me), coll, M[mat], 0.0, 2, smooth_angle=ang)
        put(o, tag, pn[no[1:]] if no.startswith("@") else no, figs[g], rho)


# ---------------- то, что стоит на цилиндре 1 и нужно трубкам (hd785_front_pipes): точки в рамке ступицы (x, y, z), м
FACE_U, BR_R = U_CF * 1e-3, 0.4475              # торец цилиндра 1 под крепёж и порты | наружный радиус
EL_L = (0.034, 0.038)                           # вылет колен 11 и 16 от плоскости — ОЦЕНКА
CP_T = 0.016                                    # толщина фланца трубок охлаждения — ОЦЕНКА
VENT_D = (0.0, 0.64, 0.77)                      # направление второго конца угольника 23 (Blender, правый борт): вверх и назад (рис. 324)
FIG_PIPE = {+1: "F4400-029024", -1: "F4400-029011"}
FIG_COOL = {+1: "F4400-029025A", -1: "F4400-029012A"}


def to_side(s, p):
    """Точка/орт правого борта в осях Blender → рамка ступицы борта s (x, y, z)."""
    x, y, z = _turn_side(s, p)
    return Vector((x, z, -y))


def side_ang(s, a):
    """Угол правого борта (градусы) → фактический угол борта s (рад): борта зеркальны, угол тот же; плюс наклон стойки."""
    return math.radians(a) + tilt(s)


def pos(s, u, R, a):
    return (s * u, R * math.cos(a), R * math.sin(a))


def rad_dir(a):
    return (0.0, math.cos(a), math.sin(a))


def tang(a):
    return (0.0, -math.sin(a), math.cos(a))


def vent_dir(s):
    """Направление выхода угольника 23 (к нему — трубка 07822-00608)."""
    return to_side(s, VENT_D).normalized()


def vent_start(s):
    """Точка начала трубки 07822-00608 (торец втулки 07831-00612) в рамке ступицы (x, y, z)."""
    return to_side(s, Q_(-331 - 13, 0, -487)) + vent_dir(s) * 0.032


def elbow_bases(s):
    """Привалочные точки колен: 11 — торец корпуса регулятора, 16 — торец цилиндра 1 (R 426, 72°); вылет колена от плоскости."""
    return [(to_side(s, P_(U_CF - (SA_FL + SA_L) * 1e3, SA_C, 90)), EL_L[0]), (to_side(s, P_(U_CF, R_O, 72)), EL_L[1])]


def port_points(s):
    """Точки стыка трубок с тормозом в рамке ступицы: 'el' — торцы колен 11, 16 (трубки 9, 14 идут вверх, вдоль стойки),
    'cool' — центры портов охлаждения на торце цилиндра 1 (центр, радиальный и касательный орты); болты фланца —
    ±CP_DR мм по радиусу, ±CP_DT мм по касательной (SAE 1½″)."""
    up = to_side(s, (0.0, 0.0, 1.0)); dv = Vector((-s, 0.0, 0.0))
    el = [b + dv * L + up * 0.030 for b, L in elbow_bases(s)]
    cool = []
    for a, R in CPORT:
        q = side_ang(s, a); cool.append((Vector(pos(s, FACE_U, R * 1e-3, q)), Vector(rad_dir(q)), Vector(tang(q))))
    return {"el": el, "cool": cool}


def build_brake(coll, s, M, figs, pn):
    """Тормоз передний — рисунки 1/3…3/3 и то, что из рисунков трубок стоит на цилиндре 1."""
    place(coll, s, M, ("b1", "b2", "b3", "pipe", "cool", "coolR" if s < 0 else "coolL"),
          {"b1": figs[0], "b2": figs[1], "b3": figs[2], "pipe": FIG_PIPE[s], "cool": FIG_COOL[s], "coolR": FIG_COOL[s], "coolL": FIG_COOL[s]}, pn)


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
