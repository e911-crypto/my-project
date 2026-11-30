"""ПАЗ-32053 — белый автобус малого класса (Blender bpy).
Запуск:  python tools/blender/paz.py -- <папка_превью>
Выход (game/assets/models/paz/): paz_body.glb, paz_door_front.glb, paz_wheel.glb.
Система координат Godot: x — левый борт (сторона водителя), y — вверх, z — вперёд, y = 0 — грунт.

Размеры — СПРАВОЧНЫЕ (веб-поиск габаритов не дал): ПАЗ-32053 7,0 × 2,5 × 2,9 м, база 3,6 м, шины 245/70R19.5.
  колесо 245/70R19.5: R = 0,419, ширина 0,245, обод 19,5" (R 0,248); колея передняя 1,94, задняя (по центрам
  спаренных колёс) 1,69, разнос спарки 0,28
  передний мост z = +1,85, задний z = −1,75 (база 3,60); перед кузова z = +3,42, бампер +3,50; корма −3,45 / −3,50
  пол салона y = 0,92, крыша 2,86, линия окон 1,50…2,42; одна двустворчатая дверь справа — за передним
  колесом (по фото ПАЗ-32053), z 0,42…1,22, высота проёма 0,40…2,42
Передок по фото: белый бампер, три сетчатые панели решётки (в центральной — эмблема), над левой — малая
  сетка, под боковыми панелями — круглые фары (по две) и круглый указатель поворота.
Компоновка: двигатель спереди под кожухом справа от водителя, 24 места 2+2 + водитель."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from buslib import *
import bpy
from mathutils import Matrix, Vector

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/paz'
GAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "game", "assets", "models", "paz")
os.makedirs(OUT, exist_ok=True); os.makedirs(GAME, exist_ok=True)

W, T = 1.25, 0.045
Z1, Z0, RC = 3.42, -3.45, 0.30
ROOF, FLOOR = 2.86, 0.92
R, TW, RR, WY = 0.419, 0.245, 0.248, 0.405
FZ, RZ = 1.85, -1.75
WXF, WXO, WXI = 0.97, 0.985, 0.705
DF = (0.42, 1.22)          # единственная дверь (z): за передним колесом, арка начинается с z = 1,33
DY0, DY1 = 0.40, 2.42      # проём двери по высоте
BELT, WTOP = 1.50, 2.42
WSW = 1.04                 # полуширина лобового стекла: почти во всю ширину передка, как у ПАЗ-32053

reset()
M = std_mats()
WHITE = mat("paint_white_bus", (0.86, 0.87, 0.87), 0.3, clearcoat=0.4)
BUMP = mat("plastic_bumper", (0.05, 0.05, 0.055), 0.55)   # молдинги
MESH = mat("grille_mesh", (0.55, 0.56, 0.57), 0.45, 0.6)
SEAT = mat("fabric_seat", (0.025, 0.04, 0.11), 0.85)
LINO = mat("floor_lino", (0.10, 0.10, 0.10), 0.75)
DASH = mat("plastic_dash", (0.035, 0.035, 0.04), 0.6)
STEP = mat("step_alu", (0.35, 0.35, 0.36), 0.45, 0.7)
GL = glass_mat()
BK, ST, SL, CH, RB = M["black"], M["steel"], M["steel_light"], M["chrome"], M["rubber"]
LT, TL, AM = M["light"], M["tail"], M["amber"]

YT = [(Z0, 2.55), (Z0 + 0.05, 2.72), (Z0 + 0.14, 2.82), (Z0 + 0.3, ROOF), (Z1 - 0.66, ROOF), (Z1 - 0.57, 2.835), (Z1 - 0.5, 2.73),
      (Z1 - 0.11, 1.26), (Z1 - 0.05, 1.18), (Z1, 1.14)]
RT = [(Z0, 0.12), (Z0 + 0.3, 0.3), (Z1 - 0.72, 0.3), (Z1 - 0.5, 0.07), (Z1, 0.06)]
YBT = [(Z0, 0.56), (Z0 + 0.25, 0.43), (Z1 - 0.3, 0.42), (Z1, 0.48)]
yt = lambda z: lerp_tab(YT, z)
cw = lambda z: corner_w(z, Z0, Z1, W, RC)

def sec_out(z):
    return rrect(cw(z), lerp_tab(YBT, z), yt(z), lerp_tab(RT, z), 0.05)

def sec_in(z):
    w = min(cw(z - T), cw(z + T)) - T
    return rrect(w, FLOOR, min(yt(z - T), yt(z + T)) - T, max(lerp_tab(RT, z) - T, 0.02), 0.02)

def zs_range(a, b):
    zs = set()
    for i in range(17): zs.add(round(Z0 + i * 0.025, 4))
    for i in range(33): zs.add(round(Z1 - 0.8 + i * 0.025, 4))
    z = Z0 + 0.6
    while z < Z1 - 0.9: zs.add(round(z, 4)); z += 0.6
    zs = sorted(v for v in zs if a < v < b)
    return [a] + zs + [b]

# slope of windshield: line through (Z1-0.5, 2.73) and (Z1-0.11, 1.26)
WS_A = math.atan2(0.39, 1.47)
def ws_z(y):
    return (Z1 - 0.11) - (y - 1.26) * 0.39 / 1.47

C = collection("paz_body")
# =============================== КУЗОВ ===============================
body = ring_solid(C, "body_shell", zs_range(Z0, Z1), sec_out, WHITE)
cut(body, ring_solid(C, "cut", zs_range(Z0 + T, Z1 - T), sec_in, WHITE))
# ниша под днищем (рама, мосты) — остаются боковые юбки и пол
cut(body, box(C, "cut", (2 * (W - 0.08), 0.42, (Z1 - 0.38) - (Z0 + 0.4)), (0, 0.45, (Z1 - 0.38 + Z0 + 0.4) / 2), WHITE, bevel=0.0))
# колёсные арки (срезаны ниже пола)
def arch_cut(zc, ro, plate, sx):
    a_top = math.degrees(math.asin(min(1.0, (0.88 - WY) / ro)))
    pts = [(zc + ro * math.cos(math.radians(a)), WY + ro * math.sin(math.radians(a))) for a in [180 - a_top + (180 + 2 * a_top) * i / 36 for i in range(37)]]
    pts = [(z, y) for (z, y) in pts]
    th = W + 0.1 - plate
    cut(body, profile(C, "cut", pts[::-1], th, sx * (plate + th / 2), WHITE, bevel=0.0))
for sx in (-1, 1):
    arch_cut(FZ, 0.52, 0.62, sx)
    arch_cut(RZ, 0.50, 0.50, sx)
# дверной проём и ступенчатый колодец (правый борт, −x)
for (z0, z1) in (DF,):
    cut(body, box(C, "cut", (0.3, DY1 - 0.36, z1 - z0), (-W, (DY1 + 0.36) / 2, (z0 + z1) / 2), WHITE, bevel=0.0))
    cut(body, box(C, "cut", (W + 0.1 - 0.63, 0.7, z1 - z0), (-(W + 0.1 + 0.63) / 2, 0.58, (z0 + z1) / 2), WHITE, bevel=0.0))
# окна
LEFT_WIN = [(2.48, 3.10, 1.42)]
n, a, b = 6, -3.08, 2.22
L = (b - a - (n - 1) * 0.1) / n
LEFT_WIN += [(a + i * (L + 0.1), a + i * (L + 0.1) + L, BELT) for i in range(n)]
n, a, b = 3, -3.08, DF[0] - 0.12          # за дверью — три окна
L = (b - a - (n - 1) * 0.1) / n
RIGHT_WIN = [(a + i * (L + 0.1), a + i * (L + 0.1) + L, BELT) for i in range(n)]
RIGHT_WIN += [(DF[1] + 0.12, 3.10, BELT)]  # перед дверью — одно большое окно до передней стойки (по фото)
for sx, wins in ((1, LEFT_WIN), (-1, RIGHT_WIN)):
    for (z0, z1, y0) in wins:
        cut(body, box(C, "cut", (0.3, WTOP - y0, z1 - z0), (sx * W, (WTOP + y0) / 2, (z0 + z1) / 2), WHITE, bevel=0.05, seg=3))
cut(body, ring_solid(C, "cut", [Z1 - 0.75, Z1 + 0.3], lambda z: rrect(WSW, 1.30, 2.62, 0.08, 0.08), WHITE))
cut(body, box(C, "cut", (1.56, 0.81, 0.3), (0, 1.955, Z0), WHITE, bevel=0.06, seg=3))
densify(body)

# остекление, уплотнители, форточки
for sx, wins in ((1, LEFT_WIN), (-1, RIGHT_WIN)):
    for (z0, z1, y0) in wins:
        zc = (z0 + z1) / 2
        box(C, "glass_side", (0.008, WTOP - y0 + 0.05, z1 - z0 + 0.05), (sx * (W - 0.022), (WTOP + y0) / 2, zc), GL, bevel=0.0)
        frame_rect(C, "body_window_seal", sx * (W + 0.003), y0, WTOP, z0, z1, RB)
        if y0 == BELT:
            box(C, "body_window_vent_bar", (0.014, 0.03, z1 - z0), (sx * (W - 0.011), 2.13, zc), BK, bevel=0.004)
            box(C, "body_window_vent_post", (0.014, 0.28, 0.025), (sx * (W - 0.011), 2.27, zc), BK, bevel=0.004)
        else:
            box(C, "body_window_slide_post", (0.014, WTOP - y0, 0.025), (sx * (W - 0.011), (WTOP + y0) / 2, zc), BK, bevel=0.004)
# лобовое стекло (две плоские половины) почти во всю ширину передка, как у ПАЗ-32053; стойки по краям узкие
nrm = Vector((0, math.sin(WS_A), math.cos(WS_A)))
yc = (1.30 + 2.62) / 2; Lw = (2.62 - 1.30) / math.cos(WS_A) + 0.06
for sx in (-1, 1):
    p = Vector((sx * WSW / 2, yc, ws_z(yc))) - nrm * 0.022
    box(C, "glass_windshield", (WSW + 0.02, Lw, 0.008), tuple(p), GL, rot=(-WS_A, 0, 0), bevel=0.0)
box(C, "body_windshield_post", (0.07, Lw - 0.04, 0.05), (0, yc, ws_z(yc) - 0.012), RB, rot=(-WS_A, 0, 0), bevel=0.01)
for (y, s) in ((1.30, 1), (2.62, 1)):
    box(C, "body_windshield_seal", (2 * WSW, 0.035, 0.012), (0, y, ws_z(y) + 0.002), RB, rot=(-WS_A, 0, 0), bevel=0.003)
for sx in (-1, 1):
    box(C, "body_windshield_seal", (0.035, Lw - 0.04, 0.012), (sx * WSW, yc, ws_z(yc) + 0.002), RB, rot=(-WS_A, 0, 0), bevel=0.003)
    # дворники
    tube(C, "body_wiper", [(sx * 0.40, 1.36, ws_z(1.36) + 0.02), (sx * 0.62, 2.12, ws_z(2.12) + 0.02)], 0.009, BK, seg=6)   # щётки в покое почти вертикально (по фото)
    cyl(C, "body_wiper_pivot", 0.02, 0.04, (sx * 0.40, 1.33, ws_z(1.33) + 0.0), BK, 'z', 10)
# маршрутоуказатель за верхом лобового стекла
box(C, "body_route_sign", (1.3, 0.2, 0.04), (0, 2.5, ws_z(2.5) - 0.07), BK, rot=(-WS_A, 0, 0), bevel=0.01)
box(C, "glass_rear", (1.6, 0.85, 0.008), (0, 1.955, Z0 + 0.022), GL, bevel=0.0)
frame_rect_z(C, "body_window_seal", Z0 - 0.003, -0.78, 0.78, 1.55, 2.36, RB)

# =============================== ПЕРЕДОК ===============================
def zf_surf(x):        # поверхность передка в плане на уровне низа
    ax = abs(x)
    return Z1 if ax <= W - RC else Z1 - RC + math.sqrt(max(0.0, RC * RC - (ax - (W - RC)) ** 2))
def bumper(name, y0, y1, front=True, depth=0.11):
    xs = [-1.2 + 2.4 * i / 24 for i in range(25)]
    if front:
        back = [(x, zf_surf(x) - 0.03) for x in xs]
        fr = [(x, zf_surf(x) + depth - (0.05 if abs(x) > 1.15 else 0.0)) for x in reversed(xs)]
    else:
        back = [(x, Z0 + (Z1 - zf_surf(x)) + 0.03) for x in xs]
        fr = [(x, Z0 + (Z1 - zf_surf(x)) - depth + (0.05 if abs(x) > 1.15 else 0.0)) for x in reversed(xs)]
    plan(C, name, back + fr, y0, y1, WHITE, bevel=0.025, seg=2)
bumper("body_bumper_front", 0.34, 0.66, True, depth=0.14)   # массивный белый бампер
bumper("body_bumper_rear", 0.44, 0.64, False)
for sx in (-1, 1):
    cyl(C, "lights_fog", 0.045, 0.03, (sx * 0.86, 0.50, zf_surf(0.86) + 0.141), LT, 'z', 16)
    cyl(C, "lights_fog_rim", 0.055, 0.02, (sx * 0.86, 0.50, zf_surf(0.86) + 0.136), CH, 'z', 16)
    box(C, "lights_marker_roof_front", (0.1, 0.05, 0.06), (sx * 0.6, 2.835, Z1 - 0.6), AM, bevel=0.012)
def mesh_panel(x0, x1, y0, y1, step=0.032):
    """Сетчатая панель решётки: тёмная подложка, рамка и частая сетка из прутков."""
    xc, yc, w, h = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    box(C, "body_grille", (w, h, 0.02), (xc, yc, Z1 + 0.004), M["grille"], bevel=0.004)
    frame_rect_z(C, "body_grille_frame", Z1 + 0.012, x0, x1, y0, y1, WHITE, w=0.022, t=0.012)
    n = int(h / step)
    for i in range(1, n + 1):
        box(C, "body_grille_mesh", (w - 0.02, 0.007, 0.008), (xc, y0 + i * h / (n + 1), Z1 + 0.016), MESH, bevel=0.0)
    n = int(w / step)
    for i in range(1, n + 1):
        box(C, "body_grille_mesh", (0.007, h - 0.02, 0.008), (x0 + i * w / (n + 1), yc, Z1 + 0.019), MESH, bevel=0.0)
# три панели решётки на уровне y ≈ 0,99 и малая над правой (по ходу) половиной
mesh_panel(-0.94, -0.36, 0.90, 1.07)
mesh_panel(-0.31, 0.37, 0.90, 1.07)
mesh_panel(0.42, 0.94, 0.90, 1.07)
mesh_panel(-0.82, -0.36, 1.10, 1.17, step=0.028)
frame_rect_z(C, "body_hood_seam", Z1 + 0.006, -0.355, 0.415, 0.875, 1.205, BK, w=0.01, t=0.006)   # контур откидной панели капота
box(C, "body_hood_handle", (0.16, 0.025, 0.03), (0.03, 1.135, Z1 + 0.015), BK, bevel=0.008)
cyl(C, "body_emblem", 0.042, 0.02, (0.03, 0.985, Z1 + 0.03), CH, 'z', 20)
cyl(C, "body_emblem_core", 0.03, 0.01, (0.03, 0.985, Z1 + 0.04), BK, 'z', 20)
# круглые фары под боковыми панелями: снаружи — указатель поворота, к центру — две фары
for sx in (-1, 1):
    for k, (xx, mt, r) in enumerate(((0.86, AM, 0.036), (0.75, LT, 0.042), (0.645, LT, 0.042))):
        cyl(C, "lights_head_rim", r + 0.012, 0.02, (sx * xx, 0.815, Z1 + 0.008), CH, 'z', 20)
        cyl(C, "lights_turn_front" if mt is AM else "lights_head", r, 0.02, (sx * xx, 0.815, Z1 + 0.016), mt, 'z', 20)
# сетчатая панель на правом борту под окном перед дверью (по фото)
SVX, SV = -(W + 0.004), (1.55, 2.25, 1.04, 1.38)
box(C, "body_grille", (0.02, SV[3] - SV[2], SV[1] - SV[0]), (SVX, (SV[2] + SV[3]) / 2, (SV[0] + SV[1]) / 2), M["grille"], bevel=0.004)
frame_rect(C, "body_grille_frame", SVX - 0.006, SV[2], SV[3], SV[0], SV[1], WHITE, w=0.022, t=0.012)
for i in range(1, 10):
    box(C, "body_grille_mesh", (0.008, 0.007, SV[1] - SV[0] - 0.02), (SVX - 0.01, SV[2] + i * (SV[3] - SV[2]) / 10, (SV[0] + SV[1]) / 2), MESH, bevel=0.0)
for i in range(1, 22):
    box(C, "body_grille_mesh", (0.008, SV[3] - SV[2] - 0.02, 0.007), (SVX - 0.013, (SV[2] + SV[3]) / 2, SV[0] + i * (SV[1] - SV[0]) / 22), MESH, bevel=0.0)
box(C, "body_plate_front", (0.52, 0.11, 0.01), (0, 0.50, Z1 + 0.145), M["white"], bevel=0.003)
for sx in (-1, 1):
    box(C, "body_tow_hook", (0.05, 0.08, 0.1), (sx * 0.35, 0.29, Z1 + 0.02), ST, bevel=0.01)
# зеркала-«уши» на кронштейнах над передними углами
for sx in (-1, 1):
    mirror_unit(C, (sx * (W - 0.01), 2.56, 2.98), [(sx * 1.40, 2.62, 3.22), (sx * 1.47, 2.3, 3.38), (sx * 1.47, 2.06, 3.38)], (sx * 1.45, 1.86, 3.38), BK, CH, size=(0.24, 0.46, 0.07))

# =============================== КОРМА, КРЫША, БОРТА ===============================
for sx in (-1, 1):
    box(C, "lights_tail_housing", (0.2, 0.5, 0.03), (sx * 0.8, 0.95, Z0 - 0.005), BK, bevel=0.01)
    for k, (yy, mt) in enumerate(((1.12, AM), (0.97, TL), (0.82, TL))):
        box(C, "lights_tail", (0.16, 0.12, 0.02), (sx * 0.8, yy, Z0 - 0.018), mt, bevel=0.008)
    box(C, "lights_reverse", (0.16, 0.05, 0.02), (sx * 0.8, 0.735, Z0 - 0.018), LT, bevel=0.006)
    box(C, "lights_marker_roof_rear", (0.1, 0.05, 0.06), (sx * 0.6, 2.835, Z0 + 0.3), TL, bevel=0.012)
    for z in (-0.4, -2.0, 1.0):
        box(C, "lights_side_marker", (0.02, 0.04, 0.08), (sx * (W + 0.006), 0.58, z), AM, bevel=0.006)
    box(C, "lights_turn_side", (0.02, 0.05, 0.1), (sx * (W + 0.006), 1.1, 2.3 if sx > 0 else 1.9), AM, bevel=0.008)
    # нижний молдинг (справа — с разрывом под дверь)
    for (za, zb) in (((-3.12, 3.1),) if sx > 0 else ((-3.12, DF[0] - 0.03), (DF[1] + 0.03, 3.1))):
        box(C, "body_rub_strip", (0.02, 0.05, zb - za), (sx * (W + 0.008), 1.0, (za + zb) / 2), BUMP, bevel=0.008)
box(C, "body_plate_rear", (0.52, 0.11, 0.01), (0, 0.74, Z0 - 0.004), M["white"], bevel=0.003)
for z in (1.0, -1.6):
    box(C, "body_roof_hatch", (0.62, 0.06, 0.62), (0, ROOF + 0.01, z), WHITE, bevel=0.02)
    box(C, "body_roof_hatch_rim", (0.68, 0.03, 0.68), (0, ROOF - 0.005, z), BK, bevel=0.01)
cyl(C, "body_antenna", 0.01, 0.4, (0.2, ROOF + 0.2, 2.2), BK, 'y', 8, 0.0)

# =============================== ХОДОВАЯ ===============================
UB = 0.66   # низ пола
for sx in (-1, 1):
    box(C, "frame_rail", (0.08, 0.14, 6.0), (sx * 0.45, UB - 0.06, -0.1), BK, bevel=0.01)
    # рессоры и серьги
    for (zc, ln) in ((FZ, 1.25), (RZ, 1.45)):
        box(C, "frame_spring", (0.075, 0.08, ln), (sx * 0.45, WY + 0.12, zc), ST, bevel=0.02)
        for dz in (-ln / 2, ln / 2):
            box(C, "frame_spring_hanger", (0.06, UB - 0.12 - WY - 0.12 + 0.02, 0.06), (sx * 0.45, (UB - 0.12 + WY + 0.12) / 2, zc + dz), BK, bevel=0.005)
    box(C, "frame_mudflap", (0.42, 0.36, 0.012), (sx * 0.85, UB - 0.17, RZ - 0.6), RB, bevel=0.0)
box(C, "frame_axle_front", (2 * 0.7, 0.12, 0.12), (0, WY, FZ), ST, bevel=0.02)
box(C, "frame_axle_rear", (2 * 0.52, 0.14, 0.14), (0, WY, RZ), ST, bevel=0.03)
sphere(C, "frame_axle_diff", 0.2, (0.1, WY, RZ), ST, scale=(0.9, 1.0, 1.1))
for sx in (-1, 1):
    cyl(C, "frame_hub_front", 0.12, 0.16, (sx * 0.76, WY, FZ), ST, 'x', 20)
    cyl(C, "frame_hub_rear", 0.13, 0.04, (sx * 0.54, WY, RZ), ST, 'x', 20)
box(C, "frame_engine_sump", (0.55, 0.2, 0.7), (0, UB - 0.1, 2.75), ST, bevel=0.04)
tube(C, "frame_driveshaft", [(0.1, UB - 0.18, 2.35), (0.1, WY + 0.06, RZ + 0.2)], 0.04, ST, seg=10)
tube(C, "frame_exhaust", [(-0.25, UB - 0.18, 2.4), (-0.25, UB - 0.18, -2.4), (-0.6, UB - 0.18, -2.75), (-0.9, 0.45, -2.95)], 0.04, ST, seg=10)
box(C, "frame_fuel_tank", (0.42, 0.26, 0.7), (0.82, UB - 0.12, 0.2), BK, bevel=0.05)
for z in (-0.05, 0.45):
    box(C, "frame_tank_strap", (0.44, 0.04, 0.04), (0.82, UB - 0.12, z), ST, bevel=0.004)

# =============================== САЛОН ===============================
WIN = W - T
for (x0, x1, z0, z1) in ((-WIN + 0.02, WIN - 0.02, Z0 + 0.09, DF[0]), (-0.63, WIN - 0.02, DF[0], DF[1]), (-WIN + 0.02, WIN - 0.02, DF[1], 2.98)):
    box(C, "body_floor_lino", (x1 - x0, 0.008, z1 - z0), ((x0 + x1) / 2, FLOOR + 0.004, (z0 + z1) / 2), LINO, bevel=0.0)
# ступени дверного колодца
for (z0, z1) in (DF,):
    zc, ln = (z0 + z1) / 2, z1 - z0 - 0.01
    box(C, "body_step_low", (0.6, 0.04, ln), (-0.94, 0.38, zc), STEP, bevel=0.005)
    box(C, "body_step_mid", (0.32, 0.31, ln), (-0.79, 0.515, zc), STEP, bevel=0.005)
    for zz in (z0 + 0.012, z1 - 0.012):
        box(C, "body_step_wall", (0.6, 0.56, 0.024), (-0.935, 0.64, zz), DASH, bevel=0.003)
# место водителя: панель, руль, сиденье, перегородка, кожух двигателя
profile(C, "cab_dashboard", [(2.98, 0.95), (3.39, 0.95), (3.39, 1.13), (3.27, 1.30), (2.98, 1.30)], 1.86, 0.05, DASH, bevel=0.02)
end = steering(C, (0.72, 1.62, 2.94), 0.6, DASH, column_len=0.42)
driver_seat(C, 0.72, FLOOR, 2.55, SEAT, ST)
box(C, "cab_partition", (0.78, 0.95, 0.03), (0.81, FLOOR + 0.475, 2.22), DASH, bevel=0.01)
# органы управления по руководству ПАЗ-32053 (рис. 2-1, 2-5): tools/blender/cab_int.py
from cab_int import paz_driver
paz_driver(C, M, DASH, ST, BK, FLOOR)
# сиденья 2+2
SW = 0.44
LX = [WIN - 0.03 - SW / 2, WIN - 0.03 - 1.5 * SW]
RX = [-x for x in LX]
LROWS = [1.95, 1.2, 0.45, -0.3, -1.05, -1.8, -2.55]
RROWS = [1.95, -0.3, -1.05, -1.8, -2.55]   # справа: ряд перед дверью и четыре за ней
for xs, rows, sx in ((LX, LROWS, 1), (RX, RROWS, -1)):
    for z in rows:
        seat_row(C, xs, FLOOR, z, SEAT, SL, wall_x=sx * WIN, leg_x=sx * (min(abs(x) for x in xs) - 0.17), handle_x=sx * min(abs(x) for x in xs))
SEATS = 2 * len(LROWS) + 2 * len(RROWS)
# поручни
RAIL_Y, CEIL = 2.5, ROOF - T
for sx in (-1, 1):
    tube(C, "rails_ceiling", [(sx * 0.26, RAIL_Y, 2.36), (sx * 0.26, RAIL_Y, -3.2)], 0.016, CH, seg=10)
    for z in (2.36, 1.2, 0.0, -1.2, -2.2, -3.2):
        tube(C, "rails_hanger", [(sx * 0.26, RAIL_Y, z), (sx * 0.26, CEIL + 0.015, z)], 0.012, CH, seg=8)
    rows = LROWS if sx > 0 else RROWS
    for z in rows[1::2]:
        tube(C, "rails_pole", [(sx * 0.26, FLOOR, z - 0.38), (sx * 0.26, RAIL_Y, z - 0.38)], 0.017, CH, seg=10)
        cyl(C, "rails_pole_foot", 0.035, 0.02, (sx * 0.26, FLOOR + 0.01, z - 0.38), CH, 'y', 12, 0.004)
for zp in (DF[0] - 0.07, DF[1] + 0.07):
    tube(C, "rails_door_pole", [(-0.58, FLOOR, zp), (-0.58, RAIL_Y - 0.1, zp), (-0.48, RAIL_Y, zp), (-0.26, RAIL_Y, zp)], 0.017, CH, seg=10)
    cyl(C, "rails_pole_foot", 0.035, 0.02, (-0.58, FLOOR + 0.01, zp), CH, 'y', 12, 0.004)
for sx in (-1, 1):
    box(C, "body_ceiling_lamp", (0.12, 0.015, 4.8), (sx * 0.75, CEIL - 0.0075, -0.4), M["white"], bevel=0.004)

# =============================== ДВЕРИ ===============================
def door(name, z0, z1):
    Dc = collection(name)
    g = 0.008
    za, zb = z0 + g, z1 - g
    zc, ln = (za + zb) / 2, zb - za
    x = -W + 0.015
    yb, ytp = DY0 + 0.005, DY1 - g
    for zz in (za + 0.025, zc, zb - 0.025):
        box(Dc, "door_stile", (0.04, ytp - yb, 0.05), (x, (yb + ytp) / 2, zz), WHITE, bevel=0.008)
    for yy in (yb + 0.03, 1.02, ytp - 0.03):
        box(Dc, "door_rail", (0.04, 0.06, ln - 0.02), (x, yy, zc), WHITE, bevel=0.008)
    box(Dc, "door_panel_low", (0.025, 1.0 - yb - 0.04, ln - 0.06), (x, (yb + 1.0) / 2 + 0.005, zc), WHITE, bevel=0.005)
    for s in (-1, 1):
        box(Dc, "glass_door", (0.008, ytp - 0.06 - 1.05 + 0.02, ln / 2 - 0.06), (x, (ytp - 0.06 + 1.05) / 2, zc + s * ln / 4), GL, bevel=0.0)
    box(Dc, "door_seal_center", (0.046, ytp - yb, 0.016), (x, (yb + ytp) / 2, zc), RB, bevel=0.004)
    box(Dc, "door_seal_edge", (0.046, ytp - yb, 0.012), (x, (yb + ytp) / 2, zb - 0.006), RB, bevel=0.004)
    for s in (-1, 1):
        tube(Dc, "door_grab", [(x + 0.03, 1.2, zc + s * ln / 4 - 0.1), (x + 0.06, 1.2, zc + s * ln / 4 - 0.1), (x + 0.06, 1.75, zc + s * ln / 4 - 0.1), (x + 0.03, 1.75, zc + s * ln / 4 - 0.1)], 0.012, CH, seg=8)
    return Dc, (-W, DY0, z1 - 0.005)
DFc, HF = door("paz_door_front", *DF)

# =============================== КОЛЕСО ===============================
DISC = mat("paint_disc_grey", (0.32, 0.33, 0.34), 0.4, 0.4)
Wc = collection("paz_wheel")
wheel(Wc, "wheel", R, TW, RR, DISC, RB, ST, kind="road", nut_n=10, disc_holes=6)

wl = []
WHEELS = [(WXF, FZ, 0.0), (-WXF, FZ, math.pi), (WXO, RZ, 0.0), (-WXO, RZ, math.pi), (WXI, RZ, math.pi), (-WXI, RZ, 0.0)]
for (x, z, ry) in WHEELS:
    wl.append(place(Wc, (x, WY, z), ry))
for o in Wc.objects: o.hide_render = True
AO = int(os.environ.get("AO_SAMPLES", "16"))
bake_all([C, DFc], wl[0], AO, dirt=(1.2, 0.25))
for o in Wc.objects: o.hide_render = False

for Dc, H in ((DFc, HF),): shift(Dc, H, -1)
export_glb(C, os.path.join(GAME, "paz_body.glb"))
export_glb(DFc, os.path.join(GAME, "paz_door_front.glb"))
export_glb(Wc, os.path.join(GAME, "paz_wheel.glb"))
for Dc, H in ((DFc, HF),): shift(Dc, H, 1)
print("EXPORT OK", GAME, "seats", SEATS, "hinge", HF)

if os.environ.get("PREVIEW", "1") == "1":
    for o in Wc.objects: o.hide_render = True
    s = int(os.environ.get("PREVIEW_SAMPLES", "24"))
    preview(os.path.join(OUT, "paz_front_right.png"), (0, 1.4, 0.3), (-7.5, 2.6, 9.0), samples=s)
    preview(os.path.join(OUT, "paz_rear_left.png"), (0, 1.4, -0.3), (7.5, 3.2, -9.0), samples=s)
    preview(os.path.join(OUT, "paz_front.png"), (0, 1.45, 0.0), (1.5, 1.8, 11.0), samples=s)
    preview(os.path.join(OUT, "paz_ortho_side.png"), (0, 1.5, 0.0), (-60.0, 1.5, 0.0), samples=10, ortho=7.8, res=(1600, 800))
    preview(os.path.join(OUT, "paz_interior.png"), (0.0, 1.3, 2.5), (0.15, 1.75, -3.1), samples=s)
    ld = bpy.data.lights.new("drvlight", 'POINT'); ld.energy = 80.0; lo_ = bpy.data.objects.new("drvlight", ld); lo_.location = B(0.6, 2.3, 2.6)
    bpy.context.scene.collection.objects.link(lo_)
    preview(os.path.join(OUT, "paz_driver.png"), (0.75, 1.12, 3.0), (0.33, 1.9, 2.42), samples=s)      # как рис. 2-1 руководства
    preview(os.path.join(OUT, "paz_panel.png"), (0.7, 1.14, 2.98), (0.72, 1.52, 2.72), samples=s)      # щиток приборов (рис. 2-5)
    print("PREVIEW OK")
