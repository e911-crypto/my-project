"""Komatsu HD785-7 — радиатор в сборе 561-03-84301 и его обвязка на раме (партия 1 системы охлаждения машины):
C0110-019001 (рис. 182: опоры 1 / 2, охладители наддувочного воздуха 4, кожух 13, баки 16 / 20, крестовина 17, кронштейны),
C0110-019002 (рис. 183: сердцевины 1…3, уплотнения, подушки, рама 22 с конденсатором 31 и маслоохладителем 25),
C0110-019003A (рис. 184: пьедесталы 1 с подушками, тяги 13 с кронштейнами 12), C0110-019004 (рис. 185: щитки),
C0110-019011 (рис. 192: сетка вентилятора). Облицовка с решёткой M3110 — hd785_grille.py.
Таблица размеров и источники — docs/measure/cooling_C0110.md; константы ссылаются на её строки в квадратных скобках.

Сопряжения: концы верхнего бака и коллектора нижнего бака входят в швеллеры опор и притянуты болтами 18 сквозь стенку;
кожух — болтами 14 к задним полкам опор; охладители — болтами 8 изнутри швеллера сквозь переднюю полку, кронштейн 3,
изолятор 6 в резьбу заднего бака охладителя; лапы опор — на подушках 2 пьедесталов, пьедесталы — болтами 11 в площадки рамы.
Под каждый болт в детали прорезается отверстие (сквозное или резьбовое) — общей булевой операцией на деталь (drill_all).

Оси машины: x — влево (+), y — вверх от грунта, z — вперёд; Blender X = x, Y = −z, Z = y (hd785_frame._bl).
Проба: PYTHONPATH=<scratchpad>/bpy_site python3 tools/blender/hd785_radiator.py -- <файл.blend>
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector
import hd785_frame as F
import hd785_fastener as FST
from hd785_frame import _bl, _circ, _prism_uv, _rev
from hd785_exhaust_pipe import fillet, tube, superell, sweep_solid, circle
from hd785_front_support import rrect, hexa

STEEL, AL, RUB = 7850.0, 2700.0, 1150.0
G1, G2, G3, G4, G11 = "C0110-019001", "C0110-019002", "C0110-019003A", "C0110-019004", "C0110-019011"
EX, EY, EZ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

# ---- ось вентилятора [Сц], кольцо кожуха [«Масштаб»: центр; «Кольцо кожуха»]
YC = 2.133
R_RING, T_RING, Z_COLLAR = 0.8005, 0.004, 4.10
# ---- радиатор [«Радиатор в сборе»]
XP, XS, XA = 0.935, 1.08, 1.16                 # пакет сердцевин, наружная грань опор, наружная грань баков охладителей
WIN = ((1.776, 2.024), (2.490, 2.635))         # окна опор под трубы наддува: нижняя (наклонная) и верхняя трубы ± 12 мм; [М82] сзади —
XWIN = 0.975                                   # полукруглые вырезы у опор на этих высотах, спереди — разрывы щитков (cooling_C0110.md, [Н9])
TW = 0.012                                     # стенка и полки швеллера опор
ZR, ZF = 4.381, 4.641                          # задняя / передняя грани рамы радиатора
YCB, YCT, YUT = 1.445, 2.902, 3.177            # низ / верх пакета сердцевин, верх верхнего бака
YLB, YLT, XL = 0.898, 1.40, 0.66               # нижний бак: низ отстойника, низ коллектора (над наклонным верхом лонжеронов), полуширина
WC, GC, DC = 0.4625, 0.0067, 0.125             # сердцевина: ширина, промежуток, глубина ([И] 445 × 125 + пластины)
ZC0 = 0.5 * (ZR + ZF) - DC / 2                 # сердцевины — по середине глубины рамы
Y_FOOT = 1.386                                 # низ опор; лапа y 1,370…1,386 (снаружи лонжеронов)
# ---- кожух [«Кожух 13»]: задняя плита наклонная; кожух выше и ниже кольца (кольцо y 1,333…2,934)
Y_SB, Y_ST, T_SH = 1.29, 2.96, 0.0032
X_RAIL, Y_SB_R = 0.655, 1.45                   # над лонжеронами (|x| ≥ 0,655) кожух кончается выше их наклонного верха


def rail_top(z):
    """Верх лонжерона спереди (hd785_frame.PORTAL: (3,196; 1,823) → (4,52; 1,345))."""
    return 1.823 + (z - 3.196) * (1.345 - 1.823) / (4.52 - 3.196)


def zbp(y):
    """Задняя грань плиты кожуха по [М82] сбоку: z 4,29 при y 1,44 → 4,154 при y 2,89."""
    return 4.29 - (y - 1.44) * 0.0937


# ---- охладители 561-03-81660 [«Охладитель наддува 561-03-81660»]. 22.12.2026: был выдуман боковой бак x 0,947…1,161 с U-потоком;
# по фото детали [Фп], рис. 182 и [М82] баки — сверху и снизу сердцевины, колена на наружных концах баков, повёрнуты навстречу
ZAC0, ZAC1 = 4.700, 4.776                      # сердцевина (76 мм [И])
XAI, XAC = 0.14, 0.86                          # сердцевина по x (0,72 [И], [Фп])
YA0, YA1 = 1.459, 2.729                        # сердцевина по y (1,27 [И]); середина 2,094 — между осями колен [М82]
ZAT0, ZAT1 = 4.700, 4.8215                     # баки по z (труба колена 4,7085…4,8215)
XAT0, XAT1 = 0.13, 0.87                        # бак по x: торцевая крышка … переход в трубу
HAT0, HAT1 = 0.050, 0.1435                     # высота бака от кромки сердцевины: у внутреннего конца / у колена ([Фп] сужение)
RAE, TAE, ZAE = 0.0515, 0.004, 4.765           # колено: наружный Ø103 — под рукав 566-02-6E141 (наружный Ø113 по komatsu.com, стенка 5 мм):
                                               # 22.12.2026, было Ø113 — по [М82], где на патрубках нарисованы рукава; [Фп] 108 ± 4; стенка ОЦЕНКА
YAE1, YAE0 = 2.816, 1.372                      # оси горизонтальных участков колен (верх / низ)
XAV, RAB, LAS = 1.041, 0.065, 0.13             # ось вертикального патрубка, радиус гиба, конец патрубка от оси горизонтали
XAM = 0.86                                     # бобышки изоляторов — на задней стенке баков у наружного конца (ОЦЕНКА места, рис. 182 стопка
YAM1, YAM0 = 2.736, 1.452                      # 8-9-7-10-5-6). 22.12.2026: были на вертикальных патрубках (там рукав наддува), затем у колен
                                               # внутри швеллера опоры — нижний болт 8 попадал то в лапу опоры (y ≤ 1,386), то в «язык» нижнего
                                               # бака (1,40…1,43): между ними 14 мм. Стало: болт 8 перед сердцевиной (z 4,63…4,64), над коллектором
# ---- рама 22 [«Рама 22»]
ZB0, ZB1, XB = 4.836, 4.862, 0.975
YB0, YB1, YBM = 1.376, 2.776, 1.945
# ---- пьедестал, тяга [«Пьедестал 1», «Тяга 13»]
X_PED, Y_PB, Z_PED = 1.10, 1.237, 4.511          # подушка — снаружи стенки опоры (лапа опоры шире швеллера)
Y_PT = 1.354                                   # верх чашки пьедестала (лапа опоры — на шайбе 5 над подушкой)
X_ROD, Y_ROD = 1.13, 2.33
X_POST = 1.20                                  # внутренняя полка стойки рамы = hd785_frame.POST_XI
Z_LUG, Z_BR12 = 4.52, 4.345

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
    _prism_uv(bm, o, eu, ev, Vector(eu).cross(Vector(ev)).normalized(), poly, t, holes)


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
def core_x(i):
    """Центр сердцевины i (0 — слева, +x)."""
    return XP - WC / 2 - i * (WC + GC)


def core(coll, M, i, pn):
    """Сердцевина: 5 рядов плоских алюминиевых трубок ([М83]); боковые пластины, плиты коллекторов сверху и снизу (входят в
    баки), пакет пластин-рёбер; трубки — рёбрами на передней и задней гранях с шагом 10 мм; спереди вверху — штуцер
    отвода воздуха (вверх, к трубке 17)."""
    xc = core_x(i); bm = bmesh.new(); h = WC / 2
    for s in (1, -1):
        bx(bm, xc + s * (h - 0.004), xc + s * h, YCB, YCT, ZC0, ZC0 + DC)
    bx(bm, xc - h, xc + h, YCB - 0.015, YCB, ZC0 + 0.006, ZC0 + DC - 0.006)
    bx(bm, xc - h, xc + h, YCT, YCT + 0.015, ZC0 + 0.006, ZC0 + DC - 0.006)
    bx(bm, xc - h + 0.004, xc + h - 0.004, YCB, YCT, ZC0 + 0.003, ZC0 + DC - 0.003)
    for k in range(int((WC - 0.012) / 0.010)):
        x = xc - h + 0.006 + 0.010 * (k + 0.5)
        for z0 in (ZC0, ZC0 + DC - 0.003):
            bx(bm, x - 0.0009, x + 0.0009, YCB, YCT, z0, z0 + 0.003)
    P = fillet([Vector((xc, 2.75, ZC0 + DC - 0.004)), Vector((xc, 2.75, 4.61)), Vector((xc, 2.785, 4.61))], 0.015, 8, 0.005)
    tube(bm, P, 0.0095, 0.0065, 20)                                       # штуцер отвода воздуха
    return _o(coll, M, "core@%s@%s" % (pn, G2), bm, "grille", AL * 0.20, False)


def cores(coll, M, T):
    out, CO = [], []
    for i, pn in enumerate(("561-03-81634", "561-03-81654", "561-03-81644", "561-03-81634")):
        CO.append(core(coll, M, i, pn)); out.append(CO[-1])
        for y0, a in ((YCB - 0.015, -1), (YCT + 0.015, 1)):            # кольца 7 на патрубках сердцевины в баках
            bm = bmesh.new(); _rev(bm, Vector((core_x(i), y0, ZC0 + DC / 2)), EY * a, [(0.030, 0.0), (0.036, 0.0), (0.036, 0.006), (0.030, 0.006)], 32)
            out.append(_o(coll, M, "oring@426-03-31220@%s" % G2, bm, "rubber", RUB))
    for k in range(3):                                                    # уплотнения 5 по швам спереди и сзади
        xs = core_x(k) - WC / 2 - GC / 2
        for z0 in (ZC0 - 0.002, ZC0 + DC):
            bm = bmesh.new(); bx(bm, xs - 0.006, xs + 0.006, YCB + 0.01, 2.70, z0, z0 + 0.002)
            out.append(_o(coll, M, "seal@561-03-81171@%s" % G2, bm, "rubber", RUB))
    for s in (1, -1):                                                     # уплотнения 6 по краям пакета (в швеллере опоры)
        bm = bmesh.new(); bx(bm, s * XP, s * (XP + 0.003), YCB + 0.01, YCT - 0.01, ZC0 + 0.01, ZC0 + DC - 0.01)
        out.append(_o(coll, M, "seal@561-03-81180@%s" % G2, bm, "rubber", RUB))
    for y0, y1 in ((YCB - 0.003, YCB), (YCT, YCT + 0.003)):               # прокладки 4 (×2) за пакетом сверху и снизу
        bm = bmesh.new(); bx(bm, -XP + 0.004, XP - 0.004, y0, y1, ZC0 - 0.004, ZC0)
        out.append(_o(coll, M, "packing@561-03-81670@%s" % G2, bm, "rubber", RUB))
    for i in range(4):                                                    # подушки 8: перед плитой нижнего коллектора сердцевины
        xc = core_x(i)
        bm = bmesh.new(); bx(bm, xc - 0.16, xc + 0.16, YCB - 0.015, YCB, ZC0 + DC - 0.006, ZC0 + DC)
        out.append(_o(coll, M, "cushion@561-03-81550@%s" % G2, bm, "rubber", RUB))
    # кронштейны 11 (×8): полка под дном верхнего бака (болты 13 / шайбы 14 вверх), ухо поперёк перед лицом сердцевины;
    # в ухе — подушки-втулки 9 с втулками 10, плиты 12 и болты 15 (M10×60) в резьбу сердцевины ([К] 183 поз. 8…15)
    ZE = ZC0 + DC + 0.0165
    for i in range(4):
        xc = core_x(i)
        for s in (1, -1):
            xb = xc + s * 0.15
            bm = bmesh.new()
            plate(bm, (xb - 0.045, YCT - 0.05, ZE), EX, EY, [(0, 0), (0.09, 0), (0.09, 0.059), (0, 0.059)], 0.006,
                  [_circ(0.045 + dx, 0.025, 0.0147, 24)[::-1] for dx in (-0.022, 0.022)])
            plate(bm, (xb - 0.045, YCT + 0.015, ZE), EX, EZ, [(0, 0), (0.09, 0), (0.09, 0.046), (0, 0.046)], 0.006,
                  [_circ(0.045 + dx, 0.028, 0.0058, 12)[::-1] for dx in (-0.022, 0.022)])
            br = _o(coll, M, "bracket@561-03-81590@%s" % G2, bm, "black", STEEL); out.append(br)
            for dx in (-0.022, 0.022):
                out += bolt(coll, M, G2, "01010-81025", "01643-31032", 0.010, 0.025, Vector((xb + dx, YCT + 0.009, ZE + 0.028)), -EY, into=[T])
                px, py = xb + dx, YCT - 0.025
                bm = bmesh.new(); pipe(bm, (px, py, ZC0 + DC + 0.002), EZ, 0.0145, 0.0072, 0.028)
                out.append(_o(coll, M, "cushion@561-03-81560@%s" % G2, bm, "rubber", RUB))
                bm = bmesh.new(); pipe(bm, (px, py, ZC0 + DC), EZ, 0.0071, 0.0053, 0.030)
                out.append(_o(coll, M, "collar@561-03-81580@%s" % G2, bm, "zinc", STEEL))
                bm = bmesh.new(); FST.ring_washer(bm, Vector((px, py, ZC0 + DC + 0.030)), EZ, 0.0053, 0.017, 0.0025, conv=_bl)
                out.append(_o(coll, M, "plate@207-03-75590@%s" % G2, bm, "zinc", STEEL))
                out += bolt(coll, M, G2, "01010-81060", "", 0.010, 0.060, Vector((px, py, ZC0 + DC + 0.0325)), EZ, into=[CO[i]])
    # отвод воздуха из сердцевин: трубка 17 (561-03-81540) с фланцем и прокладкой 16 под дном верхнего бака (болты 18 / шайбы 19,
    # M10×25 ×2), рукав 20 (561-03-81530) к штуцеру сердцевины, хомуты 21 (07299-00070) — по два на каждом конце рукава
    for i in range(4):
        xc = core_x(i)
        bm = bmesh.new(); FST.ring_washer(bm, Vector((xc, YCT + 0.015, 4.61)), -EY, 0.0065, 0.022, 0.0015, conv=_bl)
        out.append(_o(coll, M, "gasket@426-03-37380@%s" % G2, bm, "rubber", RUB))
        bm = bmesh.new()
        plate(bm, (xc - 0.035, YCT + 0.0135, 4.61 - 0.016), EX, EZ, [(0, 0), (0.07, 0), (0.07, 0.032), (0, 0.032)], 0.006,
              [_circ(0.035 + dx, 0.016, 0.0055, 12)[::-1] for dx in (-0.024, 0.024)] + [_circ(0.035, 0.016, 0.0065, 16)[::-1]])
        pipe(bm, (xc, YCT + 0.0075, 4.61), -EY, 0.0095, 0.0065, 0.07)
        t17 = _o(coll, M, "tube@561-03-81540@%s" % G2, bm, "steel_light", STEEL); out.append(t17)
        for dx in (-0.024, 0.024):
            out += bolt(coll, M, G2, "01010-81025", "01643-31032", 0.010, 0.025, Vector((xc + dx, YCT + 0.0075, 4.61)), -EY, thru=[t17], into=[T])
        bm = bmesh.new(); pipe(bm, (xc, 2.775, 4.61), EY, 0.0135, 0.0095, YCT + 0.0075 - 0.07 - 2.775 + 0.035)
        out.append(_o(coll, M, "hose@561-03-81530@%s" % G2, bm, "hose", RUB))
        for y in (2.781, 2.793, 2.828, 2.840):
            bm = bmesh.new(); _rev(bm, Vector((xc, y - 0.004, 4.61)), EY, [(0.0136, 0), (0.0152, 0), (0.0152, 0.008), (0.0136, 0.008)], 24)
            bx(bm, xc + 0.012, xc + 0.022, y - 0.004, y + 0.004, 4.605, 4.615)
            out.append(_o(coll, M, "clamp@07299-00070@%s" % G2, bm, "zinc", STEEL))
    return out


# ================================================================ 019001: опоры, баки, кожух
def supports(coll, M):
    """Опоры 1 (561-03-81121, слева) и 2 (561-03-81131, справа): швеллер (стенка снаружи, полки вперёд-назад), внизу лапа
    наружу до 1,13 — на подушке пьедестала, сбоку на высоте тяги — ухо с отверстием под втулку 7."""
    out = {}
    for s, pn in ((1, "561-03-81121"), (-1, "561-03-81131")):
        bm = bmesh.new()
        ys = [Y_FOOT] + [y for w in WIN for y in w] + [YUT]                  # окна под трубы наддува (hd785_chargeair): стенка и полки
        for y0, y1 in zip(ys[0::2], ys[1::2]):                              # снаружи x XWIN вырезаны на высоте труб
            bx(bm, s * (XS - TW), s * XS, y0, y1, ZR, ZF)
            for z0 in (ZR, ZF - TW):
                bx(bm, s * XWIN, s * (XS - TW), y0, y1, z0, z0 + TW)
        for z0 in (ZR, ZF - TW):
            bx(bm, s * XP, s * XWIN, Y_FOOT, YUT, z0, z0 + TW)
        bx(bm, s * XP, s * 1.13, Y_FOOT - 0.016, Y_FOOT, ZR, ZF)
        lug = [(XS - 0.004, -0.05), (XS + 0.07, -0.05), (XS + 0.095, -0.025), (XS + 0.095, 0.025), (XS + 0.07, 0.05), (XS - 0.004, 0.05)]
        lug = [(s * u, Y_ROD + v) for u, v in lug]
        plate(bm, (0, 0, Z_LUG), EX, EY, lug if s > 0 else lug[::-1], 0.016, [_circ(s * X_ROD, Y_ROD, 0.020, 24)[::-1]])
        out[s] = _o(coll, M, "support@%s@%s" % (pn, G1), bm, "black", STEEL)
    return out


def upper_tank(coll, M, SUP):
    """Верхний бак 561-03-81110: коробка y 2,917…3,06 с концами-«языками» в швеллерах опор, входы A на задней стенке,
    горловины; на задней стенке — карманы-овалы ([М82] сзади; глухие — бак с жидкостью, ОЦЕНКА). Над баком — кронштейн 27
    (561-03-81622): швеллер полками вниз, в крыше — окна-овалы и круглое окно горловины ([М82] сверху), лапы полок — к крыше
    бака болтами 28 (M12×25 ×18), концевые плиты — в швеллерах опор болтами 30 (M10×25 ×10). Пробки 23 — на горловинах."""
    YT = 3.06
    bm = bmesh.new()
    bx(bm, -XP, XP, YCT + 0.015, YT, ZR, ZF)
    for s in (1, -1):
        bx(bm, s * XP, s * (XS - TW - 0.002), YCT + 0.015, YT - 0.004, ZR + TW + 0.002, ZF - TW - 0.002)
    for x in (0.61, -0.608):                                               # входы A от двигателя
        pipe(bm, (x, 2.997, ZR + 0.004), -EZ, 0.0335, 0.0285, 0.064)
        _rev(bm, Vector((x, 2.997, ZR - 0.052)), -EZ, [(0.0285, 0), (0.037, 0), (0.037, 0.006), (0.0285, 0.006)], 32)
    for x in (0.215, -0.152):                                              # горловины сквозь окна кронштейна 27
        pipe(bm, (x, YT - 0.004, 4.511), EY, 0.032, 0.026, YUT - YT + 0.045)
    o = _o(coll, M, "tank_upper@561-03-81110@%s" % G1, bm, "black", STEEL * 0.12)
    cut = bmesh.new()
    for xc, L in ((0.796, 0.226), (0.156, 0.26), (-0.178, 0.27), (-0.472, 0.226)):
        _prism_uv(cut, (0, 0, ZR - 0.01), EX, EY, EZ, [(xc + u, 2.99 + v) for u, v in superell(L / 2, 0.055, 2.6, 32)], 0.035)
    _cut(o, cut)
    out = [o]
    bm = bmesh.new()
    roof_h = [[(xc + u, 4.511 + v) for u, v in superell(L / 2, 0.072, 2.6, 32)][::-1] for xc, L in ((-0.678, 0.33), (-0.152, 0.27), (0.68, 0.33))]
    roof_h.append(_circ(0.215, 4.511, 0.0735, 32)[::-1])
    F._prism_xz(bm, [(-XP, ZR), (XP, ZR), (XP, ZF), (-XP, ZF)], YUT - 0.012, YUT, roof_h)
    for z0, z1 in ((ZR, ZR + 0.010), (ZF - 0.010, ZF)):
        bx(bm, -XP, XP, YT, YUT - 0.012, z0, z1)
    for z0, z1 in ((ZR + 0.010, ZR + 0.050), (ZF - 0.050, ZF - 0.010)):
        bx(bm, -XP, XP, YT, YT + 0.008, z0, z1)
    for s in (1, -1):                                                      # концевые плиты в швеллерах опор + связи к стенкам
        bx(bm, s * (XS - TW - 0.012), s * (XS - TW - 0.002), YT, YUT, ZR + TW + 0.002, ZF - TW - 0.002)
        for z0 in (ZR + TW + 0.002, ZF - TW - 0.012):
            bx(bm, s * XP, s * (XS - TW - 0.012), YT, YUT, z0, z0 + 0.010)
    b27 = _o(coll, M, "bracket@561-03-81622@%s" % G1, bm, "black", STEEL)
    out.append(b27)
    for x in (0.215, -0.152):                                              # пробки 23 (17A-03-42990)
        yc = YUT + 0.041
        bm = bmesh.new()
        _rev(bm, Vector((x, yc, 4.511)), EY, [(0.0001, 0.0), (0.042, 0.0), (0.045, 0.008), (0.045, 0.026), (0.040, 0.034), (0.0001, 0.034)], 48)
        bx(bm, x - 0.035, x + 0.035, yc + 0.033, yc + 0.048, 4.506, 4.516)
        out.append(_o(coll, M, "cap@17A-03-42990@%s" % G1, bm, "black", STEEL))
    for k in range(9):                                                     # болты 28 / шайбы 29
        x = -0.85 + 0.2125 * k
        for z in (ZR + 0.030, ZF - 0.030):
            out += bolt(coll, M, G1, "01010-81225", "01643-31232", 0.012, 0.025, Vector((x, YT + 0.008, z)), EY, thru=[b27], into=[o])
    for s in (1, -1):                                                      # болты 30 / шайбы 31
        for y, z in ((3.09, 4.44), (3.09, 4.58), (3.14, 4.44), (3.14, 4.58), (3.115, 4.511)):
            out += bolt(coll, M, G1, "01010-81025", "01643-31032", 0.010, 0.025, Vector((s * XS, y, z)), EX * s, thru=[SUP[s]], into=[b27])
    return out


def lower_tank(coll, M):
    """Нижний бак 561-03-81310: коллектор во всю ширину пакета y 1,40…1,43 (концы-«языки» в швеллерах опор; дно — над
    наклонным верхом лонжеронов) + отстойник между лонжеронами (внутри — маслоохладитель гидротрансформатора и тормозов
    PTO-LS [М83]); порты E, F, G и D ([М82] сзади; D перенесён на отстойник — на чертеже он над лонжероном, ОЦЕНКА); пробки 21
    с кольцами 22 снизу. Кронштейн 24 (561-03-85190) под передней кромкой отстойника — болты 25 / шайбы 26 (M12×30 ×4)."""
    bm = bmesh.new()
    bx(bm, -XP, XP, YLT, YCB - 0.015, ZR, ZF)
    for s in (1, -1):
        bx(bm, s * XP, s * (XS - TW - 0.002), YLT, YCB - 0.015, ZR + TW + 0.002, ZF - TW - 0.002)
    F._prism_zy(bm, [(ZR, YLT), (ZR, YLB + 0.05), (ZR + 0.05, YLB), (ZF - 0.05, YLB), (ZF, YLB + 0.05), (ZF, YLT)], -XL, XL)
    for s in (1, -1):
        bx(bm, s * 0.57, s * 0.655, 0.95, 1.25, ZR - 0.05, ZR + 0.01)
    bx(bm, -0.05, 0.05, 1.18, 1.28, ZR - 0.015, ZR + 0.01)
    for p, r, L in (((0.6125, 1.11, ZR - 0.05), 0.024, 0.05), ((-0.6125, 1.11, ZR - 0.05), 0.024, 0.05), ((0.0, 1.23, ZR - 0.015), 0.026, 0.05),
                    ((-0.49, 0.995, ZR + 0.004), 0.034, 0.08), ((0.55, 1.33, ZR + 0.004), 0.017, 0.06)):
        pipe(bm, p, -EZ, r, r - 0.005, L)
        _rev(bm, Vector(p) - EZ * (L - 0.012), -EZ, [(r - 0.005, 0), (r + 0.005, 0), (r + 0.005, 0.006), (r - 0.005, 0.006)], 32)
    o = _o(coll, M, "tank_lower@561-03-81310@%s" % G1, bm, "black", STEEL * 0.09)
    out = [o]
    for x in (-0.30, 0.0, 0.30):
        bm = bmesh.new(); FST.hex_plug(bm, Vector((x, YLB + 0.0096, 4.511)), -EY, 0.009, 0.016, conv=_bl)
        out.append(_o(coll, M, "plug@07040-11007@%s" % G1, bm, "zinc", STEEL))
        bm = bmesh.new(); FST.ring_washer(bm, Vector((x, YLB - 0.0005, 4.511)), -EY, 0.0068, 0.0125, 0.0005, conv=_bl)
        out.append(_o(coll, M, "oring@07002-21023@%s" % G1, bm, "rubber", RUB))
        hole(o, (x, YLB - 0.001, 4.511), EY, 0.0062, 0.014)
    bm = bmesh.new()
    bx(bm, -0.50, 0.50, YLB - 0.008, YLB, 4.57, ZF - 0.02)
    bx(bm, -0.50, 0.50, YLB - 0.07, YLB - 0.008, ZF - 0.028, ZF - 0.02)
    b24 = _o(coll, M, "bracket@561-03-85190@%s" % G1, bm, "black", STEEL); out.append(b24)
    for x in (-0.42, -0.14, 0.14, 0.42):
        out += bolt(coll, M, G1, "01010-81230", "01643-31232", 0.012, 0.030, Vector((x, YLB - 0.008, 4.595)), -EY, thru=[b24], into=[o])
    return out


def _shroud_outline():
    """Контур кожуха (x, y): над лонжеронами (|x| ≥ X_RAIL) низ — Y_SB_R, между ними — Y_SB."""
    return [(-XP, Y_SB_R), (-X_RAIL, Y_SB_R), (-X_RAIL, Y_SB), (X_RAIL, Y_SB), (X_RAIL, Y_SB_R), (XP, Y_SB_R), (XP, Y_ST), (-XP, Y_ST)]


def shroud(coll, M):
    """Кожух 561-03-81411: задняя плита наклонная по [М82] (5,35°), отверстие Ø1601 и обечайка соосно вентилятору (зазор
    20 мм [М1681]); над лонжеронами — вырез (кольцо там не ниже y 1,70); боковые стенки — до задней грани рамы радиатора;
    по заднему краю обечайки — отбортовка; фланцы к задним полкам опор и полосы к бакам — под болты 18 / 14."""
    from mathutils.geometry import tessellate_polygon
    bm = bmesh.new(); N = 96
    outer = _shroud_outline()
    ang = [2 * math.pi * k / N for k in range(N)]
    rings = [outer, [(R_RING * math.cos(t), YC + R_RING * math.sin(t)) for t in ang][::-1]]
    pts = [p for r in rings for p in r]
    tris = tessellate_polygon([[Vector((p[0], p[1], 0.0)) for p in r] for r in rings])
    va = [bm.verts.new(_bl((x, y, zbp(y)))) for x, y in pts]
    vb = [bm.verts.new(_bl((x, y, zbp(y) + T_SH))) for x, y in pts]
    for t in tris:
        bm.faces.new([va[i] for i in t[::-1]]); bm.faces.new([vb[i] for i in t])
    off = 0
    for r in rings:
        n = len(r)
        for k in range(n):
            i, j = off + k, off + (k + 1) % n
            bm.faces.new((va[i], va[j], vb[j], vb[i]))
        off += n

    def loop(r, z_of):
        return [bm.verts.new(_bl((r * math.cos(t), YC + r * math.sin(t), z_of(t)))) for t in ang]
    zp = lambda t: zbp(YC + R_RING * math.sin(t)) + 0.0008
    L = [loop(R_RING + T_RING, zp), loop(R_RING + T_RING, lambda t: Z_COLLAR + 0.03), loop(R_RING + 0.030, lambda t: Z_COLLAR),
         loop(R_RING + 0.030, lambda t: Z_COLLAR - 0.004), loop(R_RING + T_RING - 0.002, lambda t: Z_COLLAR - 0.004),
         loop(R_RING, lambda t: Z_COLLAR + 0.004), loop(R_RING, zp)]
    for a, b in zip(L, L[1:] + L[:1]):
        for k in range(N):
            k2 = (k + 1) % N
            bm.faces.new((a[k], a[k2], b[k2], b[k]))
    for s in (1, -1):                                                     # боковые стенки
        F._prism_zy(bm, [(zbp(Y_SB_R) + T_SH, Y_SB_R), (ZR, Y_SB_R), (ZR, Y_ST), (zbp(Y_ST) + T_SH, Y_ST)], *sorted((s * (XP - T_SH), s * XP)))
    F._prism_xz(bm, [(-XP + T_SH, zbp(Y_ST) + T_SH), (XP - T_SH, zbp(Y_ST) + T_SH), (XP - T_SH, ZR), (-XP + T_SH, ZR)], Y_ST - T_SH, Y_ST)
    F._prism_xz(bm, [(-X_RAIL, zbp(Y_SB) + T_SH), (X_RAIL, zbp(Y_SB) + T_SH), (X_RAIL, ZR), (-X_RAIL, ZR)], Y_SB, Y_SB + T_SH)
    for s in (1, -1):                                                     # низ над лонжеронами и стенки выреза
        F._prism_xz(bm, [(s * X_RAIL, zbp(Y_SB_R) + T_SH), (s * (XP - T_SH), zbp(Y_SB_R) + T_SH), (s * (XP - T_SH), ZR), (s * X_RAIL, ZR)][::s],
                    Y_SB_R, Y_SB_R + T_SH)
        F._prism_zy(bm, [(zbp(Y_SB) + T_SH, Y_SB), (ZR, Y_SB), (ZR, Y_SB_R), (zbp(Y_SB_R) + T_SH, Y_SB_R)], *sorted((s * (X_RAIL - T_SH), s * X_RAIL)))
        for y0, y1 in ((1.55, WIN[0][0]), (WIN[0][1], WIN[1][0]), (WIN[1][1], 2.88)):   # фланцы к задним полкам опор (разрывы — окна труб)
            bx(bm, s * XP, s * 1.065, y0, y1, ZR - 0.004, ZR)
    bx(bm, -XP + T_SH, XP - T_SH, YCT + 0.015, Y_ST, ZR - 0.004, ZR)    # полоса к верхнему баку
    _prism_uv(bm, (0, 0, ZR - 0.004), EX, EY, EZ, [(-X_RAIL + T_SH, Y_SB + T_SH), (X_RAIL - T_SH, Y_SB + T_SH), (X_RAIL - T_SH, YCB - 0.015),
                                                     (-X_RAIL + T_SH, YCB - 0.015)], 0.004, [_circ(0.55, 1.33, 0.024, 24)[::-1]])
    return [_o(coll, M, "shroud@561-03-81411@%s" % G1, bm, "black", STEEL)]


def cross_stay(coll, M):
    """Крестовина 561-03-81450: две полосы 60 × 8 по диагоналям кожуха (38° — [М82] сзади), одна за другой, с накладкой
    0,17 в центре; между вентилятором (перед z 4,287) и рамой радиатора; концы — лапами к боковым стенкам кожуха (приварены)."""
    bm = bmesh.new(); z0 = 4.330
    y0, y1 = Y_SB_R + 0.02, Y_ST - 0.02
    yc = 0.5 * (y0 + y1)
    for k, sgn in enumerate((1, -1)):
        a = Vector((XP - T_SH - 0.012, sgn * (y1 - y0 - 0.06) / 2, 0.0)); Lh = a.length; d = a.normalized(); n = Vector((-d.y, d.x, 0.0))
        p0 = Vector((0.0, yc, z0 + 0.008 * k)) - d * Lh
        _prism_uv(bm, p0, d, n, EZ, [(0, -0.03), (2 * Lh, -0.03), (2 * Lh, 0.03), (0, 0.03)], 0.008)
    bx(bm, -0.085, 0.085, yc - 0.085, yc + 0.085, z0 + 0.016, z0 + 0.024)
    for s in (1, -1):
        for y in (y0 + 0.03, y1 - 0.03):
            bx(bm, s * (XP - T_SH), s * (XP - T_SH - 0.012), y - 0.05, y + 0.05, z0 - 0.01, z0 + 0.03)
    return [_o(coll, M, "stay_cross@561-03-81450@%s" % G1, bm, "black", STEEL)]


# ================================================================ охладители 4 (561-03-81660 ×2)
def _ac_map(s, top):
    """Узел охладителя строится для правого (+x) верхнего бака; низ — зеркально относительно середины сердцевины по y."""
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
    """Сечение бака (y, z — местные для верхнего бака): центр, полуразмеры, показатель суперэллипса."""
    h = HAT0 + (x - XAT0) / (XAT1 - XAT0) * (HAT1 - HAT0)
    y0, y1 = YA1 - 0.004, YA1 + h
    return 0.5 * (y0 + y1), 0.5 * (ZAT0 + ZAT1), 0.5 * (y1 - y0), 0.5 * (ZAT1 - ZAT0), 5.0


def aftercooler(coll, M, s):
    """Охладитель наддува 561-03-81660 ([«Охладитель наддува 561-03-81660»]: фото детали [Фп], рис. 182, [М82]): сердцевина
    0,72 × 1,27 × 0,076 (плоские трубки — рёбрами вдоль y через 16 мм спереди и сзади, боковые пластины); литые баки сверху и
    снизу вдоль x — сужаются к внутреннему концу (высота 0,05 → 0,1435); на наружном конце бак переходит в трубу Ø113, она идёт
    наружу и поворачивает навстречу второму колену (верхнее — вниз, нижнее — вверх); патрубок под рукав с пояском. Бобышки:
    сзади патрубков — под болты 8 изоляторов, на верху верхнего бака — болт 11 кронштейна 10, спереди нижнего бака — болты 23
    рамы 22. Полость баков не построена (ОЦЕНКА — см. таблицу)."""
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
            st.append((XAT1 + 0.03 * t, (yc0 + (YAE1 - yc0) * t, zc0 + (ZAE - zc0) * t, ay0 + (RAE - ay0) * t,
                                         az0 + (RAE - az0) * t, p0 + (2.0 - p0) * t)))
        _skin(bm, [[bm.verts.new(_bl(mp(x, yc + v, zc + u))) for u, v in superell(az, ay, p, 48)] for x, (yc, zc, ay, az, p) in st])
        P = fillet([Vector((XAT1 + 0.025, YAE1, ZAE)), Vector((XAV, YAE1, ZAE)), Vector((XAV, YAE1 - LAS, ZAE))], RAB, 14, 0.01)
        tube(bm, [mp(*p) for p in P], RAE, RAE - TAE, 36)
        d = mp(0.0, -1.0, 0.0) - mp(0.0, 0.0, 0.0)                         # поясок под хомут рукава
        _rev(bm, mp(XAV, YAE1 - LAS + 0.022, ZAE), d, [(RAE - TAE, 0.0), (RAE + 0.003, 0.002), (RAE + 0.003, 0.006), (RAE - TAE, 0.008)], 36)
        cyl(bm, mp(XAM, YAM1, 4.665), EZ, 0.016, ZAT0 + 0.012 - 4.665, 24)    # бобышка изолятора на задней стенке бака (входит в бак на 12 мм)
        if top:
            cyl(bm, mp(0.175, 2.775, ZAT0 + 0.5 * (ZAT1 - ZAT0)), EY, 0.015, 0.025, 24)   # бобышка болта 11 (верх бака до y 2,800)
        else:
            for x in (0.45, 0.75):                                          # бобышки болтов 23 рамы 22 (до задней грани её полки)
                cyl(bm, mp(x, (YA0 + YA1) - 1.405, 4.81), EZ, 0.013, 0.046, 24)
    return [_o(coll, M, "aftercooler@561-03-81660@%s" % G1, bm, "steel_light", AL * 0.20, False)]


def aftercooler_mounts(coll, M, SUP, AC, UT):
    """Кронштейн 3 (561-03-81610) на передней полке опоры (болты 18 ×2), изолятор 6 с проставкой 5 между кронштейном и
    бобышкой сзади патрубка охладителя; болт 8 (M12×80) изнутри швеллера с шайбами 7 и 9 — в резьбу бобышки (по 2 на
    охладитель: у верхнего и у нижнего патрубка). Кронштейн 10 (561-03-81922): полка над верхним баком (болт 11 вниз в бобышку),
    стенка к верхнему баку радиатора (болты 11 ×2), отгиб под верхний уголок рамы 22 (её болт 23)."""
    out = []
    XB = 0.955                                                              # болты 18 — в переднюю полку опоры (x 0,935…0,975)
    for s in (1, -1):
        for y, dys in ((YAM1, (-0.018, -0.068)), (YAM0, (0.018, 0.068))):     # болты 18 — мимо «языка» нижнего бака (y ≤ 1,43) и окна (≥ 2,635)
            p = Vector((s * XAM, y, ZF))
            ya, yb = min(-0.03, min(dys) - 0.015), max(0.03, max(dys) + 0.015)
            bm = bmesh.new()                                                # консоль от полки опоры к бобышке бака (x 0,84…0,975)
            xa, xb = sorted((s * (XAM - 0.02), s * (XB + 0.02)))                   # лист в осях машины (нормаль EX × EY = +z — вперёд)
            plate(bm, Vector((0.0, y + ya, ZF)), EX, EY, rrect(0.5 * (xa + xb), 0.5 * (yb - ya), xb - xa, yb - ya, 0.010), 0.010,
                  [_circ(s * XAM, -ya, 0.0068, 16)[::-1]] + [_circ(s * XB, dy - ya, 0.0068, 16)[::-1] for dy in dys])
            br = _o(coll, M, "bracket@561-03-81610@%s" % G1, bm, "black", STEEL); out.append(br)
            for dy in dys:
                out += bolt(coll, M, G1, "01010-81230", "01643-31232", 0.012, 0.030, Vector((s * XB, y + dy, ZF + 0.010)), EZ, thru=[br], into=[SUP[s]])
            bm = bmesh.new(); pipe(bm, p + EZ * 0.010, EZ, 0.0105, 0.0065, 0.014)
            out.append(_o(coll, M, "spacer@21N-03-37960@%s" % G1, bm, "zinc", STEEL))
            bm = bmesh.new(); pipe(bm, p + EZ * 0.010, EZ, 0.024, 0.0106, 0.014)
            out.append(_o(coll, M, "isolator@198-03-22290@%s" % G1, bm, "rubber", RUB))
            q = Vector((s * XAM, y, ZF))                                     # болт 8 — сзади консоли, перед сердцевиной (её перед z 4,620)
            out.append(washer(coll, M, G1, "175-54-34170", 0.012, q, -EZ, 0.004, 0.019))
            out += bolt(coll, M, G1, "01010-81280", "01643-31232", 0.012, 0.080, q - EZ * 0.004, -EZ, into=[AC[s]])
    B10 = {}
    YTB = 2.800                                                             # верх бобышки верхнего бака
    for s in (1, -1):
        bm = bmesh.new()
        bx(bm, s * 0.10, s * 0.25, YTB, YTB + 0.008, ZF, 4.856)
        bx(bm, s * 0.10, s * 0.25, YTB + 0.008, 3.04, ZF, ZF + 0.008)
        bx(bm, s * 0.10, s * 0.25, 2.738, YTB, 4.848, 4.856)
        br = _o(coll, M, "bracket@561-03-81922@%s" % G1, bm, "black", STEEL); out.append(br); B10[s] = br
        xm = s * 0.175
        out += bolt(coll, M, G1, "01010-81230", "01643-31232", 0.012, 0.030, Vector((xm, YTB + 0.008, ZAT0 + 0.5 * (ZAT1 - ZAT0))), EY,
                    thru=[br], into=[AC[s]])
        for y in (2.95, 3.01):
            out += bolt(coll, M, G1, "01010-81230", "01643-31232", 0.012, 0.030, Vector((xm, y, ZF + 0.008)), EZ, thru=[br], into=[UT])
    return out, B10


# ================================================================ рама 22, конденсатор 31, маслоохладитель 25
def _angle(bm, x0, x1, y0, y1, edge, t=0.006):
    """Уголок рамы 22: лицевая полка (z ZB1 − t…ZB1) и полка назад до ZB0 вдоль кромки edge ('x0', 'x1', 'y0', 'y1')."""
    bx(bm, x0, x1, y0, y1, ZB1 - t, ZB1)
    if edge == "y0":
        bx(bm, x0, x1, y0, y0 + t, ZB0, ZB1 - t)
    elif edge == "y1":
        bx(bm, x0, x1, y1 - t, y1, ZB0, ZB1 - t)
    elif edge == "x0":
        bx(bm, x0, x0 + t, y0, y1, ZB0, ZB1 - t)
    else:
        bx(bm, x1 - t, x1, y0, y1, ZB0, ZB1 - t)


def front_frame(coll, M, AC, B10):
    """Рама 561-03-85510: уголки 45 × 26 × 6 по контуру, горизонталь y 1,945, вертикаль вверху по середине, внизу — две стойки
    по бокам маслоохладителя ([М82] спереди: 2 окна сверху, 3 снизу; [М1679] CPH13060). Болты 23 / шайбы 24 (M12×30 ×6):
    внизу — сквозь лицевую полку нижнего уголка в бобышки нижних баков охладителей (по 2), вверху — в отгибы кронштейнов 10.
    22.12.2026: были сплошные брусья 45 × 26 (болт 30 мм не доставал до резьбы) и выдуманные лапы к опорам — они проходили
    сквозь нижние колена охладителей."""
    bm = bmesh.new(); w = 0.045
    _angle(bm, -XB, XB, YB1 - w, YB1, "y0")
    _angle(bm, -XB, XB, YB0, YB0 + w, "y0")
    _angle(bm, -XB, XB, YBM - w / 2, YBM + w / 2, "y0")
    for s in (1, -1):
        _angle(bm, *sorted((s * XB, s * (XB - w))), YB0 + w, YB1 - w, "x1" if s > 0 else "x0")
    _angle(bm, 0.01, 0.055, YBM + w / 2, YB1 - w, "x0")
    for x in (-0.395, 0.18):                                              # стойки у маслоохладителя (22.12.2026: были зеркально)
        _angle(bm, x - w / 2, x + w / 2, YB0 + w, YBM - w / 2, "x0")
    fr = _o(coll, M, "frame@561-03-85510@%s" % G2, bm, "black", STEEL)
    out = [fr]
    for s in (1, -1):
        for x in (0.45, 0.75):
            out += bolt(coll, M, G2, "01010-81230", "01643-31232", 0.012, 0.030, Vector((s * x, 1.405, ZB1)), EZ, thru=[fr], into=[AC[s]])
        out += bolt(coll, M, G2, "01010-81230", "01643-31232", 0.012, 0.030, Vector((s * 0.175, YB1 - 0.022, ZB1)), EZ, thru=[fr], into=[B10[s]])
        weld_nut(B10[s], (s * 0.175, YB1 - 0.022, 4.848), -EZ, 0.012)
    return out


def hx_bm(x0, x1, y0, y1, z0, z1, tank):
    """Теплообменник: пакет с горизонтальными трубками спереди, боковые баки слева и справа."""
    bm = bmesh.new()
    bx(bm, x0 + tank, x1 - tank, y0, y1, z0 + 0.002, z1 - 0.002)
    for k in range(int((y1 - y0 - 0.01) / 0.009)):
        y = y0 + 0.005 + 0.009 * (k + 0.5)
        bx(bm, x0 + tank, x1 - tank, y - 0.001, y + 0.001, z1 - 0.002, z1)
    for xa, xb in ((x0, x0 + tank), (x1 - tank, x1)):
        F._prism_xz(bm, [(0.5 * (xa + xb) + u, 0.5 * (z0 + z1) + v) for u, v in superell(0.5 * (xb - xa), 0.5 * (z1 - z0), 4.0, 24)], y0 - 0.01, y1 + 0.01)
    return bm


def hx_unit(coll, M, name, pn, fig, x0, x1, y0, y1, z0, z1, tank, mat="grille"):
    return _o(coll, M, "%s@%s@%s" % (name, pn, fig), hx_bm(x0, x1, y0, y1, z0, z1, tank), mat, AL * 0.4, False)


def condenser_cooler(coll, M, FR):
    """Конденсатор кондиционера 56E-07-21133 — в верхнем окне рамы 22 слева по ходу (+x), маслоохладитель 561-03-81280 — внизу
    у середины. 22.12.2026: оба стояли зеркально — [М82] вид спереди (правая сторона листа = левый борт машины): конденсатор
    справа на листе, маслоохладитель 550…790 пкс = x −0,36…+0,18; на фото заказчика 1_front конденсатор виден за решёткой справа.
    Крепление конденсатора — боковые скобы-«П» (вид спереди [М82]: 720…775 и 1065…1125 пкс) к средней стойке рамы 22 и к её
    боковому уголку, болты 32 / шайбы 33 (M8×20 ×4) — по 2 на скобу (было: болты сквозь баки «в раму», где рамы нет)."""
    out = []
    bm = hx_bm(0.125, 0.77, 1.975, 2.31, ZB1, ZB1 + 0.045, 0.035)
    XH = ((0.0325, 0.125), (0.9525, 0.77))                                 # скобы: стойка рамы 22 → бак конденсатора
    for xf, xt in XH:
        for y in (2.0, 2.265):
            bx(bm, xf - 0.0125, xt, y - 0.0125, y + 0.0125, ZB1, ZB1 + 0.005)
        bx(bm, xf - 0.0125, xf + 0.0125, 2.0 - 0.0125, 2.265 + 0.0125, ZB1, ZB1 + 0.005)
    con = _o(coll, M, "condenser@56E-07-21133@%s" % G2, bm, "grille", AL * 0.4, False)
    out.append(con)
    for xf, xt in XH:
        for y in (2.0, 2.265):
            out += bolt(coll, M, G2, "01010-80820", "01643-30823", 0.008, 0.020, Vector((xf, y, ZB1 + 0.005)), EZ, thru=[con], into=[FR])
            weld_nut(FR, (xf, y, ZB1 - 0.006), -EZ, 0.008)
    for y in (2.20, 2.07):                                                # угольники 34 и кольца 35 / 36: наружу и назад в окно рамы 22
                                                                          # (между плечами скобы y 2,0 / 2,265; место штуцеров — ОЦЕНКА)
        bm = bmesh.new(); P = fillet([Vector((0.772, y, ZB1 + 0.0225)), Vector((0.83, y, ZB1 + 0.0225)), Vector((0.83, y, ZB1 + 0.0225 - 0.06))], 0.02, 8, 0.01)
        tube(bm, P, 0.0095, 0.006, 20)
        out.append(_o(coll, M, "elbow@02782-10628@%s" % G2, bm, "steel_light", STEEL))
        bm = bmesh.new(); FST.ring_washer(bm, Vector((0.7735, y, ZB1 + 0.0225)), EX, 0.0095, 0.0115, 0.0015, conv=_bl)
        out.append(_o(coll, M, "oring@07002-22434@%s" % G2, bm, "rubber", RUB))
        bm = bmesh.new(); FST.ring_washer(bm, Vector((0.83, y, ZB1 + 0.0225 - 0.06)), -EZ, 0.0045, 0.006, 0.0015, conv=_bl)
        out.append(_o(coll, M, "oring@02896-21018@%s" % G2, bm, "rubber", RUB))
    # 22.12.2026: болты 30 шли сквозь бак маслоохладителя (55 мм) «в кронштейн», которого под ними не было; стало: проушины бака
    # (10 мм, ОЦЕНКА формы) лежат на кронштейнах 28, болты 30 — сквозь проушину и кронштейн в стойку рамы 22
    bm = hx_bm(-0.374, 0.158, 1.50, 1.89, ZB1, ZB1 + 0.055, 0.04)
    for s, x in ((-1, -0.374), (1, 0.158)):
        for y in (1.58, 1.81):
            bx(bm, x - s * 0.004, x + s * 0.026, y - 0.02, y + 0.02, ZB1 + 0.006, ZB1 + 0.016)
    hc = _o(coll, M, "cooler_hyd@561-03-81280@%s" % G2, bm, "grille", AL * 0.4, False)
    out.append(hc)
    for s, x in ((-1, -0.374), (1, 0.158)):                               # кронштейны 28 (×2): к раме болтами 29 / 30, охладитель — 26 / 27
        bm = bmesh.new()
        poly = [(x, 1.45), (x + s * 0.045, 1.45), (x + s * 0.045, 1.94), (x, 1.94)]
        plate(bm, (0, 0, ZB1), EX, EY, poly if s > 0 else poly[::-1], 0.006,
              [_circ(x + s * 0.033, y, 0.0055, 12)[::-1] for y in (1.475, 1.915)])
        br = _o(coll, M, "bracket@561-03-81242@%s" % G2, bm, "black", STEEL); out.append(br)
        for y in (1.475, 1.915):
            out += bolt(coll, M, G2, "01010-81040", "01643-31032", 0.010, 0.040, Vector((x + s * 0.033, y, ZB1 + 0.006)), EZ, into=[FR])
        for y in (1.58, 1.81):
            out += bolt(coll, M, G2, "01010-81030", "01643-51032", 0.010, 0.030, Vector((x + s * 0.013, y, ZB1 + 0.016)), EZ, thru=[hc], into=[br, FR])
    return out


def side_seals(coll, M, SUP):
    """Кронштейны 37…40 (561-03-82760 / 70 / 80 / 90) с уплотнениями 43 (561-03-82750 ×8): уголки на стенках опор снаружи,
    резиновые полосы закрывают щель между радиатором и полкой стойки рамы (поток воздуха мимо сердцевин); болты 41 (M12×50)
    с шайбами 42 в резьбу стенки опоры; под кронштейнами — прокладки-шимы 44 (0,5 мм ×10) и 45 (1,5 мм ×5) для выверки
    зазора 20 мм вентилятор — кольцо ([М1681]). Места по высоте — ОЦЕНКА по рис. 183."""
    out = []
    shim = {("561-03-82760"): (3, 1), ("561-03-82770"): (3, 1), ("561-03-82780"): (2, 2), ("561-03-82790"): (2, 1)}
    # 22.12.2026: по высоте — мимо окон опор под трубы наддува и кронштейнов труб (было 1,95 / 2,65 — ОЦЕНКА по рис. 183)
    for (pn, s, y) in (("561-03-82760", 1, 1.55), ("561-03-82770", 1, 2.76), ("561-03-82780", -1, 1.55), ("561-03-82790", -1, 2.76)):
        n05, n15 = shim[pn]
        x = s * XS
        for k in range(n05):
            bm = bmesh.new(); bx(bm, x + s * 0.0005 * k, x + s * 0.0005 * (k + 1), y - 0.045, y + 0.045, 4.45, 4.57)
            out.append(_o(coll, M, "shim@561-03-82240@%s" % G2, bm, "zinc", STEEL))
        x += s * 0.0005 * n05
        for k in range(n15):
            bm = bmesh.new(); bx(bm, x + s * 0.0015 * k, x + s * 0.0015 * (k + 1), y - 0.045, y + 0.045, 4.45, 4.57)
            out.append(_o(coll, M, "shim@561-03-82250@%s" % G2, bm, "zinc", STEEL))
        x += s * 0.0015 * n15
        bm = bmesh.new()
        bx(bm, x, x + s * 0.008, y - 0.045, y + 0.045, 4.45, 4.57)
        bx(bm, x + s * 0.008, x + s * 0.075, y - 0.045, y + 0.045, 4.45, 4.458)
        br = _o(coll, M, "bracket@%s@%s" % (pn, G2), bm, "black", STEEL); out.append(br)
        for z0 in (4.458, 4.470):
            bm = bmesh.new(); bx(bm, x + s * 0.03, x + s * (X_POST - abs(x) - 0.005), y - 0.04, y + 0.04, z0, z0 + 0.012)
            out.append(_o(coll, M, "seal@561-03-82750@%s" % G2, bm, "rubber", RUB))
        for zz in (4.485, 4.545):
            out += bolt(coll, M, G2, "01010-81250", "01643-31232", 0.012, 0.050, Vector((x + s * 0.008, y, zz)), EX * s,
                        thru=[br] + [o for o in out if o.name.startswith("shim") and abs((o.matrix_world @ o.data.vertices[0].co).z - y) < 0.05
                                     and (o.matrix_world @ o.data.vertices[0].co).x * s > 0], into=[SUP[s]])
    return out


# ================================================================ 019003A: пьедесталы и тяги
def pedestals(coll, M, SUP):
    """Пьедестал 561-03-81712: плита основания на площадке рамы (y 1,237), две стенки-трапеции, верхняя плита; на ней подушка 2
    (581-61-21520) с шайбой 5 (561-03-81230) под лапой опоры радиатора; болты 11 (M14×80) с шайбами 3 сквозь лапу, подушку
    и верхнюю плиту, гайки 4 под плитой ([К] 184 деталь A). Основание — 4 болтами 01010-81645 (M16×45) с шайбами
    01643-31645 в резьбу площадки рамы (рис. 192 поз. 1 / 2; мануал SRU05949 стр. 23 — нижние болты 103 у основания пьедестала)."""
    out = []
    for s in (1, -1):
        xc = s * X_PED
        bm = bmesh.new()
        bx(bm, xc - 0.085, xc + 0.085, Y_PB, Y_PB + 0.020, Z_PED - 0.12, Z_PED + 0.12)
        for dx in (-0.048, 0.040):
            hexa(bm, [(xc + dx, Y_PB + 0.020, Z_PED - 0.11), (xc + dx + 0.008, Y_PB + 0.020, Z_PED - 0.11),
                      (xc + dx + 0.008, Y_PB + 0.020, Z_PED + 0.11), (xc + dx, Y_PB + 0.020, Z_PED + 0.11),
                      (xc + dx, Y_PT - 0.016, Z_PED - 0.08), (xc + dx + 0.008, Y_PT - 0.016, Z_PED - 0.08),
                      (xc + dx + 0.008, Y_PT - 0.016, Z_PED + 0.08), (xc + dx, Y_PT - 0.016, Z_PED + 0.08)])
        bx(bm, xc - 0.05, xc + 0.05, Y_PT - 0.016, Y_PT, Z_PED - 0.09, Z_PED + 0.09)
        ped = _o(coll, M, "pedestal@561-03-81712@%s" % G3, bm, "black", STEEL); out.append(ped)
        bm = bmesh.new(); bx(bm, xc - 0.03, xc + 0.03, Y_PT, Y_FOOT - 0.016 - 0.004, Z_PED - 0.08, Z_PED + 0.08)
        cush = _o(coll, M, "cushion@581-61-21520@%s" % G3, bm, "rubber", RUB); out.append(cush)
        for dz in (-0.05, 0.05):
            out.append(washer(coll, M, G3, "561-03-81230", 0.014, (xc, Y_FOOT - 0.020, Z_PED + dz), EY, 0.004, 0.028))
            out += bolt(coll, M, G3, "01010-81480", "01643-31445", 0.014, 0.080, Vector((xc, Y_FOOT, Z_PED + dz)), EY, thru=[SUP[s], cush, ped])
            out += nut(coll, M, G3, "01596-01413", "01643-31445", 0.014, (xc, Y_PT - 0.016, Z_PED + dz), -EY, 0.0025)
        for dx in (-0.065, 0.065):
            for dz in (-0.10, 0.10):
                out += bolt(coll, M, G11, "01010-81645", "01643-31645", 0.016, 0.045,             # рис. 192 поз. 1 / 2 (мануал: болты 103)
                            Vector((xc + dx, Y_PB + 0.020, Z_PED + dz)), EY, thru=[ped])
    return out


def rods(coll, M):
    """Тяга 582-03-13180 (M20): от уха опоры радиатора назад к кронштейну 12 (561-03-81722) на внутренней полке стойки рамы;
    на каждом ухе — втулка 7, подушки 6 с двух сторон, плиты 8; шайбы 9, гайки 10 (на концах — с контргайками). Кронштейн 12 —
    к полке стойки двумя болтами 01010-81235 (M12×35) с шайбами 01643-31232 (рис. 192 поз. 3 / 4)."""
    out = []
    for s in (1, -1):
        x = s * X_ROD
        bm = bmesh.new()
        bx(bm, s * (X_POST - 0.012), s * X_POST, Y_ROD - 0.06, Y_ROD + 0.06, Z_BR12, Z_BR12 + 0.15)
        ear = [(s * (X_POST - 0.012), Y_ROD - 0.05), (s * (X_ROD - 0.05), Y_ROD - 0.05), (s * (X_ROD - 0.05), Y_ROD + 0.05), (s * (X_POST - 0.012), Y_ROD + 0.05)]
        plate(bm, (0, 0, Z_BR12), EX, EY, ear if s > 0 else ear[::-1], 0.012, [_circ(x, Y_ROD, 0.020, 24)[::-1]])
        br = _o(coll, M, "bracket@561-03-81722@%s" % G3, bm, "black", STEEL); out.append(br)
        for dz in (0.06, 0.12):
            out += bolt(coll, M, G11, "01010-81235", "01643-31232", 0.012, 0.035,                  # рис. 192 поз. 3 / 4 (M12×35)
                        Vector((s * (X_POST - 0.012), Y_ROD, Z_BR12 + dz)), -EX * s, thru=[br])
        L = (Z_LUG + 0.016 + 0.07) - (Z_BR12 - 0.075)
        bm = bmesh.new(); FST.stud(bm, Vector((x, Y_ROD, Z_BR12 - 0.075)), EZ, 0.020, L, conv=_bl)
        out.append(_o(coll, M, "rod@582-03-13180@%s" % G3, bm, "zinc", STEEL))
        for ze, te in ((Z_LUG, 0.016), (Z_BR12, 0.012)):
            bm = bmesh.new(); pipe(bm, (x, Y_ROD, ze - 0.001), EZ, 0.0195, 0.0105, te + 0.002, 24)
            out.append(_o(coll, M, "bushing@566-54-21910@%s" % G3, bm, "zinc", STEEL))
            for zc, a in ((ze + te + 0.001, 1), (ze - 0.001, -1)):
                bm = bmesh.new(); pipe(bm, (x, Y_ROD, zc), EZ * a, 0.040, 0.0106, 0.020, 32)
                out.append(_o(coll, M, "cushion@566-54-12212@%s" % G3, bm, "rubber", RUB))
                bm = bmesh.new(); FST.ring_washer(bm, Vector((x, Y_ROD, zc + a * 0.020)), EZ * a, 0.0106, 0.042, 0.004, conv=_bl)
                out.append(_o(coll, M, "plate@566-54-21920@%s" % G3, bm, "zinc", STEEL))
        for ze, te in ((Z_LUG, 0.016), (Z_BR12, 0.012)):
            for zc, a in ((ze + te + 0.025, 1), (ze - 0.025, -1)):
                out += nut(coll, M, G3, "01582-12016", "01643-32060", 0.020, (x, Y_ROD, zc), EZ * a)
        out += nut(coll, M, G3, "01582-12016", "", 0.020, (x, Y_ROD, Z_LUG + 0.016 + 0.025 + 0.003 + 0.016), EZ)
        out += nut(coll, M, G3, "01582-12016", "", 0.020, (x, Y_ROD, Z_BR12 - 0.025 - 0.003 - 0.016), -EZ)
    return out


# ================================================================ 019004: щитки
BAFFLE_BOLT = {"561-03-81813": ("01010-81225", "01643-31232", 0.012, 0.025), "561-03-81741": ("01010-81225", "01643-31232", 0.012, 0.025),
               "561-03-81843": ("01010-81225", "01643-31232", 0.012, 0.025), "561-03-81853": ("01010-81225", "01643-31232", 0.012, 0.025),
               "561-03-81861": ("01010-81220", "01643-31232", 0.012, 0.020), "561-03-81871": ("01010-81220", "01643-31232", 0.012, 0.020),
               "561-03-81884": ("01010-81220", "01643-31232", 0.012, 0.020), "561-03-81894": ("01010-81220", "01643-31232", 0.012, 0.020),
               "561-03-81761": ("01010-81016", "01643-31032", 0.010, 0.016), "561-03-81751": ("01010-81016", "01643-31032", 0.010, 0.016),
               "561-03-81771": ("01010-81016", "01643-31032", 0.010, 0.016)}


def baffles(coll, M, SUP, B27):
    """Щитки-уплотнители между радиатором и облицовкой (рис. 185): 1 / 4 — по верху кронштейна 27 (две половины) с отгибом
    вниз перед охладителями; по бокам — 7 / 10 (верх), 13…34 — ниже; лист 3 мм на передней полке опоры, отгиб наружу до
    |x| 1,165 (за облицовкой). Высоты боковых щитков — ОЦЕНКА по рис. 185."""
    out = []
    t = 0.003
    for x0, x1, pn in ((0.002, XS, "561-03-81813"), (-XS, -0.002, "561-03-81741")):
        bm = bmesh.new(); bx(bm, x0, x1, YUT, YUT + t, ZF - 0.09, ZF + 0.21)
        bx(bm, x0, x1, YUT - 0.07, YUT, ZF + 0.21, ZF + 0.21 + t)
        o = _o(coll, M, "baffle@%s@%s" % (pn, G4), bm, "black", STEEL); out.append(o)
        sg = 1 if x0 > 0 else -1
        b, w, d, Lb = BAFFLE_BOLT[pn]
        # 22.12.2026: места болтов — мимо окон крыши кронштейна 27 (овалы x −0,81…−0,55, −0,26…−0,05, 0,55…0,81 и круг 0,165…0,265
        # на z 4,565) и за полкой облицовки (z ≥ 4,585); было через 0,205 м — 3 болта в окнах (резьбы нет)
        for x in ((0.06, 0.33, 0.47, 0.86, 0.92) if sg > 0 else (-0.03, -0.30, -0.40, -0.50, -0.88)):
            out += bolt(coll, M, G4, b, w, d, Lb, Vector((x, YUT + t, ZF - 0.076)), EY, thru=[o], into=[B27])
    # 22.12.2026: разрывы между щитками — на высоте труб наддува (колено у верхнего патрубка y 2,506…2,618, нижняя труба 1,782…1,900
    # в плоскости щитков); [М82] спереди: наружные полосы с разрывами на этих высотах. Было 2,56…2,62 и 1,82…1,86 (ОЦЕНКА по рис. 185)
    sides = {1: [("561-03-81843", 2.63, 3.10, 2), ("561-03-81861", 2.12, 2.495, 3), ("561-03-81761", 1.91, 2.11, 2),
                 ("561-03-81884", 1.60, 1.776, 3), ("561-03-81771", 1.40, 1.56, 2)],
             -1: [("561-03-81853", 2.63, 3.10, 2), ("561-03-81871", 2.12, 2.495, 3), ("561-03-81751", 1.91, 2.11, 2),
                  ("561-03-81894", 1.60, 1.776, 4), ("561-03-81761", 1.40, 1.56, 2)]}
    for s, L in sides.items():
        for pn, y0, y1, nb in L:
            bm = bmesh.new()
            bx(bm, s * (XS - 0.025), s * 1.100, y0, y1, ZF, ZF + t)             # 22.12.2026: до |x| 1,10 — облицовка ±1,108 (было 1,165)
            bx(bm, s * 1.097, s * 1.100, y0, y1, ZF + t, ZF + 0.016)
            o = _o(coll, M, "baffle@%s@%s" % (pn, G4), bm, "black", STEEL); out.append(o)
            b, w, d, Lb = BAFFLE_BOLT[pn]
            ya, yb = y0, y1
            for w0, w1 in WIN:                                              # болты — только там, где у полки опоры есть металл (не в окне)
                if w0 - 0.012 < ya < w1 + 0.012:
                    ya = w1 + 0.012
                if w0 - 0.012 < yb < w1 + 0.012:
                    yb = w0 - 0.012
            for k in range(nb):
                y = min(ya + (yb - ya) * (k + 0.5) / nb, YCT + 0.003)       # 22.12.2026: конец болта (7,5 мм за полкой опоры) — ниже
                out += bolt(coll, M, G4, b, w, d, Lb, Vector((s * (XS - 0.0175), y, ZF + t)), EZ, thru=[o], into=[SUP[s]])   # концевой плиты верхнего бака
    return out


# ================================================================ 019011: ветрозащитная пластина 17
def windbreak(coll, M):
    """Ветрозащитная пластина 17 (561-03-81832, мануал SRU05949 стр. 23 — пластина 100 «под радиатором», фото CPH13060: лист во всю
    ширину под охладителями, болты 101 спереди): горизонтальный лист 6 мм y 1,300…1,306 от радиатора (z 4,646) до задней стенки
    середины бампера (z 4,85), отгиб вверх по стенке; болты 18 / шайбы 19 (M12×20 ×6) сквозь отгиб в резьбу стенки бампера
    (hd785_frame.WINDBREAK_HOLES). Ширина ±0,95 (под коленами охладителей, зазор 9,5 мм) и места болтов — ОЦЕНКА по фото."""
    import hd785_frame as HF
    bm = bmesh.new()
    bx(bm, -0.95, 0.95, 1.300, 1.306, 4.646, HF.BUMPER_ZM - 0.006)
    bx(bm, -0.95, 0.95, 1.300, 1.340, HF.BUMPER_ZM - 0.006, HF.BUMPER_ZM)
    o = _o(coll, M, "baffle@561-03-81832@%s" % G11, bm, "black", STEEL)
    out = [o]
    for x, y in HF.WINDBREAK_HOLES:
        out += bolt(coll, M, G11, "01010-81220", "01643-31232", 0.012, 0.020, Vector((x, y, HF.BUMPER_ZM - 0.006)), -EZ, thru=[o])
    return out


# ================================================================ 019011: сетка вентилятора
NET_SEC = [("561-03-84111", 8, 92, 7), ("561-03-84111", 98, 182, 7), ("561-03-84121", 188, 238, 4), ("561-03-84131", 302, 352, 5)]


def _net_pt(r, a):
    return Vector((r * math.cos(a), YC + r * math.sin(a), Z_COLLAR - 0.012 - (0.83 - r) / 0.33 * 0.07))


def fan_net(coll, M, SH):
    """Сетка вентилятора (рис. 192): секторы из проволочных колец Ø4 на конусе от отбортовки обечайки (r 0,83, z 4,088) к r 0,50
    (z 4,018) с радиальными полосами; 5 (561-03-84111 ×2) — верхние, 6 (84121) — правый нижний, 7 (84131) — левый нижний; внизу у
    ремней привода вентилятора — проём. Болты 8 (M12×30 ×23) с шайбами 9 — в отбортовку обечайки (приварные гайки — ОЦЕНКА)."""
    out = []
    for pn, a0, a1, nb in NET_SEC:
        bm = bmesh.new(); A0, A1 = math.radians(a0), math.radians(a1)
        for r in [0.505 + 0.027 * k for k in range(12)]:
            n = max(6, int((A1 - A0) * r / 0.02))
            sweep_solid(bm, [_net_pt(r, A0 + (A1 - A0) * k / n) for k in range(n + 1)], circle(0.002, 6))
        na = max(2, int((a1 - a0) / 12))
        for k in range(na + 1):
            a = A0 + (A1 - A0) * k / na
            sweep_solid(bm, [_net_pt(0.50, a), _net_pt(0.83, a)], [(-0.006, -0.0015), (0.006, -0.0015), (0.006, 0.0015), (-0.006, 0.0015)])
        bang = [A0 + 0.03 + (A1 - A0 - 0.06) * k / (nb - 1) for k in range(nb)]
        for a in bang:                                                    # лапки к отбортовке
            p = Vector((0.815 * math.cos(a), YC + 0.815 * math.sin(a), Z_COLLAR - 0.016))
            plate(bm, p + Vector((-0.02, -0.02, 0)), EX, EY, [(0, 0), (0.04, 0), (0.04, 0.04), (0, 0.04)], 0.004,
                  [_circ(0.02, 0.02, 0.0068, 12)[::-1]])
        o = _o(coll, M, "net@%s@%s" % (pn, G11), bm, "black", STEEL); out.append(o)
        for a in bang:
            p = Vector((0.815 * math.cos(a), YC + 0.815 * math.sin(a), Z_COLLAR - 0.016))
            out += bolt(coll, M, G11, "01010-81230", "01643-31232", 0.012, 0.030, p, -EZ, into=[SH])
    return out


def build_radiator(coll, M):
    HOLES.clear(); NUTS.clear()
    objs = []
    SUP = supports(coll, M); objs += list(SUP.values())
    ut = upper_tank(coll, M, SUP); objs += ut; UT = ut[0]
    B27 = [o for o in ut if o.name.startswith("bracket@561-03-81622")][0]
    lt = lower_tank(coll, M); objs += lt; LT = lt[0]
    SH = shroud(coll, M)[0]; objs.append(SH)
    objs += cross_stay(coll, M)
    objs += cores(coll, M, UT)
    AC = {s: aftercooler(coll, M, s)[0] for s in (1, -1)}; objs += list(AC.values())
    am, B10 = aftercooler_mounts(coll, M, SUP, AC, UT); objs += am
    fr = front_frame(coll, M, AC, B10); objs += fr; FR = fr[0]
    objs += condenser_cooler(coll, M, FR)
    objs += side_seals(coll, M, SUP)
    objs += pedestals(coll, M, SUP)
    objs += rods(coll, M)
    objs += baffles(coll, M, SUP, B27)
    objs += fan_net(coll, M, SH)
    objs += windbreak(coll, M)
    objs += tank_bolts(coll, M, SUP, UT, LT, SH)
    import hd785_chargeair as CA                                          # трубы наддува 019007 / C0120-009003 и их кронштейны на опорах
    objs += CA.build_machine(coll, M, SUP)
    for i in range(4):                                                    # гнёзда колец 7 сердцевин в баках (22.12.2026: кольца сидели в металле)
        hole(LT, (core_x(i), YCB - 0.015 + 0.001, ZC0 + DC / 2), -EY, 0.0365, 0.008)
        hole(UT, (core_x(i), YCT + 0.015 - 0.001, ZC0 + DC / 2), EY, 0.0365, 0.008)
    add_nuts(objs)
    drill_all(objs)
    print("RADIATOR %d деталей, %.0f кг" % (len(objs), sum(o.get("mass", 0.0) for o in objs)))
    return objs


def tank_bolts(coll, M, SUP, UT, LT, SH):
    """Болты 18 / 19 (M12×30 ×52): концы верхнего бака сквозь стенки опор (3 ряда × 2 × 2 = 12), концы коллектора нижнего
    (4 × 2 = 8), кронштейны 3 к опорам (8), кронштейны 10 (6 — в aftercooler_mounts), фланцы кожуха к задним полкам
    опор (5 × 2 = 10), полосы кожуха к верхнему баку (8) и к коллектору нижнего (6) = 52. Болты 14 (M12×25 ×10): фланцы кожуха у опор (5 × 2)."""
    out = []
    for s in (1, -1):
        for y in (YCT + 0.045, YCT + 0.085, YCT + 0.125):
            for z in (ZR + 0.06, ZF - 0.06):
                out += bolt(coll, M, G1, "01010-81230", "01643-31232", 0.012, 0.030, Vector((s * XS, y, z)), EX * s, thru=[SUP[s]], into=[UT])
        for z in (4.42, 4.48, 4.54, 4.60):                                # 22.12.2026: по одному в высоту «языка» коллектора (30 мм);
            out += bolt(coll, M, G1, "01010-81230", "01643-31232", 0.012, 0.030, Vector((s * XS, 1.415, z)), EX * s,   # было по 2
                        thru=[SUP[s]], into=[LT])                          # (y 1,405 / 1,425) — резьба выходила за кромки языка
        for y in (1.70, 2.10, 2.30, 2.43, 2.80):                         # 22.12.2026: мимо окон труб наддува (было 1,80 / 2,05 / 2,55)
            out += bolt(coll, M, G1, "01010-81230", "01643-31232", 0.012, 0.030, Vector((s * 0.995, y, ZR - 0.004)), -EZ, thru=[SH], into=[SUP[s]])
        for y in (1.60, 2.06, 2.20, 2.38, 2.70):                         # было 1,62 / 1,92 / 2,18 / 2,43 / 2,68
            out += bolt(coll, M, G1, "01010-81225", "01643-31232", 0.012, 0.025, Vector((s * 1.045, y, ZR - 0.004)), -EZ, thru=[SH], into=[SUP[s]])
    for x in (-0.85, -0.66, -0.335, 0.0, 0.32, 0.50, 0.92, -0.92):        # полоса кожуха к задней стенке верхнего бака
        out += bolt(coll, M, G1, "01010-81230", "01643-31232", 0.012, 0.030, Vector((x, 2.94, ZR - 0.004)), -EZ, thru=[SH], into=[UT])
    for x in (-0.50, -0.30, -0.10, 0.10, 0.30, 0.50):                     # полоса кожуха к коллектору нижнего бака (между лонжеронами)
        out += bolt(coll, M, G1, "01010-81230", "01643-31232", 0.012, 0.030, Vector((x, 1.415, ZR - 0.004)), -EZ, thru=[SH], into=[LT])
    return out


if __name__ == "__main__":
    from mlib import std_mats
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    K = bpy.data.collections.new("cooling"); bpy.context.scene.collection.children.link(K)
    objs = build_radiator(K, std_mats())
    import numpy as np
    for key in ("core@", "tank_upper", "tank_lower", "support@", "shroud", "aftercooler@", "pedestal", "frame@", "net@", "rod@", "baffle@", "bracket@561-03-8276"):
        P = np.array([tuple(o.matrix_world @ v.co) for o in objs if key in o.name for v in o.data.vertices])
        if len(P):
            print("%-20s x %.3f…%.3f  y %.3f…%.3f  z %.3f…%.3f" % (key, P[:, 0].min(), P[:, 0].max(), P[:, 2].min(), P[:, 2].max(), -P[:, 1].max(), -P[:, 1].min()))
    if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 1:
        bpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index("--") + 1])
