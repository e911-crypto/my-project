"""УРАЛ-4320 6×6 — передвижная ремонтная мастерская (ПРМ) с кунгом и КМУ в корме (Blender bpy).
Запуск:  python tools/blender/ural.py -- <папка_превью>
Выход (game/assets/models/ural/): ural_body.glb, ural_crane_column.glb, ural_crane_boom.glb, ural_wheel.glb.
Система координат Godot: x — левый борт, y — вверх, z — вперёд, y = 0 — грунт.

Размеры (справочные данные УРАЛ-4320 + фото docs/reference/ural_prm_1..4):
  длина ≈ 7,7 м (шасси 7,37 + площадка КМУ), ширина 2,5 м, высота по кабине 2,87, по кунгу 3,40
  колёса 1220×400-533: R = 0,61, ширина 0,40; колея 2,0 м
  база 3525 + 1400: передний мост z = +2,28, задние z = −1,245 и −2,645
  кабина капотная (задняя стенка z = 0, лобовое z ≈ 1,7), капот до z = 3,38, бампер до z = 3,66
  кунг z −2,85…−0,20, пол 1,38, крыша 3,40, передний скос крыши
  КМУ в корме: ось поворота z = −3,50, шарнир стрелы y = 2,55; стрела в транспортном положении (75°, к кунгу)
Цвет — синий (sRGB ≈ 35,110,205), полоса жёлтая, бампер/рама/диски чёрные."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *
import bpy
from mathutils import Matrix, Vector

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/ural'
GAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "game", "assets", "models", "ural")
os.makedirs(OUT, exist_ok=True); os.makedirs(GAME, exist_ok=True)

R, TW, WY = 0.61, 0.40, 0.60        # колесо: радиус, ширина, высота оси (лёгкое обжатие)
WX = 1.0                            # колея 2000 мм
FZ, R1, R2 = 2.28, -1.245, -2.645   # мосты
FRONT, REAR = 3.66, -4.05
FR_X, FR_Y0, FR_Y1 = 0.45, 0.86, 1.14   # лонжероны рамы
CB, CF, CY0, CY1, CW = 0.0, 1.72, 1.20, 2.87, 1.12   # кабина
HZ1, HW = 3.38, 0.58                # капот: перед, полуширина
FD_Y, FD_X = 1.62, 1.24             # крылья: верх, наружный край
KB, KF, KY0, KY1, KW = -2.85, -0.20, 1.38, 3.40, 1.25   # кунг
PL_Y = 1.45                         # пол площадки КМУ
CR_Z, CR_Y = -3.50, 1.78            # ось поворота КМУ, верх основания (начало колонны)
HINGE = (0.0, 2.45, -3.42)          # шарнир стрелы (мир)
BOOM_A = math.radians(72)           # угол стрелы в транспортном положении (от горизонта, вершиной вперёд)

reset()
M = std_mats()
BLUE = mat("paint_blue", (0.012, 0.13, 0.62), 0.35, clearcoat=0.3)
BLUE_D = mat("paint_blue_dark", (0.015, 0.1, 0.42), 0.5)
YEL = mat("paint_stripe_yellow", (0.92, 0.5, 0.0), 0.4)
BK, ST, SL, CH, RB, GL = M["black"], M["steel"], M["steel_light"], M["chrome"], M["rubber"], M["glass"]
ALU = mat("alu_trim", (0.7, 0.71, 0.72), 0.3, 0.9)
WHT = mat("paint_white", (0.85, 0.86, 0.86), 0.4)
LT, TL, AM = M["light"], M["tail"], M["amber"]

def arc(cz, cy, r, a0, a1, n=14):
    return [(cz + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

C = collection("ural_body")
# =============================== РАМА И ХОДОВАЯ ===============================
for sx in (-1, 1):
    box(C, "frame_rail", (0.09, FR_Y1 - FR_Y0, 3.42 - REAR - 0.05), (sx * FR_X, (FR_Y0 + FR_Y1) / 2, (3.42 + REAR + 0.05) / 2), BK, bevel=0.01)
for z in (3.3, 1.6, 0.2, -0.9, -1.95, -3.0, -3.95):
    box(C, "frame_cross", (2 * FR_X, 0.18, 0.09), (0, (FR_Y0 + FR_Y1) / 2, z), BK, bevel=0.01)
# мосты (балки с картерами редукторов)
for z in (FZ, R1, R2):
    box(C, "axle_beam", (1.64, 0.16, 0.16), (0, WY, z), ST, bevel=0.03)
    sphere(C, "axle_diff", 0.24, (0.12, WY, z), ST, scale=(0.9, 1.0, 1.1))
    for sx in (-1, 1):
        cyl(C, "axle_hub", 0.17, 0.12, (sx * 0.77, WY, z), ST, 'x', 20, 0.02)
# карданы
tube(C, "frame_driveshaft", [(0.12, WY + 0.05, FZ - 0.3), (0.12, 0.82, 0.6)], 0.045, ST)
tube(C, "frame_driveshaft", [(0.12, 0.82, 0.2), (0.12, WY + 0.05, R1 + 0.3)], 0.045, ST)
tube(C, "frame_driveshaft", [(0.12, WY + 0.05, R1 - 0.3), (0.12, WY + 0.05, R2 + 0.3)], 0.045, ST)
box(C, "frame_transfer_case", (0.45, 0.32, 0.45), (0.12, 0.85, 0.4), ST, bevel=0.03)
for sx in (-1, 1):
    # передние рессоры: между балкой моста и лонжероном
    box(C, "frame_spring", (0.08, 0.1, 1.3), (sx * FR_X, WY + 0.13, FZ), ST, bevel=0.02)
    for dz in (-0.66, 0.66):
        box(C, "frame_spring_hanger", (0.06, FR_Y0 - WY - 0.12, 0.08), (sx * (FR_X + 0.0), (FR_Y0 + WY + 0.12) / 2 + 0.03, FZ + dz), BK, bevel=0.01)
    # балансирная рессора тележки и кронштейн оси качания
    box(C, "frame_spring_bogie", (0.09, 0.14, 1.6), (sx * FR_X, WY + 0.14, (R1 + R2) / 2), ST, bevel=0.02)
    box(C, "frame_bogie_bracket", (0.12, FR_Y0 - WY - 0.15, 0.3), (sx * FR_X, (FR_Y0 + WY + 0.15) / 2 + 0.05, (R1 + R2) / 2), BK, bevel=0.02)
    cyl(C, "frame_bogie_pivot", 0.1, 0.2, (sx * (FR_X + 0.02), WY + 0.2, (R1 + R2) / 2), ST, 'x', 16)
    for z in (R1, R2):
        tube(C, "frame_torque_rod", [(sx * 0.3, WY + 0.12, z), (sx * 0.3, FR_Y0 - 0.02, (R1 + R2) / 2 + (0.25 if z > (R1 + R2) / 2 else -0.25))], 0.03, ST)
    # брызговики задних колёс
    box(C, "frame_mudflap", (0.42, 0.55, 0.012), (sx * WX, 0.62, R2 - 0.72), RB, bevel=0.0)
    box(C, "frame_mudflap_arm", (WX + 0.2 - FR_X, 0.06, 0.06), (sx * (FR_X + WX + 0.2) / 2, 0.92, R2 - 0.72), BK, bevel=0.005)

# передний бампер с фарами
box(C, "frame_bumper", (2.36, 0.32, 0.24), (0, 0.98, 3.54), BK, bevel=0.03)
for sx in (-1, 1):
    box(C, "frame_bumper_bracket", (0.1, 0.22, 0.12), (sx * FR_X, 1.0, 3.40), BK, bevel=0.01)
    cyl(C, "lights_head_bezel", 0.11, 0.04, (sx * 0.86, 0.99, 3.67), CH, 'z', 24)
    cyl(C, "lights_head", 0.092, 0.03, (sx * 0.86, 0.99, 3.68), LT, 'z', 24)
    cyl(C, "lights_fog", 0.055, 0.03, (sx * 0.52, 0.99, 3.67), LT, 'z', 16)
    box(C, "frame_tow_hook", (0.06, 0.14, 0.16), (sx * 0.3, 0.84, 3.68), ST, bevel=0.015)
box(C, "frame_plate", (0.52, 0.11, 0.01), (0, 1.0, 3.665), WHT, bevel=0.003)

# =============================== КАБИНА ===============================
cab = profile(C, "cab_shell", [(CB, CY0), (1.50, CY0), (1.50, FD_Y), (CF, FD_Y), (CF, 2.12), (1.62, 2.80), (1.50, CY1), (0.12, CY1), (0.0, 2.80)], 2 * CW, 0, BLUE, bevel=0.06, seg=3)
box(C, "cab_firewall", (2 * HW, FD_Y - CY0, 0.2), (0, (FD_Y + CY0) / 2, 1.61), BK, bevel=0.01)
box(C, "cab_floor_pan", (2 * CW - 0.1, 0.06, 1.5), (0, CY0 - 0.02, 0.75), BK, bevel=0.01)
for sx in (-1, 1):
    box(C, "cab_mount", (0.12, CY0 - FR_Y1 + 0.03, 0.14), (sx * FR_X, (CY0 + FR_Y1) / 2 - 0.01, 0.2), BK, bevel=0.01)
    box(C, "cab_mount", (0.12, CY0 - FR_Y1 + 0.03, 0.14), (sx * FR_X, (CY0 + FR_Y1) / 2 - 0.01, 1.35), BK, bevel=0.01)
# лобовое (двухстворчатое) и боковые стёкла
wa = math.atan2(0.10, 0.68)
for sx in (-1, 1):
    box(C, "cab_glass_windshield", (0.98, 0.58, 0.02), (sx * 0.52, 2.45, CF - 0.05 - 0.002), GL, rot=(-wa, 0, 0), bevel=0.01)
    box(C, "cab_glass_side", (0.02, 0.56, 0.78), (sx * CW, 2.44, 1.12), GL, bevel=0.008)
    box(C, "cab_glass_rear_quarter", (0.02, 0.5, 0.28), (sx * CW, 2.47, 0.28), GL, bevel=0.008)
    # дверь: швы, ручка, полоса
    for (sz, sy, pz, py) in ((0.012, 1.42, 1.66, 2.06), (0.012, 1.42, 0.62, 2.06), (1.04, 0.012, 1.14, 1.35)):
        box(C, "cab_door_seam", (0.008, sy, sz), (sx * (CW + 0.002), py, pz), BK, bevel=0.0)
    box(C, "cab_door_handle", (0.03, 0.035, 0.16), (sx * (CW + 0.012), 2.02, 0.78), CH, bevel=0.008)
    box(C, "cab_stripe", (0.006, 0.05, 1.48), (sx * (CW + 0.002), 1.80, 0.86), YEL, bevel=0.0)
    # зеркала на кронштейнах
    tube(C, "cab_mirror_arm", [(sx * CW, 2.25, 1.62), (sx * (CW + 0.28), 2.3, 1.66), (sx * (CW + 0.28), 2.85, 1.66)], 0.016, BK)
    box(C, "cab_mirror", (0.05, 0.36, 0.22), (sx * (CW + 0.3), 2.6, 1.66), BK, bevel=0.015)
    box(C, "cab_mirror_glass", (0.01, 0.32, 0.18), (sx * (CW + 0.3), 2.6, 1.66 - 0.0), CH, bevel=0.004, rot=(0, 0, 0))
    # подножки
    for k, y in enumerate((0.62, 0.95)):
        box(C, "cab_step", (0.26, 0.03, 0.4), (sx * (CW - 0.08), y, 1.22), SL, bevel=0.008)
    box(C, "cab_step_hanger", (0.03, CY0 - 0.6, 0.04), (sx * (CW - 0.2), (CY0 + 0.6) / 2, 1.04), BK, bevel=0.004)
    box(C, "cab_step_hanger", (0.03, CY0 - 0.6, 0.04), (sx * (CW - 0.2), (CY0 + 0.6) / 2, 1.40), BK, bevel=0.004)
    # поручень у двери
    tube(C, "rails_cab_grab", [(sx * (CW + 0.0), 1.55, 1.69), (sx * (CW + 0.06), 1.6, 1.69), (sx * (CW + 0.06), 2.1, 1.69), (sx * CW, 2.15, 1.69)], 0.014, BK)
box(C, "cab_glass_rear", (0.9, 0.36, 0.02), (0, 2.45, CB - 0.002), GL, bevel=0.008)
box(C, "cab_pillar_center", (0.06, 0.6, 0.03), (0, 2.45, CF - 0.04), BLUE, rot=(-wa, 0, 0), bevel=0.01)
for sx in (-1, 0, 1):
    box(C, "lights_cab_marker", (0.12, 0.05, 0.06), (sx * 0.42, CY1 + 0.02, 1.35), AM, bevel=0.012)
box(C, "cab_visor", (2.0, 0.03, 0.18), (0, CY1 - 0.06, 1.55), BLUE, bevel=0.01)
# стеклоочистители
for sx in (-1, 1):
    tube(C, "cab_wiper", [(sx * 0.3, 2.18, CF - 0.03), (sx * 0.62, 2.62, CF - 0.09)], 0.008, BK)

# =============================== КАПОТ, РЕШЁТКА, КРЫЛЬЯ ===============================
profile(C, "cab_hood", [(CF - 0.02, 1.25), (HZ1, 1.25), (HZ1, 1.94), (HZ1 - 0.12, 2.02), (CF - 0.02, 2.10)], 2 * HW, 0, BLUE, bevel=0.05, seg=3)
box(C, "cab_grille_core", (0.86, 0.56, 0.02), (0, 1.62, HZ1 + 0.003), M["grille"], bevel=0.004)
for i in range(9):
    box(C, "cab_grille_bar", (0.045, 0.58, 0.035), (-0.4 + i * 0.1, 1.62, HZ1 + 0.015), BLUE, bevel=0.008)
box(C, "cab_grille_frame", (0.92, 0.04, 0.04), (0, 1.93, HZ1 + 0.012), BLUE, bevel=0.01)
box(C, "cab_grille_frame", (0.92, 0.04, 0.04), (0, 1.31, HZ1 + 0.012), BLUE, bevel=0.01)
box(C, "cab_emblem", (0.12, 0.12, 0.02), (0, 2.0, HZ1 - 0.02), CH, rot=(0, 0, math.pi / 4), bevel=0.01)
# воздухозаборник с циклоном справа (по фото)
cyl(C, "cab_air_filter", 0.15, 0.62, (-0.86, FD_Y + 0.31, 1.92), BK, 'y', 24, 0.02)
cyl(C, "cab_air_cap", 0.12, 0.16, (-0.86, FD_Y + 0.7, 1.92), BK, 'y', 24, 0.03, r2=0.07)
tube(C, "cab_air_pipe", [(-0.86, FD_Y + 0.3, 2.08), (-0.75, FD_Y + 0.3, 2.3), (-HW + 0.02, FD_Y + 0.25, 2.45)], 0.08, BK, seg=16)
for sx in (-1, 1):
    fpts = [(1.50, FD_Y), (3.18, FD_Y), (HZ1 + 0.02, FD_Y - 0.12), (HZ1 + 0.04, 0.95)] + arc(FZ, WY, 0.80, 22, 158, 18) + [(1.50, 0.9)]
    profile(C, "cab_fender", fpts, FD_X - HW + 0.01, sx * (HW + FD_X) / 2, BLUE, bevel=0.035, seg=2)
    box(C, "cab_fender_liner", (FD_X - HW - 0.1, 0.02, 0.3), (sx * (HW + FD_X) / 2, FD_Y - 0.6, 1.62), BK, bevel=0.0)
    cyl(C, "lights_fender_turn", 0.05, 0.03, (sx * 0.98, 1.38, HZ1 + 0.05), AM, 'z', 16)
    cyl(C, "lights_fender_side", 0.075, 0.03, (sx * 0.72, 1.40, HZ1 + 0.05), LT, 'z', 20)
    box(C, "cab_fender_stripe", (0.006, 0.05, 1.3), (sx * (FD_X + 0.003), 1.5, 2.4), YEL, bevel=0.0)

# =============================== БАК, АККУМУЛЯТОРЫ, ЯЩИКИ ===============================
box(C, "frame_fuel_tank", (0.5, 0.48, 0.9), (-0.92, 0.88, -0.05), BK, bevel=0.08, seg=3)
box(C, "frame_battery_box", (0.5, 0.42, 0.6), (0.92, 0.9, 0.38), BK, bevel=0.03)
box(C, "frame_battery_lid", (0.52, 0.03, 0.62), (0.92, 1.125, 0.38), ST, bevel=0.01)
for sx in (-1, 1):
    for z in ((-0.4, 0.3) if sx < 0 else (0.18, 0.58)):
        box(C, "frame_tank_bracket", (0.24, 0.06, 0.08), (sx * (FR_X + 0.16), 1.0, z), BK, bevel=0.005)
for z in (-0.55, 0.05):
    box(C, "frame_air_tank_strap", (0.32, 0.1, 0.04), (0.6, 0.85, z), BK, bevel=0.005)
cyl(C, "frame_air_tank", 0.12, 0.9, (0.68, 0.72, -0.25), ST, 'z', 18)

# =============================== КУНГ ===============================
kung = profile(C, "body_kung", [(KB, KY0), (KF, KY0), (KF, 3.0), (KF - 0.35, KY1), (KB, KY1)], 2 * KW, 0, BLUE, bevel=0.05, seg=3)
for sx in (-1, 1):
    box(C, "frame_subframe", (0.12, KY0 - FR_Y1 + 0.02, REAR - KF), (sx * FR_X, (KY0 + FR_Y1) / 2, (REAR + KF) / 2), BK, bevel=0.01)
for z in (-0.4, -1.2, -2.0, -2.75, -3.5):
    box(C, "frame_subframe_cross", (2 * KW - 0.1, 0.1, 0.1), (0, KY0 - 0.05, z), BK, bevel=0.01)
# отделка: алюминиевые уголки по рёбрам, нижняя жёлтая полоса
for sx in (-1, 1):
    for z in (KB, KF):
        box(C, "body_trim_corner", (0.05, (KY1 if z == KB else 3.0) - KY0, 0.05), (sx * KW, ((KY1 if z == KB else 3.0) + KY0) / 2, z), ALU, bevel=0.01)
    box(C, "body_trim_top", (0.05, 0.05, KF - 0.35 - KB), (sx * KW, KY1, (KB + KF - 0.35) / 2), ALU, bevel=0.01)
    box(C, "body_trim_bottom", (0.04, 0.12, KF - KB), (sx * (KW + 0.01), KY0 + 0.1, (KB + KF) / 2), ALU, bevel=0.01)
    box(C, "body_stripe", (0.006, 0.06, KF - KB - 0.1), (sx * (KW + 0.032), KY0 + 0.24, (KB + KF) / 2), YEL, bevel=0.0)
# левый борт: дверь с окном + окно
DZ0, DZ1 = -0.98, -0.28
box(C, "body_door", (0.03, 1.78, DZ1 - DZ0), (KW + 0.005, KY0 + 0.15 + 0.89, (DZ0 + DZ1) / 2), BLUE, bevel=0.01)
for (sy, sz, py, pz) in ((1.84, 0.04, KY0 + 1.04, DZ0 - 0.02), (1.84, 0.04, KY0 + 1.04, DZ1 + 0.02), (0.04, 0.79, KY0 + 1.96, (DZ0 + DZ1) / 2), (0.04, 0.79, KY0 + 0.12, (DZ0 + DZ1) / 2)):
    box(C, "body_door_trim", (0.03, sy, sz), (KW + 0.012, py, pz), ALU, bevel=0.006)
box(C, "body_door_window_frame", (0.03, 0.5, 0.46), (KW + 0.02, 2.85, (DZ0 + DZ1) / 2), WHT, bevel=0.01)
box(C, "body_door_window", (0.03, 0.4, 0.36), (KW + 0.028, 2.85, (DZ0 + DZ1) / 2), GL, bevel=0.005)
box(C, "body_door_handle", (0.05, 0.04, 0.16), (KW + 0.03, 2.1, DZ0 + 0.1), CH, bevel=0.01)
for (wz, wsz) in ((-2.45, 0.55), (-1.6, 0.55)):
    box(C, "body_window_frame", (0.03, 0.6, wsz + 0.1), (KW + 0.008, 2.75, wz), WHT, bevel=0.012)
    box(C, "body_window", (0.03, 0.5, wsz), (KW + 0.016, 2.75, wz), GL, bevel=0.006)
# правый борт: двустворчатые двери инструментального отсека, окно
for (z0, z1) in ((-1.62, -1.08), (-1.06, -0.52)):
    box(C, "body_hatch", (0.03, 1.72, z1 - z0), (-KW - 0.005, KY0 + 0.15 + 0.86, (z0 + z1) / 2), BLUE, bevel=0.01)
    for zz in (z0, z1):
        box(C, "body_hatch_trim", (0.03, 1.76, 0.03), (-KW - 0.012, KY0 + 1.01, zz), ALU, bevel=0.005)
    box(C, "body_hatch_handle", (0.05, 0.16, 0.04), (-KW - 0.03, 2.2, (z0 + z1) / 2 + (0.2 if z0 > -1.3 else -0.2)), CH, bevel=0.01)
box(C, "body_hatch_trim", (0.03, 0.03, 1.12), (-KW - 0.012, KY0 + 0.13, -1.07), ALU, bevel=0.005)
box(C, "body_hatch_trim", (0.03, 0.03, 1.12), (-KW - 0.012, KY0 + 1.89, -1.07), ALU, bevel=0.005)
box(C, "body_window_frame", (0.03, 0.6, 0.65), (-KW - 0.008, 2.75, -2.35), WHT, bevel=0.012)
box(C, "body_window", (0.03, 0.5, 0.55), (-KW - 0.016, 2.75, -2.35), GL, bevel=0.006)
# задняя стенка: окно; крыша: вентилятор, люк, антенна, прожектор
box(C, "body_window_frame", (0.8, 0.6, 0.03), (0.4, 2.75, KB - 0.008), WHT, bevel=0.012)
box(C, "body_window", (0.7, 0.5, 0.03), (0.4, 2.75, KB - 0.016), GL, bevel=0.006)
box(C, "body_roof_vent", (0.5, 0.14, 0.5), (0.3, KY1 + 0.07, -1.6), ALU, bevel=0.03)
box(C, "body_roof_hatch", (0.7, 0.06, 0.7), (-0.4, KY1 + 0.03, -2.2), BLUE_D, bevel=0.02)
cyl(C, "body_antenna", 0.012, 0.9, (-0.9, KY1 + 0.45, -0.9), BK, 'y', 8, 0.0)
box(C, "lights_body_flood", (0.18, 0.14, 0.1), (-0.8, KY1 - 0.15, KB - 0.06), LT, bevel=0.02)
for sx in (-1, 1):
    box(C, "lights_body_marker", (0.06, 0.06, 0.03), (sx * (KW - 0.08), KY1 - 0.12, KB - 0.02), AM, bevel=0.01)
    box(C, "lights_body_marker_front", (0.06, 0.06, 0.03), (sx * (KW - 0.08), 2.95, KF + 0.02), WHT, bevel=0.01)
# приставная лестница к двери (зацеплена за порог кунга)
LX = KW + 0.06
for dz in (-0.27, 0.27):
    tube(C, "stairs_rail", [(LX, KY0 + 0.1, (DZ0 + DZ1) / 2 + dz), (LX + 0.28, 0.06, (DZ0 + DZ1) / 2 + dz)], 0.02, SL, seg=8)
for k in range(4):
    t = (k + 1) / 5
    box(C, "stairs_tread", (0.12, 0.025, 0.52), (LX + 0.28 * t, KY0 + 0.1 - (KY0 + 0.04) * t, (DZ0 + DZ1) / 2), SL, bevel=0.005)
box(C, "stairs_hook", (0.08, 0.06, 0.6), (KW + 0.04, KY0 + 0.1, (DZ0 + DZ1) / 2), SL, bevel=0.005)
# крылья задней тележки (плоские, на кронштейнах от надрамника)
for sx in (-1, 1):
    box(C, "body_rear_fender", (0.5, 0.025, 2.75), (sx * WX, 1.30, (R1 + R2) / 2), BK, bevel=0.005)
    for z in (R1 - 0.0, R2 + 0.0, (R1 + R2) / 2):
        pass
    box(C, "body_rear_fender_arm", (WX - FR_X - 0.25 + 0.06, 0.05, 0.06), (sx * (FR_X + 0.06 + (WX - FR_X - 0.25) / 2), 1.30, (R1 + R2) / 2), BK, bevel=0.005)
# ЗИП-ящики между кабиной и тележкой (под кунгом)

# =============================== ПЛОЩАДКА КМУ ===============================
box(C, "body_platform", (2 * KW, PL_Y - KY0 + 0.02, KB - REAR), (0, (PL_Y + KY0) / 2 - 0.01, (KB + REAR) / 2), ST, bevel=0.01)
for sx in (-1, 1):
    box(C, "body_platform_side", (0.04, 0.42, KB - REAR - 0.02), (sx * (KW - 0.02), PL_Y + 0.21, (KB + REAR) / 2), BLUE, bevel=0.01)
    box(C, "body_platform_stripe", (0.006, 0.05, KB - REAR - 0.1), (sx * (KW + 0.002), PL_Y + 0.08, (KB + REAR) / 2), YEL, bevel=0.0)
box(C, "body_platform_tail", (2 * KW - 0.08, 0.42, 0.04), (0, PL_Y + 0.21, REAR + 0.02), BLUE, bevel=0.01)
# основание КМУ (неповоротное) и опорный круг
box(C, "crane_base", (0.9, CR_Y - 0.25 - PL_Y, 0.8), (0, (CR_Y - 0.25 + PL_Y) / 2, CR_Z), BLUE, bevel=0.03)
cyl(C, "crane_slew_ring", 0.33, 0.25, (0, CR_Y - 0.125, CR_Z), BLUE_D, 'y', 32, 0.02)
for sx in (-1, 1):
    box(C, "crane_control_lever_box", (0.12, 0.25, 0.3), (sx * 0.52, PL_Y + 0.12 + 0.2, CR_Z), ST, bevel=0.01)
    for i in range(4):
        tube(C, "crane_control_lever", [(sx * 0.58, PL_Y + 0.42, CR_Z - 0.1 + i * 0.065), (sx * 0.62, PL_Y + 0.62, CR_Z - 0.1 + i * 0.065)], 0.008, BK, seg=6)
# аутригеры: выдвижная балка под площадкой + гидроопоры
box(C, "crane_outrigger_beam", (2 * KW + 0.1, 0.2, 0.22), (0, KY0 - 0.12, CR_Z), BLUE, bevel=0.02)
for sx in (-1, 1):
    box(C, "crane_outrigger_head", (0.18, 0.3, 0.26), (sx * (KW + 0.05), KY0 - 0.12, CR_Z), BLUE, bevel=0.02)
    cyl(C, "crane_outrigger_leg", 0.065, 0.95, (sx * (KW + 0.05), KY0 - 0.6, CR_Z), YEL, 'y', 16)
    cyl(C, "crane_outrigger_rod", 0.04, 0.15, (sx * (KW + 0.05), KY0 - 1.12, CR_Z), CH, 'y', 12)
    cyl(C, "crane_outrigger_pad", 0.16, 0.04, (sx * (KW + 0.05), KY0 - 1.21, CR_Z), BK, 'y', 20)
    box(C, "crane_outrigger_stripe", (0.006, 0.18, 0.2), (sx * (KW + 0.141), KY0 - 0.12, CR_Z), mat("paint_red", (0.55, 0.03, 0.02), 0.4), bevel=0.0)
# задняя поперечина, фонари, фаркоп
box(C, "frame_rear_beam", (2.2, 0.2, 0.12), (0, 1.0, REAR + 0.08), BK, bevel=0.02)
for sx in (-1, 1):
    box(C, "lights_tail_housing", (0.3, 0.12, 0.05), (sx * 0.85, 1.02, REAR + 0.01), BK, bevel=0.01)
    box(C, "lights_tail", (0.12, 0.08, 0.02), (sx * 0.92, 1.02, REAR - 0.015), TL, bevel=0.005)
    box(C, "lights_tail_amber", (0.08, 0.08, 0.02), (sx * 0.78, 1.02, REAR - 0.015), AM, bevel=0.005)
cyl(C, "frame_hitch", 0.06, 0.18, (0, 0.92, REAR - 0.05), ST, 'z', 16)

# =============================== КМУ: колонна и стрела ===============================
Cc = collection("ural_crane_column")
CH_Y = HINGE[1]
box(Cc, "crane_column", (0.36, CH_Y - CR_Y - 0.05, 0.4), (0, (CH_Y + CR_Y) / 2 - 0.05, CR_Z), BLUE, bevel=0.03, taper=(0.85, 0.85))
cyl(Cc, "crane_column_base", 0.31, 0.12, (0, CR_Y + 0.06, CR_Z), BLUE, 'y', 32, 0.02)
for sx in (-1, 1):
    box(Cc, "crane_column_ear", (0.04, 0.3, 0.32), (sx * 0.14, CH_Y - 0.02, HINGE[2]), BLUE, bevel=0.01)
    box(Cc, "crane_column_ear_low", (0.04, 0.2, 0.18), (sx * 0.1, CR_Y + 0.4, CR_Z + 0.22), BLUE, bevel=0.01)
cyl(Cc, "crane_column_pin", 0.04, 0.36, HINGE, CH, 'x', 12)
cyl(Cc, "crane_column_pin_low", 0.035, 0.26, (0, CR_Y + 0.4, CR_Z + 0.25), CH, 'x', 12)
box(Cc, "crane_column_seat_post", (0.06, 0.4, 0.06), (0.0, CR_Y + 0.3, CR_Z - 0.26), ST, bevel=0.005)

Cb = collection("ural_crane_boom")
ca, sa = math.cos(BOOM_A), math.sin(BOOM_A)
def bp(t, n=0.0):
    """Точка на стреле: t — вдоль от шарнира, n — по нормали (к корме/вверх)."""
    return (0.0, HINGE[1] + sa * t + ca * n, HINGE[2] + ca * t - sa * n)
LB = 1.3
bm_rot = (math.pi / 2 - BOOM_A, 0, 0)   # ось y коробки → вдоль стрелы
box(Cb, "boom_main", (0.2, LB, 0.24), bp(LB / 2), BLUE, rot=(math.pi / 2 - BOOM_A, 0, 0), bevel=0.025)
box(Cb, "boom_head", (0.24, 0.26, 0.28), bp(LB), BLUE, rot=bm_rot, bevel=0.03)
box(Cb, "boom_root", (0.24, 0.26, 0.3), bp(0.05), BLUE, rot=bm_rot, bevel=0.03)
cyl(Cb, "boom_pin_head", 0.04, 0.3, bp(LB), CH, 'x', 12)
# рукоять (сложена вниз вдоль стрелы со стороны кормы) с телескопом
LA = 1.2
box(Cb, "boom_arm", (0.17, LA, 0.2), bp(LB - LA / 2 - 0.05, 0.32), BLUE, rot=bm_rot, bevel=0.02)
box(Cb, "boom_arm_tele", (0.12, 0.5, 0.15), bp(LB - LA - 0.05, 0.32), YEL, rot=bm_rot, bevel=0.015)
box(Cb, "boom_arm_link", (0.18, 0.2, 0.42), bp(LB, 0.16), BLUE, rot=bm_rot, bevel=0.02)
box(Cb, "boom_hook_block", (0.14, 0.2, 0.12), bp(LB - LA - 0.38, 0.32), YEL, rot=bm_rot, bevel=0.02)
tube(Cb, "boom_hook", [bp(LB - LA - 0.48, 0.32), bp(LB - LA - 0.6, 0.32), bp(LB - LA - 0.62, 0.42), bp(LB - LA - 0.56, 0.47)], 0.02, ST, seg=8)
# гидроцилиндр подъёма стрелы: от нижнего пальца колонны к стреле (со стороны кабины)
a = Vector((0, CR_Y + 0.4, CR_Z + 0.25)); b = Vector(bp(0.75, -0.17))
d = b - a
tube(Cb, "boom_cyl_barrel", [tuple(a), tuple(a + d * 0.62)], 0.07, BLUE_D, seg=16)
tube(Cb, "boom_cyl_rod", [tuple(a + d * 0.55), tuple(b)], 0.04, CH, seg=12)
box(Cb, "boom_cyl_ear", (0.16, 0.14, 0.16), bp(0.75, -0.12), BLUE, rot=bm_rot, bevel=0.02)
# цилиндр рукояти: по задней стороне стрелы
tube(Cb, "boom_arm_cyl_barrel", [bp(0.3, 0.16), bp(1.0, 0.16)], 0.055, BLUE_D, seg=14)
tube(Cb, "boom_arm_cyl_rod", [bp(0.95, 0.16), bp(LB - 0.05, 0.16)], 0.032, CH, seg=12)
box(Cb, "boom_arm_cyl_ear", (0.12, 0.12, 0.12), bp(0.3, 0.13), BLUE, rot=bm_rot, bevel=0.01)
box(Cb, "boom_label", (0.006, 0.4, 0.1), (0.101, *bp(0.8)[1:]), WHT, rot=bm_rot, bevel=0.0)

# =============================== КОЛЕСО ===============================
Wc = collection("ural_wheel")
RO = R - 0.03          # каркас шины (грунтозацепы выступают до R)
RR = 0.285             # обод 533 мм
rc, hh, hw = (RO + RR) / 2, (RO - RR) / 2, TW / 2
sg = lambda v: (abs(v) ** 0.35) * (1 if v >= 0 else -1)
pts = [(RR, -hw * 0.7)]
for i in range(33):
    t = -0.88 * math.pi + 1.76 * math.pi * i / 32
    pts.append((rc + hh * sg(math.cos(t)), hw * sg(math.sin(t))))
pts.append((RR, hw * 0.7))
revolve(Wc, "wheel_tire", pts, (0, 0, 0), RB, seg=64, smooth=50)
n = 18
for i in range(n):
    for sd in (-1, 1):
        a = 2 * math.pi * (i + (0.5 if sd > 0 else 0)) / n
        box(Wc, "wheel_lug", (TW * 0.5, 0.05, 0.13), (sd * TW * 0.24, math.cos(a) * (R - 0.02), math.sin(a) * (R - 0.02)), RB, rot=(a, 0, 0), local_ry=sd * 0.5, bevel=0.015)
        box(Wc, "wheel_lug_shoulder", (0.05, 0.1, 0.11), (sd * TW * 0.47, math.cos(a) * (RO - 0.04), math.sin(a) * (RO - 0.04)), RB, rot=(a, 0, 0), bevel=0.015)
revolve(Wc, "wheel_rim", [(RR - 0.02, -TW * 0.42), (RR + 0.025, -TW * 0.41), (RR + 0.025, -TW * 0.37), (RR - 0.01, -TW * 0.34),
                         (RR - 0.01, TW * 0.34), (RR + 0.025, TW * 0.37), (RR + 0.025, TW * 0.41), (RR - 0.02, TW * 0.42)], (0, 0, 0), BK, seg=64, smooth=40)
revolve(Wc, "wheel_disc", [(RR - 0.01, TW * 0.3), (RR - 0.03, TW * 0.18), (0.2, TW * 0.12), (0.15, TW * 0.2), (0.13, TW * 0.27), (0.0, TW * 0.27)], (0, 0, 0), BK, seg=64, smooth=35)
for i in range(8):
    a = 2 * math.pi * i / 8
    cyl(Wc, "wheel_disc_hole_rim", 0.04, 0.02, (TW * 0.19, math.cos(a) * 0.235, math.sin(a) * 0.235), M["grille"], 'x', 14, 0.004)
for i in range(10):
    a = 2 * math.pi * i / 10
    cyl(Wc, "wheel_nut", 0.018, 0.05, (TW * 0.28, math.cos(a) * 0.11, math.sin(a) * 0.11), ST, 'x', 6, 0.003)
cyl(Wc, "wheel_hubcap", 0.075, 0.1, (TW * 0.3, 0, 0), ST, 'x', 20, 0.015)
cyl(Wc, "wheel_inflation_valve", 0.025, 0.06, (TW * 0.37, 0, 0), SL, 'x', 10, 0.004)

# ---- сборка для запекания и превью ----
inst = []
def place(src, pos, rot_y=0.0, extra=None):
    out = []
    for o in src.objects:
        d = o.copy(); d.data = o.data
        m = Matrix.Translation(B(*pos)) @ Matrix.Rotation(rot_y, 4, 'Z')
        d.matrix_world = m @ o.matrix_world
        bpy.context.scene.collection.objects.link(d); out.append(d)
    return out
wl = []
for sx in (-1, 1):
    for z in (FZ, R1, R2):
        wl.append(place(Wc, (sx * WX, WY, z), 0.0 if sx > 0 else math.pi))
for o in Wc.objects: o.hide_render = True
AO = int(os.environ.get("AO_SAMPLES", "16"))
bake_ao_and_dirt(C, samples=AO, dirt_height=1.4, dirt_amount=0.35)
bake_ao_and_dirt(Cc, samples=AO, dirt_height=1.4, dirt_amount=0.2)
bake_ao_and_dirt(Cb, samples=AO, dirt_height=1.4, dirt_amount=0.2)
bake_ao_and_dirt(None, samples=AO, dirt_height=1.6, dirt_amount=0.4, objs=wl[3])
for o in Wc.objects: o.hide_render = False

# ---- экспорт: колонна — начало на оси поворота (верх основания), стрела — в шарнире ----
COL0 = (0.0, CR_Y, CR_Z)
def shift(coll, p, sgn):
    for o in coll.objects: o.matrix_world = Matrix.Translation(sgn * B(*p)) @ o.matrix_world
shift(Cc, COL0, -1); shift(Cb, HINGE, -1)
export_glb(C, os.path.join(GAME, "ural_body.glb"))
export_glb(Cc, os.path.join(GAME, "ural_crane_column.glb"))
export_glb(Cb, os.path.join(GAME, "ural_crane_boom.glb"))
export_glb(Wc, os.path.join(GAME, "ural_wheel.glb"))
shift(Cc, COL0, 1); shift(Cb, HINGE, 1)
print("EXPORT OK", GAME)

if os.environ.get("PREVIEW", "1") == "1":
    for o in Wc.objects: o.hide_render = True
    s = int(os.environ.get("PREVIEW_SAMPLES", "24"))
    preview(os.path.join(OUT, "ural_front_left.png"), (0, 1.7, 0.0), (8.5, 3.6, 9.5), samples=s)
    preview(os.path.join(OUT, "ural_rear_right.png"), (0, 1.7, -0.8), (-8.0, 4.0, -9.5), samples=s)
    preview(os.path.join(OUT, "ural_front_right.png"), (0, 1.6, 1.0), (-7.5, 2.2, 9.0), samples=s)
    preview(os.path.join(OUT, "ural_ortho_side.png"), (0, 1.9, -0.2), (60.0, 1.9, -0.2), samples=10, ortho=9.0, res=(1600, 900))
    preview(os.path.join(OUT, "ural_ortho_front.png"), (0, 1.9, 0.0), (0.0, 1.9, 60.0), samples=10, ortho=4.5, res=(900, 900))
    preview(os.path.join(OUT, "ural_cab_close.png"), (0.6, 1.8, 2.4), (3.6, 2.6, 6.0), samples=s)
    print("PREVIEW OK")
