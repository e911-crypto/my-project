"""Блок цилиндров двигателя KOMATSU SAA12V140E-3 (HD785-7) — каталог LinkOne, рисунок A2010-001001 (Cylinder Block,
32 строки) [К]. Переписан 17.12.2026: вместо двух брусков — одна отливка по рисунку каталога.

Геометрия — hd785_engine_geom: развал 50°, шаг цилиндров 0,199 м, от оси коленвала до плоскости головок 0,474 м, смещение рядов
0,053 м (левый ряд впереди). Таблицы — docs/measure/eng_pitch.md, eng_block_width.md, head_valvetrain_A1010_A2411.md. Диаметр × ход 140 × 165 мм — мануал стр. 81 [М].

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
import json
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
import hd785_ext_lib as X_  # noqa: E402
import hd785_sdf as SD  # noqa: E402

V_DEG, PITCH, L_DECK, STAGGER, NBANK = G.V_DEG, G.PITCH, G.L_DECK, G.STAGGER, G.NBANK
ALPHA = math.radians(V_DEG / 2.0)
SA, CA = math.sin(ALPHA), math.cos(ALPHA)
BANK_IN, BANK_OUT = 0.1157, 0.1807    # плоскость ряда от оси цилиндра: к развалу и наружу; ширина 296 — кромки по всей длине на рис. 81, 64, 18 (296,5 / 297 / 295); было 111 / 177
BORE_R = 0.070                       # цилиндр Ø140 [М]
LINER_R = 0.0775                     # наружный радиус гильзы = расточка блока Ø155 (ОЦЕНКА, см. hd785_engine_geom)
LINER_FL_R, LINER_FL_H = 0.08525, 0.010  # гнездо бурта Ø170,5 (бурт Ø170 — фото 6211-22-2220 и рис. 81); высота — ОЦЕНКА
LINER_LEN = 0.275                    # длина гильзы: ход 165 + поршень (ОЦЕНКА)
X_HALF = 2.5 * PITCH + STAGGER / 2 + 0.1125      # полудлина блока 631,5: от оси крайнего цилиндра до торца 112,5 (рис. 18, 81); по углам плоскостей рис. 18 — 626 ± 6
MAIN_X = [(j - 3) * PITCH for j in range(7)]        # 7 коренных опор
BULK_T = 0.050                       # толщина перегородки: шейка между щеками 60, вкладыш 48 (рис. 59); ОЦЕНКА ±3
R_SADDLE = 0.0785                    # постель под вкладыш: Ø157 (рис. 59: шейка Ø150, вкладыш снаружи R 79)
# 22.12.2026: картер блока сужен и опущен по шести листам каталога (docs/measure/eng_block_width.md): стенка 0,265 → 0,205, фланец поддона
# 0,290 → 0,232, низ −0,145 → −0,196 (мануал стр. 328, виды C4H15020). Всё навесное на стенке берёт место отсюда, а не из чисел
Y_BOT, Y_RAIL = -0.196, -0.166       # низ блока и верх фланца поддона
Z_WALL, Z_RAIL = 0.205, 0.232        # полуширина картера и фланца
R_CAV = 0.190                        # полость коленвала: противовес R 184 (рис. 59) + 6 мм
Z_CAV = 0.189                        # полуширина полости ниже оси; стенка 16 мм (ОЦЕНКА: наружная 205 по рис. 81/22/25, противовес 184)
CAM_L, CAM_OFF, CAM_R = 0.3587, 0.1351, 0.034       # ось распредвала y 268, |z| 274 (рис. 63, 81, 22); расточка — ОЦЕНКА
L_WALL = 0.318                       # низ наклонной стенки ряда (плоскость BANK_OUT, параллельная оси цилиндров): рис. 41, 81, 22
Y_BAND = 0.120                       # начало расширения стенки картера
BAND = [(Z_WALL, 0.090), (0.209, Y_BAND), (0.245, 0.173)]     # контур расширения (|z|, y), рис. 22, вид Z
CAP_HW, CAP_H = 0.128, 0.152         # крышка коренной (рис. 18, k 0,3202): полуширина 128, высота 152; болты через 210 мм
CAP_BZ, CAP_BL = 0.105, 0.259        # полушаг болтов крышки и длина стержня 6215-21-1710 под фланцем (рис. 18: 265 мм от конца до фланца)
RHO_CI, RHO_ST, RHO_RB = 7200.0, 7850.0, 1150.0
BLOCK_FILL = 0.80                    # доля металла в отливке (рубашка охлаждения и каналы не моделируются), ОЦЕНКА
VAL_HX, VAL_HZ, VAL_D = 0.0855, 0.0450, 0.040        # окна развала: 171 × 90 (рис. 81, замер 23.12.2026; было 105), шаг 2 × 199; глубина — ОЦЕНКА
VAL_SK, VAL_R = 0.118, 0.008         # окна и крышки развала — параллелограммы: L.H. край сдвинут назад на 0,118 от |z| (рис. 81: 13,7 мм на 116; рис. 18, 25 — так же). 23.12.2026
EXH_BR = [(0.537, 0.070), (0.537, 0.014), (0.609, 0.071), (0.609, -0.071)]      # (x, z) резьбы М12 на палубе развала сзади — опора выпуска 561-02-81141 (рис. 176); места: рис. 81, 18, 25 (вид Z), ± 2 мм
HEAD_BOLT_R = 0.0083                 # отверстия болтов головки М16 (шайба 01643-51645, стержень на рис. 0)
CAP7_X1 = X_HALF                     # крышка №7 (6215-99-4180) шире остальных: до заднего торца блока, на ней упорные полукольца
CAP7_XB = (MAIN_X[6] - BULK_T / 2 + X_HALF) / 2     # болты крышки №7 — по её середине
CAP7_PINS = [Vector((CAP7_XB + 0.020, 0.0, sz * 0.117)) for sz in (1, -1)]      # поз. 5 рис. 18 на стыке крышки №7; место — ОЦЕНКА
TH_RI, TH_RO, TH_T, TH_RP = 0.0798, 0.090, 0.0035, 0.0849   # упорное полукольцо (рис. 59 поз. 8: R 79,7…89,9), штифты под ±32°; толщина — ОЦЕНКА
CAM_PLATE_BOLTS = {1: ((0.320, 0.268), (0.221, 0.285)), -1: ((0.316, -0.293), (0.226, -0.253))}      # болты упорных пластин на переднем торце (y, z): рис. 81
WIN_Y0, WIN_Y1 = 0.262, 0.318        # окна толкателей по высоте (ОЦЕНКА по рисунку)
FIG = "A2010-001001"


def bank_x(i, sgn):
    """x оси цилиндра i (0…5) ряда sgn."""
    return (i - (NBANK - 1) / 2.0) * PITCH - sgn * STAGGER / 2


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


def _outline():
    """Точки правой стенки снизу вверх (|z|, y): картер, расширение, наклонная стенка ряда, наружная и внутренняя кромки плоскости ряда."""
    q = lambda L, off: (L * SA + off * CA, L * CA - off * SA)
    return [*BAND, q(L_WALL, BANK_OUT), q(L_DECK, BANK_OUT), q(L_DECK, -BANK_IN)]


def side_z(y):
    """Полуширина отливки блока на высоте y (боковая стенка ниже плоскости ряда)."""
    P = _outline()[:-1]
    if y <= P[0][1]: return Z_WALL
    if y >= P[-1][1]: return P[-1][0]
    for (z0, y0), (z1, y1) in zip(P[:-1], P[1:]):
        if y <= y1: return z0 + (z1 - z0) * (y - y0) / (y1 - y0)


def _section():
    """Контур сечения отливки (z, y), против часовой стрелки. Развал — плоский между внутренними кромками рядов (рис. 81)."""
    P = _outline()
    right = [(Z_RAIL, Y_BOT), (Z_RAIL, Y_RAIL), (Z_WALL, Y_RAIL), *P]
    left = [(-z, y) for z, y in right][::-1]
    return right + left, BAND[1], P[-2], P[-1]


def val_window(x0, hx=VAL_HX, hz=VAL_HZ, r=VAL_R, n=5):
    """Контур окна развала (x, z): параллелограмм со скосом VAL_SK и углами r."""
    P = [Vector((x0 + a * hx + VAL_SK * b * hz, b * hz)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; out = []
    for i, p in enumerate(P):
        u, v = (P[i - 1] - p).normalized(), (P[(i + 1) % 4] - p).normalized(); h = math.acos(max(-1.0, min(1.0, u.dot(v)))) / 2
        c = p + (u + v).normalized() * (r / math.sin(h)); q0 = p + u * (r / math.tan(h)) - c; q1 = p + v * (r / math.tan(h)) - c; a0 = math.atan2(q0.y, q0.x); da = (math.atan2(q1.y, q1.x) - a0 + math.pi) % (2 * math.pi) - math.pi
        out += [(c.x + r * math.cos(a0 + da * k / n), c.y + r * math.sin(a0 + da * k / n)) for k in range(n + 1)]
    return out


def _prism_xz(bm, poly, y0, y1):
    """Призма вдоль y по контуру (x, z); сетка — в осях Blender (x, −z, y), как у HF._box."""
    A = [bm.verts.new((x, -z, y0)) for x, z in poly]; B = [bm.verts.new((x, -z, y1)) for x, z in poly]; n = len(poly); F = [bm.faces.new(A), bm.faces.new(B[::-1])]
    F += [bm.faces.new((A[i], B[i], B[(i + 1) % n], A[(i + 1) % n])) for i in range(n)]; bmesh.ops.recalc_face_normals(bm, faces=F)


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
# болты — по 10 фото прокладки 6210-17-1814 (R 98,2 ± 0,2; рис. 81 совпадает); первые три — длинные 6217-11-1610 на верхнем борту, остальные — 6217-11-1620 ниже на 37,6
HEAD_BOLTS = [(-0.0674, -0.0713), (0.0844, -0.0500), (-0.0847, 0.0499), (0.0677, 0.0712), (0.0129, -0.0972), (-0.0300, 0.0937)]
HEAD_DOWELS = [(-0.0556, -0.0901), (0.0630, 0.0958)]      # фото низа головки, прокладка 19
HEAD_PIPE = (0.0155, 0.1279)         # трубка 6210-11-1150 (рис. 0 поз. 5): Ø25 (кольцо 07000-73025 = G25) × 93, внутри — штанга впуска
PIPE_D = 0.008                       # глубина гнезда трубки в блоке (ОЦЕНКА)


def deck_pt(sgn, i, lx, lz, depth=0.0):
    """Точка плоскости ряда под головкой цилиндра i: (lx, lz) — местные координаты головки; головки правого ряда
    развёрнуты на 180° вокруг оси цилиндра (одна и та же головка на обоих рядах)."""
    return bank_pt(sgn, L_DECK - depth, lz, bank_x(i, sgn) + sgn * lx)


def _deck_dowels():
    return [(deck_pt(sgn, i, lx, lz), bank_ax(sgn)) for sgn in (1, -1) for i in range(NBANK) for lx, lz in HEAD_DOWELS]     # 24


def cam_plate_bolts():
    """Болты 01437-01220 упорных пластин распредвалов на переднем торце блока: точки на торце (по 2 на вал)."""
    return [Vector((-X_HALF, y, z)) for sgn in (1, -1) for y, z in CAM_PLATE_BOLTS[sgn]]


def head_bolt_holes():
    """Резьбовые отверстия болтов головок: по 6 на цилиндр (болты 6217-11-1610 ×36 и 6217-11-1620 ×36)."""
    return [(deck_pt(sgn, i, lx, lz), bank_ax(sgn)) for sgn in (1, -1) for i in range(NBANK) for lx, lz in HEAD_BOLTS]      # 72


# ---- камеры толкателей (в осях головки: x вдоль коленвала, y от плоскости ряда вверх, z наружу); рис. A2411-001001, A2060, таблица
# docs/measure/head_valvetrain_A1010_A2411.md. Вал рычагов привёрнут к наружной плоскости стенки ряда, рычаги входят в окно
PUSH = [(0.0155, 0.1279), (-0.0365, 0.1270)]             # штанги: впуск, выпуск (прокладка 6210-17-1814, фото низа головки)
FW_WIN = [(-.050, -.120), (-.032, -.138), (.049, -.138), (.049, -.040), (-.050, -.040)]     # окно в наружной стенке (x, y): штриховой контур рис. 64, выпрямленный на плоскость стенки (от отверстий вала), ±3 мм
FW_X = (-0.057, 0.041)                                   # камера за стенкой по длине: рычаги с осями роликов занимают −55…+34 (фото 09, 10)
FW_Y = (-0.138, -0.030)                                  # камера по высоте: гнездо штанги на полном ходе до −36 (ОЦЕНКА)
FW_WT = 0.012                                            # толщина наружной стенки у окна (ОЦЕНКА)
FW_Z0 = 0.106                                            # глубина камеры — до внутреннего края расточки распредвала
FW_P = (-0.058, 0.185)                                   # ось рычагов толкателей (y, z): вал Ø22,2 с лысками на стенке; рис. 64 — y −60 (отверстия), −65 (наклон рычага), вертикаль штанги — −60; рис. 81 — −48,5 (расходится)
FW_BOLT = (-0.0622, 0.0655)                              # болты вала 6210-41-2450, шаг 127,7 (фото 2400): ступица рычага на 6,2 мм дальше ролика (фото 2320-09); рис. 81 — −60,4 / +67,3
FC = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "follower_cover_6215-21-6431.json")))      # контур и отверстия прокладки крышки (фото 6431-02), мм
R_WELL = 0.011                                           # колодцы штанг в блоке
CAM_JX = (-0.604, -0.446, -0.247, -0.048, 0.151, 0.350, 0.598)     # опоры распредвала левого ряда (рис. 63); правый — зеркально
_CM = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def cam_x(sgn):
    """x семи опор распредвала ряда sgn, спереди назад."""
    return CAM_JX if sgn > 0 else tuple(-x for x in CAM_JX[::-1])


def deck_matrix(sgn, i):
    """Матрица «оси головки → двигатель» в координатах Blender (правый ряд — та же деталь, развёрнутая на 180° вокруг оси цилиндра)."""
    c = bank_pt(sgn, L_DECK, 0.0, bank_x(i, sgn))
    m = Matrix.Translation(c) @ Matrix.Rotation(sgn * ALPHA, 4, 'X')
    if sgn < 0:
        m = m @ Matrix.Rotation(math.pi, 4, 'Y')
    return _CM @ m @ _CM.inverted()


def fcover_bolts():
    """Болты крышки толкателей в осях головки (x, y) на плоскости z = BANK_OUT."""
    return [(x / 1e3, y / 1e3) for x, y, r in FC["holes"] if abs(y + 95.0) > 10.0]


def fcover_free():
    """Боковая пара отверстий крышки (y −95): в блоке и прокладке есть (рис. 81, фото), болтов на рис. A2060 к ней нет."""
    return [(x / 1e3, y / 1e3) for x, y, r in FC["holes"] if abs(y + 95.0) <= 10.0]


def cap_bolt_x(x):
    return CAP7_XB if x == MAIN_X[6] else x


def thrust_pins():
    """Штифты 6210-21-1390 упорных полуколец (по 2 на полукольцо): (точка на поверхности, ось наружу, в крышке?).
    Верхнее заднее — на заднем торце блока; два нижних — на переднем и заднем торцах крышки №7 (рис. A2310-001001)."""
    X = Vector((1, 0, 0)); out = []
    for ang in (-32, 32):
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
PLUG_DECK_X = (-0.6085, -0.4535, -0.2535, -0.0545, 0.1445, 0.3435, 0.6045)     # поз. 15 на наружной кромке плоскости ряда L.H. (рис. 81); R.H. — разворот на 180°
FRONT_CUPS = ((0.148, -0.226), (0.140, -0.178), (0.023, -0.210), (0.293, 0.003), (0.238, 0.224))     # поз. 14 Ø31, передний торец (y, z), рис. 81
FRONT_44016 = ((0.275, -0.148), (0.189, -0.252))                                                     # поз. 10 Ø40, передний торец
REAR_CUPS = ((0.227, 0.220), (0.133, 0.179), (0.286, -0.002), (0.133, -0.180), (0.015, -0.210))      # поз. 14, задний торец, рис. 18 вид Z
FRONT_DOWELS = ((-0.064, 0.186), (0.324, -0.144))                                                    # поз. 12 04020-01434: штифты картера шестерён
REAR_DOWELS = ((0.004, 0.172), (0.004, -0.172))                                                      # поз. 13 6127-21-1160: рис. 56 и 18
PORT20 = ((0.096, 0.192), (0.163, 0.192), (0.2275, 0.192))      # поз. 20 на приливе под поясом L.H. (x, y): рис. 25 при k 0,3743 от болтов C / D кронштейна рейки (Δx 215 = 215), шаг бора 198,6; y −4…6 мм в пределах точности рисунка — выключатель задевал крышку толкателей на 2,8; было (53…186; 194) по рис. 18 / 22 — рейка L.H. задевала датчик на 4,2 мм
Z_P20 = 0.290
FL1740 = (-0.505, 0.186, 0.290)                         # крышка 6219-21-1740 (рис. 25 поз. 8) вместо пробки 15 под поясом L.H. у цилиндра 1; её болт — на 35 мм позади (рис. 25, ±5 мм; было 30 впереди, ОЦЕНКА)
PLUG9210_RH = (-0.090, -0.105, -0.2515)                # заглушка 6215-21-9210 на перемычке R.H. (рис. 25 поз. 17, вид Z, ±25 мм, ОЦЕНКА); z — стенка по лучу, x −80: вся заглушка на утолщённой части стенки (была на 20 мм внутри металла)
DIP_BOSS = (-0.215, -0.150, -0.236)                    # вертикальная бобышка фланца R.H. под втулку 6215-21-5490 (рис. 25 поз. 16, ±25 мм, ОЦЕНКА)
BOSS_P22 = (-0.038, 0.105)                                                                           # наклонный прилив пробки поз. 22 на стенке L.H. (x, y): рис. 18
# бобышки кронштейна рейки (рис. 80, две нижние — и на рис. 18): места и плоскость — hd785_fuel_rails.BLOCK_B, Z_BOSS


R_P15 = 0.0070                                                                                        # 6215-81-9510: M14 × 1,5, буртик Ø18,5 × 5 (фото: шаг / Ø резьбы 0,105, буртик / Ø 1,32; отверстие на рис. 81 Ø13,8)


def _small():
    """(tag, номер, точка на поверхности, ось наружу, вид, радиус): plug — пробка с внутренним шестигранником, sunk — то же в цековке заподлицо,
    disc — тарельчатая заглушка 07046-DDDTT, cup — чашечная 6210-81-9210 (Ø31, рис. 81), pin — штифт. Места — рис. 18 и 81 (docs/measure/eng_block_width.md)."""
    X = Vector((1, 0, 0)); Z = Vector((0, 0, 1)); out = []; pl = "6215-81-9510"
    for s in (1, -1):                                 # поз. 15 + 16: 14 на кромках рядов; ещё 4 — торцы, стенка L.H. и низ R.H. (мест на рис. 19 при количестве 18)
        for x in PLUG_DECK_X:
            out.append(("plug", pl, bank_pt(s, L_DECK, 0.163, s * x), bank_ax(s), "sunk", R_P15))
    out += [("plug", pl, Vector((-X_HALF, 0.322, -0.3144)), -X, "plug", R_P15), ("plug", pl, Vector((X_HALF, 0.318, 0.314)), X, "plug", R_P15),
            ("plug", pl, Vector((0.106 + DQ, -0.178, -Z_RH + 0.0007)), -Z, "plug", R_P15)]
    out += [("plug_expansion", "6210-81-9210", Vector((-X_HALF, y, z)), -X, "cup", 0.0155) for y, z in FRONT_CUPS]
    out += [("plug_expansion", "6210-81-9210", Vector((X_HALF, y, z)), X, "cup", 0.0155) for y, z in REAR_CUPS]
    out += [("plug_expansion", "6210-81-9210", Vector((x, Y_BOT, -0.208)), Vector((0, -1, 0)), "cup", 0.0155) for x in (-0.029, 0.0395)]     # поз. 9: снизу перемычки R.H. (вид Z)
    out += [("plug", "07046-44016", Vector((-X_HALF, y, z)), -X, "disc", 0.020) for y, z in FRONT_44016]                                      # поз. 10
    out += [("pin_dowel", "04020-01434", Vector((-X_HALF, y, z)), -X, "pin", 0.007) for y, z in FRONT_DOWELS]                                 # поз. 12
    out += [("pin_dowel", "6127-21-1160", Vector((X_HALF, y, z)), X, "pin", 0.007) for y, z in REAR_DOWELS]                                   # поз. 13
    out += [("plug", "07046-42516", bank_pt(1, L_DECK, 0.133, x), bank_ax(1), "disc", 0.0125) for x in (-0.219, 0.179)]                       # поз. 18: плоскость ряда L.H.
    out.append(("plug", "07046-42010", Vector((-0.424, -0.145, 0.2322)), Z, "disc", 0.010))                                                   # поз. 17: бобышка Ø42 L.H.; выноска 17 есть и на виде Z (x −0,262), количество по каталогу 1
    out += [("plug", "6215-81-9520", Vector((x, y, Z_P20)), Z, "plug", 0.0090) for x, y in PORT20]                                            # поз. 20 + 21 (на двигателе вместо них датчики A2011)
    out.append(("plug", "6215-81-9540", Vector((BOSS_P22[0], BOSS_P22[1], Z_WALL + 0.030)), Z, "plug", 0.012))                            # поз. 22 + 23
    return out


ORING_OF = {"6215-81-9510": "6215-81-9710", "6215-81-9520": "6215-81-9720", "6215-81-9540": "6215-81-9740"}


# --- стенки и передний торец по рис. 18 (вид спереди слева и вид Z) и 81; мм → м, ±6 мм
RAIL_BOSS = {1: (-0.478, -0.429, -0.371, -0.292, -0.110, -0.062, 0.060, 0.138, 0.186, 0.325), -1: (0.571, 0.438, 0.351, -0.309)}      # 0,229 и −0,182 были под прежние кронштейны 11 / 20; настоящие бобышки даёт hd785_waterpump.block_bosses()
RAIL_BOSS_Y, RAIL_BOSS_R = -0.180, 0.013                  # горизонтальные бобышки фланца поддона с резьбой М10 под скобы и кронштейны других групп
Z_RH = 0.252                                             # правая стенка: обработанная плоскость под маслоохладители и фильтр масла. Было 0,232; вид справа (мануал стр. 328):
#   порты труб 15 / 16 дают 254, верхний ряд болтов крышек y 182 — 247 (±5). Контуры ниже сняты с изометрии рис. 18 для 0,232 и сдвигаются вдоль взгляда на DQ по x и y
DQ = Z_RH - 0.232
COOL_POCK = tuple((a + DQ, b + DQ) for a, b in ((-0.478, -0.038), (0.105, 0.575)))           # две ниши маслоохладителей (x0, x1): шаг 598 = 3 × 199; y 0…0,147; дно — стенка |z| 205
COOL_PAD = ([(-502, -14), (-455, -14), (-442, -18), (-442, -115), (-432, -141), (-406, -165), (-342, -167), (-315, -135), (-251, -56), (-14, -46), (-14, 185), (-502, 185)],
            [(81, -82), (117, -82), (164, -36), (272, -23), (326, -39), (362, -25), (452, -11), (467, -47), (525, -59), (618, -8), (606, 185), (81, 185)])      # обработанные приливы ниш, волнистая нижняя кромка (рис. 18, вид Z), мм; низ под фланцем колена 36 — по рис. 103 (±8), 23.12.2026
COOL_PAD = tuple([(x + DQ * 1e3, y + DQ * 1e3) for x, y in q] for q in COOL_PAD)
COOL_Y, COOL_RIM = (0.000 + DQ, 0.147 + DQ), 0.024
RH_ISLE = (-0.125 + DQ, 0.117 + DQ)                                # перемычка между нишами до фланца поддона — каналы масла
LH_PAD = (-0.243, 0.020, -0.185, -0.028)                 # площадка топливного блока A4110 L.H. (x0, x1, y0, y1), вылет 14 мм
LH_PAD_B = [(-0.220, -0.062), (-0.220, -0.092), (-0.218, -0.150), (-0.002, -0.058), (-0.002, -0.093), (-0.002, -0.149), (-0.042, -0.141)]
LH_BAY = (-0.505, -0.411)                                # отсек стенки L.H. с портом Ø42 (x −0,457; y −0,112) и двумя болтами
WATER_WIN = [(-0.100, 0.373), (0.095, 0.373), (0.103, 0.389), (0.097, 0.406), (0.103, 0.423), (0.103, 0.438), (0.096, 0.443), (-0.092, 0.446), (-0.102, 0.436), (-0.103, 0.418),
             (-0.097, 0.406), (-0.103, 0.388)]           # водяное окно переднего торца (z, y): рис. 81
OVAL_WIN = [(-0.141, 0.362), (-0.126, 0.362), (-0.116, 0.370), (-0.117, 0.382), (-0.122, 0.397), (-0.117, 0.424), (-0.117, 0.442), (-0.126, 0.448), (-0.143, 0.443), (-0.155, 0.433),
            (-0.168, 0.412), (-0.168, 0.390), (-0.157, 0.374)]
NICHE_L = [(0.110, 0.560), (0.112, 0.475), (0.121, 0.460), (0.114, 0.443), (0.121, 0.408), (0.114, 0.363), (0.115, 0.342), (0.128, 0.334), (0.215, 0.334), (0.226, 0.348), (0.300, 0.462)]
NICHE_R = [(-0.270, 0.430), (-0.251, 0.407), (-0.201, 0.368), (-0.189, 0.362), (-0.182, 0.367), (-0.180, 0.438), (-0.180, 0.530)]
# резьбы переднего торца чужих групп (z, y): крышка водяного окна, A5080, A6010 и др. (рис. 81)
FRONT_TAPS = [(s * z, y) for s in (1, -1) for z, y in ((0.038, 0.457), (0.107, 0.457), (0.038, 0.357), (0.107, 0.357), (0.107, 0.403))] + [
    (-0.261, 0.388), (0.266, 0.389), (-0.248, -0.135), (-0.246, -0.176), (0.194, -0.176), (-0.144, 0.324), (-0.081, 0.323), (0.003, 0.323), (0.085, 0.322)]


def _xy(bm, poly, s, z0, z1):
    """Призма по контуру (x, y) на стороне s от |z| z0 до z1."""
    HF._prism_uv(bm, (0, 0, s * z0), Vector((1, 0, 0)), Vector((0, 1, 0)) if s > 0 else Vector((0, 1, 0)), Vector((0, 0, s)), HF._ccw(poly), z1 - z0, [])


def _rr(x0, x1, y0, y1, r=0.015):
    return X_.rpoly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], r, 5)


def _walls(bm):
    """Приливы левой и правой стенок: рамки ниш маслоохладителей, перемычка с каналами, площадки, бобышки фланца."""
    for k, q in enumerate(COOL_PAD): _xy(bm, X_.rpoly([(x / 1e3, y / 1e3 + 0.0004 * k * (y > 100)) for x, y in q], 0.009, 3), -1, 0.190, Z_RH)
    _xy(bm, _rr(RH_ISLE[0], RH_ISLE[1], Y_BOT + 0.0009, 0.1846, 0.012), -1, 0.1905, Z_RH - 0.0007)
    _solid_cyl(bm, (-0.182, -0.153, -0.190), (0, 0, -1), 0.022, 0.0432, 40)
    _xy(bm, _rr(LH_PAD[0], LH_PAD[1], Y_RAIL - 0.010, LH_PAD[3], 0.012), 1, 0.190, Z_WALL + 0.014)
    _xy(bm, _rr(LH_BAY[0], LH_BAY[1], Y_RAIL - 0.0104, 0.046, 0.012), 1, 0.1904, Z_WALL + 0.010)
    _solid_cyl(bm, (-0.424, -0.145, 0.1902), (0, 0, 1), 0.021, 0.042, 40)
    _xy(bm, X_.rpoly([(-0.196, Y_RAIL - 0.008), (0.009, Y_RAIL - 0.008), (0.009, -0.149), (-0.099, -0.149)], [0.004, 0.004, 0.008, 0.020], 4), 1, 0.1908, 0.2266)
    for s in (1, -1):
        for x in RAIL_BOSS[s]: _solid_cyl(bm, (x, RAIL_BOSS_Y, s * 0.1897), (0, 0, s), RAIL_BOSS_R, Z_RAIL - 0.1897 + 0.0015, 32)


def _face_cuts(bm):
    """Окна и углубления переднего торца, ниши маслоохладителей (рубашка и галереи внутри не моделируются)."""
    x0 = -X_HALF - 0.01
    HF._prism_zy(bm, HF._ccw(X_.rpoly(WATER_WIN, 0.006, 3)), x0, -X_HALF + 0.038)
    HF._prism_zy(bm, HF._ccw(X_.rpoly(OVAL_WIN, 0.004, 2)), x0, -X_HALF + 0.022)
    HF._prism_zy(bm, HF._ccw(NICHE_L), x0, -X_HALF + 0.013); HF._prism_zy(bm, HF._ccw(NICHE_R), x0, -X_HALF + 0.008)


def _wall_taps():
    """Резьбы стенок и торца под крепёж чужих групп: (точка, ось внутрь, r, глубина)."""
    out = [(Vector((x, RAIL_BOSS_Y, s * (Z_RAIL + 0.0015))), Vector((0, 0, -s)), 0.0043, 0.022) for s in (1, -1) for x in RAIL_BOSS[s]]
    out += [(Vector((x, y, Z_WALL + 0.014)), Vector((0, 0, -1)), 0.0043, 0.018) for x, y in LH_PAD_B]
    out += [(Vector((-0.457, -0.112, Z_WALL + 0.010)), Vector((0, 0, -1)), 0.021, 0.014)] + [(Vector((x, -0.080, Z_WALL + 0.010)), Vector((0, 0, -1)), 0.0043, 0.016) for x in (-0.480, -0.438)]
    return out + [(Vector((-X_HALF, y, z)), Vector((1, 0, 0)), 0.0061, 0.020) for z, y in FRONT_TAPS]


def _plates(bm):
    """Литые пояса торцов и приливы стенок (рис. 18: вид спереди слева и вид Z; k 0,3202; ±6 мм)."""
    lh = [(0.200, Y_BOT), (0.206, -0.174), (0.210, 0.046), (0.342, 0.197), (0.342, 0.275), (0.350, 0.304), (0.150, 0.304), (0.150, Y_BOT)]
    HF._prism_zy(bm, HF._ccw(lh), -X_HALF, -X_HALF + 0.022)                                          # спереди слева — пояс 22 мм до |z| 342
    rh = [(-0.262, Y_BOT), (-0.265, 0.118), (-0.338, 0.294), (-0.150, 0.294), (-0.150, Y_BOT)]
    HF._prism_zy(bm, HF._ccw(rh), -X_HALF, -X_HALF + 0.030)                                          # спереди справа — нога под насос, |z| 262
    HF._prism_zy(bm, HF._ccw([(-0.2325, Y_BOT + 0.0006), (-0.2325, 0.190), (-0.150, 0.190), (-0.150, Y_BOT + 0.0006)]), -X_HALF + 0.0006, -0.570)
    for s in (1, -1):                                                                                # сзади — пояс 60 мм, |z| 232 → 212 под осью
        HF._prism_zy(bm, HF._ccw([(s * 0.212, Y_BOT + 0.0006), (s * 0.214, -0.020), (s * 0.2325, 0.004), (s * 0.2325, 0.190), (s * 0.150, 0.190), (s * 0.150, Y_BOT + 0.0006)]), 0.571, X_HALF - 0.0006 * (s < 0))


def _casting(coll, M):
    import hd785_gearcase as GC
    poly, band, outer, inner = _section()
    B = bmesh.new(); HF._prism_zy(B, poly, -X_HALF, X_HALF); GC._norm(B)

    def op(fill, how="DIFFERENCE"):
        b = bmesh.new(); fill(b); GC.bool_mf(B, GC._norm(b), how)
    op(_plates, "UNION")

    op(_walls, "UNION")

    def bosses(b):                                    # прилив под три порта поз. 20 и галерея с портом поз. 22 на стенке L.H.
        for x, y in PORT20: _solid_cyl(b, (x, y, 0.235), (0, 0, 1), 0.020, Z_P20 - 0.235, 40)
        _solid_cyl(b, (*BOSS_P22, 0.190), (0, 0, 1), 0.021, Z_WALL + 0.030 - 0.190, 40)
        fx, fy, fz = FL1740; HF._prism_uv(b, (fx, fy, 0.235), (1, 0, 0), (0, 1, 0), (0, 0, 1), HF._ccw(SD.hull_circles([(0.0, 0.0, 0.0215), (0.035, 0.0, 0.0125)], 24)), fz - 0.235)
        _solid_cyl(b, (DIP_BOSS[0], Y_BOT + 0.004, DIP_BOSS[2]), (0, 1, 0), 0.016, DIP_BOSS[1] - Y_BOT - 0.004, 40)
        import hd785_waterpump as HWP
        for p, a, r, L in HWP.block_bosses(): _solid_cyl(b, p, a, r, L, 48)                      # бобышка трубы 32 водяного насоса
        import hd785_fuel_rails as HFR
        for x, y in HFR.BLOCK_B: _solid_cyl(b, (x / 1e3, y / 1e3, 0.190), (0, 0, 1), 0.0125, HFR.Z_BOSS / 1e3 - 0.190, 40)          # бобышки кронштейна 6219-71-4410
    op(bosses, "UNION"); op(_face_cuts)
    # площадки R.H. под прокладки маслоохладителей, соединитель 1 и клапан фильтра, втулки топливного блока: прилив до плоскости и срез выше неё
    import hd785_oilcooler as HOC
    import hd785_oilfilter as HOF
    import hd785_fuelblock as HFB
    import hd785_ext_lib as XLO
    for k, (q, zp) in enumerate(HOC.block_pads() + HOF.block_pads()):
        b = bmesh.new(); _xy(b, q, -1, 0.1893 + 0.0004 * k, zp - 0.00003 * k); GC.bool_mf(B, GC._norm(b), "UNION")
        b = bmesh.new(); _xy(b, [tuple(v) for v in XLO.offset([tuple(v) for v in q], -0.005)], -1, zp + 0.00035, zp + 0.09); GC.bool_mf(B, GC._norm(b))      # срез шире прокладки на 5 мм: край крышки нависает
    for x, y, r, zp in HFB.block_pads(): op(lambda b: _solid_cyl(b, (x, y, -0.1888), (0, 0, -1), r, zp - 0.1888 - 0.0004, 40), "UNION")
    # ниши под элементы маслоохладителей; дно не ближе R 196 к оси коленвала (стенка картера 6 мм). Расхождение источников: элемент (рис. 70, глубина 80) нижним
    # внутренним углом стоит на R 175, противовесы (рис. 59) — R 184 ± 3; НЕ ПОДТВЕРЖДЕНО, что неверно
    for x0_, x1_, y0_, y1_, zf_, rr_ in HOC.block_pockets():
        b = bmesh.new(); _xy(b, _rr(x0_, x1_, y0_, y1_, rr_), -1, zf_, Z_RH + 0.02); q = bmesh.new(); _solid_cyl(q, (x0_ - 0.01, 0.0, 0.0), (1, 0, 0), 0.196, x1_ - x0_ + 0.02, 160)
        GC.bool_mf(b, GC._norm(q)); GC.bool_mf(B, GC._norm(b))
    # 1) полость картера: шесть отсеков между перегородками, над осью — по дуге противовесов R 190
    a1 = math.asin(0.020 / R_CAV); a2 = math.acos(0.100 / R_CAV)
    arc = [(R_CAV * math.cos(a1 + (a2 - a1) * k / 14), R_CAV * math.sin(a1 + (a2 - a1) * k / 14)) for k in range(15)]
    cav = [(Z_CAV, Y_BOT - 0.01), (Z_CAV, 0.019)] + arc + [(0.099, 0.200)]; cav = HF._ccw(cav + [(-z, y) for z, y in cav[::-1]])
    op(lambda b: [HF._prism_zy(b, cav, MAIN_X[j] + BULK_T / 2, MAIN_X[j + 1] - BULK_T / 2) for j in range(6)])

    # 2) расточки под гильзы с гнездом бурта, ниже гильзы — выборка под юбку поршня (R 72 от 0,100; ОЦЕНКА по ходу поршня); каналы распредвалов
    def bores(b):
        import hd785_geartrain as HG_
        for sgn in (1, -1):
            for i in range(NBANK):
                x = bank_x(i, sgn); a = bank_ax(sgn); h = L_DECK - 0.100
                HG_.solid_rev(b, bank_pt(sgn, 0.100, 0.0, x), a, [(0.072, 0.0), (0.072, 0.070), (LINER_R, 0.070), (LINER_R, h - LINER_FL_H), (LINER_FL_R, h - LINER_FL_H), (LINER_FL_R, h + 0.004)], 64)
            _solid_cyl(b, cam_center(sgn, -X_HALF - 0.01), (1, 0, 0), CAM_R, 2 * X_HALF + 0.02, 48)
    op(bores)
    # 3) карманы под крышки коренных (снизу); перед крышкой №1 торец открыт между ногами: z −128…+174 (рис. 18, 81)
    def pockets(b):
        for x in MAIN_X:
            HF._box(b, (-X_HALF - 0.01) if x == MAIN_X[0] else x - BULK_T / 2 - 0.001, (X_HALF + 0.01) if x == MAIN_X[6] else x + BULK_T / 2 + 0.001, Y_BOT - 0.01, 0.0, -CAP_HW, CAP_HW)
        HF._prism_zy(b, HF._ccw([(0.120, Y_BOT - 0.01), (0.174, Y_BOT - 0.01), (0.181, -0.078), (0.167, -0.040), (0.120, -0.040)]), -X_HALF - 0.01, MAIN_X[0] - BULK_T / 2)
    op(pockets)

    # 4) постель коленвала сквозь все перегородки и торцы; три окна развала
    def saddle(b):
        _solid_cyl(b, (-X_HALF - 0.01, 0.0, 0.0), (1, 0, 0), R_SADDLE, 2 * X_HALF + 0.02, 96)
        for k in (-1, 0, 1): _prism_xz(b, val_window(2 * k * PITCH), inner[1] - VAL_D, inner[1] + 0.01)
    op(saddle)
    # 4а) прилив R.H. за карманом маслонасоса: в него ввёрнут клапан 6219-51-2700 и идёт масло из насоса (рис. 66)
    import hd785_oilpump as HOP
    pads, r_free = HOP.block_pad()
    for (px0, px1), (py0, py1), (pz0, pz1) in pads:
        b = bmesh.new(); HF._box(b, px0, px1, py0, py1, pz0, pz1); q = bmesh.new(); _solid_cyl(q, (px0 - 0.01, 0.0, 0.0), (1, 0, 0), r_free, px1 - px0 + 0.02, 96)
        GC.bool_mf(b, GC._norm(q)); GC.bool_mf(B, GC._norm(b), "UNION")
    # 5) отверстия под штифты, пробки, заглушки, болты крышек коренных и болты форсунок
    holes = [(p, -a, 0.004, 0.010) for p, a in _deck_dowels()]
    holes += [(p, -a, 0.0041, 0.0062) for p, a, in_cap in thrust_pins() if not in_cap]
    for tag, pn, p, a, kind, r in _small():
        if kind == "sunk": holes += [(p, -a, 0.0125, 0.0090), (p - a * 0.0090, -a, r + 0.0002, 0.0125)]
        elif kind == "disc": holes.append((p, -a, r + 0.00005, 0.004)); holes.append((p - a * 0.004, -a, r - 0.002, 0.012))
        else: holes.append((p, -a, r + (0.0002 if kind == "plug" else 0.00005), 0.012 if kind != "pin" else 0.010))
    for x in MAIN_X:
        holes += [(Vector((cap_bolt_x(x), 0.0, sz * CAP_BZ)), Vector((0, 1, 0)), 0.0122, 0.108) for sz in (1, -1)]
    holes += [(p, -a, HEAD_BOLT_R, 0.072) for p, a in head_bolt_holes()]                      # болт входит на 62 мм (фото 1610 / 1620)
    holes += [(deck_pt(sgn, i, *HEAD_PIPE), -bank_ax(sgn), r, L) for sgn in (1, -1) for i in range(NBANK) for r, L in ((0.01255, PIPE_D), (0.0154, 0.0027))]      # гнездо трубки и выточка под кольцо 07000-73025
    holes += [(p, Vector((1, 0, 0)), 0.0061, 0.016) for p in cam_plate_bolts()] + _wall_taps()
    import hd785_geartrain as HG
    holes += [(p, Vector((1, 0, 0)), r, L) for p, r, L in HG.block_holes()]
    import hd785_housing as HHS
    holes += [(p, Vector((-1, 0, 0)), r, L) for p, r, L in HHS.block_holes()]
    import hd785_pan as HPN
    holes += [(p, Vector((0, 1, 0)), r, L) for p, r, L in HPN.block_holes()]
    import hd785_oilpump as HOP                       # маслонасос 6219-51-1000: резьба M12 под болты 13, 14 в торце (рис. 66)
    import hd785_waterpump as HWP
    import hd785_fuel_rails as HFR
    holes += HFR.block_holes()                                # резьба М10 болтов кронштейна рейки L.H. (A4010-001009)
    holes += HWP.block_holes()                                # гнездо трубы 32, окно и резьба фланца трубы 14, болты кронштейнов (рис. 103, 107)
    import hd785_thermostat as HTH
    holes += HTH.block_holes()                                # резьба болтов 10 корпуса термостатов и окна воды на заднем торце (рис. 101)
    holes += HOC.block_holes()                                # резьба болтов 7, 8, 9 крышек маслоохладителей, окна воды, сверления масла (рис. 70)
    holes += HOF.block_holes()                                # резьба болтов 7 соединителя 1, 35 клапана, 24 пластин 23; каналы (рис. 67, 68)
    import hd785_eng_oilside as HOS
    holes += HOS.block_holes()                                # порт горловины, болт 4 и щуп на стенке L.H. (рис. 48, 50)
    holes += HFB.block_holes()                                # резьба болтов топливных блоков A4110-007001 / 007002 (рис. 90, 93)
    holes += HOP.lug_tap_holes() + HOP.valve_tap_holes()      # и M10 под болты 21, 22 клапана 6219-51-2700 в низу блока
    holes += [(p, Vector((0, 1, 0)), 0.004, 0.0105) for p in CAP7_PINS]
    holes += [(Vector((x, inner[1], z)), Vector((0, -1, 0)), 0.0051, 0.026) for x, z in EXH_BR]      # болты 01010-81240 опоры выпуска 561-02-81141
    for sgn in (1, -1):
        holes += [(_nozzle_pt(sgn, i) + Vector((0.009, 0, 0)), Vector((0, 1, 0)), 0.0052, 0.012) for i in range(NBANK)]
    op(lambda b: [_solid_cyl(b, Vector(p) - Vector(a) * 0.002, a, r, L + 0.002, 28) for p, a, r, L in holes])
    # подрезки под соседей (23.12.2026, найдено проверкой узлов): фланцы Ø60 болтов коренных крышек, торцы пробок 20, фланец горловины 1 (рис. 48), ушко
    # нижнего стартера (рис. 56), задний торец блока
    cuts = [(Vector((-(3 - j) * PITCH, -0.1525, s * CAP_BZ)), (0, -1, 0), 0.0325, 0.05) for j in range(7) for s in (1, -1)]
    cuts += [(Vector((x, y, Z_P20)), (0, 0, 1), 0.0195, 0.03) for x, y in PORT20] + [(Vector((-0.457, -0.112, 0.2150)), (0, 0, 1), 0.0385, 0.03)]
    cuts += [(Vector((0.6075, -0.159, 0.237)), (1, 0, 0), 0.0160, 0.03)]
    for p, a, r, L in cuts: op(lambda b: _solid_cyl(b, p, a, r, L, 40))
    for _, bx0, bx1, bz0, bz1 in HPN.BARS: op(lambda b: HF._box(b, bx0 - 0.0015, bx1 + 0.0017, Y_BOT - 0.01, HPN.Y_G5 + HPN.BAR_H + 0.0015, bz0 - 0.0015, bz1 + 0.0018))      # место планок 3, 4 поддона
    op(lambda b: HF._box(b, X_HALF, X_HALF + 0.03, -0.25, 0.30, -0.30, 0.30))
    GC.bool_mf(B, GC._norm(HOP.env_bm("block")))     # выточка под крышку 8, карманы головок болтов 12, расточка прилива Ø66,5
    op(lambda b: [_solid_cyl(b, p, a, r, L, 24) for p, a, r, L in HOP.block_channels()])       # литой канал: выход насоса → вход клапана (ОЦЕНКА)

    # 6) окна толкателей: по одному на цилиндр сквозь наклонную стенку до распредвала; резьба вала рычагов и крышки; колодцы штанг
    def each(fn):
        def f(b):
            for sgn in (1, -1):
                for i in range(NBANK):
                    q = bmesh.new(); fn(q); bmesh.ops.transform(q, matrix=deck_matrix(sgn, i), verts=q.verts)
                    me = bpy.data.meshes.new("t"); q.to_mesh(me); q.free(); b.from_mesh(me); bpy.data.meshes.remove(me)
        op(f)
    import hd785_ext_lib as XL_
    win = XL_.rpoly(XL_.ccw(FW_WIN), [.010, .010, .014, .006, .006], 5)
    each(lambda q: HF._box(q, FW_X[0], FW_X[1], FW_Y[0], FW_Y[1], FW_Z0, BANK_OUT - FW_WT))
    each(lambda q: HF._prism_uv(q, (0, 0, BANK_OUT - FW_WT - 0.001), (1, 0, 0), (0, 1, 0), (0, 0, 1), win, FW_WT + 0.011))
    each(lambda q: [_solid_cyl(q, (lx, 0.002, lz), (0, -1, 0), R_WELL, 0.004 - FW_Y[1], 24) for lx, lz in PUSH])
    each(lambda q: [_solid_cyl(q, (x, FW_P[0], BANK_OUT + 0.002), (0, 0, -1), 0.0043, 0.026, 16) for x in FW_BOLT]
         + [_solid_cyl(q, (x, y, BANK_OUT + 0.002), (0, 0, -1), 0.0043, 0.016, 16) for x, y in fcover_bolts() + fcover_free()])
    each(lambda q: [_solid_cyl(q, (x, FW_P[0], BANK_OUT + 0.003), (0, 0, -1), 0.0063, 0.008, 20) for x in FW_BOLT])     # гнёзда втулок 6210-41-2431
    import hd785_head as HH_
    each(lambda q: [_solid_cyl(q, (x / 1e3, 0.002, z / 1e3), (0, -1, 0), r_ / 1e3, 0.032, 24) for x, z, r_ in HH_.WATER] + [_solid_cyl(q, (HH_.SMALL_BOLT[0], 0.002, HH_.SMALL_BOLT[1]), (0, -1, 0), 0.0043, 0.020, 16)])      # вода в головку, болт 01438-01020
    bad = sum(1 for e in B.edges if len(e.link_faces) != 2)
    if bad: print("блок: незамкнутых рёбер", bad)
    blk = HF._obj(coll, M, "cylinder_block", B, "steel", RHO_CI, False)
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
    import hd785_gearcase as GC
    for j, x in enumerate(MAIN_X):
        o_ = [(-CAP_HW + g, -CAP_H), (CAP_HW - g, -CAP_H), (CAP_HW - g, -g)] + arc + [(-CAP_HW + g, -g)]
        x0c, x1c = x - BULK_T / 2 + g, (CAP7_X1 if j == 6 else x + BULK_T / 2 - g); xb = cap_bolt_x(x)
        c = bmesh.new(); HF._prism_zy(c, HF._ccw(X_.clean(o_)), x0c, x1c); GC._norm(c)
        if j == 6:                                 # лапа крышки №7 до плиты поддона: в неё входят три средних болта 7 заднего края (рис. 45); форма — ОЦЕНКА
            import hd785_pan as HPN
            b = bmesh.new(); HF._prism_zy(b, HF._ccw([(-0.1268, Y_BOT + 0.0003), (0.1268, Y_BOT + 0.0003), (0.1268, -0.1805), (0.071, -0.1805), (0.071, -0.140), (-0.071, -0.140), (-0.071, -0.1805), (-0.1268, -0.1805)]), 0.6000, x1c - 0.0004)
            GC._norm(b); GC.bool_mf(c, b, "UNION"); b = bmesh.new()
            for px, pz in HPN.B7:
                if px > 0.61 and abs(pz) < 0.125: _solid_cyl(b, (px, Y_BOT - 0.002, pz), (0, 1, 0), 0.0052, 0.0215, 20)
            GC.bool_mf(c, GC._norm(b))
        b = bmesh.new()                                # панели между рёбрами на торцах (рис. 18: рёбра на z −81, −38, 27, 85; глубина 4 мм — ОЦЕНКА)
        for z0, z1 in ((-0.077, -0.042), (-0.034, 0.023), (0.031, 0.077)):
            top = [(z0 + (z1 - z0) * k / 10, -math.sqrt((R_SADDLE + 0.026) ** 2 - (z0 + (z1 - z0) * k / 10) ** 2)) for k in range(11)]
            for xa, xe in ((x0c - 0.002, x0c + 0.004), (x1c - 0.004, x1c + 0.002)):
                HF._prism_zy(b, HF._ccw([(z0, -CAP_H + 0.012), (z1, -CAP_H + 0.012)] + top[::-1]), xa, xe)
        GC.bool_mf(c, GC._norm(b))
        b = bmesh.new()
        for sz in (1, -1): _solid_cyl(b, (xb, -CAP_H - 0.002, sz * CAP_BZ), (0, 1, 0), 0.0125, CAP_H + 0.004, 40)
        if j == 6:
            for p, a, in_cap in thrust_pins():
                if in_cap: _solid_cyl(b, p + a * 0.002, -a, 0.0041, 0.0082, 20)
            for p in CAP7_PINS: _solid_cyl(b, p + Vector((0, 0.002, 0)), (0, -1, 0), 0.004, 0.0125, 20)
        GC.bool_mf(c, GC._norm(b))
        _part(coll, M, "main_cap", cap_pn[j], c, smooth=False)
        for sz in (1, -1):                             # болт 6215-21-1710 с фланцем Ø60 (рис. 18), шайба 01643-32460
            p = Vector((xb, -CAP_H, sz * CAP_BZ))
            bm = bmesh.new(); HF._washer(bm, p, (0, -1, 0), 0.024, 0.004); _part(coll, M, "main_washer", "01643-32460", bm)
            p = p - Vector((0, 0.004, 0)); bm = bmesh.new(); HF._rev(bm, p, (0, -1, 0), [(0.0125, 0.0), (0.030, 0.0), (0.030, 0.003), (0.021, 0.0065), (0.0125, 0.0065)], 40)
            HF._bolt(bm, p - Vector((0, 0.0060, 0)), (0, -1, 0), 0.024, CAP_BL + 0.0060); _part(coll, M, "main_bolt", "6215-21-1710", bm)
    for p in CAP7_PINS:                                 # поз. 5: штифты крышки №7 (на рис. 18 стоят над площадкой поз. 4)
        bm = bmesh.new(); HF._cyl(bm, p - Vector((0, 0.0098, 0)), (0, 1, 0), 0.0039, 0.0196, 12); _part(coll, M, "cap_dowel", "04020-00820", bm)
    # втулки распредвалов 6210-21-1491 ×14: по 7 на ряд, в канале на каждой перегородке
    for sgn in (1, -1):
        for x in cam_x(sgn):
            bm = bmesh.new(); HF._tube(bm, cam_center(sgn, x - 0.020), (1, 0, 0), CAM_R - 0.004, CAM_R - 0.0002, 0.040, 32)
            _part(coll, M, "camshaft_bushing", "6210-21-1491", bm)
    for p, a, in_cap in thrust_pins():                  # поз. 19: 6 мм в блоке/крышке, 3 мм в полукольце
        bm = bmesh.new(); HF._cyl(bm, p - a * 0.006, a, 0.004, 0.006 + TH_T - 0.0005, 12); _part(coll, M, "metal_thrust_pin", "6210-21-1390", bm)
    for p, a in _deck_dowels():                         # поз. 11: штифты головок, наполовину в плоскости блока
        bm = bmesh.new(); HF._cyl(bm, p - a * 0.0098, a, 0.0039, 0.020, 12); _part(coll, M, "pin_dowel", "04020-00820", bm)
    import hd785_geartrain as HG
    for tag, pn, p, a, kind, r in _small():
        bm = bmesh.new(); a = Vector(a)
        if kind in ("plug", "sunk"):                    # резьбовая часть и головка Ø 3,1 r с внутренним шестигранником (рис. 18, 81)
            q = p - a * 0.0090 if kind == "sunk" else p; s_ = r * 0.95; kb = 1.32 if pn == "6215-81-9510" else 1.40; k6 = 1 / math.cos(math.pi / 6)
            HG.solid_rev(bm, q - a * 0.0118, a, [(r - 0.001, 0.0), (r, 0.001), (r, 0.0118), (r * kb - 0.0006, 0.0118), (r * kb, 0.0124), (r * kb, 0.0160), (r * kb - 0.0008, 0.0168)], 40)
            c = bmesh.new(); HG.solid_rev(c, q - a * 0.0010, a, [(s_ / 2 * k6, 0.0), (s_ / 2 * k6, 0.012)], 6)
            import hd785_gearcase as GC
            GC.bool_mf(GC._norm(bm), GC._norm(c)); p = q
        elif kind == "disc":                            # тарельчатая заглушка 07046: выпуклость наружу, распёрта в гнезде глубиной 4 мм
            n_, h_, t_ = 6, r * 0.10, 0.0016
            up = [(max(r * (k + 0.02) / n_, 0.0004), h_ * (1 - (k / n_) ** 2) + t_) for k in range(n_)] + [(r - 0.0001, t_)]
            HG.solid_rev(bm, p - a * 0.0040, a, [(R_, h - t_) for R_, h in up] + [(R_, h) for R_, h in up[::-1]], 40)
        elif kind == "pin":
            HG.solid_rev(bm, p - a * 0.0098, a, [(r - 0.0012, 0.0), (r, 0.0012), (r, 0.0188), (r - 0.0012, 0.020)], 32)
        else:                                           # чашечная заглушка 6210-81-9210: дном внутрь, борт наружу, стенка 1,6 мм
            HG.solid_rev(bm, p - a * 0.0110, a, [(r - 0.0025, 0.0), (r - 0.0007, 0.0007), (r, 0.0025), (r, 0.0100), (r - 0.0016, 0.0100), (r - 0.0016, 0.0028), (r - 0.0028, 0.0016), (0.0004, 0.0016)], 40)
        _part(coll, M, tag, pn, bm)
        if pn in ORING_OF:
            bm = bmesh.new(); HF._oring(bm, p + a * 0.0016, a, 2 * r * 0.9 + 0.0006, 0.0015); _part(coll, M, "o_ring", ORING_OF[pn], bm, "rubber", RHO_RB)
    return coll
