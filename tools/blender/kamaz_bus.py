"""Вахтовый автобус НефАЗ-4208 на шасси КАМАЗ-43118 6×6 (Blender bpy).
Запуск:  python tools/blender/kamaz_bus.py -- <папка_превью>
Выход (game/assets/models/kamaz_bus/): kamaz_bus_body.glb, kamaz_bus_door.glb, kamaz_bus_wheel.glb.
Система координат Godot: x — левый борт (сторона водителя), y — вверх, z — вперёд, y = 0 — грунт.

Размеры — СПРАВОЧНЫЕ (веб-поиск габаритов не дал): ≈ 8,5 × 2,5 × 3,4 м, шины 425/85R21, база 3690 + 1320.
  колесо 425/85R21: R = 0,628, ширина 0,425, обод 21" (R 0,267); колея 2,01 (x = ±1,005)
  мосты: передний z = +2,90, задние z = −0,79 и −2,11; бампер z = +4,25, корма −4,25
  кабина КАМАЗ (бескапотная) z 2,05…3,95, низ 1,12, пол 1,50, крыша 3,15
  кузов-салон z −4,25…+1,92, низ 1,42, пол салона 1,58, крыша 3,40; дверь справа (−x) z 0,95…1,70, проём 1,45…3,12
Цвет — оранжевый (sRGB ≈ 240,125,15), как у большинства вахтовых НефАЗ; бампер, рама, диски тёмные."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from buslib import *
import bpy
from mathutils import Matrix, Vector

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/kamaz_bus'
GAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "game", "assets", "models", "kamaz_bus")
os.makedirs(OUT, exist_ok=True); os.makedirs(GAME, exist_ok=True)

R, TW, RR, WY, WX = 0.628, 0.425, 0.267, 0.61, 1.005
FZ, R1, R2 = 2.90, -0.79, -2.11
FRONT, REAR = 4.25, -4.25
FR_X, FR_Y0, FR_Y1 = 0.45, 0.92, 1.20
W, T = 1.25, 0.045
CB, CF, CY0, CFL, CY1 = 2.05, 3.95, 1.12, 1.50, 3.15       # кабина
SF, SB, SY0, SFL, SROOF = 1.92, -4.25, 1.42, 1.58, 3.40    # салон
DZ = (0.95, 1.70); DY0, DY1 = 1.45, 3.12                     # дверь салона
BELT, WTOP = 2.15, 2.85

reset()
M = std_mats()
OR = mat("paint_orange", (0.93, 0.13, 0.002), 0.34, clearcoat=0.35)
OR_D = mat("paint_orange_dark", (0.55, 0.07, 0.002), 0.5)
BUMP = mat("paint_bumper_grey", (0.06, 0.065, 0.07), 0.5, 0.2)
SEAT = mat("fabric_seat", (0.04, 0.04, 0.05), 0.85)
SEAT_C = mat("fabric_seat_cab", (0.05, 0.05, 0.06), 0.85)
LINO = mat("floor_lino", (0.08, 0.085, 0.09), 0.75)
DASH = mat("plastic_dash", (0.035, 0.035, 0.04), 0.6)
WALL = mat("interior_panel", (0.55, 0.55, 0.52), 0.6)
DISC = mat("paint_disc_grey", (0.12, 0.13, 0.13), 0.45, 0.3)
STEP = mat("step_alu", (0.35, 0.35, 0.36), 0.45, 0.7)
GL = glass_mat()
BK, ST, SL, CH, RB = M["black"], M["steel"], M["steel_light"], M["chrome"], M["rubber"]
LT, TL, AM = M["light"], M["tail"], M["amber"]

C = collection("kamaz_bus_body")
# =============================== РАМА И ХОДОВАЯ ===============================
for sx in (-1, 1):
    box(C, "frame_rail", (0.09, FR_Y1 - FR_Y0, 4.05 - REAR - 0.15), (sx * FR_X, (FR_Y0 + FR_Y1) / 2, (4.05 + REAR + 0.15) / 2), BK, bevel=0.01)
for z in (3.9, 2.0, 0.3, -1.45, -2.8, -4.0):
    box(C, "frame_cross", (2 * FR_X, 0.18, 0.09), (0, (FR_Y0 + FR_Y1) / 2, z), BK, bevel=0.01)
for z in (FZ, R1, R2):
    box(C, "axle_beam", (1.62, 0.17, 0.17), (0, WY, z), ST, bevel=0.03)
    sphere(C, "axle_diff", 0.25, (0.12, WY, z), ST, scale=(0.9, 1.0, 1.1))
    for sx in (-1, 1):
        cyl(C, "axle_hub", 0.2, 0.14, (sx * 0.78, WY, z), ST, 'x', 20, 0.02)
        cyl(C, "axle_hub_reducer", 0.15, 0.08, (sx * 0.86, WY, z), ST, 'x', 20, 0.02)
tube(C, "frame_driveshaft", [(0.12, WY + 0.05, FZ - 0.3), (0.12, 0.85, 0.7)], 0.045, ST)
tube(C, "frame_driveshaft", [(0.12, 0.85, 0.3), (0.12, WY + 0.05, R1 + 0.3)], 0.045, ST)
tube(C, "frame_driveshaft", [(0.12, WY + 0.05, R1 - 0.3), (0.12, WY + 0.05, R2 + 0.3)], 0.045, ST)
tube(C, "frame_driveshaft", [(0.12, 0.95, 2.1), (0.12, 0.88, 0.75)], 0.05, ST)
box(C, "frame_transfer_case", (0.48, 0.34, 0.48), (0.12, 0.85, 0.5), ST, bevel=0.03)
box(C, "frame_engine", (0.8, 0.5, 1.3), (0, 1.15, 2.85), ST, bevel=0.05)
box(C, "frame_gearbox", (0.5, 0.36, 0.6), (0, 1.05, 2.0), ST, bevel=0.04)
for sx in (-1, 1):
    box(C, "frame_spring", (0.08, 0.1, 1.35), (sx * FR_X, WY + 0.14, FZ), ST, bevel=0.02)
    for dz in (-0.66, 0.66):
        box(C, "frame_spring_hanger", (0.06, FR_Y0 - WY - 0.12, 0.08), (sx * FR_X, (FR_Y0 + WY + 0.12) / 2 + 0.03, FZ + dz), BK, bevel=0.01)
    box(C, "frame_spring_bogie", (0.09, 0.14, 1.6), (sx * FR_X, WY + 0.15, (R1 + R2) / 2), ST, bevel=0.02)
    box(C, "frame_bogie_bracket", (0.12, FR_Y0 - WY - 0.15, 0.3), (sx * FR_X, (FR_Y0 + WY + 0.15) / 2 + 0.05, (R1 + R2) / 2), BK, bevel=0.02)
    cyl(C, "frame_bogie_pivot", 0.1, 0.2, (sx * (FR_X + 0.02), WY + 0.22, (R1 + R2) / 2), ST, 'x', 16)
    for z in (R1, R2):
        tube(C, "frame_torque_rod", [(sx * 0.3, WY + 0.12, z), (sx * 0.3, FR_Y0 - 0.02, (R1 + R2) / 2 + (0.25 if z > (R1 + R2) / 2 else -0.25))], 0.03, ST)
    box(C, "frame_mudflap", (0.45, 0.6, 0.012), (sx * WX, 0.72, R2 - 0.8), RB, bevel=0.0)
    box(C, "frame_mudflap_arm", (0.08, SY0 - 1.02, 0.06), (sx * WX, (SY0 + 1.02) / 2, R2 - 0.8), BK, bevel=0.005)
    # крылья задней тележки под полом салона
    box(C, "body_rear_fender", (0.5, 0.025, (R1 - R2) + 1.5), (sx * WX, 1.31, (R1 + R2) / 2), BK, bevel=0.005)
    for z in (R1 + 0.6, R2 - 0.6, (R1 + R2) / 2):
        box(C, "body_rear_fender_bracket", (0.05, SY0 - 1.31 + 0.02, 0.05), (sx * (WX - 0.15), (SY0 + 1.31) / 2, z), BK, bevel=0.004)
# надрамник салона
for sx in (-1, 1):
    box(C, "frame_subframe", (0.12, SY0 - FR_Y1 + 0.02, SF - REAR - 0.2), (sx * FR_X, (SY0 + FR_Y1) / 2, (SF + REAR + 0.2) / 2), BK, bevel=0.01)
# бак, аккумуляторы, ресиверы
box(C, "frame_fuel_tank", (0.48, 0.48, 1.0), (0.98, 0.98, 0.9), BK, bevel=0.08, seg=3)
for z in (0.55, 1.25):
    box(C, "frame_tank_strap", (0.5, 0.04, 0.04), (0.98, 0.98, z), ST, bevel=0.004)
    box(C, "frame_tank_bracket", (0.3, 0.06, 0.06), (0.65, 0.98, z), BK, bevel=0.005)
box(C, "frame_battery_box", (0.42, 0.4, 0.6), (-0.95, 1.0, 0.3), BK, bevel=0.03)
box(C, "frame_battery_bracket", (0.3, 0.06, 0.5), (-0.62, 1.0, 0.3), BK, bevel=0.005)
cyl(C, "frame_air_tank", 0.13, 0.9, (-0.7, 0.75, -0.5 + 1.95), ST, 'z', 18)
for z in (1.1, 1.75):
    box(C, "frame_air_tank_strap", (0.3, 0.06, 0.04), (-0.62, 0.8, z), BK, bevel=0.004)
# передний бампер с фарами
box(C, "frame_bumper", (2.44, 0.4, 0.24), (0, 0.98, FRONT - 0.12), BUMP, bevel=0.03)
for sx in (-1, 1):
    box(C, "frame_bumper_bracket", (0.1, 0.24, 0.26), (sx * FR_X, 1.0, 3.98), BK, bevel=0.01)
    box(C, "lights_head_housing", (0.46, 0.2, 0.04), (sx * 0.84, 1.03, FRONT + 0.005), BK, bevel=0.012)
    for dx in (-0.11, 0.11):
        cyl(C, "lights_head", 0.08, 0.03, (sx * (0.84 + dx), 1.03, FRONT + 0.02), LT, 'z', 24)
    box(C, "lights_turn_front", (0.12, 0.07, 0.03), (sx * 1.12, 1.03, FRONT + 0.01), AM, bevel=0.01)
    cyl(C, "lights_fog", 0.05, 0.03, (sx * 0.45, 0.88, FRONT + 0.01), LT, 'z', 16)
    box(C, "frame_tow_hook", (0.06, 0.14, 0.16), (sx * 0.3, 0.85, FRONT + 0.03), ST, bevel=0.015)
box(C, "frame_plate", (0.52, 0.11, 0.01), (0, 1.1, FRONT + 0.006), M["white"], bevel=0.003)

# =============================== КАБИНА ===============================
cab_pts = [(CB, CY0), (CF, CY0), (CF, 2.12), (CF - 0.04, 2.18), (CF - 0.22, 2.95), (CF - 0.32, CY1), (CB + 0.06, CY1), (CB, CY1 - 0.06)]
cab = profile(C, "cab_shell", cab_pts, 2 * W, 0, OR, bevel=0.07, seg=3)
inner = clip_poly(inset_poly(cab_pts, T), lambda p: p[1] - CFL)
cut(cab, profile(C, "cut", inner, 2 * (W - T), 0, OR, bevel=0.0))
cut(cab, box(C, "cut", (2 * (W - 0.1), CFL - 0.08 - CY0 + 0.2, CF - CB - 0.2), (0, (CFL - 0.08 + CY0 - 0.2) / 2, (CF + CB) / 2), OR, bevel=0.0))
for sx in (-1, 1):
    pts = [(FZ + 0.74 * math.cos(2 * math.pi * i / 40), WY + 0.74 * math.sin(2 * math.pi * i / 40)) for i in range(40)]
    cut(cab, profile(C, "cut", pts, W + 0.1 - 0.55, sx * (0.55 + (W + 0.1 - 0.55) / 2), OR, bevel=0.0))
WA = math.atan2(0.18, 0.77)
def cab_ws_z(y): return (CF - 0.04) - (y - 2.18) * 0.18 / 0.77
nrm = Vector((0, math.sin(WA), math.cos(WA)))
yc = 2.57; Lw = 0.66 / math.cos(WA)
cut(cab, box(C, "cut", (2.12, Lw, 0.3), (0, yc, cab_ws_z(yc)), OR, rot=(-WA, 0, 0), bevel=0.05, seg=3))
CWIN = (2.5, 3.55)
for sx in (-1, 1):
    cut(cab, box(C, "cut", (0.3, 0.72, CWIN[1] - CWIN[0]), (sx * W, 2.52, sum(CWIN) / 2), OR, bevel=0.05, seg=3))
cut(cab, box(C, "cut", (0.9, 0.42, 0.3), (0, 2.55, CB), OR, bevel=0.05, seg=3))
densify(cab, 0.16)
paint_inner(cab, WALL, lambda c: abs(c[0]) < W - 0.7 * T and CFL - 0.01 < c[1] < CY1 - 0.7 * T and CB + 0.7 * T < c[2] < CF - 0.7 * T and (c[1] < 2.18 or c[2] < cab_ws_z(c[1]) - 0.032))
for sx in (-1, 1):
    p = Vector((sx * 0.535, yc, cab_ws_z(yc))) - nrm * 0.022
    box(C, "glass_cab_windshield", (1.07, Lw + 0.06, 0.008), tuple(p), GL, rot=(-WA, 0, 0), bevel=0.0)
    box(C, "glass_cab_side", (0.008, 0.76, CWIN[1] - CWIN[0] + 0.04), (sx * (W - 0.022), 2.52, sum(CWIN) / 2), GL, bevel=0.0)
    frame_rect(C, "cab_window_seal", sx * (W + 0.003), 2.16, 2.88, CWIN[0], CWIN[1], RB)
    box(C, "cab_vent_post", (0.014, 0.72, 0.03), (sx * (W - 0.011), 2.52, CWIN[1] - 0.3), BK, bevel=0.004)
    # дверь кабины: швы, ручка, подножки, поручень
    for (sz, sy, pz, py) in ((0.012, 1.85, 3.72, 2.08), (0.012, 1.85, 2.2, 2.08), (1.52, 0.012, 2.96, 3.0)):
        box(C, "cab_door_seam", (0.008, sy, sz), (sx * (W + 0.002), py, pz), BK, bevel=0.0)
    box(C, "cab_door_handle", (0.03, 0.035, 0.18), (sx * (W + 0.012), 2.02, 2.42), CH, bevel=0.008)
    for y in (0.58, 0.98):
        box(C, "cab_step", (0.26, 0.03, 0.17), (sx * (W - 0.14), y, 2.155), STEP, bevel=0.006)
    for z in (2.08, 2.23):
        box(C, "cab_step_hanger", (0.03, CY0 + 0.05 - 0.56, 0.03), (sx * (W - 0.03), (CY0 + 0.05 + 0.56) / 2, z), BK, bevel=0.004)
    tube(C, "rails_cab_grab", [(sx * W, 1.75, 2.12), (sx * (W + 0.06), 1.8, 2.12), (sx * (W + 0.06), 2.45, 2.12), (sx * W, 2.5, 2.12)], 0.016, BK)
    # чёрные накладки арок
    arc_o = [(FZ + 0.80 * math.cos(math.radians(a)), WY + 0.80 * math.sin(math.radians(a))) for a in range(0, 181, 9)]
    arc_i = [(FZ + 0.74 * math.cos(math.radians(a)), WY + 0.74 * math.sin(math.radians(a))) for a in range(180, -1, -9)]
    arc_o = [p for p in arc_o if p[1] > CY0 - 0.25]; arc_i = [p for p in arc_i if p[1] > CY0 - 0.25]
    profile(C, "cab_fender_flare", arc_o + arc_i, 0.2, sx * (W - 0.08), BK, bevel=0.01)
    # зеркала
    mirror_unit(C, (sx * W, 2.75, 3.62), [(sx * 1.45, 2.8, 3.68), (sx * 1.5, 2.85, 3.7)], (sx * 1.52, 2.62, 3.72), BK, CH, size=(0.22, 0.38, 0.06))
box(C, "glass_cab_rear", (0.94, 0.46, 0.008), (0, 2.55, CB + 0.022), GL, bevel=0.0)
box(C, "cab_pillar_center", (0.06, Lw, 0.05), (0, yc, cab_ws_z(yc) - 0.01), OR, rot=(-WA, 0, 0), bevel=0.01)
for y in (2.24, 2.9):
    box(C, "cab_windshield_seal", (2.14, 0.035, 0.012), (0, y, cab_ws_z(y) + 0.003), RB, rot=(-WA, 0, 0), bevel=0.003)
# решётка, надпись, козырёк, фонари на крыше, дворники
box(C, "cab_grille", (1.9, 0.5, 0.02), (0, 1.66, CF + 0.003), M["grille"], bevel=0.006)
for i in range(6):
    box(C, "cab_grille_bar", (1.92, 0.035, 0.035), (0, 1.46 + i * 0.08, CF + 0.014), OR_D, bevel=0.008)
txt = text3d(C, "cab_logo", "KAMA3", 0.16, (0, 2.0, CF + 0.012), (0, 0, 0), CH, depth=0.008)
box(C, "cab_visor", (2.2, 0.03, 0.26), (0, CY1 - 0.04, CF - 0.24), OR, rot=(0.12, 0, 0), bevel=0.01)
for sx in (-1, 1):
    box(C, "cab_visor_bracket", (0.04, 0.04, 0.2), (sx * 0.9, CY1 - 0.02, CF - 0.38), BK, bevel=0.005)
for sx in (-1, 0, 1):
    box(C, "lights_cab_marker", (0.12, 0.05, 0.07), (sx * 0.42, CY1 + 0.02, CF - 0.55), AM, bevel=0.012)
for sx in (-1, 1):
    tube(C, "cab_wiper", [(sx * 0.25, 2.22, cab_ws_z(2.22) + 0.02), (sx * 0.72, 2.6, cab_ws_z(2.6) + 0.02)], 0.009, BK, seg=6)
    box(C, "lights_cab_side_turn", (0.02, 0.06, 0.12), (sx * (W + 0.008), 1.62, 3.7), AM, bevel=0.008)
# воздухозаборник за кабиной (справа)
tube(C, "cab_air_intake", [(-0.9, 1.3, 1.99), (-0.9, 3.25, 1.99)], 0.06, BK, seg=14)
cyl(C, "cab_air_cap", 0.09, 0.14, (-0.9, 3.3, 1.99), BK, 'y', 16, 0.02)
for y in (1.6, 2.6):
    box(C, "cab_air_bracket", (0.06, 0.04, 0.08), (-0.9, y, 1.99 - 0.04), BK, bevel=0.005)
tube(C, "frame_exhaust", [(-0.5, 0.95, 2.4), (-0.75, 0.95, 1.5), (-0.75, 0.95, -0.2), (-1.05, 0.85, -0.35)], 0.05, ST, seg=12)
cyl(C, "frame_muffler", 0.16, 0.7, (-0.75, 0.95, 0.85), ST, 'z', 18, 0.03)
# интерьер кабины
box(C, "cab_floor", (2 * (W - T) - 0.02, 0.01, CF - CB - 0.12), (0, CFL + 0.005, (CF + CB) / 2), LINO, bevel=0.0)
profile(C, "cab_dashboard", [(3.4, 1.85), (3.91, 1.85), (3.91, 2.15), (3.82, 2.24), (3.4, 2.24)], 2 * (W - T) - 0.02, 0, DASH, bevel=0.02)
box(C, "cab_engine_hump", (0.62, 0.36, 1.25), (0, CFL + 0.18, 2.8), DASH, bevel=0.06, seg=3)
box(C, "cab_instrument_hood", (0.62, 0.12, 0.22), (0.58, 2.29, 3.52), DASH, bevel=0.03)
for dx in (-0.13, 0.13):
    cyl(C, "cab_gauge", 0.06, 0.01, (0.58 + dx, 2.26, 3.405), M["white"], 'z', 16, 0.0)
steering(C, (0.58, 2.33, 3.12), 0.85, DASH, column_len=0.42, r=0.23)
driver_seat(C, 0.58, CFL, 2.55, SEAT_C, ST, h=0.48)
driver_seat(C, -0.6, CFL, 2.55, SEAT_C, ST, h=0.48)
tube(C, "cab_gear_lever", [(0.2, CFL + 0.36, 2.85), (0.24, CFL + 0.75, 2.75)], 0.012, BK, seg=6)
sphere(C, "cab_gear_knob", 0.03, (0.24, CFL + 0.77, 2.75), BK)

# =============================== САЛОН ===============================
RC = 0.08
sw = lambda z: corner_w(z, SB, SF, W, RC)
def s_out(z): return rrect(sw(z), SY0, SROOF, 0.18, 0.03)
def s_in(z): return rrect(min(sw(z - T), sw(z + T)) - T, SFL, SROOF - T, 0.14, 0.02)
def s_zs(a, b):
    zs = [SB + RC * (1 - math.cos(math.radians(9 * i))) for i in range(11)] + [SF - RC * (1 - math.cos(math.radians(9 * i))) for i in range(11)]
    return [a] + sorted(z for z in set(round(v, 4) for v in zs) if a + 0.005 < z < b - 0.005) + [b]
sal = ring_solid(C, "body_salon", s_zs(SB, SF), s_out, OR)
cut(sal, ring_solid(C, "cut", s_zs(SB + T, SF - T), s_in, OR))
cut(sal, box(C, "cut", (0.3, DY1 - DY0 + 0.1, DZ[1] - DZ[0]), (-W, (DY1 + DY0 - 0.1) / 2, sum(DZ) / 2), OR, bevel=0.0))
n, a, b = 7, -3.95, 1.65
L = (b - a - (n - 1) * 0.15) / n
LW = [(a + i * (L + 0.15), a + i * (L + 0.15) + L) for i in range(n)]
n, a, b = 6, -3.95, 0.78
L = (b - a - (n - 1) * 0.15) / n
RW = [(a + i * (L + 0.15), a + i * (L + 0.15) + L) for i in range(n)]
for sx, wins in ((1, LW), (-1, RW)):
    for (z0, z1) in wins:
        cut(sal, box(C, "cut", (0.3, WTOP - BELT, z1 - z0), (sx * W, (WTOP + BELT) / 2, (z0 + z1) / 2), OR, bevel=0.0))
cut(sal, box(C, "cut", (0.55, 0.55, 0.3), (0, 2.6, SB), OR, bevel=0.05, seg=3))     # окно аварийной двери
densify(sal, 0.16)
paint_inner(sal, WALL, lambda c: abs(c[0]) < W - 0.7 * T and SFL - 0.01 < c[1] < SROOF - 0.7 * T and SB + 0.7 * T < c[2] < SF - 0.7 * T)
for sx, wins in ((1, LW), (-1, RW)):
    for (z0, z1) in wins:
        zc = (z0 + z1) / 2
        box(C, "glass_side", (0.008, WTOP - BELT + 0.05, z1 - z0 + 0.05), (sx * (W - 0.022), (WTOP + BELT) / 2, zc), GL, bevel=0.0)
        frame_rect(C, "body_window_seal", sx * (W + 0.003), BELT, WTOP, z0, z1, RB)
        box(C, "body_window_vent_bar", (0.014, 0.03, z1 - z0), (sx * (W - 0.011), 2.6, zc), SL, bevel=0.004)
box(C, "glass_rear", (0.6, 0.6, 0.008), (0, 2.6, SB + 0.022), GL, bevel=0.0)
frame_rect_z(C, "body_window_seal", SB - 0.003, -0.275, 0.275, 2.325, 2.875, RB)
# аварийная дверь в корме (не открывается): швы, ручка, петли
for (sx_, sy_, px, py) in ((0.012, 1.62, -0.42, 2.36), (0.012, 1.62, 0.42, 2.36), (0.85, 0.012, 0, 3.17)):
    box(C, "body_rear_door_seam", (sx_, sy_, 0.008), (px, py, SB - 0.002), BK, bevel=0.0)
box(C, "body_rear_door_handle", (0.16, 0.035, 0.03), (0.3, 2.1, SB - 0.012), CH, bevel=0.008)
for y in (1.8, 2.9):
    box(C, "body_rear_door_hinge", (0.04, 0.1, 0.03), (-0.43, y, SB - 0.012), BK, bevel=0.006)
# лестница на крышу (корма справа)
for x in (-0.95, -0.6):
    tube(C, "rails_ladder", [(x, 1.5, SB - 0.07), (x, SROOF + 0.25, SB - 0.07), (x, SROOF + 0.25, SB + 0.2), (x, SROOF, SB + 0.2)], 0.016, SL, seg=8)
    for y in (1.7, 3.2):
        tube(C, "rails_ladder_bracket", [(x, y, SB - 0.07), (x, y, SB + 0.01)], 0.012, SL, seg=6)
for k in range(6):
    tube(C, "rails_ladder_rung", [(-0.95, 1.65 + k * 0.29, SB - 0.07), (-0.6, 1.65 + k * 0.29, SB - 0.07)], 0.012, SL, seg=6)
# нижний пояс, полоса, крыша
for sx in (-1, 1):
    za, zb = (SB + 0.1, SF - 0.1) if sx > 0 else (SB + 0.1, DZ[0] - 0.03)
    box(C, "body_skirt_band", (0.02, 0.1, zb - za), (sx * (W + 0.006), SY0 + 0.07, (za + zb) / 2), BK, bevel=0.006)
    box(C, "body_rub_strip", (0.02, 0.05, zb - za), (sx * (W + 0.008), 1.95, (za + zb) / 2), BK, bevel=0.008)
    if sx < 0:
        box(C, "body_skirt_band", (0.02, 0.1, SF - 0.1 - DZ[1] - 0.03), (-(W + 0.006), SY0 + 0.07, (SF - 0.1 + DZ[1] + 0.03) / 2), BK, bevel=0.006)
        box(C, "body_rub_strip", (0.02, 0.05, SF - 0.1 - DZ[1] - 0.03), (-(W + 0.008), 1.95, (SF - 0.1 + DZ[1] + 0.03) / 2), BK, bevel=0.008)
    for z in (SF - 0.15, -1.2, SB + 0.15):
        box(C, "lights_side_marker", (0.02, 0.05, 0.09), (sx * (W + 0.006), SY0 + 0.2, z), AM, bevel=0.006)
    box(C, "lights_body_marker_rear", (0.08, 0.06, 0.03), (sx * (W - 0.1), SROOF - 0.12, SB - 0.01), TL, bevel=0.01)
    box(C, "lights_body_marker_front", (0.08, 0.06, 0.03), (sx * (W - 0.1), SROOF - 0.12, SF + 0.01), M["white"], bevel=0.01)
    # поручни у двери снаружи
for zz in (DZ[0] - 0.08, DZ[1] + 0.08):
    tube(C, "rails_door_grab", [(-W, 1.7, zz), (-(W + 0.06), 1.75, zz), (-(W + 0.06), 2.6, zz), (-W, 2.65, zz)], 0.016, SL, seg=8)
for z in (0.4, -2.2):
    box(C, "body_roof_hatch", (0.62, 0.07, 0.62), (0, SROOF + 0.015, z), OR, bevel=0.02)
    box(C, "body_roof_hatch_rim", (0.68, 0.03, 0.68), (0, SROOF - 0.0, z), BK, bevel=0.01)
# лестница под дверью (3 ступени)
for zz in (DZ[0] + 0.02, DZ[1] - 0.02):
    box(C, "body_door_step_side", (0.32, SY0 - 0.48 + 0.02, 0.025), (-(W - 0.17), (SY0 + 0.48) / 2 + 0.01, zz), STEP, bevel=0.004)
for k, y in enumerate((0.52, 0.84, 1.16)):
    box(C, "body_door_step", (0.3, 0.035, DZ[1] - DZ[0] - 0.07), (-(W - 0.17), y, sum(DZ) / 2), STEP, bevel=0.004)
# задняя поперечина, фонари, фаркоп
box(C, "frame_rear_beam", (2.3, 0.22, 0.14), (0, 1.0, REAR + 0.15), BUMP, bevel=0.02)
for sx in (-1, 1):
    box(C, "frame_rear_beam_bracket", (0.1, 0.26, 0.18), (sx * FR_X, 1.06, REAR + 0.3), BK, bevel=0.01)
    box(C, "lights_tail_housing", (0.42, 0.14, 0.05), (sx * 0.85, 1.02, REAR + 0.065), BK, bevel=0.01)
    box(C, "lights_tail", (0.12, 0.09, 0.02), (sx * 0.95, 1.02, REAR + 0.035), TL, bevel=0.005)
    box(C, "lights_tail_amber", (0.1, 0.09, 0.02), (sx * 0.8, 1.02, REAR + 0.035), AM, bevel=0.005)
    box(C, "lights_tail_reverse", (0.08, 0.09, 0.02), (sx * 0.68, 1.02, REAR + 0.035), LT, bevel=0.005)
cyl(C, "frame_hitch", 0.06, 0.18, (0, 0.92, REAR + 0.05), ST, 'z', 16)
box(C, "frame_plate_rear", (0.52, 0.11, 0.01), (0, 1.2, REAR + 0.08), M["white"], bevel=0.003)
# интерьер салона
WIN = W - T
box(C, "body_floor_lino", (2 * WIN - 0.04, 0.008, SF - SB - 2 * T - 0.1), (0, SFL + 0.004, (SF + SB) / 2), LINO, bevel=0.0)
SW = 0.44
LX = [WIN - 0.03 - SW / 2, WIN - 0.03 - 1.5 * SW]
RX = [-x for x in LX]
LROWS = [1.45 - 0.8 * i for i in range(7)]
RROWS = [0.65 - 0.8 * i for i in range(6)]
for xs, rows, sx in ((LX, LROWS, 1), (RX, RROWS, -1)):
    for z in rows:
        seat_row(C, xs, SFL, z, SEAT, SL, wall_x=sx * WIN, leg_x=sx * (min(abs(x) for x in xs) - 0.17), handle_x=sx * min(abs(x) for x in xs))
SEATS = 2 * len(LROWS) + 2 * len(RROWS)
RAIL_Y, CEIL = SROOF - 0.33, SROOF - T
for sx in (-1, 1):
    tube(C, "rails_ceiling", [(sx * 0.26, RAIL_Y, SF - 0.2), (sx * 0.26, RAIL_Y, SB + 0.3)], 0.016, CH, seg=10)
    for z in (SF - 0.2, 0.5, -1.0, -2.5, SB + 0.3):
        tube(C, "rails_hanger", [(sx * 0.26, RAIL_Y, z), (sx * 0.26, CEIL + 0.015, z)], 0.012, CH, seg=8)
    box(C, "body_ceiling_lamp", (0.12, 0.015, 5.0), (sx * 0.75, CEIL - 0.0075, (SF + SB) / 2), M["white"], bevel=0.004)
    box(C, "body_heater", (0.08, 0.16, 4.6), (sx * (WIN - 0.04), SFL + 0.08, -1.55), WALL, bevel=0.01)
tube(C, "rails_door_pole", [(-0.6, SFL, 1.8), (-0.6, RAIL_Y - 0.1, 1.8), (-0.5, RAIL_Y, 1.8), (-0.26, RAIL_Y, 1.8)], 0.017, CH, seg=10)
cyl(C, "rails_pole_foot", 0.035, 0.02, (-0.6, SFL + 0.01, 1.8), CH, 'y', 12, 0.004)
box(C, "body_luggage_shelf", (0.6, 0.02, 0.55), (0, SFL + 0.45, SB + 0.4), WALL, bevel=0.005)
for sx in (-1, 1):
    box(C, "body_luggage_leg", (0.03, 0.45, 0.03), (sx * 0.28, SFL + 0.225, SB + 0.6), SL, bevel=0.004)

# =============================== ДВЕРЬ ===============================
Dc = collection("kamaz_bus_door")
g = 0.008
za, zb = DZ[0] + g, DZ[1] - g
zc, ln = (za + zb) / 2, zb - za
x = -W + 0.015
yb, ytp = DY0 + 0.01, DY1 - g
box(Dc, "door_panel_low", (0.04, BELT - 0.05 - yb, ln), (x, (yb + BELT - 0.05) / 2, zc), OR, bevel=0.01)
box(Dc, "door_panel_top", (0.04, ytp - WTOP - 0.05, ln), (x, (ytp + WTOP + 0.05) / 2, zc), OR, bevel=0.01)
for s in (-1, 1):
    box(Dc, "door_stile", (0.04, WTOP - BELT + 0.12, 0.09), (x, (WTOP + BELT) / 2, zc + s * (ln / 2 - 0.045)), OR, bevel=0.01)
box(Dc, "glass_door", (0.008, WTOP - BELT + 0.05, ln - 0.14), (x, (WTOP + BELT) / 2, zc), GL, bevel=0.0)
frame_rect(Dc, "door_window_seal", -W - 0.008, BELT - 0.02, WTOP + 0.02, za + 0.09, zb - 0.09, RB, w=0.03)
box(Dc, "door_handle", (0.03, 0.04, 0.18), (-W - 0.02, 2.0, za + 0.14), CH, bevel=0.01)
box(Dc, "door_handle_inner", (0.03, 0.04, 0.16), (-W + 0.05, 2.0, za + 0.14), CH, bevel=0.01)
for y in (1.75, 2.9):
    box(Dc, "door_hinge", (0.03, 0.12, 0.05), (-W - 0.01, y, zb - 0.02), BK, bevel=0.006)
box(Dc, "door_skirt_band", (0.02, 0.1, ln), (-W - 0.008, SY0 + 0.07 + 0.03, zc), BK, bevel=0.006)
box(Dc, "door_rub_strip", (0.02, 0.05, ln), (-W - 0.012, 1.95, zc), BK, bevel=0.008)
HINGE = (-W, DY0, DZ[1] - 0.005)

# =============================== КОЛЕСО ===============================
Wc = collection("kamaz_bus_wheel")
wheel(Wc, "wheel", R, TW, RR, DISC, RB, ST, kind="mud", nut_n=10, disc_holes=8)
cyl(Wc, "wheel_inflation_valve", 0.025, 0.06, (TW * 0.33, 0, 0), SL, 'x', 10, 0.004)

wl = []
for sx in (-1, 1):
    for z in (FZ, R1, R2):
        wl.append(place(Wc, (sx * WX, WY, z), 0.0 if sx > 0 else math.pi))
for o in Wc.objects: o.hide_render = True
AO = int(os.environ.get("AO_SAMPLES", "16"))
bake_all([C, Dc], wl[0], AO, dirt=(1.5, 0.3))
for o in Wc.objects: o.hide_render = False

shift(Dc, HINGE, -1)
export_glb(C, os.path.join(GAME, "kamaz_bus_body.glb"))
export_glb(Dc, os.path.join(GAME, "kamaz_bus_door.glb"))
export_glb(Wc, os.path.join(GAME, "kamaz_bus_wheel.glb"))
shift(Dc, HINGE, 1)
print("EXPORT OK", GAME, "seats", SEATS, "hinge", HINGE)

if os.environ.get("PREVIEW", "1") == "1":
    for o in Wc.objects: o.hide_render = True
    s = int(os.environ.get("PREVIEW_SAMPLES", "24"))
    preview(os.path.join(OUT, "kamaz_bus_front_right.png"), (0, 1.8, 0.3), (-9.0, 3.2, 10.5), samples=s)
    preview(os.path.join(OUT, "kamaz_bus_rear_left.png"), (0, 1.8, -0.3), (9.0, 4.0, -10.5), samples=s)
    preview(os.path.join(OUT, "kamaz_bus_front_left.png"), (0, 1.9, 1.5), (6.5, 2.6, 9.5), samples=s)
    preview(os.path.join(OUT, "kamaz_bus_ortho_side.png"), (0, 1.8, 0.0), (-60.0, 1.8, 0.0), samples=10, ortho=9.4, res=(1600, 800))
    preview(os.path.join(OUT, "kamaz_bus_interior.png"), (0.0, 2.1, 1.5), (0.1, 2.5, -4.0), samples=s)
    print("PREVIEW OK")
