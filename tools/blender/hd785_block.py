"""Блок цилиндров двигателя KOMATSU SAA12V140E-3 (HD785-7) — каталог LinkOne, рисунок A2010-001001 (Cylinder Block,
32 строки) [К]. Переписан 17.12.2026: вместо двух брусков — одна отливка по рисунку каталога.

Геометрия — hd785_engine_geom (измерено по рисунку A2010-001001): развал 50°, шаг цилиндров 0,190 м, от оси коленвала
до плоскости головок 0,455 м, смещение рядов 0,053 м. Диаметр × ход 140 × 165 мм — мануал стр. 81 [М].

Что построено по рисунку:
  • отливка: две плоскости головок под ±25°, между ними плоская «долина», под наружной кромкой плоскости — вертикальная стенка
    галереи распредвала с окнами толкателей (по 3 на борт, в окнах видны кулачки), ниже — стенки картера с наружными
    рёбрами напротив коренных опор, фланец поддона; в «долине» три прямоугольных окна; отверстия болтов головок;
  • 12 расточек под гильзы (сквозные в картер), полость картера, 7 перегородок с постелями коренных шеек,
    карманы под крышки коренных, два канала распредвалов (по одному на ряд, снаружи ряда — рис. A2410);
  • гильзы 12 (бурт сверху, пояса под уплотнения), кольца гильз 3 × 12; форсунки охлаждения поршней 12 с болтом и шайбой;
    крышки коренных 7 с болтами и шайбами по 2; втулки распредвалов 14 — в каналах на перегородках;
    штифты головок 24 — в плоскостях головок; заглушки и пробки — в отверстиях стенок и торцов.
ОЦЕНКА (нет размеров в источниках, взято по пропорциям рисунка): ширина плоскости головки 0,231 м, полуширина картера
0,265 м, низ блока y −0,145 м, длина блока 1,273 м, диаметр постели коренной шейки 0,130 м (шейка Ø123 + вкладыши),
канал распредвала Ø68 мм (ось — по рис. A2410-001001, ±15 мм), выборки под юбки поршней в перегородках, места заглушек, пробок и штифтов (взяты по рисунку качественно: борт, торец, плоскость).
Система координат двигателя: x — ось коленвала (перёд −x), y — вверх, z — поперёк; ряд sgn = +1 наклонён к +z.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
import hd785_wheel as HW  # noqa: E402
import hd785_frame as HF  # noqa: E402
import hd785_engine_geom as G  # noqa: E402

V_DEG, PITCH, L_DECK, STAGGER, NBANK = G.V_DEG, G.PITCH, G.L_DECK, G.STAGGER, G.NBANK
ALPHA = math.radians(V_DEG / 2.0)
SA, CA = math.sin(ALPHA), math.cos(ALPHA)
BANK_W = 0.231                       # ширина плоскости головки: наружная кромка над галереей распредвала (рис. A2010-001001, A2410-001001)
BORE_R = 0.070                       # цилиндр Ø140 [М]
LINER_R = 0.0775                     # наружный радиус гильзы = расточка блока Ø155 (ОЦЕНКА, см. hd785_engine_geom)
LINER_FL_R, LINER_FL_H = 0.0835, 0.010   # бурт гильзы и его гнездо в плоскости блока (ОЦЕНКА)
LINER_LEN = 0.275                    # длина гильзы: ход 165 + поршень (ОЦЕНКА)
X_HALF = (5 * PITCH + STAGGER) / 2 + 0.135          # полудлина блока 0,6365
MAIN_X = [(j - 3) * PITCH for j in range(7)]        # 7 коренных опор
BULK_T = 0.042                       # толщина перегородки (ОЦЕНКА)
R_SADDLE = 0.065                     # постель коренной шейки Ø130 (ОЦЕНКА)
# 22.12.2026: картер блока сужен и опущен по шести листам каталога (docs/measure/eng_block_width.md): стенка 0,265 → 0,205, фланец поддона
# 0,290 → 0,232, низ −0,145 → −0,196 (мануал стр. 328, виды C4H15020). Всё навесное на стенке берёт место отсюда, а не из чисел
Y_BOT, Y_RAIL = -0.196, -0.166       # низ блока и верх фланца поддона
Z_WALL, Z_RAIL = 0.205, 0.232        # полуширина картера и фланца
Z_CAV = Z_WALL - 0.022               # полуширина полости коленвала: стенка 22 мм под резьбы навесного (размах шатуна 0,166 — qa)
CAM_L, CAM_OFF, CAM_R = 0.330, 0.120, 0.034         # ось распредвала: под наружной кромкой плоскости ряда (рис. A2410-001001), ОЦЕНКА ±15 мм
Y_GAL, Y_BAND = 0.200, 0.120         # низ вертикальной стенки галереи распредвала и начало расширения стенки картера
BAND = [(Z_WALL, 0.090), (0.209, Y_BAND), (0.234, 0.165)]     # контур расширения (|z|, y), рис. 22, вид Z
CAP_HW, CAP_H = 0.125, 0.145         # крышка коренной: полуширина и высота кармана
RHO_CI, RHO_ST, RHO_RB = 7200.0, 7850.0, 1150.0
BLOCK_FILL = 0.80                    # доля металла в отливке (рубашка охлаждения и каналы не моделируются), ОЦЕНКА
RIB_HW, RIB_H = 0.015, 0.014         # наружные рёбра стенок: полуширина и вылет (ОЦЕНКА)
VAL_HX, VAL_HZ, VAL_D = 0.100, 0.050, 0.040          # окна развала: полудлина, полуширина, глубина (ОЦЕНКА)
HEAD_BOLT_R = 0.009                  # отверстия болтов головки (М16, ОЦЕНКА)
CAP7_X1 = X_HALF                     # крышка №7 (6215-99-4180) шире остальных: до заднего торца блока, на ней упорные полукольца
CAP7_XB = (MAIN_X[6] - BULK_T / 2 + X_HALF) / 2     # болты крышки №7 — по её середине
TH_RI, TH_RO, TH_T, TH_RP = 0.064, 0.085, 0.0035, 0.0745   # упорное полукольцо коленвала и радиус его штифтов (ОЦЕНКА)
CAM_PLATE_B = 0.046                  # полушаг болтов упорной пластины распредвала (ОЦЕНКА)
WIN_Y0, WIN_Y1 = 0.262, 0.318        # окна толкателей по высоте (ОЦЕНКА по рисунку)
FIG = "A2010-001001"


def bank_x(i, sgn):
    """x оси цилиндра i (0…5) ряда sgn."""
    return (i - (NBANK - 1) / 2.0) * PITCH + sgn * STAGGER / 2


def bank_pt(sgn, L, off=0.0, x=0.0):
    """Точка в системе двигателя: вдоль оси ряда L от оси коленвала, off — наружу от оси ряда."""
    return Vector((x, L * CA - off * SA, sgn * (L * SA + off * CA)))


def bank_ax(sgn):
    return Vector((0.0, CA, sgn * SA))


def bank_out(sgn):
    return Vector((0.0, -SA, sgn * CA))


def cam_center(sgn, x=0.0):
    return bank_pt(sgn, CAM_L, CAM_OFF, x)


def _weld(o, d=3e-6):
    """Сшить сетку после булевых операций: совпавшие вершины и вырожденные грани дают открытые рёбра."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=d)
    fs = [f for f in bm.faces if f.calc_area() < 1e-13]
    if fs: bmesh.ops.delete(bm, geom=fs, context='FACES')
    ws = [e for e in bm.edges if e.is_wire]
    if ws: bmesh.ops.delete(bm, geom=ws, context='EDGES')
    bd = [e for e in bm.edges if e.is_boundary]
    if bd:
        bmesh.ops.holes_fill(bm, edges=bd, sides=12)
    # многоугольники «с прорезью» вокруг отверстий: стандартная триангуляция Blender иногда затягивает отверстие,
    # поэтому грани с числом вершин > 4 разбиваются здесь корректной тесселяцией
    from mathutils.geometry import tessellate_polygon
    for f in [f for f in bm.faces if len(f.verts) > 4]:
        vs = f.verts[:]; n = f.normal.copy(); sm = f.smooth; mi = f.material_index
        tris = tessellate_polygon([[v.co for v in vs]])
        bmesh.ops.delete(bm, geom=[f], context='FACES_ONLY')
        for a, b, c in tris:
            if len({a, b, c}) < 3: continue
            try:
                t = bm.faces.new((vs[a], vs[b], vs[c]))
            except ValueError:
                continue
            if t.normal.dot(n) < 0: t.normal_flip()
            t.smooth = sm; t.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data); bm.free(); o.data.update()


def side_z(y):
    """Полуширина отливки блока на высоте y (боковая стенка ниже плоскости ряда)."""
    d = (L_DECK * SA, L_DECK * CA); oz = d[0] + BANK_W / 2 * CA
    P = BAND + [(oz, Y_GAL)]
    if y <= P[0][1]: return Z_WALL
    if y >= Y_GAL: return oz
    for (z0, y0), (z1, y1) in zip(P[:-1], P[1:]):
        if y <= y1: return z0 + (z1 - z0) * (y - y0) / (y1 - y0)


def _section():
    """Контур сечения отливки (z, y), против часовой стрелки."""
    d = (L_DECK * SA, L_DECK * CA)
    inner = (d[0] - BANK_W / 2 * CA, d[1] + BANK_W / 2 * SA)
    outer = (d[0] + BANK_W / 2 * CA, d[1] - BANK_W / 2 * SA)
    band = BAND[1]                                  # стенка галереи распредвала вертикальна от кромки плоскости ряда до Y_GAL
    right = [(0.0, Y_BOT), (Z_RAIL, Y_BOT), (Z_RAIL, Y_RAIL), (Z_WALL, Y_RAIL), *BAND, (outer[0], Y_GAL), outer, inner, (inner[0] - 0.012, inner[1] - 0.012)]
    left = [(-z, y) for z, y in right[1:]][::-1]
    return right[1:] + left, band, outer, inner


def _solid_cyl(bm, p0, a, r, L, seg=32):
    a = Vector(a).normalized(); u, v = HF._perp(a); p0 = Vector(p0)
    ra = [bm.verts.new(HF._bl(p0 + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * r)) for k in range(seg)]
    rb = [bm.verts.new(HF._bl(p0 + a * L + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * r)) for k in range(seg)]
    bm.faces.new(ra); bm.faces.new(rb[::-1])
    for k in range(seg):
        bm.faces.new((ra[k], rb[k], rb[(k + 1) % seg], ra[(k + 1) % seg]))


def _boolean(o, bm, op="DIFFERENCE"):
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new("cutter"); bm.to_mesh(me); bm.free()
    t = bpy.data.objects.new("cutter", me); bpy.context.scene.collection.objects.link(t)
    v0 = _vol(o)
    m = o.modifiers.new("b", "BOOLEAN"); m.operation = op; m.solver = "EXACT"; m.object = t
    new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.remove(m); old = o.data; o.data = new; bpy.data.meshes.remove(old)
    bpy.data.objects.remove(t, do_unlink=True); bpy.data.meshes.remove(me)
    v1 = _vol(o)                                      # защита: 20.12.2026 сборка молча сохранила пустой блок (213,7 → 0 дм³)
    if o.name.startswith("cylinder_block") and v0 > 1e-6 and v1 < 0.5 * v0:   # только отливка блока: другие модули законно режут много
        raise RuntimeError(f"блок: булева операция {op} уменьшила объём {v0 * 1e3:.2f} → {v1 * 1e3:.2f} дм³ (вырожденные резцы)")


def _vol(o):
    bm = bmesh.new(); bm.from_mesh(o.data); v = abs(bm.calc_volume()); bm.free(); return v


def _part(coll, M, tag, pn, bm, mat="steel", rho=RHO_ST, smooth=True):
    o = HF._obj(coll, M, tag, bm, mat, rho, smooth)
    return HW._mark(o, tag, pn, o["mass"])


# места мелких деталей — общие для отверстий в отливке и для самих деталей
# привязка головки к плоскости ряда (общая с hd785_head): местные (x вдоль двигателя, z наружу от оси ряда), ОЦЕНКА по рис. A1010-001001A
HEAD_BOLTS = [(-0.080, 0.070), (0.020, 0.094), (0.080, 0.070), (-0.080, -0.070), (0.0, -0.100), (0.080, -0.070)]
HEAD_DOWELS = [(-0.089, -0.035), (0.089, 0.035)]
HEAD_PIPE = (-0.068, -0.100)         # трубка 6210-11-1150 между блоком и головкой (Ø30 по O-ring 07000-73025)


def deck_pt(sgn, i, lx, lz, depth=0.0):
    """Точка плоскости ряда под головкой цилиндра i: (lx, lz) — местные координаты головки; головки левого ряда
    развёрнуты на 180° вокруг оси цилиндра (одна и та же головка на обоих рядах)."""
    return bank_pt(sgn, L_DECK - depth, lz, bank_x(i, sgn) + sgn * lx)


def _deck_dowels():
    return [(deck_pt(sgn, i, lx, lz), bank_ax(sgn)) for sgn in (1, -1) for i in range(NBANK) for lx, lz in HEAD_DOWELS]     # 24


def cam_plate_bolts():
    """Болты 01437-01220 упорных пластин распредвалов на переднем торце блока: точки на торце (по 2 на вал)."""
    return [cam_center(sgn, -X_HALF) + Vector((0, dy, 0)) for sgn in (1, -1) for dy in (-CAM_PLATE_B, CAM_PLATE_B)]


def head_bolt_holes():
    """Резьбовые отверстия болтов головок: по 6 на цилиндр (болты 6217-11-1610 ×36 и 6217-11-1620 ×36)."""
    return [(deck_pt(sgn, i, lx, lz), bank_ax(sgn)) for sgn in (1, -1) for i in range(NBANK) for lx, lz in HEAD_BOLTS]      # 72


# ---- камеры толкателей (в осях головки: x вдоль коленвала, y от плоскости ряда вверх, z наружу); ОЦЕНКА по рис. A2411-001001, A2060
PUSH = [(-0.016, 0.097), (-0.038, 0.097)]                 # колодцы штанг: впуск, выпуск
FW_X = (-0.075, -0.056, 0.002, 0.021)                    # площадка | камера | площадка
FW_Y = (-0.135, -0.045)
FW_Z0 = 0.081
FW_PAD = (0.1470, 0.1474)                                # плоскости площадок осей толкателей
FW_P = (-0.088, 0.158)                                   # ось качания рычагов толкателей (y, z)
_CM = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def deck_matrix(sgn, i):
    """Матрица «оси головки → двигатель» в координатах Blender (левый ряд развёрнут на 180° вокруг оси цилиндра)."""
    c = bank_pt(sgn, L_DECK, 0.0, bank_x(i, sgn))
    m = Matrix.Translation(c) @ Matrix.Rotation(sgn * ALPHA, 4, 'X')
    if sgn < 0:
        m = m @ Matrix.Rotation(math.pi, 4, 'Y')
    return _CM @ m @ _CM.inverted()


def wall_z():
    return L_DECK * SA + BANK_W / 2 * CA


FC_Y = (0.203, 0.327)                                    # крышка толкателей по высоте (двигатель)


def fcover_x(sgn, i):
    a, b = bank_x(i, sgn) + sgn * FW_X[0], bank_x(i, sgn) + sgn * FW_X[3]
    return min(a, b) - 0.022, max(a, b) + 0.022


def fcover_bolts(sgn, i):
    """Точки под головками болтов 6215-21-6450 на стенке блока (4 на крышку)."""
    x0, x1 = fcover_x(sgn, i)
    return [Vector((x, y, sgn * wall_z())) for x in (x0 + 0.007, x1 - 0.007) for y in (FC_Y[0] + 0.007, FC_Y[1] - 0.007)]


def cap_bolt_x(x):
    return CAP7_XB if x == MAIN_X[6] else x


def thrust_pins():
    """Штифты 6210-21-1390 упорных полуколец (по 2 на полукольцо): (точка на поверхности, ось наружу, в крышке?).
    Верхнее заднее — на заднем торце блока; два нижних — на переднем и заднем торцах крышки №7 (рис. A2310-001001)."""
    X = Vector((1, 0, 0)); out = []
    for ang in (-40, 40):
        s_, c_ = TH_RP * math.sin(math.radians(ang)), TH_RP * math.cos(math.radians(ang))
        out.append((Vector((X_HALF, c_, s_)), X, False))
        out.append((Vector((X_HALF, -c_, s_)), X, True))
        out.append((Vector((MAIN_X[6] - BULK_T / 2, -c_, s_)), -X, True))
    return out


def _nozzle_pt(sgn, i):
    return Vector((bank_x(i, sgn), 0.20, 0.0))        # на своде картера, в полосе между расточками рядов


# пробки 6215-81-9510 на стенках (по 6): x −0,285 / −0,095 / 0,095 были под крышками маслоохладителей (рис. 70) — перенесены назад
# на 0,35 / 0,415 / 0,545 (20.12.2026, чертёж установки qa/install_drawing.py), y 0,045 — ОЦЕНКА места
# справа 0,285 / 0,350 — под соединителем 1 фильтра масла (рис. 68) → вперёд −0,62 / −0,55, под корпус водяного насоса (зазор 7 мм)
PLUG_WALL_X = {1: (-0.475, 0.285, 0.350, 0.415, 0.475, 0.545), -1: (-0.620, -0.550, -0.475, 0.415, 0.475, 0.545)}


def _small():
    """(tag, номер, точка на поверхности, ось наружу, вид, радиус): вид plug — резьбовая пробка с шестигранником,
    cup — чашечная заглушка, pin — штифт (наполовину в отверстии), flush — коническая пробка заподлицо."""
    X = Vector((1, 0, 0)); out = []
    for sgn in (1, -1):                               # поз. 15 + 16: пробки масляной магистрали на стенках (по 6) и торцах (по 3)
        for x in PLUG_WALL_X[sgn]:
            out.append(("plug", "6215-81-9510", Vector((x, 0.045, sgn * Z_WALL)), Vector((0, 0, sgn)), "plug", 0.0088))
    for sx in (-1, 1):
        for z in (-0.17, 0.0, 0.17):
            out.append(("plug", "6215-81-9510", Vector((sx * X_HALF, 0.284 if z == 0.0 else (0.03 if sx < 0 else -0.02), z if sx < 0 else z * 0.15 / 0.17)), X * sx, "plug", 0.0088))
    for s in (1, -1):                                 # поз. 9: задние концы каналов распредвалов
        out.append(("plug_expansion", "6210-81-9210", cam_center(s, X_HALF), X, "camcup", CAM_R - 0.0003))
    for sx in (-1, 1):                                # поз. 14: торцы рубашки охлаждения (по 5)
        for s in (1, -1):
            if sx < 0:
                out.append(("plug_expansion", "6210-81-9210", bank_pt(s, 0.40, -0.03, sx * X_HALF), X * sx, "cup", 0.0197))
                out.append(("plug_expansion", "6210-81-9210", bank_pt(s, 0.40, 0.06, sx * X_HALF), X * sx, "cup", 0.0197))
            else:   # сзади верх торца занят корпусом термостатов (рис. 101: y 0,36…0,548, |z| ≤ 0,205) и стыком картера маховика
                    # (верх 0,360): гнёзда на y 0,375 налезали на окна воды Ø27 и болты 10 (20.12.2026). Свободного места над картером
                    # маховика до деки (L 0,455) не хватает 4 мм — заглушки в полости картера маховика, между резьбовыми отверстиями
                    # его болтов (R 0,24…0,28) и вне зоны коленвала: R 0,21…0,22, запас до соседних отверстий ≥ 28 мм. ОЦЕНКА места.
                out.append(("plug_expansion", "6210-81-9210", Vector((X_HALF, 0.20, s * 0.10)), X, "cup", 0.0197))
                out.append(("plug_expansion", "6210-81-9210", Vector((X_HALF, 0.10, s * 0.13)), X, "cup", 0.0197))
        # средняя заглушка: спереди y 0,36; сзади на y 0,36 её гнездо налезало на отверстие болта 10 корпуса термостатов (рис. 101,
        # y 0,376) и на стык картера маховика (верх 0,360) — булева операция блока давала пустую отливку (20.12.2026). Сзади — y 0,25,
        # в полости картера маховика (R 0,25 + 0,02 < 0,312), на 0,05 ниже пробки 6215-81-9510 (y 0,30). Место — ОЦЕНКА.
        out.append(("plug_expansion", "6210-81-9210", Vector((sx * X_HALF, 0.36 if sx < 0 else 0.25, 0.0)), X * sx, "cup", 0.0197))
    for s in (1, -1):                                 # поз. 10: пробки на переднем торце; поз. 12, 13: штифты торцов
        out.append(("plug", "07046-44016", Vector((-X_HALF, 0.215, s * 0.20)), -X, "flush", 0.010))
        out.append(("pin_dowel", "04020-01434", Vector((X_HALF, 0.004, s * 0.172)), X, "pin", 0.007))
        out.append(("pin_dowel", "6127-21-1160", Vector((-X_HALF, -0.06, s * 0.19)), -X, "pin", 0.006))
        out.append(("plug", "07046-42516", Vector((0.30 if s > 0 else -0.42, 0.12, Z_WALL)), Vector((0, 0, 1)), "flush", 0.008))   # поз. 18 (x −0,30 → −0,42:
    out.append(("plug", "07046-42010", Vector((-0.455, 0.12, Z_WALL)), Vector((0, 0, 1)), "flush", 0.007))    # поз. 17 (x 0,06 → −0,455)  место под крышкой
                                                                                                                # маслоохладителя, ОЦЕНКА)
    for k in range(3):                                # поз. 20 + 21: пробки с O-ring на правой стенке сзади (рис., вид Z)
        out.append(("plug", "6215-81-9520", Vector((0.43 + 0.05 * k, -0.04, Z_WALL)), Vector((0, 0, 1)), "plug", 0.0105))
    out.append(("plug", "6215-81-9540", Vector((0.475, 0.115, Z_WALL)), Vector((0, 0, 1)), "plug", 0.012))            # поз. 22 + 23
    return out


ORING_OF = {"6215-81-9510": "6215-81-9710", "6215-81-9520": "6215-81-9720", "6215-81-9540": "6215-81-9740"}


def _casting(coll, M):
    poly, band, outer, inner = _section()
    bm = bmesh.new(); HF._prism_zy(bm, poly, -X_HALF, X_HALF)
    blk = HF._obj(coll, M, "cylinder_block", bm, "steel", RHO_CI, False)
    # 0) наружные вертикальные рёбра стенок картера напротив каждой коренной опоры (рис. A2010-001001; ширина и вылет — ОЦЕНКА)
    bm = bmesh.new()
    for x in MAIN_X:
        for sz in (1, -1):
            HF._box(bm, x - RIB_HW, x + RIB_HW, Y_RAIL - 0.005, band[1] + 0.020, min(sz * (Z_WALL - 0.01), sz * (Z_WALL + RIB_H)), max(sz * (Z_WALL - 0.01), sz * (Z_WALL + RIB_H)))
    _boolean(blk, bm, "UNION")
    # 1) полость картера: шесть отсеков между перегородками (верх — свод под рядами)
    cav = [(-Z_CAV, Y_BOT - 0.01), (Z_CAV, Y_BOT - 0.01), (Z_CAV, 0.02), (0.10, 0.20), (-0.10, 0.20), (-Z_CAV, 0.02)]
    bm = bmesh.new()
    for j in range(6):
        HF._prism_zy(bm, cav, MAIN_X[j] + BULK_T / 2, MAIN_X[j + 1] - BULK_T / 2)
    _boolean(blk, bm)
    # 2) расточки под гильзы с гнездом бурта (один объём на цилиндр), каналы распредвалов
    bm = bmesh.new()
    for sgn in (1, -1):
        for i in range(NBANK):
            x = bank_x(i, sgn); a = bank_ax(sgn)
            # ниже гильзы — выборка в перегородках под юбку поршня в НМТ (R72 от 0,100; ОЦЕНКА по ходу поршня)
            HF._rev(bm, bank_pt(sgn, 0.100, 0.0, x), a, [(0.0005, 0.0), (0.072, 0.0), (0.072, 0.070), (LINER_R, 0.070), (LINER_R, L_DECK - 0.100 - LINER_FL_H),
                                                           (LINER_FL_R, L_DECK - 0.100 - LINER_FL_H), (LINER_FL_R, L_DECK - 0.100 + 0.004),
                                                           (0.0005, L_DECK - 0.100 + 0.004)], 48)
        _solid_cyl(bm, cam_center(sgn, -X_HALF - 0.01), (1, 0, 0), CAM_R, 2 * X_HALF + 0.02, 32)
    _boolean(blk, bm)
    # 3) карманы под крышки коренных в перегородках (снизу)
    bm = bmesh.new()
    for x in MAIN_X:
        HF._box(bm, x - BULK_T / 2 - 0.001, (X_HALF + 0.01) if x == MAIN_X[6] else x + BULK_T / 2 + 0.001, Y_BOT - 0.01, 0.0, -CAP_HW, CAP_HW)
    _boolean(blk, bm)
    # 4) постель коленвала сквозь все перегородки и торцы; окна толкателей на скосах (по 3 на борт)
    bm = bmesh.new()
    _solid_cyl(bm, (-X_HALF - 0.01, 0.0, 0.0), (1, 0, 0), R_SADDLE, 2 * X_HALF + 0.02, 48)
    for k in (-1, 0, 1):                              # три прямоугольных окна развала (закрываются крышками рис. A2030, поз. блока — литьё)
        HF._box(bm, 2 * k * PITCH - VAL_HX, 2 * k * PITCH + VAL_HX, inner[1] - 0.012 - VAL_D, inner[1] + 0.01, -VAL_HZ, VAL_HZ)
    _boolean(blk, bm)
    # 5) отверстия под штифты, пробки, заглушки, болты крышек коренных и болты форсунок
    holes = [(p, -a, 0.004, 0.010) for p, a in _deck_dowels()]
    holes += [(p, -a, 0.0041, 0.0062) for p, a, in_cap in thrust_pins() if not in_cap]
    for tag, pn, p, a, kind, r in _small():
        if kind != "camcup":
            holes.append((p, -a, r + (0.0002 if kind in ("plug", "flush") else 0.0001), 0.012 if kind != "pin" else 0.010))
    for x in MAIN_X:
        holes += [(Vector((cap_bolt_x(x), 0.0, sz * 0.100)), Vector((0, 1, 0)), 0.0125, 0.045) for sz in (1, -1)]
    holes += [(p, -a, HEAD_BOLT_R, 0.045) for p, a in head_bolt_holes()]
    holes += [(deck_pt(sgn, i, *HEAD_PIPE), -bank_ax(sgn), 0.0152, 0.0205) for sgn in (1, -1) for i in range(NBANK)]
    holes += [(p, Vector((1, 0, 0)), 0.0061, 0.016) for p in cam_plate_bolts()]
    import hd785_geartrain as HG
    holes += [(p, Vector((1, 0, 0)), r, L) for p, r, L in HG.block_holes()]
    import hd785_housing as HHS
    holes += [(p, Vector((-1, 0, 0)), r, L) for p, r, L in HHS.block_holes()]
    import hd785_pan as HPN
    holes += [(p, Vector((0, 1, 0)), r, L) for p, r, L in HPN.block_holes()]
    import hd785_oilpump as HOP                       # маслонасос 6219-51-1000: резьба M12 под болты 13, 14 в торце (рис. 66)
    import hd785_waterpump as HWP
    import hd785_fuel_hp as HFU
    holes += HFU.block_holes()                                # резьба болтов кронштейна топливной рейки (A4010-001009)
    holes += HWP.block_holes()                                # гнездо трубы 32, окно и резьба фланца трубы 14, болты кронштейнов (рис. 103, 107)
    import hd785_thermostat as HTH
    holes += HTH.block_holes()                                # резьба болтов 10 корпуса термостатов и окна воды на заднем торце (рис. 101)
    import hd785_oilcooler as HOC
    holes += HOC.block_holes()                                # резьба болтов 7, 8, 9 крышек маслоохладителей, окна воды, сверления масла (рис. 70)
    import hd785_oilfilter as HOF
    holes += HOF.block_holes()                                # резьба болтов 7 соединителя 1, 35 клапана, 24 пластин 23; каналы (рис. 67, 68)
    import hd785_fuelblock as HFB
    holes += HFB.block_holes()                                # резьба болтов топливных блоков A4110-007001 / 007002 (рис. 90, 93)
    holes += HOP.lug_tap_holes() + HOP.valve_tap_holes()      # и M10 под болты 21, 22 клапана 6219-51-2700 в низу блока
    holes += [(Vector((MAIN_X[3], 0.0, sz * 0.118)), Vector((0, 1, 0)), 0.004, 0.0105) for sz in (1, -1)]
    for sgn in (1, -1):
        holes += [(_nozzle_pt(sgn, i) + Vector((0.009, 0, 0)), Vector((0, 1, 0)), 0.0052, 0.012) for i in range(NBANK)]
    bm = bmesh.new()
    for p, a, r, L in holes:
        _solid_cyl(bm, p - a * 0.002, a, r, L + 0.002, 16)
    _boolean(blk, bm)
    _boolean(blk, HOP.env_bm("block"))               # выточка под крышку 8, карманы головок болтов 12, расточка прилива Ø66,5
    import hd785_oilcooler as HOC                     # обработанные площадки под крышки маслоохладителей (рис. 18, 70): рёбра на них срезаны
    bm = bmesh.new()
    for x0, x1, y0, y1, s in HOC.block_pads():
        HF._box(bm, x0, x1, y0, y1, *sorted((s * (Z_WALL - 0.0001), s * 0.330)))
    _boolean(blk, bm)
    bm = bmesh.new()
    for p, a, r, L in HOP.block_channels():          # литой канал: выход насоса → вход клапана (ОЦЕНКА)
        _solid_cyl(bm, p, a, r, L, 24)
    _boolean(blk, bm)
    # 6) камеры толкателей: по одной на цилиндр, открыты наружу (крышки рис. A2060) и на распредвал; площадки осей; колодцы штанг
    bm = bmesh.new()
    for sgn in (1, -1):
        for i in range(NBANK):
            t = bmesh.new()
            poly = [(FW_X[1], FW_Z0), (FW_X[2], FW_Z0), (FW_X[2], FW_PAD[1]), (FW_X[3], FW_PAD[1]), (FW_X[3], 0.24), (FW_X[0], 0.24), (FW_X[0], FW_PAD[0]), (FW_X[1], FW_PAD[0])]
            HF._prism_uv(t, (0, FW_Y[0], 0), (1, 0, 0), (0, 0, 1), (0, -1, 0), HF._ccw(poly), -(FW_Y[1] - FW_Y[0]))
            bmesh.ops.transform(t, matrix=deck_matrix(sgn, i), verts=t.verts)
            me = bpy.data.meshes.new("t"); t.to_mesh(me); t.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    _boolean(blk, bm)
    bm = bmesh.new()
    for sgn in (1, -1):
        for i in range(NBANK):
            t = bmesh.new()
            for k, xc in enumerate(((FW_X[0] + FW_X[1]) / 2, (FW_X[2] + FW_X[3]) / 2)):
                _solid_cyl(t, (xc - 0.003, FW_P[0], FW_PAD[k] + 0.002), (0, 0, -1), 0.0041, 0.024, 12)
                _solid_cyl(t, (xc + 0.006, FW_P[0], FW_PAD[k] + 0.002), (0, 0, -1), 0.0031, 0.0075, 12)
            for lx, lz in PUSH:
                _solid_cyl(t, (lx, 0.002, lz), (0, -1, 0), 0.0095, 0.002 - FW_Y[1] + 0.002, 20)
            bmesh.ops.transform(t, matrix=deck_matrix(sgn, i), verts=t.verts)
            me = bpy.data.meshes.new("t"); t.to_mesh(me); t.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
            for p in fcover_bolts(sgn, i):
                _solid_cyl(bm, p + Vector((0, 0, sgn * 0.002)), (0, 0, -sgn), 0.0041, 0.016, 12)
    _boolean(blk, bm)
    for pl in blk.data.polygons:
        pl.use_smooth = False
    HW._mark(blk, "cylinder_block", "(без номера) Block, Cylinder", _vol(blk) * RHO_CI * BLOCK_FILL)
    return blk


def build_block(coll, M):
    HW._fig(FIG)
    blk = _casting(coll, M)
    # гильзы 6211-22-2220 (поз. 27): бурт сверху, три канавки нижнего пояса; кольца в канавках: 6210-21-2270 (28), -2240 (29), -2230 (30)
    GR = (0.205, 0.219, 0.233)                         # канавки от верха гильзы (ОЦЕНКА)
    for sgn in (1, -1):
        a = bank_ax(sgn)
        for i in range(NBANK):
            x = bank_x(i, sgn); top = bank_pt(sgn, L_DECK, 0.0, x); ro = LINER_R - 0.0003
            prof = [(BORE_R, 0.0), (LINER_FL_R - 0.0003, 0.0), (LINER_FL_R - 0.0003, LINER_FL_H - 0.0001), (ro, LINER_FL_H - 0.0001)]
            for g in GR:
                prof += [(ro, g - 0.002), (ro - 0.0034, g - 0.002), (ro - 0.0034, g + 0.002), (ro, g + 0.002)]
            prof += [(ro, LINER_LEN), (BORE_R, LINER_LEN)]
            bm = bmesh.new(); HF._rev(bm, top, -a, prof, 48); _part(coll, M, "liner", "6211-22-2220", bm)
            for g, (tag, pn) in zip(GR, (("seal_crevice", "6210-21-2270"), ("o_ring_center", "6210-21-2240"), ("o_ring_lower", "6210-21-2230"))):
                bm = bmesh.new(); HF._oring(bm, top - a * g, a, 2 * (ro - 0.0033), 0.0016); _part(coll, M, tag, pn, bm, "rubber", RHO_RB)
            # форсунка охлаждения поршня 6219-21-1950 (24), болт 01437-01025 (25), шайба 01643-51032 (26): на своде картера
            c = _nozzle_pt(sgn, i)
            # корпус вытянут вдоль оси двигателя и не выходит за |z| 10 мм: юбка поршня в НМТ проходит рядом (проверка пересечений)
            bm = bmesh.new(); HF._box(bm, c.x - 0.016, c.x + 0.020, c.y - 0.010, c.y - 0.0002, -0.010, 0.010)
            HF._tube(bm, Vector((c.x - 0.009, c.y - 0.010, sgn * 0.005)) - a * 0.004, a, 0.0015, 0.0035, 0.004 + 0.008, 12)
            _part(coll, M, "nozzle", "6219-21-1950", bm)
            HF._drill(bpy.data.objects[coll.objects[-1].name], [(Vector((c.x + 0.009, c.y - 0.010, 0.0)), Vector((0, 1, 0)), 0.0052, 0.0098)])
            pb = Vector((c.x + 0.009, c.y - 0.010, 0.0))
            bm = bmesh.new(); HF._washer(bm, pb, (0, -1, 0), 0.010, 0.002); _part(coll, M, "nozzle_washer", "01643-51032", bm)
            bm = bmesh.new(); HF._bolt(bm, pb + Vector((0, -0.002, 0)), (0, -1, 0), 0.010, 0.002 + 0.012 + 0.010); _part(coll, M, "nozzle_bolt", "01437-01025", bm)
    # крышки коренных (поз. 2, 3, 4), болты 6215-21-1710 (6), шайбы 01643-32460 (7): в карманах перегородок
    cap_pn = ["6215-99-4160", "6215-99-4160", "6215-99-4160", "6215-99-4170", "6215-99-4160", "6215-99-4160", "6215-99-4180"]
    arc = [(R_SADDLE * math.cos(math.pi * k / 24), min(-0.0004, -R_SADDLE * math.sin(math.pi * k / 24))) for k in range(25)]
    g = 0.0004
    for j, x in enumerate(MAIN_X):
        half = [(0.0, -R_SADDLE)] + [q for q in arc if q[0] > 1e-9][::-1] + [(CAP_HW - g, -g), (CAP_HW - g, -0.075), (0.074, -0.075), (0.060, Y_BOT + 0.004), (0.0, Y_BOT + 0.004)]
        x0c, x1c = x - BULK_T / 2 + g, (CAP7_X1 if j == 6 else x + BULK_T / 2 - g)
        bm = bmesh.new(); HF._prism_zy(bm, HF._ccw(half), x0c, x1c)
        cap = _part(coll, M, "main_cap", cap_pn[j], bm, smooth=False)
        bm = bmesh.new(); HF._prism_zy(bm, HF._ccw([(-z, y) for z, y in half]), x0c, x1c)
        _boolean(cap, bm, "UNION")
        xb = cap_bolt_x(x)
        HF._drill(cap, [(Vector((xb, -0.075, sz * 0.100)), Vector((0, 1, 0)), 0.0125, 0.080) for sz in (1, -1)])
        if j == 6:
            HF._drill(cap, [(p, -a, 0.0041, 0.0062) for p, a, in_cap in thrust_pins() if in_cap])
        if j == 3:
            HF._drill(cap, [(Vector((x, -0.0105, sz * 0.118)), Vector((0, 1, 0)), 0.004, 0.012) for sz in (1, -1)])
        cap["mass"] = float(_vol(cap) * RHO_ST)
        for sz in (1, -1):
            bm = bmesh.new(); HF._washer(bm, (xb, -0.075, sz * 0.100), (0, -1, 0), 0.024, 0.004); _part(coll, M, "main_washer", "01643-32460", bm)
            bm = bmesh.new(); HF._bolt(bm, (xb, -0.079, sz * 0.100), (0, -1, 0), 0.024, 0.004 + 0.075 + 0.040); _part(coll, M, "main_bolt", "6215-21-1710", bm)
    for sz in (1, -1):                                  # поз. 5: штифты крышки №4 (между крышкой и блоком)
        bm = bmesh.new(); HF._cyl(bm, (MAIN_X[3], -0.0098, sz * 0.118), (0, 1, 0), 0.0039, 0.0196, 12); _part(coll, M, "cap_dowel", "04020-00820", bm)
    # втулки распредвалов 6210-21-1491 ×14: по 7 на ряд, в канале на каждой перегородке
    for sgn in (1, -1):
        for x in MAIN_X:
            bm = bmesh.new(); HF._tube(bm, cam_center(sgn, x - 0.020), (1, 0, 0), CAM_R - 0.004, CAM_R - 0.0002, 0.040, 32)
            _part(coll, M, "camshaft_bushing", "6210-21-1491", bm)
    for p, a, in_cap in thrust_pins():                  # поз. 19: 6 мм в блоке/крышке, 3 мм в полукольце
        bm = bmesh.new(); HF._cyl(bm, p - a * 0.006, a, 0.004, 0.006 + TH_T - 0.0005, 12); _part(coll, M, "metal_thrust_pin", "6210-21-1390", bm)
    for p, a in _deck_dowels():                         # поз. 11: штифты головок, наполовину в плоскости блока
        bm = bmesh.new(); HF._cyl(bm, p - a * 0.0098, a, 0.0039, 0.020, 12); _part(coll, M, "pin_dowel", "04020-00820", bm)
    for tag, pn, p, a, kind, r in _small():
        bm = bmesh.new()
        if kind == "plug":
            HF._cyl(bm, p - a * 0.0118, a, r, 0.0118, 16)
            HF._rev(bm, p + a * 0.0032, a, [(HF.TINY, 0), (r * 1.55, 0), (r * 1.55, 0.008), (HF.TINY, 0.008)], 6)
            HF._rev(bm, p, a, [(HF.TINY, 0), (r * 0.9, 0), (r * 0.9, 0.0032), (HF.TINY, 0.0032)], 12)
        elif kind == "flush":
            HF._cyl(bm, p - a * 0.0118, a, r, 0.0118, 16)
        elif kind == "pin":
            HF._cyl(bm, p - a * 0.0098, a, r, 0.020, 12)
        else:
            HF._rev(bm, p - a * 0.010, a, [(HF.TINY, 0.0), (r, 0.0), (r, 0.009), (r - 0.002, 0.009), (r - 0.002, 0.002), (HF.TINY, 0.002)], 24)
        _part(coll, M, tag, pn, bm)
        if pn in ORING_OF:
            bm = bmesh.new(); HF._oring(bm, p + a * 0.0016, a, 2 * r * 0.9 + 0.0006, 0.0015); _part(coll, M, "o_ring", ORING_OF[pn], bm, "rubber", RHO_RB)
    return coll
