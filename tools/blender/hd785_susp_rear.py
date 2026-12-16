"""Задняя подвеска HD785-7: два гидропневмоцилиндра и датчики давления.
Каталог: S3300-004001 «Rear Suspension (Extreme Cold Area Specification (-40 deg C))» — цилиндр «Cylinder Assembly» (qty 2);
S3310-001001 «Rear Suspension Pressure Sensor» (датчик 7861-93-1620 ×2, кольца, скобы).

Система координат: Godot (x — левый борт, y — вверх, z — вперёд, y = 0 — грунт), как в hd785.py.
Положение: центр цилиндра x = ±0,6 м, z = −2,72 м (как в hd785.py: axle_susp_*). Нижняя проушина штока y = 0,98 м
(axle_susp_eye), верхняя проушина головы y = 1,95 м (hd785 frame_susp_bracket y = 1,92 м, высота 1,86–1,98: проушина внутри кронштейна рамы; поднята на 2 см от 1,93, чтобы кольца проушины не входили в головку). Ход цилиндра 127 мм
(Komatsu, Australia: «Rear suspension (mm): 127»; источник https://komatsu.com.au/equipment/dump-trucks/mechanical-rigid-dump-trucks/hd785-7).

Масштаб рисунка S3300-004001 (fig 685 каталога): 1,90 мм/пиксель — по O-ring 07000-55240 (Ø 239,3 + 2×5,7 = 250,7 мм,
на рисунке 132 пикс.). Замеры по пикселям рисунка (ОЦЕНКА, чертежей с размерами нет):
  корпус цилиндра Ø 321 мм (169 пикс.), фланец Ø 321 мм (169 пикс.), шток Ø 222 мм (117 пикс.),
  кольцо штока Ø 253 мм (133 пикс.), кожух Ø 340 мм (179 пикс.).
Размеры колец и датчика по номерам деталей (Komatsu Australia, my.komatsu.com.au/shop):
  07000-55240 — 239,3 × 5,7 мм; 07000-52090 — 89,4 × 3,1 мм; 07000-51009 — 8,8 × 1,9 мм.
  По серии (ОЦЕНКА): 07000-52020 — 19,4 × 3,1 мм (серия 52xxx: ID = код − 0,6); 07001-05240 — ID 240 мм (по номеру);
  04434-51010 — скоба, размер не найден (ОЦЕНКА 20×12×30 мм по рисунку 686).
Не подтверждено (нет данных, запрос заказчику): 07000-11006 — по серии 51006 / b1006 это 58 × 1,9 мм, но на рисунке
  кольцо 17 малое (Ø ≈ 15 мм) — расхождение, моделируется по рисунку; 07002-51823 (ОЦЕНКА ID 25 мм, на корпусе датчика);
  04071-00140 (стопорное кольцо, ОЦЕНКА по посадке 62 мм); 01011-81425 — М14 × 25 по номеру (подтверждения нет);
  01010-81020 — М10 × 20 по номеру; 7861-93-1620 — датчик, форма ОЦЕНКА (источник только каталог Komatsu, сходный
  HD785-7 KAL spec, SN 8832+).

Внутренняя компоновка цилиндра (порядок снизу вверх — по разнесённому рисунку каталога, точные размеры нет данных):
  фланец 4 — наружный, на торце корпуса (16 болтов с шайбами через фланец), гайка-заглушка 3 — внутри торца,
  кольца 8, 24, 11, 13, 9, 8, 5, 10 — в полости корпуса вокруг штока. Шток — полая труба, снизу проушина.
  Пылезащита 12, кожух 19 и хомут 20 — на штоке под фланцем. Расхождение источников: на рисунке кожух 19 — высокая
  втулка (≈0,35 м), по фото заказчика шток открыт на выдвижной части; решает фото — кожух 0,10 м, Ø 340 мм (ОЦЕНКА).
Альтернативный клапан 561-86-8A700 (рисунок позиции 28–29) — вариант по серийному номеру, не монтируется вместе
  с базовым 561-50-8A200 (позиции 14–17); моделируется базовый. Второе уплотнение 18 стоит в порту под альтернативный
  клапан (порт открыт, клапан не монтируется).

Ведомость назначения (мануал «Устройство и работа» по задней подвеске не получен — назначение по рисунку):
  цилиндр 561-50-8B111 — корпус гидропневмоцилиндра, проушина крепления к раме; шток 561-50-8B131 — выдвижная труба
  с проушиной к мосту; 82140/82150 — фланец и гайка торца, удерживают кольца штока; 8 / 9 — уплотнения (кольца);
  11 / 13 — манжетные уплотнения штока; 24 / 5 / 10 — направляющие втулки штока; 12 — пылезащитный уплотнитель;
  19 — кожух штока, 20 — хомут кожуха; 21 — кронштейн под жгут датчика; 25 — втулки проушин; 26 — стопорные кольца
  втулок; 27 — уплотнения втулок; 14–17 — клапан зарядки азота (корпус 14, сердечник 15, колпачок 16, уплотнение 17);
  18 — уплотнение порта клапана; датчик 7861-93-1620 — давление в гидропневмоаккумуляторе, по сигналу — в бортовой
  компьютер (цепь уточнить по Shop Manual, раздел «Diagrams and drawings»).

Массы: объём × 7850 кг/м³ (металл), × 1150 кг/м³ (резина, NBR). Записываются в o["mass"] — в ведомость.
Пересечения: собственные деталь-на-деталь (BVH) — см. scratchpad susp_rear; зазоры: кольца и фланец к штоку — 1,5 мм радиально, болты в отверстиях фланца.
"""
import math
import os
import sys

import bpy
import bmesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402  (B, box, cyl, cut, join, std_mats)

FIG_C = "S3300-004001"       # цилиндр подвески
FIG_S = "S3310-001001"       # датчики давления
STEEL = 7850.0
RUBBER = 1150.0
_FIG = [FIG_C]

Y0 = 1.33                    # торец корпуса цилиндра (нижняя плоскость бочки), м
ZC = -2.72                   # ось цилиндра по z, м
RODEYE_Y = 0.9302            # центр нижней проушины штока до постановки на место, м (между проушинами 1,0198 м — [М] стр. 204)
# ПОСТАНОВКА НА МЕСТО (16.12.2026). Цилиндр строится вертикально в точке (ZC; HEADEYE_Y), затем весь узел поворачивается и
# переносится так, чтобы проушины встали по чертежу мануала SRU05912-00 стр. 204 «Опора заднего моста» (вид сбоку в масштабе,
# привязка — ось заднего моста z −2,10, y 1,345; точность ± 20 мм): верхняя — на раме (y 2,232; z −2,576), нижняя — на вилке
# картера моста (y 1,215; z −2,500). Наклон оси 4,27° (верх назад). Было: вертикально на z −2,72, нижняя проушина y 0,98 —
# на 0,24 м ниже и на 0,22 м позади места по чертежу, вилки на мосту под неё не было. Координата x 0,60 — ОЦЕНКА.
EYE_TOP = (2.232, -2.576)    # верхняя проушина на месте (y, z)
EYE_BOT = (1.215, -2.500)    # нижняя проушина на месте (y, z) = hd785_axle_support.SP + ось моста
HEADEYE_Y = 1.95             # центр верхней проушины головы, м (кольца проушины R 62 мм не входят в крышку головки, y 1,88)
PORT_LO_Y = Y0 + 0.35        # нижний порт (клапан 561-50-8A200), м
PORT_UP_Y = Y0 + 0.45        # верхний порт (альтернативный клапан, не монтируется), м
SENSOR_Y = Y0 + 0.49         # порт датчика, м


def _vol(o):
    """Объём замкнутой сетки (вершины — в координатах Blender, матрица — единичная)."""
    V = [v.co for v in o.data.vertices]
    vol = 0.0
    for p in o.data.polygons:
        idx = list(p.vertices)
        a = V[idx[0]]
        for k in range(1, len(idx) - 1):
            vol += a.dot(V[idx[k]].cross(V[idx[k + 1]])) / 6.0
    return abs(vol)


def _mark(o, tag, pn, rho=STEEL):
    o.name = "%s@%s@%s" % (tag, pn, _FIG[0])
    o["mass"] = round(_vol(o) * rho, 4)
    return o


def _shade(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    o.select_set(False)


def _rev(coll, name, mat, center, axis, prof, seg=40):
    """Тело вращения (кольцо, труба, тор) вокруг оси axis ('x'|'y'|'z') Godot через center.
    prof — замкнутый контур [(r, t)]: r — расстояние от оси, t — смещение вдоль оси. r > 0 (без вырожденных точек)."""
    cx, cy, cz = center
    n = len(prof)
    verts = []
    for s in range(seg):
        a = 2.0 * math.pi * s / seg
        ca, sa = math.cos(a), math.sin(a)
        for r, t in prof:
            if axis == 'y':
                g = (cx + r * ca, cy + t, cz + r * sa)
            elif axis == 'x':
                g = (cx + t, cy + r * ca, cz + r * sa)
            else:
                g = (cx + r * ca, cy + r * sa, cz + t)
            verts.append(tuple(B(*g)))
    faces = []
    for s in range(seg):
        s2 = (s + 1) % seg
        for i in range(n):
            i2 = (i + 1) % n
            faces.append((s * n + i, s * n + i2, s2 * n + i2, s2 * n + i))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    o.data.materials.append(mat)
    return o


def _ann(r0, r1, t0, t1):
    return [(r0, t0), (r1, t0), (r1, t1), (r0, t1)]


def _torus(rc, rt, n=16):
    return [(rc + rt * math.cos(2 * math.pi * k / n), rt * math.sin(2 * math.pi * k / n)) for k in range(n)]


def _bolt_circle(xc, zc, R, n=16):
    return [(xc + R * math.cos(2 * math.pi * k / n), zc + R * math.sin(2 * math.pi * k / n)) for k in range(n)]


BOLT_R = 0.150               # окружность болтов фланца, м (16 болтов, 16 шайб на цилиндр)


def _cylinder_side(coll, M, sx):
    _FIG[0] = FIG_C
    ST, BK, CH, RB, ZN = M["steel"], M["black"], M["chrome"], M["rubber"], M["zinc"]
    xc, zc = sx * 0.6, ZC

    # --- Cylinder 561-50-8B111: корпус, головка, верхняя проушина, порты (одна деталь)
    parts = [
        _rev(coll, "cyl_tube", BK, (xc, Y0, zc), 'y', _ann(0.140, 0.160, 0.0, 0.505)),    # корпус Ø 321 / внутр. Ø 280, высота 0,505 м
        cyl(coll, "cyl_head", 0.160, 0.030, (xc, Y0 + 0.520, zc), BK, 'y', 40, 0),          # крышка головки (верх y 1,865: на 85 мм ниже оси проушины — после наклона 4,27° не задевает щёки рамы)
        _rev(coll, "cyl_eye", BK, (xc, HEADEYE_Y, zc), 'x', _ann(0.060, 0.110, -0.04, 0.04)),  # проушина головы, отв. Ø 120
        cyl(coll, "port_lo", 0.018, 0.030, (xc + 0.165 * sx, PORT_LO_Y, zc), BK, 'x', 24, 0),  # прилив нижнего порта
        cyl(coll, "port_up", 0.018, 0.030, (xc + 0.165 * sx, PORT_UP_Y, zc), BK, 'x', 24, 0),  # прилив верхнего порта
    ]
    cylinder = join(coll, "cylinder", parts)
    _mark(cylinder, "cylinder", "561-50-8B111")

    # --- Rod 561-50-8B131: шток — труба Ø 222 / внутр. Ø 200 с проушиной внизу
    rod = join(coll, "rod", [
        _rev(coll, "rod_tube", CH, (xc, RODEYE_Y + 0.10, zc), 'y', _ann(0.100, 0.111, 0.0, 0.43)),
        _rev(coll, "rod_eye", CH, (xc, RODEYE_Y, zc), 'x', _ann(0.060, 0.110, -0.04, 0.04)),
    ])
    _mark(rod, "rod", "561-50-8B131")

    # --- Flange 561-50-82140: наружный фланец на торце корпуса, 16 отверстий под болты
    flange = _rev(coll, "flange4", ST, (xc, Y0 - 0.012, zc), 'y', _ann(0.1125, 0.1605, 0.0, 0.012))
    for bx, bz in _bolt_circle(xc, zc, BOLT_R):
        cut(flange, cyl(coll, "hole", 0.0073, 0.030, (bx, Y0 - 0.006, bz), ST, 'y', 12, 0))
    _mark(flange, "flange", "561-50-82140")

    # --- Bolts 01011-81425 ×16 (головка ниже шайбы, стержень сквозь шайбу и фланец), шайбы 01643-31445 ×16
    for bx, bz in _bolt_circle(xc, zc, BOLT_R):
        head = cyl(coll, "bolt_head", 0.0105, 0.010, (bx, Y0 - 0.0195, bz), ZN, 'y', 16, 0)
        shank = cyl(coll, "bolt_shank", 0.007, 0.0145, (bx, Y0 - 0.00725, bz), ZN, 'y', 12, 0)
        bolt = join(coll, "bolt", [head, shank])
        _mark(bolt, "bolt", "01011-81425")
        w = _rev(coll, "washer7", ST, (bx, Y0 - 0.0145, bz), 'y', _ann(0.0075, 0.014, 0.0, 0.0025))
        _mark(w, "washer", "01643-31445")

    # --- Retainer 561-50-8B150 — гайка-заглушка в торце, внутри корпуса
    _mark(_rev(coll, "retainer", ST, (xc, Y0, zc), 'y', _ann(0.1125, 0.138, 0.0, 0.02)), "retainer", "561-50-8B150")

    # --- Кольца и уплотнения в полости (порядок снизу вверх по рисунку)
    _mark(_rev(coll, "bushing24", ST, (xc, Y0 + 0.026, zc), 'y', _ann(0.1125, 0.128, 0.0, 0.020)), "bushing", "561-50-82341")
    _mark(_rev(coll, "packing11", RB, (xc, Y0 + 0.046, zc), 'y', _ann(0.1125, 0.125, 0.0, 0.012)), "packing", "561-50-86110", RUBBER)
    _mark(_rev(coll, "packing13", RB, (xc, Y0 + 0.058, zc), 'y', _ann(0.1125, 0.125, 0.0, 0.012)), "packing", "561-50-84650", RUBBER)
    _mark(_rev(coll, "backup9", ST, (xc, Y0 + 0.070, zc), 'y', _ann(0.120, 0.1225, 0.0, 0.003)), "backup", "07001-05240")
    _mark(_rev(coll, "bushing5", ST, (xc, Y0 + 0.080, zc), 'y', _ann(0.1125, 0.130, 0.0, 0.030)), "bushing", "561-50-82331")
    _mark(_rev(coll, "wear10", ST, (xc, Y0 + 0.110, zc), 'y', _ann(0.1125, 0.126, 0.0, 0.025)), "wear", "568-50-12180")
    # O-ring 07000-55240 ×2 (ID 239,3 × 5,7)
    for yy in (Y0 + 0.02285, Y0 + 0.0770):
        _mark(_rev(coll, "oring8", RB, (xc, yy, zc), 'y', _torus(0.1225, 0.00285)), "oring", "07000-55240", RUBBER)

    # --- Пылезащита 561-50-82381, кожух 561-50-82410, хомут 566-09-6A120
    _mark(_rev(coll, "dustseal12", RB, (xc, Y0 - 0.040, zc), 'y', _ann(0.111, 0.125, 0.0, 0.020)), "dustseal", "561-50-82381", RUBBER)
    _mark(_rev(coll, "guard19", RB, (xc, Y0 - 0.130, zc), 'y', _ann(0.160, 0.170, 0.0, 0.100)), "guard", "561-50-82410", RUBBER)
    _mark(_rev(coll, "clamp20", ST, (xc, Y0 - 0.042, zc), 'y', _ann(0.170, 0.175, 0.0, 0.010)), "clamp", "566-09-6A120")

    # --- Втулки проушин 561-50-82311 ×2, стопорные кольца 04071-00140 ×4, уплотнения втулок 07000-52090 ×4
    for yy in (HEADEYE_Y, RODEYE_Y):
        _mark(_rev(coll, "eyebush25", ST, (xc, yy, zc), 'x', _ann(0.0452, 0.060, -0.05, 0.05)), "eyebush", "561-50-82311")   # зазор 0,2 мм на палец Ø90
        for d in (-1, 1):
            _mark(_rev(coll, "snap26", ST, (xc + d * 0.0575, yy, zc), 'x', _ann(0.045, 0.062, -0.0015, 0.0015)),
                  "snap", "04071-00140")
            _mark(_rev(coll, "oring27", RB, (xc + d * 0.0518, yy, zc), 'x', _torus(0.0467, 0.00155)), "oring", "07000-52090", RUBBER)

    # --- Клапан зарядки (базовый вариант 561-50-8A200): 14 — ниппель, 15 — сердечник, 16 — колпачок, 17 — уплотнение
    valve = _rev(coll, "valve14", ST, (xc, PORT_LO_Y, zc), 'x', _ann(0.0045, 0.0095, 0.18 * sx, 0.21 * sx))
    _mark(valve, "valve", "561-50-8A210")
    _mark(cyl(coll, "core15", 0.0043, 0.020, (xc + 0.205 * sx, PORT_LO_Y, zc), ST, 'x', 16, 0), "core", "56E-50-28330")
    _mark(_rev(coll, "cap16", ST, (xc, PORT_LO_Y, zc), 'x', _ann(0.0095, 0.0125, 0.200 * sx, 0.212 * sx)), "cap", "561-50-8A220")
    _mark(_rev(coll, "oring17", RB, (xc + 0.1985 * sx, PORT_LO_Y, zc), 'x', _torus(0.01045, 0.00095)), "oring", "07000-11006", RUBBER)
    # уплотнение порта 07000-52020 ×2: одно — на ниппеле, второе — на порту альтернативного клапана
    _mark(_rev(coll, "oring18a", RB, (xc + 0.18155 * sx, PORT_LO_Y, zc), 'x', _torus(0.01125, 0.00155)), "oring", "07000-52020", RUBBER)
    _mark(_rev(coll, "oring18b", RB, (xc + 0.18155 * sx, PORT_UP_Y, zc), 'x', _torus(0.01125, 0.00155)), "oring", "07000-52020", RUBBER)

    # --- Кронштейн 561-92-62331 на головке с двумя болтами 01010-81020 и шайбами 01643-31032
    plate = box(coll, "guard21", (0.060, 0.004, 0.050), (xc + 0.10 * sx, 1.867, zc), ST, bevel=0.0)
    for bx, bz in ((xc + 0.085 * sx, zc - 0.016), (xc + 0.085 * sx, zc + 0.016)):
        cut(plate, cyl(coll, "hole", 0.005, 0.020, (bx, 1.867, bz), ST, 'y', 12, 0))
    _mark(plate, "guard", "561-92-62331")
    for bx, bz in ((xc + 0.085 * sx, zc - 0.016), (xc + 0.085 * sx, zc + 0.016)):
        bh = cyl(coll, "bolt22_head", 0.008, 0.0065, (bx, 1.8743, bz), ZN, 'y', 16, 0)
        bs = cyl(coll, "bolt22_shank", 0.005, 0.006, (bx, 1.868, bz), ZN, 'y', 12, 0)
        _mark(join(coll, "bolt22", [bh, bs]), "bolt", "01010-81020")
        _mark(_rev(coll, "washer23", ST, (bx, 1.869, bz), 'y', _ann(0.0055, 0.0105, 0.0, 0.002)), "washer", "01643-31032")


def _sensor_side(coll, M, sx):
    _FIG[0] = FIG_S
    ST, BK, RB = M["steel"], M["black"], M["rubber"]
    xc, zc = sx * 0.6, ZC
    # Датчик 7861-93-1620: резьбовая шейка Ø 8,8 + корпус Ø 25 (ОЦЕНКА формы)
    sensor = join(coll, "sensor", [
        cyl(coll, "sensor_neck", 0.0044, 0.005, (xc + 0.1625 * sx, SENSOR_Y, zc), ST, 'x', 16, 0),
        cyl(coll, "sensor_body", 0.0125, 0.035, (xc + 0.1825 * sx, SENSOR_Y, zc), BK, 'x', 24, 0),
    ])
    _mark(sensor, "sensor", "7861-93-1620")
    # 07000-51009 — уплотнение шейки (8,8 × 1,9); 07002-51823 — уплотнение корпуса (ОЦЕНКА ID 25)
    _mark(_rev(coll, "oring_s1", RB, (xc + 0.1625 * sx, SENSOR_Y, zc), 'x', _torus(0.00535, 0.00095)), "oring", "07000-51009", RUBBER)
    _mark(_rev(coll, "oring_s2", RB, (xc + 0.19 * sx, SENSOR_Y, zc), 'x', _torus(0.0137, 0.0012)), "oring", "07002-51823", RUBBER)
    # Скоба 04434-51010 — на жгут датчика (ОЦЕНКА размеров и места)
    _mark(box(coll, "clip", (0.010, 0.020, 0.030), (xc + 0.175 * sx, 1.735, zc), BK, bevel=0.0), "clip", "04434-51010")


def build_rear(coll, M):
    """Задняя подвеска: два цилиндра (по каталогу, базовый вариант клапана) и два датчика давления. Массы в o['mass']."""
    from mathutils import Matrix
    before = set(coll.objects)
    for sx in (-1, 1):
        _cylinder_side(coll, M, sx)
    for sx in (-1, 1):
        _sensor_side(coll, M, sx)
    th = -math.atan2(EYE_BOT[1] - EYE_TOP[1], EYE_TOP[0] - EYE_BOT[0])      # поворот вокруг оси x (Blender X): верх назад
    T = (Matrix.Translation((0.0, -EYE_TOP[1], EYE_TOP[0])) @ Matrix.Rotation(th, 4, 'X')
         @ Matrix.Translation((0.0, ZC, -HEADEYE_Y)))
    for o in list(coll.objects):
        if o not in before:
            o.matrix_world = T @ o.matrix_world
    for o in list(coll.objects):
        _shade(o)
    return coll
