"""Лестница HD785-7 (узел ladder) — каталог LinkOne, группа J3240-006 «Stairway» и J3240-007002 «Guard».

ВАРИАНТ: БЕЗ СИЛОВОЙ ЛЕСТНИЦЫ. Силовая лестница (гидроцилиндр, шарнир, датчик угла, гидролинии, жгут)
не моделируется: на фото машины (docs/reference/hd785_site, 2_left и 4_right) гидроцилиндра и блока привода
лестницы не видно, обе лестницы выглядят неподвижными. Рисунки силовой лестницы не входят в узел:
J3240-006003, 006004, 006006, 006007, 006008, 006010, 006011, 006012, 006013, 006014, 006015.
Если заказчик подтвердит силовую лестницу — эти рисунки добавляются в узел и строятся по тем же правилам.

Рисунки узла: J3240-006001 (Ladder and Step), 006002 (Handrail), 006009 (Step Mounting), 007002 (Guard).
Каждая позиция каталога — отдельная деталь: имя «метка@номер@рисунок», количество равно каталогу (сверка
tools/hd785_catalog/check_node.py). Масса: объём × плотность (сталь 7850, резина и пластик 1150, ОЦЕНКА);
у труб — по стенке 2,5 мм (Ø27), у гаек — с отверстием (поправка на отверстие).

Размеры: нет в источниках → ОЦЕНКА (лестница, ступени, поручни). Положение крепежа и точки крепления
→ НЕТ ДАННЫХ по контактам; расположение приблизительное, по рисункам 006001/007002 и фото.
Порядок разборки и сборки узла — по рисункам каталога (отдельно в ведомости узла).

Система координат Godot: x — левый борт (сторона кабины), y — вверх, z — вперёд. y = 0 — грунт.
Палуба по hd785.py: верх y = 3,20 м, передний край z = 4,48 м.

Запуск: PYTHONPATH=<scratchpad>/bpy_site:<scratchpad>/mp_site python3 tools/blender/hd785_ladder.py -- <папка_вывода>
Выход: ladder.glb и ladder.glb.parts.json (габариты, масса каждой детали).
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector
from mlib import B, reset, std_mats, collection, tube, join, export_glb, write_parts

STEEL, RUBBER = 7850.0, 1150.0
TUBE_HF = 1.0 - (0.011 / 0.0135) ** 2      # труба Ø27 × 2,5: доля металла по стенке (ОЦЕНКА толщины стенки)
TUBE_R = 0.0135                            # радиус трубы поручней (Ø27)
F1, F2, F3, F4 = 'J3240-006001', 'J3240-006002', 'J3240-006009', 'J3240-007002'
FIGS = [F1, F2, F3, F4]
REG = {}

# ---- крепёж по обозначению Komatsu (01010-8XXYY: M{XX}×{YY} мм; 01643 — шайба; 01580/01583/01597 — гайка) ----
BOLT_AF = {8: 13, 10: 16, 12: 18, 16: 24, 20: 30}                 # размер под ключ, мм (ISO)
BOLT_K = {8: 5.3, 10: 6.4, 12: 7.5, 16: 10.0, 20: 12.5}           # высота головки, мм (ISO 4017)
WASH_T = {8: 1.6, 10: 2.0, 12: 2.5, 16: 3.0, 20: 3.0}             # толщина шайбы, мм (ISO 7089, ОЦЕНКА t)
WASH_ID = {8: 8.4, 10: 10.5, 12: 13.0, 16: 17.0, 20: 21.0}
WASH_OD = {8: 16.0, 10: 20.0, 12: 24.0, 16: 30.0, 20: 37.0}
NUT_AF = {8: 13, 10: 16, 12: 18, 16: 24, 20: 30}                  # ISO 4032
NUT_M = {8: 6.5, 10: 8.0, 12: 10.8, 16: 14.8, 20: 18.0}           # высота гайки, мм


def _mm(v):
    return v / 1000.0


def V(*a):
    return Vector(a) if len(a) == 3 else Vector(a[0])


def _perp(dn, ref=(1, 0, 0)):
    """Два единичных вектора, перпендикулярных dn (e1 ≈ ref, e2 = dn × e1)."""
    r = Vector(ref)
    if abs(r.dot(dn)) > 0.95:
        r = Vector((0, 0, 1))
    e1 = (r - r.dot(dn) * dn).normalized()
    return e1, dn.cross(e1)


# ================= примитивы (bmesh, координаты Godot) =================
def bm_box(bm, c, ex, ey, ez):
    """Параллелепипед с центром c и полуосями ex, ey, ez (векторы Godot)."""
    v = {}
    for ix in (0, 1):
        for iy in (0, 1):
            for iz in (0, 1):
                sx, sy, sz = 2 * ix - 1, 2 * iy - 1, 2 * iz - 1
                p = c + ex * sx + ey * sy + ez * sz
                v[4 * ix + 2 * iy + iz] = bm.verts.new(B(p.x, p.y, p.z))
    for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([v[i] for i in q])


def bm_bar(bm, p0, p1, w, h, ref=(1, 0, 0)):
    """Брусок прямоугольного сечения w × h от p0 до p1."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    L = d.length
    dn = d / L
    e1, e2 = _perp(dn, ref)
    bm_box(bm, (p0 + p1) / 2, e1 * (w / 2), e2 * (h / 2), dn * (L / 2))


def bm_rect_tube(bm, p0, p1, W, H, t, ref=(1, 0, 0)):
    """Квадратная/прямоугольная труба W × H со стенкой t (4 пластины, без перекрытий)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    L = d.length
    dn = d / L
    e1, e2 = _perp(dn, ref)
    c = (p0 + p1) / 2
    ez = dn * (L / 2)
    bm_box(bm, c + e2 * (H / 2 - t / 2), e1 * (W / 2), e2 * (t / 2), ez)
    bm_box(bm, c - e2 * (H / 2 - t / 2), e1 * (W / 2), e2 * (t / 2), ez)
    bm_box(bm, c + e1 * (W / 2 - t / 2), e1 * (t / 2), e2 * ((H - 2 * t) / 2), ez)
    bm_box(bm, c - e1 * (W / 2 - t / 2), e1 * (t / 2), e2 * ((H - 2 * t) / 2), ez)


def bm_cyl(bm, p0, p1, r, seg=12, ref=(1, 0, 0)):
    """Цилиндр (seg=6 — шестигранная призма по радиусу описанной окружности)."""
    p0, p1 = Vector(p0), Vector(p1)
    dn = (p1 - p0).normalized()
    e1, e2 = _perp(dn, ref)
    r0, r1 = [], []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        off = e1 * (r * math.cos(a)) + e2 * (r * math.sin(a))
        r0.append(bm.verts.new(B(*(p0 + off))))
        r1.append(bm.verts.new(B(*(p1 + off))))
    for k in range(seg):
        k1 = (k + 1) % seg
        bm.faces.new((r0[k], r0[k1], r1[k1], r1[k]))
    bm.faces.new(r0[::-1])
    bm.faces.new(r1)


def bm_ring(bm, p0, p1, ro, ri, seg=20, ref=(1, 0, 0)):
    """Кольцо (шайба, втулка, хомут) от p0 до p1 с наружным ro и внутренним ri радиусом."""
    p0, p1 = Vector(p0), Vector(p1)
    dn = (p1 - p0).normalized()
    e1, e2 = _perp(dn, ref)
    O0, O1, I0, I1 = [], [], [], []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        u = e1 * math.cos(a) + e2 * math.sin(a)
        O0.append(bm.verts.new(B(*(p0 + u * ro))))
        O1.append(bm.verts.new(B(*(p1 + u * ro))))
        I0.append(bm.verts.new(B(*(p0 + u * ri))))
        I1.append(bm.verts.new(B(*(p1 + u * ri))))
    for k in range(seg):
        k1 = (k + 1) % seg
        bm.faces.new((O0[k], O0[k1], O1[k1], O1[k]))     # наружная стенка
        bm.faces.new((I0[k], I1[k], I1[k1], I0[k1]))     # внутренняя стенка
        bm.faces.new((O1[k], O1[k1], I1[k1], I1[k]))     # торец p1
        bm.faces.new((O0[k], I0[k], I0[k1], O0[k1]))     # торец p0


def bm_bolt(bm, c, d, M, L, wt=0.0):
    """Болт с шестигранной головкой: c — опорная точка (поверхность детали под шайбой), d — от детали к головке.
    Головка лежит на шайбе (толщина wt, м), шпилька длиной L (м) уходит в деталь."""
    d = Vector(d).normalized()
    hb = Vector(c) + d * wt
    k = _mm(BOLT_K[M])
    bm_cyl(bm, hb, hb + d * k, _mm(BOLT_AF[M]) / math.sqrt(3), seg=6)
    bm_cyl(bm, hb - d * L, hb, _mm(M) / 2, seg=10)


def bm_washer(bm, c, d, M):
    """Шайба ISO 7089 от поверхности c по направлению d."""
    d = Vector(d).normalized()
    bm_ring(bm, Vector(c), Vector(c) + d * _mm(WASH_T[M]), _mm(WASH_OD[M]) / 2, _mm(WASH_ID[M]) / 2, seg=20)


def bm_nut(bm, start, d, M):
    """Шестигранная гайка от точки start по d (наружу от детали)."""
    d = Vector(d).normalized()
    m = _mm(NUT_M[M])
    bm_cyl(bm, Vector(start), Vector(start) + d * m, _mm(NUT_AF[M]) / math.sqrt(3), seg=6)


def bm_tray(bm, box, t):
    """Закрытая коробка из листа толщиной t: box = (x0, x1, y0, y1, z0, z1)."""
    x0, x1, y0, y1, z0, z1 = box
    cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
    hx, hy, hz = (x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2
    bm_box(bm, V(cx, y1 - t / 2, cz), V(hx, 0, 0), V(0, t / 2, 0), V(0, 0, hz))     # верх
    bm_box(bm, V(cx, y0 + t / 2, cz), V(hx, 0, 0), V(0, t / 2, 0), V(0, 0, hz))     # низ
    bm_box(bm, V(cx, cy, z1 - t / 2), V(hx, 0, 0), V(0, hy - t, 0), V(0, 0, t / 2))  # перед
    bm_box(bm, V(cx, cy, z0 + t / 2), V(hx, 0, 0), V(0, hy - t, 0), V(0, 0, t / 2))  # зад
    bm_box(bm, V(x0 + t / 2, cy, cz), V(t / 2, 0, 0), V(0, hy - t, 0), V(0, 0, hz - t))  # левый борт
    bm_box(bm, V(x1 - t / 2, cy, cz), V(t / 2, 0, 0), V(0, hy - t, 0), V(0, 0, hz - t))  # правый борт


def bm_plate(bm, c, hx, hy, hz):
    bm_box(bm, V(*c), V(hx, 0, 0), V(0, hy, 0), V(0, 0, hz))


# ================= регистрация деталей каталога =================
def _vol(ob):
    """Объём замкнутой сетки (сумма тетраэдров от центроида детали: без потери точности далеко от начала координат)."""
    me = ob.data
    n = len(me.vertices)
    o = Vector((0.0, 0.0, 0.0))
    for vt in me.vertices:
        o += vt.co
    o /= max(n, 1)
    v = 0.0
    for p in me.polygons:
        co = [me.vertices[i].co - o for i in p.vertices]
        for k in range(1, len(co) - 1):
            v += co[0].dot(co[k].cross(co[k + 1]))
    return abs(v) / 6.0


def _reg(ob, fig, pn, tag, rho, factor=1.0):
    ob.name = '%s@%s@%s' % (tag, pn, fig)
    ob['mass'] = round(_vol(ob) * rho * factor, 4)
    REG[(fig, pn)] = REG.get((fig, pn), 0) + 1
    return ob


def part(C, fig, pn, tag, rho, mat, draw, factor=1.0):
    """Одна позиция каталога: draw(bm) строит геометрию одной детали."""
    bm = bmesh.new()
    draw(bm)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(tag)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(tag, me)
    C.objects.link(ob)
    ob.data.materials.append(mat)
    return _reg(ob, fig, pn, tag, rho, factor)


def tube_part(C, fig, pn, tag, paths, mat, r=TUBE_R, factor=TUBE_HF, seg=12):
    """Труба по ломаным путям (поручни, тяги). factor — доля металла по стенке."""
    objs = [tube(C, 'tube_tmp', [tuple(p) for p in path], r, mat, seg=seg) for path in paths]
    ob = objs[0] if len(objs) == 1 else join(C, 'tube_tmp', objs)
    return _reg(ob, fig, pn, tag, 7850.0, factor)


def nut_factor(M):
    """Гайка с отверстием: доля объёма гайки без отверстия (шестигранник минус отверстие под резьбу)."""
    af = BOLT_AF[M]
    hex_area = math.sqrt(3) / 2 * af * af
    return 1.0 - math.pi * (M / 2) ** 2 / hex_area


# ================= геометрия узла (координаты Godot, м) =================
XL, HW = 1.35, 0.18                      # ось лестницы и полуширина между тетивами (ОЦЕНКА; hd785.py: 1,17 / 1,53)
XS = (XL - HW, XL + HW)
Y_FOOT, Y_TOP = 0.80, 2.70               # низ и верх наклонной лестницы (ОЦЕНКА по фото)
Z_TOP, Z_FOOT = 4.50, 4.89               # ось лестницы по z: верх у низа площадки, низ у нижней ступени (≈78°, ОЦЕНКА)
SLOPE = (Z_FOOT - Z_TOP) / (Y_TOP - Y_FOOT)


def zl(y):
    return Z_FOOT - SLOPE * (y - Y_FOOT)


RUNG_Y = (0.95, 1.25, 1.55, 1.85, 2.15, 2.45)   # 6 ступеней лестницы (fig 006001 item 13, вид Z: 6 ступеней)
FOOT_BOX = (1.00, 1.70, 0.55, 0.80, 4.92, 5.32)   # нижняя ступень-коробка (006001 item 1)
LAND_BOX = (1.00, 1.70, 2.70, 3.20, 4.50, 5.00)   # верхняя ступень-площадка, верх вровень с палубой (007002 item 9)
SHEET = 0.003                                     # лист ступеней 3 мм (ОЦЕНКА)
R1 = Vector((1.66, 2.62, 4.40))                   # верх тяги (006001 item 23) у нижней кромки площадки
R2 = Vector((1.66, 1.50, zl(1.50)))               # низ тяги на наружной стороне тетивы
MOUNT_TOP = [(XS[0], 2.64, 4.45), (XS[1], 2.64, 4.45)]     # крепление лестницы под площадкой (6006001 items 5–12)
MOUNT_FOOT = [(XS[0], 0.80, 4.85), (XS[1], 0.80, 4.85)]   # крепление низа лестницы (items 16–22)
GUARD_LO_X = (0.95, 1.75)                         # стойки нижнего ограждения (006001 item 30)
GUARD_LO_Z = 5.45
LAND_GUARD_Z = 5.02                               # ограждение площадки (007002 item 1)
LAND_GUARD_X = (0.95, 1.75)


def _ladder_geom(bm):
    """Наклонная лестница: 2 тетивы (труба 40×40×3) и 6 листовых ступеней 360×200×3 мм (по виду Z рисунка 006001;
    перфорация не моделируется, ОЦЕНКА размеров ступени)."""
    bm_rect_tube(bm, (XS[0], Y_FOOT, zl(Y_FOOT)), (XS[0], Y_TOP, zl(Y_TOP)), 0.04, 0.04, 0.003)
    bm_rect_tube(bm, (XS[1], Y_FOOT, zl(Y_FOOT)), (XS[1], Y_TOP, zl(Y_TOP)), 0.04, 0.04, 0.003)
    for y in RUNG_Y:
        bm_box(bm, V(XL, y, zl(y)), V(HW, 0, 0), V(0, 0.0015, 0), V(0, 0, 0.10))


def _mount_draw(mount, a, role, k=0):
    """Узел крепления: роли деталей вокруг точки m вдоль оси a (вертикаль или ось тяги)."""
    m = Vector(mount)
    a = Vector(a).normalized()
    e1, e2 = _perp(a)

    def draw(bm):
        if role == 'cush':                 # резиновая подушка r 20, L 20 мм, по обе стороны втулки
            s = 1 if k == 0 else -1
            c = m + e1 * (0.04 * s) - a * 0.02
            bm_cyl(bm, c, c + a * 0.02, 0.02, seg=14)
        elif role == 'bush':               # втулка ro 16 / ri 10,5 мм
            bm_ring(bm, m - a * 0.02, m + a * 0.01, 0.016, 0.0105, seg=16)
        elif role == 'plate7':             # пластины: k=0 верхняя, k=1 нижняя
            c = m + a * (0.0125 if k == 0 else -0.0215)
            bm_box(bm, c, e1 * 0.025, a * 0.0015, e2 * 0.025)
        elif role == 'plate11':            # боковая лапка кронштейна
            c = m + e1 * 0.045
            bm_box(bm, c, e1 * 0.004, a * 0.02, e2 * 0.02)
        elif role == 'cap':                # колпачок гайки-болта
            c = m + a * 0.031
            bm_cyl(bm, c, c + a * 0.010, 0.012, seg=12)
    return draw


def _bolt_at(mount, a, L_mm, M, wt_mm=3.0):
    """Болт вдоль оси a, опорная точка над верхней пластиной."""
    c = Vector(mount) + Vector(a).normalized() * 0.0155
    return lambda bm: bm_bolt(bm, c, a, M, _mm(L_mm), wt=_mm(wt_mm))


def _washer_at(mount, a, M):
    c = Vector(mount) + Vector(a).normalized() * 0.0155
    return lambda bm: bm_washer(bm, c, a, M)


def _nut_at(mount, a, M):
    start = Vector(mount) - Vector(a).normalized() * 0.024
    return lambda bm: bm_nut(bm, start, -Vector(a).normalized(), M)


def build_ladder(C, M):
    """Строит узел: каждая позиция каталога — объекты с количеством как в каталоге."""
    REG.clear()
    S, BK, YW, RB, CH, ZN = M['steel'], M['black'], M['yellow'], M['rubber'], M['chrome'], M['zinc']
    STL = M['steel']
    Up = (0, 1, 0)

    # ---------- J3240-006001 «Ladder and Step» (39 позиций, 108 деталей) ----------
    F = F1
    # 1 Step 561-89-86933 — нижняя ступень-коробка у низа лестницы (ОЦЕНКА размеров)
    part(C, F, '561-89-86933', 'Step', 7850.0, YW, lambda bm: bm_tray(bm, FOOT_BOX, SHEET))
    # 2 Plate 561-89-86810 — лапка крепления ступени к раме снизу
    part(C, F, '561-89-86810', 'Plate', 7850.0, YW, lambda bm: bm_plate(bm, (1.35, 0.530, 4.96), 0.12, 0.004, 0.08))
    # 3 Bolt 01010-81025 (M10×25) ×2 и 4 Washer 01643-31032 (M10) ×2 — через лапку
    for x in (1.25, 1.45):
        c = Vector((x, 0.522, 4.96))
        part(C, F, '01010-81025', 'Bolt', STEEL, ZN,
             lambda bm, c=c: bm_bolt(bm, c, (0, -1, 0), 10, _mm(25), wt=_mm(WASH_T[10])))
    for x in (1.25, 1.45):
        c = Vector((x, 0.522, 4.96))
        part(C, F, '01643-31032', 'Washer', STEEL, ZN, lambda bm, c=c: bm_washer(bm, c, (0, -1, 0), 10))
    # 5–12 Узел верхнего крепления лестницы (2 точки под площадкой, по 2 подушки, 1 втулка, 2 пластины)
    for m in MOUNT_TOP:
        for k in (0, 1):
            part(C, F, '566-54-12212', 'Cushion', RUBBER, RB, _mount_draw(m, Up, 'cush', k))
    for m in MOUNT_TOP:
        part(C, F, '566-54-21910', 'Bushing', RUBBER, RB, _mount_draw(m, Up, 'bush'))
    for m in MOUNT_TOP:
        for k in (0, 1):
            part(C, F, '566-54-21920', 'Plate', STEEL, YW, _mount_draw(m, Up, 'plate7', k))
    for m in MOUNT_TOP:
        part(C, F, '01011-82015', 'Bolt', STEEL, ZN, _bolt_at(m, Up, 15, 20))
    for m in MOUNT_TOP:
        part(C, F, '01580-12016', 'Nut', STEEL, ZN, _nut_at(m, Up, 20), factor=nut_factor(20))
    for m in MOUNT_TOP:
        part(C, F, '01643-32060', 'Washer', STEEL, ZN, _washer_at(m, Up, 20))
    for m in MOUNT_TOP:
        part(C, F, '566-54-21931', 'Plate', STEEL, YW, _mount_draw(m, Up, 'plate11'))
    for m in MOUNT_TOP:
        part(C, F, '09415-03614', 'Cap', RUBBER, RB, _mount_draw(m, Up, 'cap'))
    # 13 Ladder 561-89-86911 — наклонная лестница: 2 тетивы и 6 ступеней
    part(C, F, '561-89-86911', 'Ladder', STEEL, YW, _ladder_geom)
    # 14 Bolt 01010-81235 (M12×35) ×6 и 15 Washer 01643-31232 (M12) ×6 — тетивы к кронштейнам
    lad_pts = []
    for y in (1.15, 1.75, 2.35):
        lad_pts.append((Vector((XS[0] - 0.02, y, zl(y))), Vector((-1, 0, 0))))
        lad_pts.append((Vector((XS[1] + 0.02, y, zl(y))), Vector((1, 0, 0))))
    for c, d in lad_pts:
        part(C, F, '01010-81235', 'Bolt', STEEL, ZN, lambda bm, c=c, d=d: bm_bolt(bm, c, d, 12, _mm(35), wt=_mm(WASH_T[12])))
    for c, d in lad_pts:
        part(C, F, '01643-31232', 'Washer', STEEL, ZN, lambda bm, c=c, d=d: bm_washer(bm, c, d, 12))
    # 16–22 Узел крепления низа лестницы (2 точки у нижней ступени)
    for m in MOUNT_FOOT:
        for k in (0, 1):
            part(C, F, '566-54-12212', 'Cushion', RUBBER, RB, _mount_draw(m, Up, 'cush', k))
    for m in MOUNT_FOOT:
        part(C, F, '566-54-21910', 'Bushing', RUBBER, RB, _mount_draw(m, Up, 'bush'))
    for m in MOUNT_FOOT:
        for k in (0, 1):
            part(C, F, '566-54-21920', 'Plate', STEEL, YW, _mount_draw(m, Up, 'plate7', k))
    for m in MOUNT_FOOT:
        part(C, F, '01011-82015', 'Bolt', STEEL, ZN, _bolt_at(m, Up, 15, 20))
    for m in MOUNT_FOOT:
        part(C, F, '01580-12016', 'Nut', STEEL, ZN, _nut_at(m, Up, 20), factor=nut_factor(20))
    for m in MOUNT_FOOT:
        part(C, F, '01643-32060', 'Washer', STEEL, ZN, _washer_at(m, Up, 20))
    for m in MOUNT_FOOT:
        part(C, F, '566-54-21931', 'Plate', STEEL, YW, _mount_draw(m, Up, 'plate11'))
    # 23 Rod 561-89-6A970 — тяга от рамы к наклонной лестнице (сплошной стержень Ø20)
    part(C, F, '561-89-6A970', 'Rod', STEEL, S, lambda bm: bm_cyl(bm, R1, R2, 0.010, seg=10))
    # 24–29 Узел крепления тяги: на каждом конце наружу по оси тяги — 2 подушки, втулка, 2 пластины,
    # гайка M20 (27), гайки M20 (28, по две на конец), шайбы M20 (29, по две на конец)
    rod_a = (R2 - R1).normalized()
    ends = ((R1, -rod_a), (R2, rod_a))            # (точка конца, наружное направление)
    for m, ao in ends:
        for k in (0, 1):
            part(C, F, '566-54-12212', 'Cushion', RUBBER, RB, _mount_draw(m, ao, 'cush', k))
    for m, ao in ends:
        part(C, F, '566-54-21910', 'Bushing', RUBBER, RB, _mount_draw(m, ao, 'bush'))
    for m, ao in ends:
        for k in (0, 1):
            part(C, F, '566-54-21920', 'Plate', STEEL, YW, _mount_draw(m, ao, 'plate7', k))
    # стопорная стопка на наружном конце шпильки (по оси ao наружу): гайка 27 — шайба — гайка 28 — шайба — гайка 28
    STACK = ((0.030, 'nut27'), (0.048, 'wash'), (0.051, 'nut28'), (0.069, 'wash'), (0.072, 'nut28'))
    for m, ao in ends:
        s = Vector(m) + ao * 0.030
        part(C, F, '01597-02016', 'Nut', STEEL, ZN, lambda bm, s=s, ao=ao: bm_nut(bm, s, ao, 20), factor=nut_factor(20))
    for m, ao in ends:
        for off, role in STACK[1:]:
            if role != 'nut28':
                continue
            s = Vector(m) + ao * off
            part(C, F, '01583-12012', 'Nut', STEEL, ZN, lambda bm, s=s, ao=ao: bm_nut(bm, s, ao, 20), factor=nut_factor(20))
    for m, ao in ends:
        for off, role in STACK:
            if role != 'wash':
                continue
            c = Vector(m) + ao * off
            part(C, F, '01643-32060', 'Washer', STEEL, ZN, lambda bm, c=c, ao=ao: bm_washer(bm, c, ao, 20))
    # 30 Guard 561-89-86961 — нижнее ограждение у ступени: 2 стойки, верхняя и средняя перекладины
    gx0, gx1 = GUARD_LO_X
    tube_part(C, F, '561-89-86961', 'Guard', [
        [(gx0, 0.0, GUARD_LO_Z), (gx0, 1.10, GUARD_LO_Z), (gx1, 1.10, GUARD_LO_Z), (gx1, 0.0, GUARD_LO_Z)],
        [(gx0, 0.60, GUARD_LO_Z), (gx1, 0.60, GUARD_LO_Z)]], BK)
    # 31 Clamp 561-54-61910 ×3 — хомуты ограждения (кольцо по трубе)
    clamps = [((gx0, 0.25, GUARD_LO_Z), (0, 1, 0)), ((gx1, 0.25, GUARD_LO_Z), (0, 1, 0)), ((XL, 1.10, GUARD_LO_Z), (1, 0, 0))]
    for c, d in clamps:
        c = Vector(c)
        part(C, F, '561-54-61910', 'Clamp', STEEL, S,
             lambda bm, c=c, d=Vector(d): bm_ring(bm, c - d * 0.015, c + d * 0.015, 0.020, 0.0145))
    # 32 Bolt 01010-81635 (M16×35) ×6 и 33 Washer 01643-31645 (M16) ×6 — по 2 на хомут
    bolt_pts = []
    for c, d in clamps:
        for s in (-1, 1):
            bolt_pts.append(Vector(c) + Vector((0.012 * s, 0, 0.020)) if d == (0, 1, 0) else Vector(c) + Vector((0, 0.012 * s, 0.020)))
    for c in bolt_pts:
        part(C, F, '01010-81635', 'Bolt', STEEL, ZN, lambda bm, c=c: bm_bolt(bm, c, (0, 0, 1), 16, _mm(35), wt=_mm(WASH_T[16])))
    for c in bolt_pts:
        part(C, F, '01643-31645', 'Washer', STEEL, ZN, lambda bm, c=c: bm_washer(bm, c, (0, 0, 1), 16))
    # 34 Stay 561-89-8A780 — кронштейн зеркала (стержень Ø16)
    st0, st1 = Vector((1.70, 2.95, 4.75)), Vector((2.05, 2.42, 4.98))
    part(C, F, '561-89-8A780', 'Stay', STEEL, S, lambda bm: bm_cyl(bm, st0, st1, 0.008, seg=10))
    # 35 Clip, Pipe 07283-32236 ×2 и 36 Seat 07283-52232 ×2 — хомутики и подушки на кронштейне
    stay_d = (st1 - st0).normalized()
    for t in (0.40, 0.75):
        p = st0 + (st1 - st0) * t
        part(C, F, '07283-32236', 'Clip, Pipe', STEEL, S,
             lambda bm, p=p: bm_ring(bm, p - stay_d * 0.006, p + stay_d * 0.006, 0.012, 0.0085))
    for t in (0.40, 0.75):
        p = st0 + (st1 - st0) * t
        part(C, F, '07283-52232', 'Seat', RUBBER, RB,
             lambda bm, p=p: bm_cyl(bm, p + stay_d * 0.006, p + stay_d * 0.012, 0.012, seg=12))
    # 37 Washer 01643-31032 ×4 и 38 Nut 01597-01009 ×4 — крепление зеркала (M10)
    mir_pts = [Vector((2.05, y, z)) for y in (2.38, 2.46) for z in (4.90, 5.06)]
    for c in mir_pts:
        part(C, F, '01643-31032', 'Washer', STEEL, ZN, lambda bm, c=c: bm_washer(bm, c, (-1, 0, 0), 10))
    for c in mir_pts:
        part(C, F, '01597-01009', 'Nut', STEEL, ZN,
             lambda bm, c=c: bm_nut(bm, c + Vector((-1, 0, 0)) * _mm(WASH_T[10]), (-1, 0, 0), 10), factor=nut_factor(10))
    # 39 Mirror, Rearview 569-54-8C330 — зеркало заднего вида (корпус пластик, ОЦЕНКА)
    part(C, F, '569-54-8C330', 'Mirror, Rearview', RUBBER, BK,
         lambda bm: bm_box(bm, V(2.075, 2.42, 4.98), V(0.025, 0, 0), V(0, 0.07, 0), V(0, 0, 0.10)))

    # ---------- J3240-006002 «Handrail» (9 позиций, 37 деталей) ----------
    F = F2
    # 1 Guard 561-89-87170 — боковое ограждение площадки (плоскость x = 0,88)
    tube_part(C, F, '561-89-87170', 'Guard', [
        [(0.88, 3.20, 4.52), (0.88, 4.10, 4.52), (0.88, 4.10, 4.98), (0.88, 3.20, 4.98)],
        [(0.88, 3.65, 4.52), (0.88, 3.65, 4.98)]], BK)
    # 2 Clamp 561-54-61910 ×3 и 3 Bolt 01010-81635 ×6 и 4 Washer 01643-31645 ×6
    cl2 = [((0.88, 3.40, 4.52), (0, 1, 0)), ((0.88, 4.10, 4.75), (0, 0, 1)), ((0.88, 3.40, 4.98), (0, 1, 0))]
    for c, d in cl2:
        c = Vector(c)
        part(C, F, '561-54-61910', 'Clamp', STEEL, S,
             lambda bm, c=c, d=Vector(d): bm_ring(bm, c - d * 0.015, c + d * 0.015, 0.020, 0.0145))
    bp2 = []
    for c, d in cl2:
        for s in (-1, 1):
            off = Vector((0, 0, 0.012 * s)) if d == (0, 1, 0) else Vector((0, 0.012 * s, 0))
            bp2.append(Vector(c) + off + Vector((-0.02, 0, 0)))
    for c in bp2:
        part(C, F, '01010-81635', 'Bolt', STEEL, ZN, lambda bm, c=c: bm_bolt(bm, c, (1, 0, 0), 16, _mm(35), wt=_mm(WASH_T[16])))
    for c in bp2:
        part(C, F, '01643-31645', 'Washer', STEEL, ZN, lambda bm, c=c: bm_washer(bm, c, (1, 0, 0), 16))
    # 5 Guard 561-89-87180 — поручень площадки (рама в плоскости z = 4,52)
    tube_part(C, F, '561-89-87180', 'Guard', [
        [(1.00, 3.20, 4.52), (1.00, 4.00, 4.52), (1.70, 4.00, 4.52), (1.70, 3.20, 4.52)]], BK)
    # 6 Bolt 01010-81245 (M12×45) ×5, 7 и 8 Washer 01643-31232 (M12) ×5 и ×5, 9 Nut 01580-11210 ×5
    bp_rail = [Vector((1.00, 3.20, 4.5335)), Vector((1.70, 3.20, 4.5335)),
               Vector((1.00, 3.60, 4.5335)), Vector((1.70, 3.60, 4.5335)), Vector((1.35, 4.00, 4.5335))]
    for c in bp_rail:
        part(C, F, '01010-81245', 'Bolt', STEEL, ZN, lambda bm, c=c: bm_bolt(bm, c, (0, 0, 1), 12, _mm(45), wt=_mm(WASH_T[12])))
    for c in bp_rail:
        part(C, F, '01643-31232', 'Washer', STEEL, ZN, lambda bm, c=c: bm_washer(bm, c, (0, 0, 1), 12))
    back = [c - Vector((0, 0, 0.027)) for c in bp_rail]           # задняя поверхность трубы
    for c in back:
        part(C, F, '01643-31232', 'Washer', STEEL, ZN, lambda bm, c=c: bm_washer(bm, c, (0, 0, -1), 12))
    for c in back:
        part(C, F, '01580-11210', 'Nut', STEEL, ZN,
             lambda bm, c=c: bm_nut(bm, c + Vector((0, 0, -1)) * _mm(WASH_T[12]), (0, 0, -1), 12), factor=nut_factor(12))

    # ---------- J3240-006009 «Step Mounting» (4 позиции, 17 деталей) ----------
    F = F3
    # 1 Bolt 01010-81645 (M16×45) ×6 — крепление ступени снизу (по нижней грани коробки)
    bm_pts = [Vector((x, 2.70, z)) for x in (1.15, 1.35, 1.55) for z in (4.65, 4.85)]
    for c in bm_pts:
        part(C, F, '01010-81645', 'Bolt', STEEL, ZN, lambda bm, c=c: bm_bolt(bm, c, (0, -1, 0), 16, _mm(45), wt=_mm(WASH_T[16])))
    # 2 Bolt 01010-81655 (M16×55) ×2 — через заднюю стенку ступени к раме
    bk_pts = [Vector((x, 2.95, 4.50)) for x in (1.25, 1.45)]
    for c in bk_pts:
        part(C, F, '01010-81655', 'Bolt', STEEL, ZN, lambda bm, c=c: bm_bolt(bm, c, (0, 0, -1), 16, _mm(55), wt=_mm(WASH_T[16])))
    # 3 Washer 01643-31645 (M16) ×8: 6 под головки нижних болтов и 2 под болты задней стенки
    for c in bm_pts:
        part(C, F, '01643-31645', 'Washer', STEEL, ZN, lambda bm, c=c: bm_washer(bm, c, (0, -1, 0), 16))
    for c in bk_pts:
        part(C, F, '01643-31645', 'Washer', STEEL, ZN, lambda bm, c=c: bm_washer(bm, c, (0, 0, -1), 16))
    # 4 Guard 561-89-87190 — защитный лист за ступенью (ОЦЕНКА размеров)
    part(C, F, '561-89-87190', 'Guard', STEEL, BK, lambda bm: bm_plate(bm, (1.35, 2.90, 4.40), 0.35, 0.30, 0.0015))

    # ---------- J3240-007002 «Guard» (34 позиции, 104 детали) ----------
    F = F4
    # 1 Guard 561-89-86950 — ограждение площадки (U-рама в плоскости z = 5,02)
    tube_part(C, F, '561-89-86950', 'Guard', [
        [(LAND_GUARD_X[0], 3.20, LAND_GUARD_Z), (LAND_GUARD_X[0], 4.10, LAND_GUARD_Z),
         (LAND_GUARD_X[1], 4.10, LAND_GUARD_Z), (LAND_GUARD_X[1], 3.20, LAND_GUARD_Z)],
        [(LAND_GUARD_X[0], 3.65, LAND_GUARD_Z), (LAND_GUARD_X[1], 3.65, LAND_GUARD_Z)]], BK)
    # 2 Clamp 561-54-61910 ×3, 3 Bolt 01010-81635 ×6, 4 Washer 01643-31645 ×6
    cl7 = [((LAND_GUARD_X[0], 3.40, LAND_GUARD_Z), (0, 1, 0)), ((LAND_GUARD_X[1], 3.40, LAND_GUARD_Z), (0, 1, 0)),
           ((1.35, 4.10, LAND_GUARD_Z), (1, 0, 0))]
    for c, d in cl7:
        c = Vector(c)
        part(C, F, '561-54-61910', 'Clamp', STEEL, S,
             lambda bm, c=c, d=Vector(d): bm_ring(bm, c - d * 0.015, c + d * 0.015, 0.020, 0.0145))
    bp7 = []
    for c, d in cl7:
        for s in (-1, 1):
            off = Vector((0, 0, 0.012 * s)) if d == (0, 1, 0) else Vector((0, 0.012 * s, 0))
            bp7.append(Vector(c) + off + Vector((0, 0, 0.020)))
    for c in bp7:
        part(C, F, '01010-81635', 'Bolt', STEEL, ZN, lambda bm, c=c: bm_bolt(bm, c, (0, 0, 1), 16, _mm(35), wt=_mm(WASH_T[16])))
    for c in bp7:
        part(C, F, '01643-31645', 'Washer', STEEL, ZN, lambda bm, c=c: bm_washer(bm, c, (0, 0, 1), 16))
    # 5 Bolt 01010-81245 (M12×45) ×2, 6 и 7 Washer 01643-31232 ×2 и ×2, 8 Nut 01580-11210 ×2 — стойки к площадке
    bp7b = [Vector((LAND_GUARD_X[0], 3.20, LAND_GUARD_Z)), Vector((LAND_GUARD_X[1], 3.20, LAND_GUARD_Z))]
    for c in bp7b:
        part(C, F, '01010-81245', 'Bolt', STEEL, ZN, lambda bm, c=c: bm_bolt(bm, c, (0, 1, 0), 12, _mm(45), wt=_mm(WASH_T[12])))
    for c in bp7b:
        part(C, F, '01643-31232', 'Washer', STEEL, ZN, lambda bm, c=c: bm_washer(bm, c, (0, 1, 0), 12))
    for c in bp7b:
        part(C, F, '01643-31232', 'Washer', STEEL, ZN, lambda bm, c=c: bm_washer(bm, c, (0, -1, 0), 12))
    for c in bp7b:
        part(C, F, '01580-11210', 'Nut', STEEL, ZN,
             lambda bm, c=c: bm_nut(bm, c + Vector((0, -1, 0)) * _mm(WASH_T[12]), (0, -1, 0), 12), factor=nut_factor(12))
    # 9 Step 561-89-86920 — ступень-коробка площадки (ОЦЕНКА; перфорация не моделируется)
    part(C, F, '561-89-86920', 'Step', 7850.0, YW, lambda bm: bm_tray(bm, LAND_BOX, SHEET))
    # 10 Bolt 01010-81635 ×6 и 11 Washer 01643-31645 ×6 — крепление коробки к раме (по боковым стенкам)
    bx_pts = [Vector((x, 2.95, z)) for x in (LAND_BOX[0], LAND_BOX[1]) for z in (4.62, 4.80, 4.95)]
    for c in bx_pts:
        d = (-1, 0, 0) if c.x < 1.35 else (1, 0, 0)
        part(C, F, '01010-81635', 'Bolt', STEEL, ZN, lambda bm, c=c, d=d: bm_bolt(bm, c, d, 16, _mm(35), wt=_mm(WASH_T[16])))
    for c in bx_pts:
        d = (-1, 0, 0) if c.x < 1.35 else (1, 0, 0)
        part(C, F, '01643-31645', 'Washer', STEEL, ZN, lambda bm, c=c, d=d: bm_washer(bm, c, d, 16))
    # 12 Plate 561-89-85990 — накладка на верхней грани коробки (ОЦЕНКА)
    part(C, F, '561-89-85990', 'Plate', 7850.0, YW, lambda bm: bm_plate(bm, (1.25, 3.201, 4.70), 0.15, 0.0015, 0.12))
    # 13 Bolt 01010-81025 (M10×25) ×2, 14 Washer 01643-31032 ×2 — накладка к коробке
    bn = [Vector((1.20, 3.201, 4.70)), Vector((1.30, 3.201, 4.70))]
    for c in bn:
        part(C, F, '01010-81025', 'Bolt', STEEL, ZN, lambda bm, c=c: bm_bolt(bm, c, (0, -1, 0), 10, _mm(25), wt=_mm(WASH_T[10])))
    for c in bn:
        part(C, F, '01643-31032', 'Washer', STEEL, ZN, lambda bm, c=c: bm_washer(bm, c, (0, -1, 0), 10))
    # 15 Guard 561-89-86970 и 19 Guard 561-89-86991 — боковые наклонные ограждения вдоль лестницы
    for x, tag_pn in ((0.92, '561-89-86970'), (1.78, '561-89-86991')):
        pts = [(x, 0.80, zl(0.80) + 0.02), (x, 1.55, zl(1.55)), (x, 2.25, zl(2.25))]
        tube_part(C, F, tag_pn, 'Guard', [pts, [(x, 1.30, zl(1.30)), (x, 1.90, zl(1.90))]], BK)
    # 16 Clamp 561-54-61910 ×2 и 17 Bolt 01010-81635 ×4 и 18 Washer 01643-31645 ×4 — к ограждению 15
    for x, yy in ((0.92, 1.55), (0.92, 2.25)):
        c = Vector((x, yy, zl(yy)))
        part(C, F, '561-54-61910', 'Clamp', STEEL, S, lambda bm, c=c: bm_ring(bm, c - Vector((0, 0.015, 0)), c + Vector((0, 0.015, 0)), 0.020, 0.0145))
    for x, yy in ((0.92, 1.55), (0.92, 2.25)):
        for s in (-1, 1):
            c = Vector((x + 0.020, yy + 0.012 * s, zl(yy)))
            part(C, F, '01010-81635', 'Bolt', STEEL, ZN, lambda bm, c=c: bm_bolt(bm, c, (1, 0, 0), 16, _mm(35), wt=_mm(WASH_T[16])))
    for x, yy in ((0.92, 1.55), (0.92, 2.25)):
        for s in (-1, 1):
            c = Vector((x + 0.020, yy + 0.012 * s, zl(yy)))
            part(C, F, '01643-31645', 'Washer', STEEL, ZN, lambda bm, c=c: bm_washer(bm, c, (1, 0, 0), 16))
    # 20 Clamp 561-54-61910 ×2, 21 Bolt 01010-81635 ×4, 22 Washer 01643-31645 ×4 — к ограждению 19
    for x, yy in ((1.78, 1.55), (1.78, 2.25)):
        c = Vector((x, yy, zl(yy)))
        part(C, F, '561-54-61910', 'Clamp', STEEL, S, lambda bm, c=c: bm_ring(bm, c - Vector((0, 0.015, 0)), c + Vector((0, 0.015, 0)), 0.020, 0.0145))
    for x, yy in ((1.78, 1.55), (1.78, 2.25)):
        for s in (-1, 1):
            c = Vector((x - 0.020, yy + 0.012 * s, zl(yy)))
            part(C, F, '01010-81635', 'Bolt', STEEL, ZN, lambda bm, c=c: bm_bolt(bm, c, (-1, 0, 0), 16, _mm(35), wt=_mm(WASH_T[16])))
    for x, yy in ((1.78, 1.55), (1.78, 2.25)):
        for s in (-1, 1):
            c = Vector((x - 0.020, yy + 0.012 * s, zl(yy)))
            part(C, F, '01643-31645', 'Washer', STEEL, ZN, lambda bm, c=c: bm_washer(bm, c, (-1, 0, 0), 16))
    # Step Assembly (без номера в ведомости — состав по строкам с потомками): ступени-подножки у низа
    # 23 Step 561-54-88210 ×1 и 24 Step 561-54-88220 ×1 — верхняя и нижняя подножки (ОЦЕНКА размеров)
    tread_y = (0.12, 0.24, 0.36, 0.48)
    tread_pn = ['561-54-88210', '561-54-88220', '569-54-8A550', '569-54-8A550']
    for i, (y, pn) in enumerate(zip(tread_y, tread_pn)):
        part(C, F, pn, 'Step', 7850.0, YW, lambda bm, y=y: bm_box(
            bm, V(1.35, y, 5.49), V(0.25, 0, 0), V(0, 0.006, 0), V(0, 0, 0.09)))
    # 25 Rubber 561-54-8A540 ×2 — резиновые накладки на подножках
    for x in (1.15, 1.55):
        part(C, F, '561-54-8A540', 'Rubber', RUBBER, RB,
             lambda bm, x=x: bm_box(bm, V(x, 0.106, 5.49), V(0.02, 0, 0), V(0, 0.006, 0), V(0, 0, 0.02)))
    # 27 Spacer 569-54-8A590 ×8 — проставки между подножками: 2 по x × 2 по z × 2 зазора между ступенями
    for x in (1.12, 1.58):
        for z in (5.42, 5.55):
            for gy in (0.180, 0.300):
                part(C, F, '569-54-8A590', 'Spacer', STEEL, ZN,
                     lambda bm, x=x, z=z, gy=gy: bm_cyl(bm, V(x, gy - 0.054, z), V(x, gy + 0.054, z), 0.010, seg=10))
    # 28 Plate 428-T86-1650 ×2 — кронштейны подножек (за торцами ступеней)
    for x in (1.085, 1.615):
        part(C, F, '428-T86-1650', 'Plate', 7850.0, S, lambda bm, x=x: bm_plate(bm, (x, 0.30, 5.52), 0.006, 0.20, 0.06))
    # 29 Bolt 01010-81040 (M10×40) ×4, 30 Washer 01643-31032 ×4 — к кронштейнам
    bo4 = [Vector((x, y, 5.46)) for x in (1.085, 1.615) for y in (0.20, 0.40)]
    for c in bo4:
        part(C, F, '01010-81040', 'Bolt', STEEL, ZN, lambda bm, c=c: bm_bolt(bm, c, (0, 0, 1), 10, _mm(40), wt=_mm(WASH_T[10])))
    for c in bo4:
        part(C, F, '01643-31032', 'Washer', STEEL, ZN, lambda bm, c=c: bm_washer(bm, c, (0, 0, 1), 10))
    # 31 Bolt 01010-81045 (M10×45) ×4, 32 Washer 01643-31032 ×4 — к ступеням
    bo5 = [Vector((x, y, 5.46)) for x in (1.20, 1.50) for y in (0.30, 0.44)]
    for c in bo5:
        part(C, F, '01010-81045', 'Bolt', STEEL, ZN, lambda bm, c=c: bm_bolt(bm, c, (0, 0, 1), 10, _mm(45), wt=_mm(WASH_T[10])))
    for c in bo5:
        part(C, F, '01643-31032', 'Washer', STEEL, ZN, lambda bm, c=c: bm_washer(bm, c, (0, 0, 1), 10))
    # 33 Bolt 01010-81235 (M12×35) ×4, 34 Washer 01643-31232 ×4 — подножки к низу ступени 006001 item 1
    bo6 = [Vector((x, 0.70, 5.32)) for x in (1.15, 1.25, 1.45, 1.55)]
    for c in bo6:
        part(C, F, '01010-81235', 'Bolt', STEEL, ZN, lambda bm, c=c: bm_bolt(bm, c, (0, 0, 1), 12, _mm(35), wt=_mm(WASH_T[12])))
    for c in bo6:
        part(C, F, '01643-31232', 'Washer', STEEL, ZN, lambda bm, c=c: bm_washer(bm, c, (0, 0, 1), 12))
    return REG


if __name__ == '__main__':
    OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/hd785_ladder'
    os.makedirs(OUT, exist_ok=True)
    reset()
    C = collection('ladder')
    Mt = std_mats()
    build_ladder(C, Mt)
    objs = [o for o in C.objects if o.type == 'MESH']
    print('ОБЪЕКТОВ:', len(objs), ' ПОЗИЦИЙ (рисунок, номер):', len(REG))
    print('ВЕС, кг (сумма):', round(sum(float(o['mass']) for o in objs if 'mass' in o.keys()), 1))
    export_glb(C, os.path.join(OUT, 'ladder.glb'))
    print('ВЫГРУЗКА:', OUT)
