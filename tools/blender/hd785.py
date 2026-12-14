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
for sx in (-FRAME_X, FRAME_X):
    profile(C, "frame_rail", [(-3.45, 1.95), (-1.45, 1.9), (-0.6, 1.05), (1.2, 1.0), (4.5, 1.0), (4.5, 1.95), (1.2, 2.05), (-0.6, 2.2), (-3.45, 2.55)], RAIL_T, sx, ST, bevel=0.025)   # над задним мостом рама поднята
# поперечины между рамами, вне габарита двигателя (двигатель по z 0,17…1,85): −3,25; −0,9; под двигателем −0,05 и 2,0; 3,9
for z, y in ((-3.25, 2.25), (-0.9, 1.75), (-0.05, 1.30), (2.0, 1.30), (3.9, 1.6)):
    box(C, "frame_cross", (2 * FRAME_X + 0.1 - RAIL_T, 0.38, 0.36), (0, y, z), ST, bevel=0.02)
for sx in (-FRAME_X, FRAME_X):
    box(C, "frame_lug", (0.3, 0.6, 0.5), (sx, PIV[1], PIV[2]), ST, bevel=0.03)   # проушина по центру оси опрокидывания кузова
# крепление кузова к раме — рисунок J3100-118001 (узлы C/D): на каждом борту бобышка 561-46-61390, палец 568-46-11421, втулка 568-46-11472
for sx in (-FRAME_X, FRAME_X):
    _s = 1 if sx > 0 else -1
    cyl(C, "frame_pivot_boss@561-46-61390@J3100-118001", 0.10, 0.06, (sx + _s * (0.15 + 0.03), PIV[1], PIV[2]), ST, 'x', 24, 0.01)
    cyl(C, "frame_pivot_pin@568-46-11421@J3100-118001", 0.035, 0.10, (sx + _s * (0.15 + 0.09), PIV[1], PIV[2]), CH, 'x', 16, 0.005)
    cyl(C, "frame_pivot_bushing@568-46-11472@J3100-118001", 0.06, 0.05, (sx + _s * (0.15 + 0.035), PIV[1], PIV[2]), ST, 'x', 24, 0.005)
# задний мост (как на фото сзади): кожух полуосей, «банджо» редуктора с крышкой назад, планетарные ступицы
cyl(C, "axle_housing", 0.42, 2.0, (0, R, RZ), ST, 'x', 28, 0.02)
sphere(C, "axle_diff", 0.72, (0, R, RZ), ST, (0.95, 0.85, 0.8))
cyl(C, "axle_diff_cover", 0.5, 0.14, (0, R, RZ - 0.6), ST, 'z', 32, 0.03)
cyl(C, "axle_diff_cover", 0.12, 0.06, (0, R - 0.1, RZ - 0.68), SL, 'z', 16, 0.01)
cyl(C, "axle_diff_nose", 0.38, 0.4, (0, R, RZ + 0.6), ST, 'z', 28, 0.02)
for sx in (-1, 1):
    cyl(C, "axle_housing", 0.5, 0.12, (sx * 0.98, R, RZ), ST, 'x', 28, 0.02)
    # подвеска задняя: два гидропневмоцилиндра между кронштейнами моста и рамой (чёрные, шток хром внизу)
    box(C, "axle_susp_bracket", (0.3, 0.3, 0.5), (sx * 0.6, 0.98, RZ - 0.42), ST, bevel=0.03)
    cyl(C, "axle_susp_eye", 0.1, 0.34, (sx * 0.6, 0.98, RZ - 0.62), CH, 'x', 16, 0.01)
    cyl(C, "axle_susp_rod", 0.085, 0.5, (sx * 0.6, 1.3, RZ - 0.62), CH, 'y', 20, 0.01)
    cyl(C, "axle_susp_barrel", 0.155, 0.62, (sx * 0.6, 1.62, RZ - 0.62), BK, 'y', 24, 0.02)
    cyl(C, "axle_susp_cap", 0.165, 0.06, (sx * 0.6, 1.93, RZ - 0.62), BK, 'y', 24, 0.01)
    box(C, "frame_susp_bracket", (0.28, 0.12, 0.42), (sx * 0.6, 1.92, RZ - 0.62), ST, bevel=0.02)
# передняя подвеска: цилиндры Neo-Con, балка, рулевые тяги
for sx in (-1, 1):
    cyl(C, "front_susp_rod", 0.13, 0.75, (sx * 1.2, 1.85, FZ), CH, 'y', 20, 0.01)
    cyl(C, "front_susp_barrel", 0.24, 0.7, (sx * 1.2, 2.55, FZ), Y, 'y', 24, 0.03)
    cyl(C, "front_susp_cap", 0.27, 0.08, (sx * 1.2, 2.94, FZ), ST, 'y', 24, 0.01)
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
    box(C, "lights_housing", (0.5, 0.16, 0.06), (sx * 2.32, 2.58, 4.61), BK, bevel=0.01)
    for k in (-0.11, 0.11):
        box(C, "lights_lens", (0.18, 0.11, 0.03), (sx * (2.32 + k), 2.58, 4.635), M["light"], bevel=0.01)
    box(C, "lights_lens", (0.07, 0.09, 0.03), (sx * 2.62, 2.58, 4.635), M["amber"], bevel=0.005)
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
CAB_LO = [(2.165, DECK), (4.36, DECK), (4.36, 3.40), (4.31, 3.71), (2.395, 3.71)]
CAB_UP = [(2.388, 3.69), (4.302, 3.69), (4.135, 4.199), (3.984, CY1), (2.78, CY1), (2.586, 4.195)]
lo = profile(C, "cab_lower", CAB_LO, cw, cxm, Y, bevel=0.04, seg=2)
CAB_FL = DECK + 0.07                       # пол кабины (низ кабины полый — салон по фото брошюры)
cut(lo, box(C, "tmp", (cw - 0.12, 0.8, CZ1 - CZ0 - 0.12), (cxm, CAB_FL + 0.4, (CZ0 + CZ1) / 2), BK, bevel=0))
up = profile(C, "cab_shell", CAB_UP, cw, cxm, BK, bevel=0.035, seg=2)
inner = [(z, 3.55 if y < 3.8 else y) for (z, y) in inset_poly(CAB_UP, 0.06)]
cut(up, profile(C, "tmp", inner, cw - 0.12, cxm, BK, bevel=0))
WINS = [[(2.535, 3.78), (3.125, 3.78), (3.125, 4.60), (2.86, 4.60)],      # заднее боковое
        [(3.209, 3.776), (3.802, 3.776), (3.802, 4.432), (3.209, 4.432)],  # окно двери
        [(3.824, 3.779), (4.075, 3.779), (3.876, 4.426), (3.824, 4.426)]]  # переднее боковое
for w in WINS:
    cut(up, profile(C, "tmp", w, cw + 0.3, cxm, BK, bevel=0))
    for x in (CX1 - 0.03, CX0 + 0.03):
        profile(C, "cab_glass_s", w, 0.02, x, M["glass"], bevel=0)
cut(up, box(C, "tmp", (cw - 0.16, 0.80, 0.65), (cxm, 4.12, 4.275), BK, bevel=0))      # лобовое
profile(C, "cab_glass_f", [(4.252, 3.72), (3.996, 4.52), (3.976, 4.52), (4.232, 3.72)], cw - 0.14, cxm, M["glass"], bevel=0)
cut(up, box(C, "tmp", (cw - 0.42, 0.6, 0.65), (cxm, 4.2, 2.525), BK, bevel=0))        # заднее
profile(C, "cab_glass_r", [(2.51, 3.9), (2.74, 4.5), (2.76, 4.5), (2.53, 3.9)], cw - 0.4, cxm, M["glass"], bevel=0)
box(C, "cab_ac", (0.9, 0.4, 0.3), (cxm, 3.45, 2.1), M["white"], bevel=0.04)
# дверь (левая стенка, выход на проход), ручка, петли
for zz in (3.15, 3.86): box(C, "cab_door_seam", (0.02, 0.5, 0.025), (CX1 + 0.012, DECK + 0.26, zz), BK, bevel=0)
box(C, "cab_handle", (0.05, 0.06, 0.25), (CX1 + 0.04, 3.55, 3.7), SL, bevel=0.01)
for yy in (3.35, 3.6): cyl(C, "cab_hinge", 0.035, 0.14, (CX1 + 0.03, yy, 3.18), SL, 'y', 10, 0.005)
text3d(C, "decals_maker", "KOMATSU", 0.17, (CX1 + 0.006, 3.33, 3.7), (0, math.pi / 2, 0), BLUE, depth=0.008)
for i in (-0.35, 0.35):
    box(C, "cab_wiper", (0.025, 0.012, 0.6), (cxm + i, 3.76, 4.255), BK, bevel=0)
# салон по фото брошюры Komatsu HD785-7 (tools/blender/cab_int.py)
from cab_int import hd785_interior
SEAT_PT, WHEEL_PT = hd785_interior(C, M, CX0, CX1, CZ0, 4.30, CAB_FL, BK)
print("CAB seat", SEAT_PT, "wheel", WHEEL_PT)
cyl(C, "cab_beacon", 0.1, 0.15, (DW - 0.05, DECK + 1.1, 4.58), M["amber"], 'y', 16, 0.01)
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
HC_BODY = (1.2, 2.50 - PIV[1], -0.47 - PIV[2])   # верхний шарнир (в координатах кузова, под наклонным дном)
for sx in (-1, 1):
    box(C, "frame_hoist_bracket", (0.52, 0.55, 0.36), (sx * (FRAME_X + RAIL_T / 2 + 0.26), 1.2, HC_FRAME[2]), ST, bevel=0.03)   # снаружи рамы, к её внешней грани
    cyl(C, "frame_hoist_pin", 0.09, 0.32, (sx * HC_FRAME[0], HC_FRAME[1], HC_FRAME[2]), CH, 'x', 16, 0.01)
# задние фонари: чёрная поперечина с четырьмя красными фонарями (как на фото сзади); брызговиков нет
box(C, "lights_tail_bar", (1.1, 0.42, 0.14), (0, 2.12, -3.4), BK, bevel=0.02)
for x in (-0.28, 0.0, 0.28):
    cyl(C, "lights_tail", 0.1, 0.05, (x, 2.03, -3.49), M["tail"], 'z', 20, 0.01)
for x in (-0.46, 0.46):
    cyl(C, "lights_tail", 0.045, 0.05, (x, 2.03, -3.49), M["amber"], 'z', 14, 0.005)
    cyl(C, "lights_reverse", 0.06, 0.05, (x * 0.85, 2.27, -3.49), M["light"], 'z', 16, 0.005)
for x in (-0.2, 0.2):
    box(C, "lights_tail_conn", (0.3, 0.12, 0.06), (x, 1.83, -3.46), SL, bevel=0.01)

# =============================== КУЗОВ ===============================
# Все контуры сняты с векторного чертежа Komatsu (вид сбоку): силуэт борта, верхний пояс, перегиб,
# нижний скос, днище, накладки снизу, козырёк, передний борт. Ширина — по виду спереди (5480 мм).
Bc = collection("body")
P = PIV
def bp(x, y, z): return (x, y, z)
def lin(a, b, z): return a[1] + (b[1] - a[1]) * (z - a[0]) / (b[0] - a[0])
E0, E1 = (0.975, 2.521), (-5.205, 3.86)                          # нижняя кромка борта
D_PTS = [(1.146, 2.817), (-3.459, 3.796), (-5.152, 4.149)]       # перегиб борта
F0, F1 = (0.781, 2.19), (-5.289, 3.62)                           # днище
def Ey(z): return lin(E0, E1, z)
def Dy(z): return lin(D_PTS[0], D_PTS[1], z) if z > D_PTS[1][0] else lin(D_PTS[1], D_PTS[2], z)
def Fy(z): return lin(F0, F1, z)
XS, XE, XF = BW / 2, 2.0, 1.55   # V-образный кузов по фото сзади: борт наверху 5480 мм (чертёж), днище ≈3100 мм (ОЦЕНКА по фото сзади)
SIDE = [(-5.17, 4.293), (1.214, 4.293), (1.896, 5.0), (2.35, 4.95), (2.476, 4.759), (2.344, 4.711), (2.216, 4.625), (1.995, 4.293),
        (1.971, 4.249), (1.768, 3.897), (1.596, 3.598), (1.4, 3.258), (1.146, 2.817), (-3.459, 3.796), (-5.152, 4.149)]
ZD = [1.146, -0.5, -2.0, -3.459, -4.3, -5.152]
def ze_of(zd): return E0[0] + (zd - D_PTS[0][0]) * (E1[0] - E0[0]) / (D_PTS[2][0] - D_PTS[0][0])
def zf_of(ze): return F0[0] + (ze - E0[0]) * (F1[0] - F0[0]) / (E1[0] - E0[0])
for sx in (-1, 1):
    profile(Bc, "body_sides", SIDE, 0.1, sx * XS, Y, bevel=0.025)
    # нижний скос и переход к днищу — короткими секциями (точные габариты для стенда проверки)
    for za, zb in zip(ZD[:-1], ZD[1:]):
        loft(Bc, "body_lowrail", [[(sx * XS, Dy(zd), zd), (sx * XE, Ey(ze_of(zd)), ze_of(zd))] for zd in (za, zb)], Y, thickness=0.08)
        loft(Bc, "body_lowrail", [[(sx * XE, Ey(ze_of(zd)), ze_of(zd)), (sx * XF, Fy(zf_of(ze_of(zd))), zf_of(ze_of(zd)))] for zd in (za, zb)], Y, thickness=0.08)
NF = 8
for i in range(NF):
    za = F0[0] + (F1[0] - F0[0]) * i / NF; zb = F0[0] + (F1[0] - F0[0]) * (i + 1) / NF
    loft(Bc, "body_floor", [[(-XF, Fy(z), z), (XF, Fy(z), z)] for z in (za, zb)], Y, thickness=0.1)
FW = [(0.781, 2.19, XF), (0.975, 2.521, XE), (1.146, 2.817, XS), (1.436, 3.272, XS), (1.916, 4.104, XS), (2.216, 4.625, XS), (2.476, 4.759, XS)]
for a, b in zip(FW[:-1], FW[1:]):
    loft(Bc, "body_front", [[(-x, y, z), (x, y, z)] for (z, y, x) in (a, b)], Y, thickness=0.1)
for x in (-1.6, -0.725, 0.0, 0.7, 1.575):   # рёбра переднего борта (вид спереди)
    profile(Bc, "body_front_rib", [(1.486, 3.272), (2.266, 4.625), (2.386, 4.625), (1.606, 3.272)], 0.14, x, Y, bevel=0.02)
profile(Bc, "canopy", [(2.476, CANOPY_TOP), (4.461, CANOPY_TOP - 0.01), (4.45, CANOPY_U), (2.476, 4.759)], 2 * XS + 0.3, 0, Y, bevel=0.03, seg=2)
profile(Bc, "canopy", [(1.80, CANOPY_TOP), (2.5, CANOPY_TOP), (2.5, 4.76), (2.216, 4.625), (1.9, 4.75)], 2 * XS + 0.3, 0, Y, bevel=0.02, seg=2)
profile(Bc, "canopy", [(2.3, 4.93), (4.4, 4.93), (4.4, 4.97), (2.3, 4.97)], 0.47, XS + 0.15 + 0.235, Y, bevel=0.01)   # козырёк над проходом (470 мм)
# «уши» у заднего верхнего края (фото сзади): косые накладки в углах, поднимаются над бортом примерно на 0,8 м
for sx in (-1, 1):
    profile(Bc, "body_ears", [(-5.15, 4.149), (-4.95, 4.149), (-4.95, 4.45), (-5.15, 4.95)], 0.12, sx * (XS + 0.02), Y, bevel=0.01)
# задняя балка днища по центру (фото сзади: вертикальная центральная балка от борта к днищу)
box(Bc, "body_tail_beam", (0.5, 4.2 - Fy(-5.1), 0.15), (0, (4.2 + Fy(-5.1)) / 2, -5.1), ST, bevel=0.01)
for sx in (-1, 1):
    xo = sx * (XS + 0.1)
    profile(Bc, "body_toprail", [(-3.459, 3.897), (1.768, 3.897), (1.971, 4.249), (-3.459, 4.249)], 0.1, xo, Y, bevel=0.02)
    profile(Bc, "body_toprail", [(-3.459, 3.789), (-5.152, 4.149), (-5.165, 4.249), (-3.459, 4.249)], 0.1, xo, Y, bevel=0.02)
    profile(Bc, "body_toprail", [(-5.17, 4.24), (1.97, 4.24), (1.995, 4.293), (-5.17, 4.293)], 0.16, sx * (XS + 0.07), Y, bevel=0.015)
    profile(Bc, "body_ribs", [(-0.452, 3.258), (1.4, 3.258), (1.596, 3.598), (-0.452, 3.598)], 0.04, sx * (XS + 0.07), Y, bevel=0.01)
    for z in (-0.15, -2.3, -4.2):
        cyl(Bc, "body_toprail_hole", 0.06, 0.02, (sx * (XS + 0.15), 4.07, z), BK, 'x', 16, 0.003)
    for (a, b) in ((0.45, 0.07), (-0.017, -0.342), (-0.789, -1.115), (-1.43, -1.755), (-2.095, -2.361), (-2.413, -2.74), (-2.84, -3.106),
                   (-3.343, -3.704), (-3.745, -4.07), (-4.116, -4.422), (-4.485, -4.765), (-4.823, -5.077)):
        profile(Bc, "body_ribs", [(a, Ey(a) + 0.03), (b, Ey(b) + 0.03), (b, Fy(b) + 0.02), (a, Fy(a) + 0.02)], 0.47, sx * (XF + XE) / 2 + sx * 0.01, Y, bevel=0.025)
# днище: продольные балки, кронштейны оси опрокидывания, проушины цилиндров
for x in (-0.25, 0.25, -1.45, 1.45):   # продольные балки днища (жёлтые, как на фото сзади), секциями
    z0, z1 = (F0[0] - 0.2 if abs(x) < 1 else -3.55), F1[0] + 0.05   # наружные — только за колёсами
    dep = 0.25 if abs(x) < 1 else 0.14
    nseg = max(1, int(round((z0 - z1) / 0.8)))
    for i in range(nseg):
        za = z0 + (z1 - z0) * i / nseg; zb = z0 + (z1 - z0) * (i + 1) / nseg
        profile(Bc, "body_under", [(za, Fy(za) - 0.02), (zb, Fy(zb) - 0.02), (zb, Fy(zb) - dep), (za, Fy(za) - dep)], 0.18, x, Y, bevel=0.02)
for x in (-0.2, 0.2):                   # патрубки обогрева кузова выхлопом
    cyl(Bc, "body_under_exhaust", 0.11, 0.16, (x, Fy(-4.35) - 0.07, -4.35), ST, 'y', 20, 0.01)
for z in (-3.7, -4.2, -4.7, -5.15):     # поперечные рёбра за задними колёсами
    box(Bc, "body_under", (2 * XF - 0.1, 0.2, 0.1), (0, Fy(z) - 0.1, z), Y, bevel=0.015)
# камнеотбойники (каталог 561-74-81620, 2 шт.): J-образная пластина на пальце в кронштейне под днищем,
# свисает в зазор между сдвоенными задними колёсами, нижний конец загнут крюком вперёд
EZ = -2.55
for sx in (-1, 1):
    xg = sx * (RX[0] + RX[1]) / 2
    ytop = Fy(EZ) - 0.1
    for dx in (-0.06, 0.06):
        box(Bc, "body_under_ejector_bracket", (0.03, 0.2, 0.16), (xg + dx, ytop + 0.02, EZ), ST, bevel=0.005)
    cyl(Bc, "body_under_ejector_pin", 0.025, 0.18, (xg, ytop - 0.03, EZ), CH, 'x', 12, 0.003)
    profile(Bc, "body_under_ejector", [(EZ - 0.05, ytop + 0.02), (EZ + 0.05, ytop + 0.02), (EZ + 0.05, 2.2), (EZ + 0.22, 2.32), (EZ + 0.28, 2.25),
                                       (EZ + 0.04, 1.99), (EZ - 0.03, 1.99), (EZ - 0.05, 2.03)], 0.035, xg, ST, bevel=0.008)
# кромка кормы: усиленный пояс по всему сечению кузова
TAILR = [(-(XS + 0.1), 4.293, -5.17), (-XS, 4.149, -5.152), (-XE, 3.86, -5.205), (-XF, 3.62, -5.289), (XF, 3.62, -5.289), (XE, 3.86, -5.205), (XS, 4.149, -5.152), (XS + 0.1, 4.293, -5.17)]
loft(Bc, "body_tail", [[(x, y - 0.0, z) for (x, y, z) in TAILR], [(x, y + 0.02, z + 0.24) for (x, y, z) in TAILR]], YW, thickness=0.12, bevel=0.02)
for sx in (-1, 1):
    box(Bc, "body_under", (0.12, Fy(P[2]) - P[1] + 0.2, 0.5), (sx * 0.8, (Fy(P[2]) + P[1] - 0.2) / 2 + 0.05, P[2]), ST, bevel=0.02)
cyl(Bc, "body_under_hinge", 0.13, 2.1, (0, P[1], P[2]), CH, 'x', 16, 0.01)
for sx in (-1, 1):
    for dx in (0.17, -0.17):
        box(Bc, "body_under_hoist_lug", (0.12, 0.34, 0.38), (sx * (HC_BODY[0] + dx), P[1] + HC_BODY[1] + 0.12, P[2] + HC_BODY[2]), ST, bevel=0.02)
# надпись модели: чёрная плашка, «HD785», синие полосы (с чертежа)
for sx in (-1, 1):
    xo = sx * (XS + 0.056)
    box(Bc, "decals_model", (0.012, 0.25, 1.296), (xo, 3.745, 0.081), BK, bevel=0)
    text3d(Bc, "decals_model", "HD785", 0.22, (sx * (XS + 0.064), 3.745, 0.081), (0, sx * math.pi / 2, 0), M["white"], depth=0.006)
    zc = 0.957 if sx > 0 else -0.795
    for (y0, y1) in ((3.826, 3.87), (3.733, 3.801), (3.62, 3.708)):
        box(Bc, "decals_stripe", (0.012, y1 - y0, 0.4), (xo, (y0 + y1) / 2, zc), BLUE, bevel=0)

# ---- кузов по номерам каталога T3110-098001 (узел tools/hd785_catalog/nodes/body_t3110.json)
# Каждая позиция каталога — отдельный объект «метка@номер@рисунок» с количеством из каталога. Весь существующий корпус
# (борта, днище, рёбра, козырёк, кронштейны) объединён в одну позицию 561-74-8B101 (Body Subassembly, 1 шт.).
# Расположение листов футеровки, планок, трубок, гаек и болтов — ОЦЕНКА по рисунку 689 и днищу; номера и количества — каталог.
BODY_FIG = "T3110-098001"
def _kmass(o, rho=7850.0):
    me = o.data; Mx = o.matrix_world; vol = 0.0
    for p in me.polygons:
        vs = [Mx @ me.vertices[i].co for i in p.vertices]
        for k in range(1, len(vs) - 1):
            vol += vs[0].dot(vs[k].cross(vs[k + 1])) / 6.0
    o["mass"] = float(abs(vol) * rho)
    return o
def _kname(o, tag, pn):
    o.name = "%s@%s@%s" % (tag, pn, BODY_FIG); return _kmass(o)
_struct = [o for o in Bc.objects if o.type == 'MESH']
_struct_mass = sum(float(_kmass(o)["mass"]) for o in _struct)   # ОЦЕНКА: сумма масс частей по объёму каждой (объединённый меш даёт завышенный объём)
_body_sub = join(Bc, "body_struct@561-74-8B101@" + BODY_FIG, _struct)
_body_sub["mass"] = _struct_mass
_LINER = [("561-83-81J50", 2), ("561-83-81J60", 2), ("561-83-8BJ80", 2), ("561-83-8BJ90", 2), ("561-83-8BE60", 2), ("561-83-8BE70", 2),
          ("561-83-81E90", 1), ("561-83-81E80", 2), ("561-83-81J40", 1), ("561-83-8BE30", 2), ("561-83-8BG80", 2), ("561-83-8BF40", 1),
          ("561-83-8BF50", 1), ("561-83-8BE40", 2), ("561-83-8BE50", 2), ("561-83-8BG10", 2), ("561-83-8BK10", 2), ("561-83-8BG50", 1),
          ("561-83-8BG60", 1), ("561-83-8BG20", 2), ("561-83-8BG30", 1), ("561-83-8BK30", 2), ("561-83-8BG40", 1), ("561-83-8BK40", 2),
          ("561-83-8BG70", 2), ("561-83-8BK50", 1), ("561-83-8BY10", 2), ("561-83-8BY20", 2), ("561-83-8BF20", 1), ("561-83-8BF30", 1)]
_OTHER_PL = [("561-83-84N90", 1), ("561-83-69450", 2), ("561-74-8BU40", 1), ("561-74-8BU20", 3), ("561-74-8BU30", 1),
             ("561-83-69481", 1), ("561-74-8BU10", 2)]
# футеровка: 6 колонок × 9 рядов по днищу (шаг 0,5 м поперёк и 0,68 м вдоль)
_k = 0
for pn, q in _LINER:
    for _ in range(q):
        col, row = _k % 6, _k // 6
        x = -1.25 + 0.5 * col; z = 0.2 - 0.68 * row; _k += 1
        o = box(Bc, "liner", (0.45, 0.012, 0.6), (x, Fy(z) + 0.07, z), Y, bevel=0.003)
        _kname(o, "liner", pn)
# планки 561-83-6AU10 ×4 — вдоль днища под футеровкой
for i in range(4):
    x = -0.9 + 0.6 * i; z = -2.2
    o = box(Bc, "bar", (0.06, 0.06, 1.5), (x, Fy(z) + 0.09, z), ST, bevel=0.005)
    _kname(o, "bar", "561-83-6AU10")
# сварные листы под днищем (ОЦЕНКА) — 11 шт.
_k = 0
for pn, q in _OTHER_PL:
    for _ in range(q):
        x = 0.9 if _k % 2 == 0 else -0.9; z = -0.4 - 0.5 * _k; _k += 1
        o = box(Bc, "plate", (0.25, 0.12, 0.2), (x, Fy(z) - 0.1, z), ST, bevel=0.005)
        _kname(o, "plate", pn)
# сварные гайки (seat) — 9 + 1 шт. на днище, трубки 581-74-11630 ×5 под днищем
_k = 0
for pn, q in (("01571-01016", 9), ("01573-20205", 1)):
    for _ in range(q):
        x = -1.0 + 0.25 * (_k % 9); z = 0.5 - 0.55 * (_k // 9); _k += 1
        o = cyl(Bc, "seat", 0.02, 0.03, (x, Fy(z) + 0.08, z), ST, 'y', 12, 0.002)
        _kname(o, "seat", pn)
for k in range(5):
    z = 0.2 - 0.9 * k
    o = cyl(Bc, "tube", 0.03, 1.2, (0.0, Fy(z) - 0.12, z), ST, 'x', 12, 0.002)
    _kname(o, "tube", "581-74-11630")
# крепёж: 5 болтов 01011-82010, 5 шайб 01643-32060, 5 гаек 01580-12016 — по углам футеровки
for k in range(5):
    x = 1.25; z = 0.2 - 0.68 * k
    _kname(cyl(Bc, "bolt", 0.01, 0.03, (x, Fy(z) + 0.1, z), ST, 'y', 10, 0.001), "bolt", "01011-82010")
    _kname(cyl(Bc, "washer", 0.017, 0.003, (x, Fy(z) + 0.085, z), ST, 'y', 12, 0.0005), "washer", "01643-32060")
    _kname(box(Bc, "nut", (0.03, 0.02, 0.03), (x, Fy(z) + 0.12, z), ST, bevel=0.002), "nut", "01580-12016")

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
    bake_ao_and_dirt(Bc, samples=AO, dirt_height=2.2, dirt_amount=0.4)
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
    seg("hoist_barrel", 0.2, 0.0, 0.6, Y); seg("hoist_ring", 0.22, 0.55, 0.6, BK); seg("hoist_ring", 0.22, 0.0, 0.06, BK)
    seg("hoist_stage1", 0.15, 0.58, 0.82, CH); seg("hoist_stage2", 0.1, 0.8, 0.97, CH)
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
