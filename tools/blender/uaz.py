"""УАЗ «Фермер» (УАЗ-39094) — бортовой грузовичок с двухрядной кабиной-«буханкой» (Blender bpy).
Запуск:  python tools/blender/uaz.py -- <папка_превью>
Выход (game/assets/models/uaz/): uaz_body.glb, uaz_wheel.glb.
Система координат Godot: x — левый борт, y — вверх, z — вперёд, y = 0 — грунт.

Размеры (справочные данные УАЗ-39094 + фото docs/reference/uaz_farmer_1..4):
  длина 5,1 м, ширина 1,96 (по кабине и платформе, без зеркал), высота по крыше кабины 2,10
  база 2550: передний мост z = +1,60, задний z = −0,95; колея 1445 (x = ±0,72)
  шины 225/75R16: R = 0,372, ширина 0,225, обод 16" (R 0,203)
  кабина z −0,05…+2,45 (нос), низ порога 0,55, линия окон 1,32, крыша 2,08 (+купол)
  бортовая платформа z −2,55…−0,15, пол 0,90, борта высотой 0,36
Цвет — серо-зелёный (sRGB ≈ 170,180,175), борта темнее, бампер чёрный, диски серые."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *
import bpy, bmesh
from mathutils import Matrix, Vector

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/uaz'
GAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "game", "assets", "models", "uaz")
os.makedirs(OUT, exist_ok=True); os.makedirs(GAME, exist_ok=True)

R, TW, WY, WX = 0.372, 0.225, 0.36, 0.72
FZ, RZ = 1.60, -0.95
ZB, ZF = -0.05, 2.45            # кабина: задняя стенка, нос
W0, TH = 0.97, 0.11             # полуширина кабины, завал боковин выше линии окон
YB, BELT, ROOF = 0.55, 1.32, 2.08
RP = 0.38                       # радиус скругления носа в плане
BED0, BED1, FLOOR = -2.55, -0.15, 0.90
BW = 0.98
FR_X, FR_Y0, FR_Y1 = 0.42, 0.50, 0.62

reset()
M = std_mats()
PAINT = mat("paint_uaz_grey", (0.40, 0.46, 0.43), 0.38, clearcoat=0.3)
BORT = mat("paint_bort_green", (0.24, 0.30, 0.25), 0.5)
DISC = mat("paint_disc_grey", (0.5, 0.52, 0.53), 0.4, 0.3)
BK, ST, SL, CH, RB, GL = M["black"], M["steel"], M["steel_light"], M["chrome"], M["rubber"], M["glass"]
LT, TL, AM = M["light"], M["tail"], M["amber"]

def lerp_tab(tab, z):
    if z <= tab[0][0]: return tab[0][1]
    for (z0, v0), (z1, v1) in zip(tab[:-1], tab[1:]):
        if z <= z1: return v0 + (v1 - v0) * (z - z0) / (z1 - z0)
    return tab[-1][1]
YT = [(ZB, 2.0), (ZB + 0.03, 2.05), (ZB + 0.09, ROOF), (1.90, ROOF), (1.97, 2.055), (2.03, 1.99), (2.34, 1.36), (2.41, 1.27), (ZF, 1.17)]
YBT = [(ZB, YB), (2.36, YB), (2.42, 0.58), (ZF, 0.64)]
RT = [(ZB, 0.2), (1.85, 0.2), (2.05, 0.11), (ZF, 0.09)]
def w_of(z):
    c = ZF - RP
    return W0 if z <= c else W0 - RP + math.sqrt(max(0.0, RP * RP - (z - c) ** 2))
def sec_params(z):
    w = w_of(z); yt = lerp_tab(YT, z); yb = lerp_tab(YBT, z); rt = lerp_tab(RT, z)
    belt = min(BELT, yt - rt - 0.03)
    wt = w - TH * (yt - rt - belt) / (ROOF - 0.2 - BELT)
    return w, wt, yt, yb, rt, belt
def section(z):
    """Замкнутое сечение кабины (x, y): канал снизу под раму, завал боковин, скругления крыши."""
    w, wt, yt, yb, rt, belt = sec_params(z)
    rb, ych = 0.06, 0.68
    half = [(0.0, ych), (0.5, ych), (0.56, yb)]
    for i in range(5):
        a = math.radians(-90 + 90 * i / 4); half.append((w - rb + rb * math.cos(a), yb + rb + rb * math.sin(a)))
    half.append((w, belt))
    for i in range(7):
        a = math.radians(90 * i / 6); half.append((wt - rt + rt * math.cos(a), yt - rt + rt * math.sin(a)))
    half += [((wt - rt) * 0.5, yt + 0.012), (0.0, yt + 0.016)]
    left = [(-x, y) for (x, y) in reversed(half[1:-1])]
    return half + left
ZS = [ZB, ZB + 0.03, ZB + 0.09, 0.5, 1.0, 1.5, 1.85, 1.92, 1.97, 2.0] + [2.03 + 0.42 * i / 14 for i in range(15)]

def SH(z, y):
    """Завал передка назад: нос «буханки» наклонён (z смещается назад с высотой)."""
    r = min(1.0, max(0.0, (z - 2.0) / (ZF - 2.0)))
    return z - r * max(0.0, y - 0.62) * 0.15
RAKE = math.atan(0.15)

C = collection("uaz_body")
def closed_loft(coll, name, zs, secf, material):
    bm = bmesh.new()
    rows = [[bm.verts.new(B(x, y, SH(z, y))) for (x, y) in secf(z)] for z in zs]
    n = len(rows[0])
    for a, b in zip(rows[:-1], rows[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(rows[0]); bm.faces.new(list(reversed(rows[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    return ob

cab = closed_loft(C, "cab_shell", ZS, section, PAINT)
cab.data.materials.append(PAINT); C.objects.link(cab)
for sx in (-1, 1):   # ниши передних колёс
    cut(cab, cyl(C, "cut", 0.465, 0.6, (sx * 0.80, WY, FZ), PAINT, 'x', 40, 0.0))
bpy.context.view_layer.objects.active = cab; cab.select_set(True)
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32)); cab.select_set(False)
# салон: оболочка полая (пол 0,72), окна прорезаны — внутри салон по фото «За рулём» (tools/blender/cab_int.py)
CAB_FLR = 0.72
cut(cab, box(C, "tmp", (2 * (W0 - 0.07), 1.98 - CAB_FLR, 2.02 - ZB - 0.06), (0, (1.98 + CAB_FLR) / 2, (ZB + 2.02) / 2 + 0.01), PAINT, bevel=0))
cut(cab, box(C, "tmp", (2 * (W0 - 0.2), 0.5, 0.36), (0, 1.0, 2.2), PAINT, bevel=0))                 # ниша под панелью в носу
_w, _wt, _yt, _yb, _rt, _belt = sec_params(1.0)
_phi = math.atan2(_w - _wt, _yt - _rt - _belt); _ya, _yb2 = _belt + 0.06, _yt - _rt - 0.02
_yc = (_ya + _yb2) / 2; _hg = (_yb2 - _ya) / math.cos(_phi); _xc = _w - (_yc - _belt) * math.tan(_phi)
for _sx in (-1, 1):
    for (_z0, _z1) in ((1.32, 1.90), (0.47, 0.82), (0.84, 1.16)):
        cut(cab, box(C, "tmp", (0.3, _hg, _z1 - _z0), (_sx * _xc, _yc, (_z0 + _z1) / 2), PAINT, rot=(0, 0, _sx * _phi), bevel=0))
cut(cab, box(C, "tmp", (1.42, 0.24, 0.62), (0, 1.66, 2.12), PAINT, rot=(1.12, 0, 0), bevel=0))         # проём лобового стекла
from cab_int import uaz_farmer_interior
SEAT_PT = uaz_farmer_interior(C, M, W0, CAB_FLR, BK)

def side_pt(z, y, off=0.004):
    """Точка на боковине кабины (x>0) на высоте y."""
    w, wt, yt, yb, rt, belt = sec_params(z)
    if y <= belt: return (w + off, y, z)
    if y <= yt - rt: return (w + (wt - w) * (y - belt) / (yt - rt - belt) + off, y, z)
    a = math.asin(min(1.0, (y - yt + rt) / rt)); return (wt - rt + rt * math.cos(a) + off, y, z)

# арки: отбортовка
for sx in (-1, 1):
    a0 = math.degrees(math.asin((YB + 0.02 - WY) / 0.465))
    pts = [(sx * (W0 - 0.01), WY + 0.475 * math.sin(math.radians(a)), FZ + 0.475 * math.cos(math.radians(a))) for a in [a0 + (180 - 2 * a0) * i / 20 for i in range(21)]]
    tube(C, "cab_arch_lip", pts, 0.022, PAINT, seg=8)
    box(C, "cab_wheelhouse", (0.03, 0.5, 0.95), (sx * 0.51, 0.72, FZ), BK, bevel=0.0)

# швы дверей, ручки, петли
def seam(z, y0, y1, sx):
    ys = [y0 + (y1 - y0) * i / 10 for i in range(11)]
    pts = [side_pt(z, y, 0.003) for y in ys]
    tube(C, "cab_door_seam", [(sx * p[0], p[1], p[2]) for p in pts], 0.005, BK, seg=6)
for sx in (-1, 1):
    seam(1.98, 0.88, 1.98, sx); seam(1.26, 0.6, 1.98, sx); seam(1.22, 0.6, 1.98, sx); seam(0.40, 0.6, 1.98, sx)
    tube(C, "cab_door_seam", [(sx * (W0 + 0.003), 0.88, 1.98), (sx * (W0 + 0.003), 0.88, 1.26)], 0.005, BK, seg=6)
    tube(C, "cab_door_seam", [(sx * (W0 + 0.003), 0.6, 1.22), (sx * (W0 + 0.003), 0.6, 0.40)], 0.005, BK, seg=6)
    for (hz, hy) in ((1.34, 1.26), (0.48, 1.26)):
        box(C, "cab_door_handle", (0.04, 0.05, 0.15), (sx * (W0 + 0.015), hy, hz), BK, bevel=0.012)
    for (hz, hy) in ((1.94, 1.05), (1.94, 1.55), (1.17, 0.9), (1.17, 1.55)):
        box(C, "cab_door_hinge", (0.03, 0.08, 0.1), (sx * (W0 + 0.012), hy, hz), BK, bevel=0.01)
    # водосток вдоль крыши
    gut = []
    for z in [0.0 + 1.92 * i / 12 for i in range(13)]:
        w, wt, yt, yb, rt, belt = sec_params(z)
        gut.append((sx * (wt - rt + rt * math.cos(math.radians(40)) + 0.008), yt - rt + rt * math.sin(math.radians(40)) + 0.008, z))
    tube(C, "cab_gutter", gut, 0.012, PAINT, seg=6)
    # боковые стёкла (по завалу боковины) с резиновыми рамками
    w, wt, yt, yb, rt, belt = sec_params(1.0)
    phi = math.atan2(w - wt, yt - rt - belt)
    ya, yb2 = belt + 0.06, yt - rt - 0.02
    yc = (ya + yb2) / 2; hgt = (yb2 - ya) / math.cos(phi)
    xc = w - (yc - belt) * math.tan(phi)
    for (z0, z1) in ((1.32, 1.90), (0.47, 0.82), (0.84, 1.16)):
        box(C, "cab_window_frame", (0.012, hgt + 0.05, z1 - z0 + 0.05), (sx * (xc + 0.002), yc, (z0 + z1) / 2), BK, rot=(0, 0, sx * phi), bevel=0.012)
        box(C, "cab_glass_side", (0.012, hgt, z1 - z0), (sx * (xc + 0.007), yc, (z0 + z1) / 2), GL, rot=(0, 0, sx * phi), bevel=0.006)
    # зеркала
    p0 = side_pt(1.95, 1.42)
    tube(C, "cab_mirror_arm", [(sx * p0[0], p0[1], p0[2]), (sx * (W0 + 0.2), 1.5, 1.98), (sx * (W0 + 0.2), 1.62, 1.98)], 0.012, BK)
    box(C, "cab_mirror", (0.05, 0.26, 0.17), (sx * (W0 + 0.22), 1.72, 1.98), BK, bevel=0.02)
    box(C, "cab_mirror_glass", (0.01, 0.22, 0.13), (sx * (W0 + 0.22), 1.72, 1.98 - 0.0), CH, bevel=0.004)
    # габарит на крыше у средней стойки
    gp = side_pt(1.24, 1.98, 0.0)
    box(C, "lights_cab_marker", (0.04, 0.06, 0.06), (sx * (gp[0] + 0.01), gp[1], gp[2]), AM, bevel=0.012)
# лючок бензобака
cyl(C, "cab_fuel_cap", 0.06, 0.02, (-(W0 + 0.004), 0.85, 0.2), PAINT, 'x', 16, 0.004)

# лобовое стекло (две половины) по верхней поверхности сечения
def wind_rows(sgn):
    rows = []
    for z in [2.05 + (2.32 - 2.05) * i / 6 for i in range(7)]:
        w, wt, yt, yb, rt, belt = sec_params(z)
        hx = wt - rt - 0.02
        rows.append([(sgn * (0.025 + (hx - 0.025) * j / 4), yt + 0.006, SH(z, yt)) for j in range(5)])
    return rows
for sg in (-1, 1):
    loft(C, "cab_glass_windshield", wind_rows(sg), GL, thickness=0.01, smooth=60)
# козырёк над лобовым, стеклоочистители
w, wt, yt, yb, rt, belt = sec_params(1.98)
box(C, "cab_visor", (2 * (wt - 0.04), 0.025, 0.12), (0, yt + 0.025, 1.99), PAINT, bevel=0.01)
for sx in (-1, 1):
    zz0, zz1 = 2.31, 2.12
    tube(C, "cab_wiper", [(sx * 0.12, lerp_tab(YT, zz0) + 0.02, SH(zz0, lerp_tab(YT, zz0))), (sx * 0.55, lerp_tab(YT, zz1) + 0.02, SH(zz1, lerp_tab(YT, zz1)))], 0.007, BK, seg=6)

# нос: фары, поворотники, решётка, лючок радиатора
def nose_z(x):
    c = W0 - RP
    return ZF if abs(x) <= c else ZF - RP + math.sqrt(max(0.0, RP * RP - (abs(x) - c) ** 2))
for sx in (-1, 1):
    zf = nose_z(0.62)
    cyl(C, "lights_head_bezel", 0.105, 0.06, (sx * 0.62, 1.0, SH(zf, 1.0)), CH, 'z', 28, 0.01, rot=(-RAKE, 0, 0))
    cyl(C, "lights_head", 0.088, 0.03, (sx * 0.62, 1.0, SH(zf, 1.0) + 0.025), LT, 'z', 28, rot=(-RAKE, 0, 0))
    zt = nose_z(0.64)
    cyl(C, "lights_turn", 0.05, 0.05, (sx * 0.64, 0.79, SH(zt, 0.79)), CH, 'z', 20, 0.006)
    cyl(C, "lights_turn_lens", 0.04, 0.02, (sx * 0.64, 0.79, SH(zt, 0.79) + 0.02), AM, 'z', 20)
    cyl(C, "lights_fog", 0.035, 0.03, (sx * 0.75, 0.66, SH(nose_z(0.75), 0.66)), LT, 'z', 16)
box(C, "cab_grille_frame", (0.84, 0.36, 0.02), (0, 0.79, SH(ZF, 0.79) + 0.004), BK, bevel=0.008, taper=(1.12, 1.0), rot=(-RAKE, 0, 0))
box(C, "cab_grille_mesh", (0.76, 0.3, 0.02), (0, 0.79, SH(ZF, 0.79) + 0.01), M["grille"], bevel=0.0, taper=(1.12, 1.0), rot=(-RAKE, 0, 0))
box(C, "cab_radiator_flap", (0.5, 0.13, 0.02), (0, 1.1, SH(ZF, 1.1) - 0.005), PAINT, bevel=0.01, rot=(-RAKE, 0, 0))
box(C, "cab_radiator_flap_gap", (0.52, 0.006, 0.02), (0, 1.03, SH(ZF, 1.03)), BK, bevel=0.0, rot=(-RAKE, 0, 0))
box(C, "cab_emblem", (0.12, 0.03, 0.015), (0, 1.19, SH(ZF, 1.19) - 0.005), CH, bevel=0.006)
# задняя стенка: окно
box(C, "cab_window_frame", (0.9, 0.36, 0.012), (0, 1.66, ZB - 0.002), BK, bevel=0.01)
box(C, "cab_glass_rear", (0.84, 0.3, 0.012), (0, 1.66, ZB - 0.007), GL, bevel=0.006)

# =============================== РАМА, МОСТЫ, ПОДВЕСКА ===============================
for sx in (-1, 1):
    box(C, "frame_rail", (0.06, FR_Y1 - FR_Y0, 2.42 - BED0 - 0.05), (sx * FR_X, (FR_Y0 + FR_Y1) / 2, (2.42 + BED0 + 0.05) / 2), BK, bevel=0.008)
for z in (2.35, 1.0, -0.2, -1.6, -2.45):
    box(C, "frame_cross", (2 * FR_X, 0.08, 0.06), (0, (FR_Y0 + FR_Y1) / 2, z), BK, bevel=0.008)
for z, L in ((FZ, 1.1), (RZ, 1.3)):
    box(C, "axle_beam", (1.18, 0.1, 0.1), (0, WY, z), ST, bevel=0.02)
    sphere(C, "axle_diff", 0.14, (-0.08 if z == FZ else 0.0, WY, z), ST, scale=(0.9, 1.0, 1.1))
    for sx in (-1, 1):
        cyl(C, "axle_hub", 0.1, 0.1, (sx * 0.56, WY, z), ST, 'x', 18, 0.01)
        box(C, "frame_spring", (0.055, 0.06, L), (sx * FR_X, 0.455, z), ST, bevel=0.012)
        for dz in (-L / 2, L / 2):
            box(C, "frame_spring_eye", (0.06, 0.06, 0.06), (sx * FR_X, 0.47, z + dz), BK, bevel=0.01)
        tube(C, "frame_shock", [(sx * (FR_X + 0.07), WY + 0.04, z - 0.12), (sx * (FR_X + 0.05), FR_Y0 + 0.02, z - 0.3)], 0.022, BK, seg=8)
        box(C, "frame_shock_mount", (0.07, 0.05, 0.05), (sx * (FR_X + 0.035), FR_Y0 + 0.02, z - 0.3), BK, bevel=0.005)
tube(C, "frame_driveshaft", [(-0.08, WY + 0.04, FZ - 0.15), (0.0, 0.47, 1.0)], 0.03, ST)
tube(C, "frame_driveshaft", [(0.0, 0.47, 0.6), (0.0, WY + 0.04, RZ + 0.15)], 0.03, ST)
box(C, "frame_transfer_case", (0.26, 0.2, 0.32), (0.0, 0.5, 0.8), ST, bevel=0.02)
# бак и глушитель
box(C, "frame_fuel_tank", (0.4, 0.28, 0.36), (0.68, 0.6, -0.31), BK, bevel=0.04)
box(C, "frame_tank_strap", (0.06, 0.04, 0.36), (FR_X + 0.06, 0.6, -0.31), BK, bevel=0.005)
cyl(C, "frame_muffler", 0.09, 0.55, (-0.62, 0.45, 0.35), ST, 'z', 18)
for z in (0.15, 0.55):
    box(C, "frame_muffler_hanger", (0.03, 0.06, 0.03), (-0.62, 0.55, z), BK, bevel=0.0)
tube(C, "frame_exhaust", [(-0.62, 0.45, 0.07), (-0.62, 0.42, -0.35), (-0.7, 0.4, -0.55)], 0.025, ST)
box(C, "frame_exhaust_hanger", (0.03, 0.1, 0.03), (-0.62, 0.47, -0.3), BK, bevel=0.0)
box(C, "frame_exhaust_hanger_arm", (0.2, 0.03, 0.03), (-0.53, 0.52, -0.3), BK, bevel=0.0)
# бампер
box(C, "frame_bumper", (1.94, 0.15, 0.12), (0, 0.5, ZF + 0.08), BK, bevel=0.03)
for sx in (-1, 1):
    box(C, "frame_bumper_guard", (0.1, 0.22, 0.06), (sx * 0.5, 0.52, ZF + 0.15), RB, bevel=0.02)
    box(C, "frame_bumper_bracket", (0.06, 0.08, 0.1), (sx * FR_X, 0.53, ZF), BK, bevel=0.005)
box(C, "frame_plate", (0.52, 0.11, 0.01), (0, 0.5, ZF + 0.145), M["white"], bevel=0.003)

# =============================== ПЛАТФОРМА ===============================
for sx in (-1, 1):
    box(C, "body_subframe", (0.08, 0.2, BED1 - BED0 - 0.05), (sx * FR_X, FR_Y1 + 0.1, (BED0 + BED1) / 2), BORT, bevel=0.008)
for z in [BED0 + 0.1 + i * (BED1 - BED0 - 0.2) / 5 for i in range(6)]:
    box(C, "body_crossbeam", (2 * BW - 0.06, 0.06, 0.06), (0, FLOOR - 0.09, z), BORT, bevel=0.006)
box(C, "body_floor", (2 * BW, 0.06, BED1 - BED0), (0, FLOOR - 0.03, (BED0 + BED1) / 2), BORT, bevel=0.01)
BH = 0.36
def bort(name, size, pos, along_x):
    box(C, name, size, pos, BORT, bevel=0.01)
    L = size[0] if along_x else size[2]
    for dy in (-0.09, 0.09):   # штампованные рёбра
        sz = (L - 0.08, 0.035, 0.012) if along_x else (0.012, 0.035, L - 0.08)
        off = (0, dy, (0.026 if pos[2] > 0 else -0.026) if along_x else 0)
        if along_x: p = (pos[0], pos[1] + dy, pos[2] + (size[2] / 2 + 0.004) * (1 if name.endswith("front") else -1))
        else: p = (pos[0] + (size[0] / 2 + 0.004) * (1 if pos[0] > 0 else -1), pos[1] + dy, pos[2])
        box(C, name + "_rib", sz, p, BORT, bevel=0.005)
for sx in (-1, 1):
    bort("body_bort_side", (0.04, BH, BED1 - BED0), (sx * (BW - 0.02), FLOOR + BH / 2, (BED0 + BED1) / 2), False)
    for z in (BED0 + 0.03, (BED0 + BED1) / 2, BED1 - 0.03):
        box(C, "body_stake", (0.05, BH + 0.08, 0.06), (sx * (BW + 0.01), FLOOR + BH / 2 - 0.04, z), BORT, bevel=0.01)
    for z in (BED0 + 0.4, BED0 + 1.2, BED1 - 0.6):
        box(C, "body_rope_hook", (0.03, 0.02, 0.05), (sx * (BW + 0.026), FLOOR + BH - 0.05, z), ST, bevel=0.005)
    box(C, "body_reflector", (0.03, 0.05, 0.05), (sx * (BW + 0.03), FLOOR + 0.05, BED0 + 0.15), TL, bevel=0.01)
bort("body_bort_front", (2 * BW - 0.08, BH, 0.04), (0, FLOOR + BH / 2, BED1 - 0.02), True)
bort("body_bort_rear", (2 * BW - 0.08, BH, 0.04), (0, FLOOR + BH / 2, BED0 + 0.02), True)
for sx in (-1, 1):
    for xx in (0.35, 0.75):
        cyl(C, "body_bort_hinge", 0.02, 0.1, (sx * xx, FLOOR + 0.015, BED0 + 0.0), ST, 'x', 10, 0.004)
    box(C, "body_bort_latch", (0.04, 0.08, 0.05), (sx * (BW - 0.06), FLOOR + BH - 0.06, BED0 - 0.02), ST, bevel=0.008)
# задние фонари, брызговики, запаска
for sx in (-1, 1):
    box(C, "lights_tail_housing", (0.26, 0.12, 0.08), (sx * 0.72, FLOOR - 0.12, BED0 + 0.08), BK, bevel=0.01)
    box(C, "lights_tail", (0.1, 0.07, 0.02), (sx * 0.78, FLOOR - 0.12, BED0 + 0.035), TL, bevel=0.005)
    box(C, "lights_tail_amber", (0.08, 0.07, 0.02), (sx * 0.66, FLOOR - 0.12, BED0 + 0.035), AM, bevel=0.005)
    box(C, "frame_mudflap", (0.26, 0.6, 0.012), (sx * WX, FLOOR - 0.06 - 0.3, RZ - 0.5), RB, bevel=0.0)
    box(C, "frame_mudflap_arm", (0.06, 0.04, 0.12), (sx * WX, FLOOR - 0.08, RZ - 0.5), BK, bevel=0.0)
SPZ, SPY = -1.98, 0.4
sp_pts = []
rc, hh, hw = (R - 0.01 + 0.203) / 2, (R - 0.01 - 0.203) / 2, TW / 2
for i in range(25):
    t = -0.88 * math.pi + 1.76 * math.pi * i / 24
    sp_pts.append((rc + hh * (abs(math.cos(t)) ** 0.4) * (1 if math.cos(t) >= 0 else -1), hw * (abs(math.sin(t)) ** 0.4) * (1 if math.sin(t) >= 0 else -1)))
revolve(C, "body_spare_tire", [(0.203, -hw * 0.7)] + sp_pts + [(0.203, hw * 0.7)], (0, SPY, SPZ), RB, seg=40, rot=(0, 0, math.pi / 2))
revolve(C, "body_spare_disc", [(0.205, -0.09), (0.205, 0.09), (0.0, 0.07)], (0, SPY, SPZ), DISC, seg=32, rot=(0, 0, math.pi / 2))
box(C, "body_spare_carrier", (2 * FR_X + 0.06, 0.04, 0.06), (0, SPY - 0.13, SPZ), BK, bevel=0.005)
for sx in (-1, 1):
    box(C, "body_spare_hanger", (0.04, FR_Y0 - SPY + 0.15, 0.04), (sx * (FR_X + 0.0), (FR_Y0 + SPY - 0.15) / 2, SPZ), BK, bevel=0.0)

# =============================== КОЛЕСО ===============================
Wc = collection("uaz_wheel")
RO, RR = R - 0.013, 0.203
rc, hh, hw = (RO + RR) / 2, (RO - RR) / 2, TW / 2
pts = [(RR, -hw * 0.75)]
for i in range(33):
    t = -0.88 * math.pi + 1.76 * math.pi * i / 32
    pts.append((rc + hh * (abs(math.cos(t)) ** 0.35) * (1 if math.cos(t) >= 0 else -1), hw * (abs(math.sin(t)) ** 0.35) * (1 if math.sin(t) >= 0 else -1)))
pts.append((RR, hw * 0.75))
revolve(Wc, "wheel_tire", pts, (0, 0, 0), RB, seg=64, smooth=50)
n = 30
for i in range(n):
    for sd in (-1, 1):
        a = 2 * math.pi * (i + (0.5 if sd > 0 else 0)) / n
        box(Wc, "wheel_tread_block", (TW * 0.4, 0.022, 0.055), (sd * TW * 0.24, math.cos(a) * (R - 0.011), math.sin(a) * (R - 0.011)), RB, rot=(a, 0, 0), local_ry=sd * 0.25, bevel=0.006)
    a = 2 * math.pi * i / n
    box(Wc, "wheel_tread_center", (TW * 0.16, 0.02, 0.035), (0, math.cos(a) * (R - 0.012), math.sin(a) * (R - 0.012)), RB, rot=(a, 0, 0), bevel=0.005)
revolve(Wc, "wheel_rim", [(RR - 0.015, -TW * 0.44), (RR + 0.018, -TW * 0.43), (RR + 0.018, -TW * 0.39), (RR - 0.008, -TW * 0.36),
                         (RR - 0.008, TW * 0.36), (RR + 0.018, TW * 0.39), (RR + 0.018, TW * 0.43), (RR - 0.015, TW * 0.44)], (0, 0, 0), DISC, seg=64, smooth=40)
revolve(Wc, "wheel_disc", [(RR - 0.008, TW * 0.2), (RR - 0.03, TW * 0.12), (0.15, TW * 0.08), (0.12, TW * 0.22), (0.085, TW * 0.26), (0.0, TW * 0.26)], (0, 0, 0), DISC, seg=64, smooth=35)
for i in range(6):
    a = 2 * math.pi * (i + 0.5) / 6
    cyl(Wc, "wheel_disc_hole", 0.024, 0.02, (TW * 0.1, math.cos(a) * 0.165, math.sin(a) * 0.165), M["grille"], 'x', 14, 0.003)
for i in range(5):
    a = 2 * math.pi * i / 5
    cyl(Wc, "wheel_nut", 0.011, 0.03, (TW * 0.27, math.cos(a) * 0.07, math.sin(a) * 0.07), ST, 'x', 6, 0.002)
cyl(Wc, "wheel_hubcap", 0.045, 0.05, (TW * 0.27, 0, 0), SL, 'x', 20, 0.01)

# ---- сборка для запекания и превью ----
def place(src, pos, rot_y=0.0):
    out = []
    for o in src.objects:
        d = o.copy(); d.data = o.data
        d.matrix_world = Matrix.Translation(B(*pos)) @ Matrix.Rotation(rot_y, 4, 'Z') @ o.matrix_world
        bpy.context.scene.collection.objects.link(d); out.append(d)
    return out
wl = []
for sx in (-1, 1):
    for z in (FZ, RZ):
        wl.append(place(Wc, (sx * WX, WY, z), 0.0 if sx > 0 else math.pi))
for o in Wc.objects: o.hide_render = True
AO = int(os.environ.get("AO_SAMPLES", "16"))
bake_ao_and_dirt(C, samples=AO, dirt_height=1.0, dirt_amount=0.3)
bake_ao_and_dirt(None, samples=AO, dirt_height=1.0, dirt_amount=0.35, objs=wl[2])
for o in Wc.objects: o.hide_render = False
export_glb(C, os.path.join(GAME, "uaz_body.glb"))
export_glb(Wc, os.path.join(GAME, "uaz_wheel.glb"))
print("EXPORT OK", GAME)

if os.environ.get("PREVIEW", "1") == "1":
    for o in Wc.objects: o.hide_render = True
    s = int(os.environ.get("PREVIEW_SAMPLES", "24"))
    ld = bpy.data.lights.new("cablight", 'POINT'); ld.energy = 60.0; lo_ = bpy.data.objects.new("cablight", ld); lo_.location = B(0.0, 1.8, 1.2)
    bpy.context.scene.collection.objects.link(lo_)
    preview(os.path.join(OUT, "uaz_cab_dash.png"), (0.0, 1.25, 2.05), (0.15, 1.75, 0.95), samples=s)        # как фото 2 «За рулём»
    preview(os.path.join(OUT, "uaz_cab_rear.png"), (0.0, 1.0, 0.4), (0.3, 1.75, 1.75), samples=s)          # задний ряд
    bpy.data.objects.remove(lo_, do_unlink=True)
    if os.environ.get("CABONLY"): sys.exit(0)
    preview(os.path.join(OUT, "uaz_front_left.png"), (0, 1.0, 0.2), (5.6, 2.4, 6.4), samples=s)
    preview(os.path.join(OUT, "uaz_rear_left.png"), (0, 1.0, -0.6), (5.0, 2.6, -6.5), samples=s)
    preview(os.path.join(OUT, "uaz_front_right.png"), (0, 1.0, 0.8), (-4.8, 1.6, 6.5), samples=s)
    preview(os.path.join(OUT, "uaz_ortho_side.png"), (0, 1.1, 0.0), (60.0, 1.1, 0.0), samples=10, ortho=6.0, res=(1500, 800))
    preview(os.path.join(OUT, "uaz_ortho_front.png"), (0, 1.1, 0.0), (0.0, 1.1, 60.0), samples=10, ortho=2.8, res=(900, 900))
    print("PREVIEW OK")
