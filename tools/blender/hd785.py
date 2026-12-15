"""Komatsu HD785-7 — модель для игры (Blender bpy). Запуск:
   python tools/blender/hd785.py -- <папка_вывода>
Выход: hd785_chassis.glb, hd785_body.glb, hd785_wheel_front.glb, hd785_wheel_outer.glb, hd785_wheel_inner.glb + превью-рендеры.
WHEELS_ONLY=1 — пересобрать только колёса (шасси и кузов строятся для затенения, но не выгружаются).
Система координат Godot: x — левый борт (кабина), y — вверх, z — вперёд. y = 0 — грунт.
Размеры согласованы со стендом проверки (game/tests/model_check.gd)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/hd785'
os.makedirs(OUT, exist_ok=True)
# ---- размеры по официальному габаритному чертежу Komatsu HD785-7 (docs/reference/hd785_dimensions_komatsu.png) ----
R, TW = 1.345, 0.749             # шина 27.00R49: Ø 2,69 м, ширина 749 мм (Bridgestone VRLS 105,8" × 29,5"; см. hd785_wheel.py)
FZ, RZ = 2.85, -2.10             # база 4950 мм
FX = 4.325 / 2                   # колея передних колёс 4325 мм
RX = (1.75 - 0.446, 1.75 + 0.446)  # задняя колея 3500 мм (центры пар); между центрами сдвоенных колёс 892 мм (чертёж Komatsu)
FRONT_END = FZ + 2.15            # передний свес 2150 мм
TAIL_Z = RZ - 3.19               # задний свес 3190 мм → общая длина 10290 мм
DECK = 3.20                      # палуба: 5050 − 1870
CX0, CX1, CZ0, CZ1, CY1 = 1.14, 2.71, 2.165, 4.36, 4.689   # кабина заподлицо с бортом, крыша 4695 мм
DW = 3.18                        # половина ширины палубы (проход у кабины ≈470 мм)
PIV = (0.0, 2.709, -3.235)          # ось опрокидывания кузова (за задним мостом)
BW = 5.18                        # центры бортовых листов: наружная ширина кузова 5480 мм (с рёбрами)
FLOOR, TAIL, FRONT, SH = 0.45, -2.6, 4.6, 2.25   # (наследие, используется в старых расчётах)
BODY_TOP = 4.295                 # высота погрузки (верх борта у кормы) 4295 мм
CANOPY_U = 4.794                  # низ козырька (над крышей кабины 4695 мм)
CANOPY_TOP = 5.05                # габаритная высота 5050 мм
CANOPY_Y = CANOPY_U - PIV[1]
CANOPY_END = 4.461 - PIV[2]

reset()
M = std_mats()
Y, YW, BK, ST, SL, CH = M["yellow"], M["yellow_worn"], M["black"], M["steel"], M["steel_light"], M["chrome"]

# =============================== ШАССИ ===============================
C = collection("chassis")
# рама
# боковые рамы — наружу от двигателя: внутренняя грань ≈0,67 (головки двигателя ±0,64), внешняя ≈0,89 (внутренние шины — грань ±0,93)
FRAME_X, RAIL_T = 0.78, 0.22
# рама по каталогу J3100 (модуль hd785_frame.py: исполнение 118001 с поддоном и подогревом, 118002, 118003).
# Старые листы рамы (frame_rail, frame_cross, frame_lug, frame_pivot_*) заменены модулем; строит в машинных координатах.
import hd785_frame as HF
HF.build_frame(C, M)
# задний мост по каталогу F3500 (модуль hd785_rear_axle.py, 2370 деталей): строится в своих координатах
# (начало — центр оси), затем переносится в точку (0; R; RZ) машины. Старый упрощённый кожух удалён.
import hd785_rear_axle as HRA
from mathutils import Matrix as _Mx
_ax_before = set(C.objects)
HRA.build_rear_axle(C, M)
_ax_T = _Mx.Translation(B(0, R, RZ))
for _o in list(C.objects):
    if _o not in _ax_before and _o.type == "MESH":
        _o.matrix_world = _ax_T @ _o.matrix_world
# передний мост: ступицы и тормоза по каталогу F4400 (hd785_front_brakes.py, 1177 деталей) — модуль строит их в рамке
# ступицы (начало — центр ступицы), в сцене — перенос на (s·FX, R, FZ) без поворотов (описание модуля). Переносим объекты
# в коллекцию шасси, чтобы они попали в выгрузку шасси. В колесе ступицы больше нет.
# Исправлено 15.12.2026: переноса не было — все 1177 деталей лежали в начале координат (под машиной на земле), колёса пустые.
import hd785_front_brakes as HFB
_fb = HFB.build_all(M)
for _s, _fc in _fb.items():
    _hub_T = _Mx.Translation(B(_s * FX, R, FZ))
    for _fo in list(_fc.objects):
        _fo.matrix_world = _hub_T @ _fo.matrix_world
        C.objects.link(_fo)
        _fc.objects.unlink(_fo)
# подвески по каталогу (модули hd785_susp_front: F4400, hd785_susp_rear: S3300/S3310); старые упрощённые цилиндры удалены
import hd785_susp_front as HSF
import hd785_susp_rear as HSR
HSF.build_front(C, M)
HSR.build_rear(C, M)
box(C, "front_susp_beam", (2.1, 0.4, 0.5), (0, 1.5, FZ), ST, bevel=0.04)
tube(C, "front_susp_tierod", [(-1.4, 1.25, FZ - 0.45), (1.4, 1.25, FZ - 0.45)], 0.06, ST)
# капот двигателя (под палубой, тёмный — как на чертеже)
hood = profile(C, "hood", [(1.85, 1.9), (4.2, 1.9), (4.2, 3.05), (1.85, 3.05)], 1.7, 0.0, ST, bevel=0.05, seg=2)
for sx in (-1, 1):
    for i in range(7):
        box(C, "hood_louver", (0.04, 0.06, 0.55), (sx * 0.87, 2.2 + i * 0.12, 3.6), BK, rot=(0.4, 0, 0), bevel=0.01)
# облицовка радиатора по чертежу (вид спереди): ±1,075 м, высота 1,33…3,27 м, передняя плоскость z≈4,95
GZ = 4.95
box(C, "grille_body", (2.0, 1.85, 0.6), (0, 2.3, GZ - 0.45), BK, bevel=0.02)
gf = box(C, "grille_frame", (2.15, 1.94, 0.22), (0, 2.30, GZ - 0.11), ST, bevel=0.04, seg=3)
cut(gf, box(C, "tmp", (1.9, 1.62, 0.6), (0, 2.25, GZ - 0.11), ST, bevel=0))
box(C, "grille_core", (1.92, 1.64, 0.06), (0, 2.25, GZ - 0.2), M["grille"], bevel=0.005)
for i in range(7):
    box(C, "grille_bar_h", (1.9, 0.07, 0.1), (0, 1.52 + i * 0.255, GZ - 0.12), ST, bevel=0.015)
for x in (-0.95, 0.0, 0.95):
    box(C, "grille_bar_v", (0.05, 1.62, 0.08), (x, 2.25, GZ - 0.1), ST, bevel=0.01)
text3d(C, "decals_maker", "KOMATSU", 0.17, (0, 3.17, GZ + 0.005), (0, 0, 0), M["white"], depth=0.01)
box(C, "grille_side", (3.12, 1.7, 0.08), (0, 2.18, GZ - 0.42), Y, bevel=0.02)   # жёлтая обшивка за лестницами
# бампер
box(C, "bumper", (3.15, 0.26, 0.36), (0, 1.2, GZ - 0.13), ST, bevel=0.04, seg=3)
for sx in (-1, 1):
    box(C, "bumper", (0.55, 0.3, 0.3), (sx * 1.25, 0.98, GZ - 0.2), ST, bevel=0.03)
    cyl(C, "bumper_hook", 0.09, 0.18, (sx * 0.62, 1.2, GZ + 0.08), ST, 'z', 16, 0.02)
# передние крылья под палубой с фарами (чертёж: ±1,56…2,70 м, низ 2,35 м)
for sx in (-1, 1):
    profile(C, "deck_fender", [(4.0, DECK - 0.12), (4.6, DECK - 0.12), (4.6, 2.42), (4.48, 2.33), (4.0, 2.33)], 1.14, sx * 2.13, Y, bevel=0.03)
# палуба: справа до x −2,75, слева проход до перил (x 3,18); от z 1,87 до переднего края 4,48
DZ0, DZ1, DXR = 1.87, 4.48, -2.75
box(C, "deck_plate", (DW - DXR, 0.12, DZ1 - DZ0), ((DW + DXR) / 2, DECK - 0.06, (DZ0 + DZ1) / 2), Y, bevel=0.03)
box(C, "deck_tread", (DW - DXR - 0.15, 0.02, DZ1 - DZ0 - 0.15), ((DW + DXR) / 2, DECK + 0.01, (DZ0 + DZ1) / 2), ST, bevel=0.005)
box(C, "deck_skirt", (DW - DXR, 0.2, 0.1), ((DW + DXR) / 2, DECK - 0.16, DZ1 - 0.05), Y, bevel=0.02)
for x in (DXR + 0.05, DW - 0.05):
    box(C, "deck_skirt", (0.1, 0.2, DZ1 - DZ0), (x, DECK - 0.16, (DZ0 + DZ1) / 2), Y, bevel=0.02)
# поручни
RXR, RXL = DXR + 0.05, DW - 0.05
RX_ = RXL
def rail_run(x0, z0, x1, z1, posts):
    for yy in (DECK + 1.0, DECK + 0.5):
        tube(C, "rails_run", [(x0, yy, z0), (x1, yy, z1)], 0.025, Y)
    for i in range(posts + 1):
        t = i / posts
        tube(C, "rails_post", [(x0 + (x1 - x0) * t, DECK, z0 + (z1 - z0) * t), (x0 + (x1 - x0) * t, DECK + 1.0, z0 + (z1 - z0) * t)], 0.028, Y)
    box(C, "rails_toe", (abs(x1 - x0) + 0.05 if x0 != x1 else 0.04, 0.12, abs(z1 - z0) + 0.05 if z0 != z1 else 0.04), ((x0 + x1) / 2, DECK + 0.06, (z0 + z1) / 2), Y, bevel=0.01)
RZF = DZ1 - 0.05
rail_run(RXR, DZ0 + 0.08, RXR, RZF, 3)
rail_run(RXL, DZ0 + 0.08, RXL, RZF, 3)
rail_run(RXR, RZF, -1.62, RZF, 2)
rail_run(-1.0, RZF, 1.0, RZF, 3)
rail_run(1.62, RZF, RXL, RZF, 2)
rail_run(CX1 + 0.05, DZ0 + 0.08, RXL, DZ0 + 0.08, 1)
rail_run(RXR, DZ0 + 0.08, -1.2, DZ0 + 0.08, 2)
# две вертикальные лестницы по бокам решётки (как на чертеже), площадки у верха
for sx in (-1, 1):
    for xr in (1.17, 1.53):
        box(C, "stairs_stringer", (0.06, DECK - 1.36, 0.09), (sx * xr, (DECK + 1.36) / 2, GZ - 0.04), Y, bevel=0.01)
        tube(C, "stairs_rail", [(sx * xr, DECK - 0.05, GZ - 0.04), (sx * xr, DECK + 1.0, GZ - 0.04), (sx * xr, DECK + 1.0, DZ1 - 0.12)], 0.028, Y)
    for k in range(5):
        box(C, "stairs_tread", (0.36, 0.035, 0.16), (sx * 1.35, 1.55 + k * 0.32, GZ - 0.06), SL, bevel=0.005)
    box(C, "stairs_landing", (0.48, 0.06, 0.47), (sx * 1.35, DECK - 0.03, (DZ1 + GZ) / 2 - 0.02), SL, bevel=0.01)
    box(C, "stairs_drop", (0.36, 0.04, 0.3), (sx * 1.35, 0.7, GZ - 0.1), SL, bevel=0.005)
    for xr in (1.2, 1.5): tube(C, "stairs_drop_chain", [(sx * xr, 0.72, GZ - 0.1), (sx * xr, 1.07, GZ - 0.05)], 0.012, ST)
# кабина оператора — контур по чертежу (вид сбоку): передняя стойка с завалом назад, задняя стенка наклонная,
# низ жёлтый, верх — чёрный каркас с большим остеклением (окна сняты с чертежа)
BLUE = mat("komatsu_blue", (0.02, 0.07, 0.38), 0.4)
cxm, cw = (CX0 + CX1) / 2, CX1 - CX0
# кабина по каталогу K0200-296 (модули hd785_cab_body.py, hd785_cab_dash.py, hd785_cab_controls.py); старый
# упрощённый каркас, стёкла и салон cab_int.py заменены. Пол кабины — константа CAB_FL (как раньше).
CAB_FL = DECK + 0.07                       # пол кабины
import hd785_cab_body as HCB
import hd785_cab_dash as HCD
import hd785_cab_controls as HCC
HCB.build_cab_body(C, M)
HCD.build_cab_dash(C, M)
HCC.build_cab_controls(C, M)
import hd785_cab_fit as HCF                 # сборка салона: места и вид деталей частей 1–3 по каталогу и брошюре
HCF.fit(C, M)
# посадка водителя и руль — как в game/scripts/sim/haul_truck.gd (TRAINER_SEAT)
SEAT_PT, WHEEL_PT = (1.47, 3.71, 3.24), (2.21, 3.99, 3.68)
print("CAB seat", SEAT_PT, "wheel", WHEEL_PT)
# воздухоочистители, впуск, выхлоп
for x in (-2.3, -1.55):
    cyl(C, "deck_eq_aircleaner", 0.3, 0.85, (x, DECK + 0.38, 3.85), ST, 'z', 28, 0.03)
    cyl(C, "deck_eq_aircap", 0.32, 0.07, (x, DECK + 0.38, 4.3), BK, 'z', 28, 0.01)
    tube(C, "deck_eq_intake", [(x, DECK + 0.4, 3.5), (x * 0.5, DECK + 0.3, 3.1), (-0.5, 3.55, 2.9)], 0.11, BK)
cyl(C, "deck_eq_muffler", 0.25, 0.8, (-0.4, DECK + 0.45, 2.3), ST, 'y', 24, 0.03)
cyl(C, "deck_eq_stack", 0.12, 0.4, (-0.4, DECK + 1.05, 2.3), ST, 'y', 16, 0.01)
box(C, "deck_eq_toolbox", (0.8, 0.5, 0.6), (-2.25, DECK + 0.25, 2.45), Y, bevel=0.04)
cyl(C, "deck_eq_extinguisher", 0.09, 0.5, (2.95, DECK + 0.28, 2.2), M["red"], 'y', 16, 0.02)
# топливный и гидравлический баки
profile(C, "tanks_fuel", [(-0.05, 1.0), (1.35, 1.0), (1.35, 2.0), (0.2, 2.0), (-0.05, 1.8)], 1.0, 1.85, BK, bevel=0.08, seg=3)
profile(C, "tanks_hyd", [(-0.05, 1.0), (1.35, 1.0), (1.35, 2.0), (-0.05, 2.0)], 1.0, -1.85, BK, bevel=0.08, seg=3)
cyl(C, "tanks_cap", 0.1, 0.1, (2.05, 2.07, 1.0), SL, 'y', 16, 0.01)
for z in (0.35, 1.1):
    for sx in (-1, 1):
        box(C, "tanks_strap", (1.04, 0.05, 0.08), (sx * 1.85, 2.02, z), SL, bevel=0.005)
# зеркала
for sx in (-1, 1):
    rx = RXL if sx > 0 else -RXR
    tube(C, "mirrors_arm", [(sx * rx, DECK + 0.95, 4.3), (sx * (rx + 0.3), DECK + 1.2, 4.7)], 0.03, BK)
    box(C, "mirrors_head", (0.14, 0.62, 0.42), (sx * (rx + 0.35), DECK + 1.2, 4.82), BK, bevel=0.04)
    box(C, "mirrors_glass", (0.02, 0.54, 0.34), (sx * (rx + 0.35), DECK + 1.2, 5.04), M["glass"], bevel=0)
# нижние кронштейны гидроцилиндров подъёма кузова (на лонжеронах)
HC_FRAME = (1.2, 1.05, -0.31)    # нижний шарнир цилиндра (±x) — перед задним колесом
HC_BODY = (1.035, 2.265 - PIV[1], -0.47 - PIV[2])  # верхний шарнир (в координатах кузова): под днищем, как в hd785_body_build.py (HCX 1,035 — вилка снаружи лонжерона рамы, 15.12.2026; по фото кузова снизу 0,97; было 1,2). Нижний — на раме x 1,2: цилиндр наклонён внутрь
# Кронштейн нижней опоры (без номера; в каталоге рамы J3100-118001/2 отдельной позицией нет — часть сварной рамы, форма — НЕТ
# ДАННЫХ, ОЦЕНКА). 15.12.2026: лонжерон поднят по линии кузова (низ у z −0,31 — y 1,77), прежний брусок (y 0,93…1,48) висел
# в 0,29 м под рамой. Теперь: передняя плита (z −0,160…−0,125, перед цилиндром — он при подъёме кузова уходит назад),
# приварена к наружной грани лонжерона (x 0,89) до y низ лонжерона + 0,25; от неё назад — две щеки вокруг проушины цилиндра
# (x 1,02…1,05 и 1,35…1,38, зазор 8 мм до гильзы r 0,128 и колец r 0,142), отверстия под палец. Палец Ø80 — мануал
# SRU05914-00 стр. 13 («опорный палец цилиндра 80»; было Ø180).
for sx in (-1, 1):
    _zp, _yp = HC_FRAME[2], HC_FRAME[1]
    _zf0, _zf1 = -0.160, -0.125
    _bm = bmesh.new()
    _x0, _x1 = sorted((sx * (FRAME_X + RAIL_T / 2), sx * 1.38))
    HF._prism_zy(_bm, [(_zf0, 0.93), (_zf1, 0.93), (_zf1, HF.RAIL_BOT(_zf1) + 0.25), (_zf0, HF.RAIL_BOT(_zf0) + 0.25)], _x0, _x1)
    _pts = [Vector((_zf1 - 0.035, 0.95)), Vector((_zf1 - 0.035, 1.15))]
    _pts += [Vector((_zp + 0.10 * math.cos(2 * math.pi * k / 32), _yp + 0.10 * math.sin(2 * math.pi * k / 32))) for k in range(32)]
    from mathutils.geometry import convex_hull_2d as _ch2
    _hull = [(_pts[i].x, _pts[i].y) for i in _ch2(_pts)]
    if sum(_hull[i - 1][0] * _hull[i][1] - _hull[i][0] * _hull[i - 1][1] for i in range(len(_hull))) < 0: _hull = _hull[::-1]
    _hole = [(_zp + 0.041 * math.cos(-2 * math.pi * k / 24), _yp + 0.041 * math.sin(-2 * math.pi * k / 24)) for k in range(24)]
    for _ca, _cb in ((1.02, 1.05), (1.35, 1.38)):
        _xa, _xb = sorted((sx * _ca, sx * _cb))
        HF._prism_zy(_bm, _hull, _xa, _xb, [_hole])
    _me = bpy.data.meshes.new("frame_hoist_bracket"); _bm.to_mesh(_me); _bm.free()
    _o = bpy.data.objects.new("frame_hoist_bracket", _me); _o.data.materials.append(ST); C.objects.link(_o)
    cyl(C, "frame_hoist_pin", 0.04, 0.37, (sx * HC_FRAME[0], HC_FRAME[1], HC_FRAME[2]), CH, 'x', 16, 0.004)
# освещение по каталогу HD785-7 (узел lights): фары, противотуманка, маячок, задний фонарный блок, фонари счётчика.
# Старые фонари (lights_housing/lights_lens у крыльев, lights_tail_*, lights_reverse, cab_beacon) удалены: пересекались с узлом.
import hd785_lights as HL
HL.build_lights(C, M)

# ---- опоры двигателя (каталог B0100-001001; мануал SRU05949-00 стр. 31): подушки, пластины, болты
import hd785_mounts as HM
HM.build_engine_mounts(C, M)
# рулевое управление по каталогу J3630/J3220/J3641 (hd785_steering.py): тяги, цилиндры обстановки, клапаны; строится после рамы, подвески, тормозов и опор двигателя
import hd785_steering as HS
HS.build_steering(C, M)

# =============================== КУЗОВ ===============================
# Кузов строит модуль hd785_body_build.py (перестроен 15.12.2026 по фото обоих бортов, фото сзади и чертежу Komatsu):
# наклонная передняя кромка бортов, «щёки» козырька, замкнутый короб переда, пояса и рельеф борта, торцы поперечных рёбер
# под нижней кромкой, задняя полка днища. Прежний блок (контуры только с чертежа) давал сквозной проём у кабины и обруч
# «дугой» на корме. Проверки кузова — в комментариях модуля (лучи на сквозные места, совпадающие грани).
import hd785_body_build as HBB
Bc = collection("body")
P = PIV
_body_sub = HBB.build_body(Bc, M)
BODY_FIG = HBB.BODY_FIG

# =============================== КОЛЁСА ===============================
# три вида колёс по фото машины заказчика (tools/blender/hd785_wheel.py): переднее, заднее наружное, заднее внутреннее
from hd785_wheel import build_wheel
Wf = collection("wheel_front"); build_wheel(Wf, "front", M, R, TW)
Wo = collection("wheel_outer"); build_wheel(Wo, "rear", M, R, TW)
Wi = collection("wheel_inner"); build_wheel(Wi, "inner", M, R, TW)
WHEELS = list(Wf.objects) + list(Wo.objects) + list(Wi.objects)

# ---- временная сборка для запекания затенения и превью ----
import bpy
from mathutils import Matrix
inst = []
def place_wheel(src, x, z, flip):
    for o in src.objects:
        d = o.copy(); d.data = o.data
        m = Matrix.Translation(B(x, R - 0.04, z))
        if flip: m = m @ Matrix.Rotation(math.pi, 4, 'Z')
        d.matrix_world = m @ o.matrix_world
        bpy.context.scene.collection.objects.link(d); inst.append(d)
for sx in (-1, 1):
    place_wheel(Wf, sx * FX, FZ, sx < 0)
    place_wheel(Wi, sx * RX[0], RZ, sx < 0)
    place_wheel(Wo, sx * RX[1], RZ, sx < 0)

# исходные колёса (в начале координат) не участвуют в запекании — затенение считается на установленных копиях
for o in WHEELS: o.hide_render = True
AO = int(os.environ.get("AO_SAMPLES", "20"))
if not os.environ.get("WHEELS_ONLY"):
    bake_ao_and_dirt(C, samples=AO, dirt_height=2.2, dirt_amount=0.45)
    bake_ao_and_dirt(Bc, samples=AO, dirt_height=2.2, dirt_amount=0.12)   # кузов ярко-жёлтый, пыль слабая (как на фото)
# колёса: затенение мягче (глубокая тарелка диска иначе чернеет), пыль не запекается — она вращалась бы вместе с колесом
# одной стороной; пыль и грязь на колёсах даёт слой vehicle_dirt в игре
n_f, n_i, n_o = len(Wf.objects), len(Wi.objects), len(Wo.objects)
for grp in (inst[0:n_f], inst[n_f:n_f + n_i], inst[n_f + n_i:n_f + n_i + n_o]):   # левые: переднее, заднее внутреннее, заднее наружное
    bake_ao_and_dirt(None, samples=AO, dirt_amount=0.0, objs=grp, ao_floor=0.9)
for o in WHEELS: o.hide_render = False

# ---- экспорт: кузов — с началом координат на оси опрокидывания ----
for o in Bc.objects:
    o.matrix_world = Matrix.Translation(-B(*PIV)) @ o.matrix_world
if not os.environ.get("WHEELS_ONLY"):
    export_glb(C, os.path.join(OUT, "hd785_chassis.glb"))
    export_glb(Bc, os.path.join(OUT, "hd785_body.glb"))
# колёса экспортируются в собственных координатах (временные копии не входят в коллекции)
export_glb(Wf, os.path.join(OUT, "hd785_wheel_front.glb"))
export_glb(Wo, os.path.join(OUT, "hd785_wheel_outer.glb"))
export_glb(Wi, os.path.join(OUT, "hd785_wheel_inner.glb"))
# те же колёса по деталям каталога — для разборки в игре (assets/models/hd785/detail)
os.makedirs(os.path.join(OUT, "detail"), exist_ok=True)
for nm, cl in (("front", Wf), ("outer", Wo), ("inner", Wi)):
    export_detail_glb(cl, os.path.join(OUT, "detail", "hd785_wheel_%s_detail.glb" % nm))
for o in Bc.objects:
    o.matrix_world = Matrix.Translation(B(*PIV)) @ o.matrix_world
print("EXPORT OK", OUT)

def hoist_cylinder(coll, a, b):
    """Двухступенчатый гидроцилиндр между точками a (рама) и b (кузов), координаты Godot."""
    import mathutils
    A, Bp = mathutils.Vector(a), mathutils.Vector(b); d = Bp - A; L = d.length; u = d / L
    def seg(name, r, t0, t1, m):
        p0, p1 = A + u * (L * t0), A + u * (L * t1)
        return tube(coll, name, [tuple(p0), tuple(p1)], r, m, seg=16)
    # радиусы — по мануалу SRU05914-00 стр. 13 и SRU05905 (цилиндр подъёмника): гильза — расточка 1-й ступени Ø215 + стенка 20 мм
    # (ОЦЕНКА) → r 0,128; подвижный цилиндр 1-й ступени Ø200 → r 0,100; шток Ø130 → r 0,065 (было 0,20 / 0,15 / 0,10 — в 1,5 раза больше)
    seg("hoist_barrel", 0.128, 0.0, 0.6, Y); seg("hoist_ring", 0.142, 0.55, 0.6, BK); seg("hoist_ring", 0.142, 0.0, 0.06, BK)
    seg("hoist_stage1", 0.100, 0.58, 0.82, CH); seg("hoist_stage2", 0.065, 0.8, 0.97, CH)
if os.environ.get("PREVIEW", "1") == "1":
    PV = collection("preview_only")
    for sx in (-1, 1):
        hoist_cylinder(PV, (sx * HC_FRAME[0], HC_FRAME[1], HC_FRAME[2]), (sx * HC_BODY[0], HC_BODY[1] + PIV[1], HC_BODY[2] + PIV[2]))
    for o in WHEELS: o.hide_render = True
    s = int(os.environ.get("PREVIEW_SAMPLES", "40"))
    sx, sy, sz = SEAT_PT
    FLc = CAB_FL
    lts = []
    for (lx, ly, lz, e) in ((cxm, FLc + 1.2, 3.2, 60.0), (cxm, FLc + 0.9, 4.0, 35.0), (CX1 + 1.5, FLc + 1.0, 3.3, 300.0)):   # плафон, свет через лобовое и дверное стекло
        ld = bpy.data.lights.new("cablight", 'POINT'); ld.energy = e; ld.shadow_soft_size = 0.3
        lo_ = bpy.data.objects.new("cablight", ld); lo_.location = B(lx, ly, lz); bpy.context.scene.collection.objects.link(lo_); lts.append(lo_)
    preview(os.path.join(OUT, "cab_dash.png"), (sx - 0.4, FLc + 0.45, 4.2), (sx - 0.02, FLc + 1.18, sz - 0.18), samples=s)        # как фото брошюры (стр. 7, внизу)
    preview(os.path.join(OUT, "cab_seats.png"), (sx - 0.1, FLc + 0.5, sz + 0.25), (CX0 + 0.32, FLc + 1.26, CZ0 + 0.7), samples=s)   # как фото брошюры (стр. 7, вверху)
    for o in lts: bpy.data.objects.remove(o, do_unlink=True)
    if os.environ.get("CABONLY"): sys.exit(0)
    preview(os.path.join(OUT, "preview_front_left.png"), (0, 2.6, 0.5), (11.5, 5.0, 14.0), samples=s)
    preview(os.path.join(OUT, "preview_rear_right.png"), (0, 2.6, -0.5), (-12.0, 5.5, -13.0), samples=s)
    preview(os.path.join(OUT, "preview_side.png"), (0, 2.7, 0.0), (19.0, 3.2, 0.5), samples=s)
    preview(os.path.join(OUT, "preview_cab_close.png"), (1.6, 4.6, 3.6), (6.5, 6.5, 9.5), samples=s)
    preview(os.path.join(OUT, "qa_body_front_low.png"), (1.5, 3.4, 0.5), (9.0, 1.2, 5.0), samples=s)
    preview(os.path.join(OUT, "ortho_side.png"), (0, 2.6, 0.0), (60.0, 2.6, 0.0), samples=12, ortho=16.0, res=(1600, 1000))
    preview(os.path.join(OUT, "ortho_front.png"), (0, 2.6, 0.0), (0.0, 2.6, 60.0), samples=12, ortho=10.0, res=(1000, 1000))
    preview(os.path.join(OUT, "qa_side_left_close.png"), (0, 3.5, -1.0), (11.0, 2.8, -1.0), samples=s)
    preview(os.path.join(OUT, "qa_rear_low.png"), (0, 2.6, -3.0), (0.0, 1.6, -15.0), samples=s)
    print("PREVIEW OK")
