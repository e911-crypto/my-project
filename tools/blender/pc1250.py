"""Komatsu PC1250SP-7 — модель для игры (Blender bpy). Запуск: python tools/blender/pc1250.py -- <папка>
Узлы экспортируются отдельно, каждый с началом координат на своём шарнире (как в game/scripts/sim/excavator.gd):
  pc1250_under.glb  — ходовая (начало — центр на грунте)
  pc1250_upper.glb  — поворотная платформа (начало — ось поворота на высоте 2,0 м)
  pc1250_boom.glb   — стрела (начало — пята стрелы; вершина — (0, 2.05, 7.7))
  pc1250_stick.glb  — рукоять (начало — шарнир на стреле; низ — (0, −3.5, 0.15))
  pc1250_bucket.glb — ковш (начало — шарнир на рукояти)
Система координат Godot: x — левый борт, y — вверх, z — вперёд."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *
import bpy
from mathutils import Matrix

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/pc1250'
os.makedirs(OUT, exist_ok=True)
reset()
M = std_mats()
Y, YW, BK, ST, SL, CH = M["yellow"], M["yellow_worn"], M["black"], M["steel"], M["steel_light"], M["chrome"]
DG = mat("dark_grey", (0.06, 0.062, 0.066), 0.6, 0.4)
TRACK = mat("track_steel", (0.07, 0.065, 0.06), 0.75, 0.6)

UP_Y = 1.75                      # ось поворотной платформы над грунтом (высота по кабине 3,93 м)
BOOM_PIV = (-0.3, 1.5, 0.9)      # пята стрелы в системе платформы
BOOM_TIP = (0.0, 2.05, 7.7)
STICK_TIP = (0.0, -3.5, 0.15)
GAUGE = 2.135                    # половина колеи: ширина по гусеницам 4,97 м при башмаке 700 мм
TL = 2.515                       # половина длины опорной поверхности 5,03 м
SHOE = 0.7
SR = 0.58                        # радиус звёздочки/ленивца
SY = 0.68                        # высота их осей

# ======================= ХОДОВАЯ ЧАСТЬ =======================
U = collection("under")
for sx in (-1, 1):
    x = sx * GAUGE
    profile(U, "under_frame", [(-TL + 0.1, 0.36), (TL - 0.1, 0.36), (TL + 0.25, SY), (TL - 0.1, 1.05), (-TL + 0.1, 1.05), (-TL - 0.25, SY)], 0.58, x, BK, bevel=0.05, seg=3)
    box(U, "under_frame_top", (0.5, 0.05, 2 * TL - 0.4), (x, 1.08, 0), DG, bevel=0.02)
    cyl(U, "under_idler", SR, 0.56, (x, SY, TL), DG, 'x', 40, 0.04)
    cyl(U, "under_idler_hub", 0.26, 0.64, (x, SY, TL), ST, 'x', 24, 0.03)
    cyl(U, "under_sprocket", SR - 0.04, 0.42, (x, SY, -TL), DG, 'x', 40, 0.04)
    cyl(U, "under_sprocket_hub", 0.38, 0.66, (x, SY, -TL), BK, 'x', 32, 0.04)
    for i in range(12):
        a = 2 * math.pi * i / 12
        box(U, "under_sprocket_tooth", (0.38, 0.14, 0.18), (x, SY + math.cos(a) * (SR + 0.04), -TL + math.sin(a) * (SR + 0.04)), ST, rot=(a, 0, 0), bevel=0.025)
    for i in range(7):
        z = -TL + 0.55 + i * (2 * TL - 1.1) / 6
        cyl(U, "under_roller", 0.2, 0.56, (x, 0.32, z), DG, 'x', 24, 0.03)
        cyl(U, "under_roller_flange", 0.24, 0.08, (x, 0.32, z), ST, 'x', 24, 0.01)
    for z in (-0.9, 0.9):
        cyl(U, "under_carrier", 0.15, 0.36, (x, 1.18, z), DG, 'x', 20, 0.02)
    # гусеничная лента 700 мм: башмаки с грунтозацепами и звенья цепи
    n = 50
    R_ = SR + 0.1
    straight = 2 * TL; per = 2 * straight + 2 * math.pi * R_
    for i in range(n):
        d = per * i / n
        if d < straight: z, y, a = -TL + d, SY - R_, 0.0
        elif d < straight + math.pi * R_: q = (d - straight) / R_; z, y, a = TL + math.sin(q) * R_, SY - math.cos(q) * R_, q
        elif d < 2 * straight + math.pi * R_: z, y, a = TL - (d - straight - math.pi * R_), SY + R_, math.pi
        else: q = (d - 2 * straight - math.pi * R_) / R_; z, y, a = -TL - math.sin(q) * R_, SY + math.cos(q) * R_, math.pi + q
        box(U, "track_shoe", (SHOE, 0.07, 0.36), (x, y, z), TRACK, rot=(-a, 0, 0), bevel=0.012)
        box(U, "track_grouser", (SHOE - 0.02, 0.06, 0.05), (x, y - math.cos(a) * 0.06, z + math.sin(a) * 0.06), TRACK, rot=(-a, 0, 0), bevel=0.008)
        box(U, "track_link", (0.16, 0.1, 0.32), (x, y + math.cos(a) * 0.08, z - math.sin(a) * 0.08), DG, rot=(-a, 0, 0), bevel=0.01)
# центральная рама (X-образная) и опорно-поворотное устройство
box(U, "under_center", (2.6, 0.7, 2.4), (0, 1.05, 0), BK, bevel=0.08, seg=3)
for sx in (-1, 1):
    for sz in (-1, 1):
        box(U, "under_center_arm", (1.3, 0.55, 0.7), (sx * 1.35, 0.95, sz * 0.9), BK, rot=(0, sx * sz * 0.35, 0), bevel=0.05)
cyl(U, "under_swing", 1.5, 0.3, (0, 1.55, 0), BK, 'y', 48, 0.04)
cyl(U, "under_swing_ring", 1.55, 0.1, (0, 1.7, 0), ST, 'y', 48, 0.02)

# ======================= ПОВОРОТНАЯ ПЛАТФОРМА (начало — ось поворота, y = UP_Y) =======================
P = collection("upper")
HT = 1.95                        # верх капота над осью поворота (≈3,7 м над грунтом)
box(P, "upper_frame", (3.0, 0.4, 6.0), (0, 0.2, -0.6), BK, bevel=0.06)
box(P, "upper_deck", (4.9, 0.12, 6.6), (0, 0.42, -0.9), BK, bevel=0.03)
# моторный отсек (правый борт) и насосный (левый)
profile(P, "upper_engine", [(-3.45, 0.48), (0.6, 0.48), (0.6, HT), (-3.45, HT)], 2.2, -1.35, Y, bevel=0.07, seg=3)
profile(P, "upper_pump", [(-3.45, 0.48), (-1.1, 0.48), (-1.1, HT - 0.1), (-3.45, HT - 0.1)], 2.2, 1.35, Y, bevel=0.07, seg=3)
box(P, "upper_tank", (1.15, 1.45, 1.6), (1.85, 1.2, -0.2), Y, bevel=0.07, seg=3)    # гидробак
box(P, "upper_fuel", (1.15, 1.45, 1.5), (-1.95, 1.2, 1.35), Y, bevel=0.07, seg=3)   # топливный бак
box(P, "upper_toolbox", (1.0, 0.7, 1.0), (-1.95, 0.85, 2.6), Y, bevel=0.05)
# противовес: плоская задняя стенка со скруглёнными углами (радиус хвоста 4,88 м)
plan(P, "upper_cw", rounded_rect(-2.45, -4.88, 2.45, -3.45, 0.9), 0.0, HT - 0.05, Y, bevel=0.06)
box(P, "upper_cw_top", (4.6, 0.06, 1.3), (0, HT - 0.02, -4.15), YW, bevel=0.02)
# большая чёрная решётка радиатора на правом борту (как на фото) + жалюзи
box(P, "upper_grille_frame", (0.1, 1.25, 2.35), (-2.48, 1.2, -2.45), BK, bevel=0.03)
box(P, "upper_grille", (0.06, 1.1, 2.2), (-2.5, 1.2, -2.45), M["grille"], bevel=0.01)
for i in range(9):
    box(P, "upper_grille_slat", (0.08, 0.035, 2.12), (-2.53, 0.72 + i * 0.12, -2.45), ST, bevel=0.005)
for i in range(6):
    box(P, "upper_louver", (0.05, 0.05, 0.75), (-2.47, 0.9 + i * 0.17, -0.55), BK, bevel=0.01)
# надпись модели на борту
for sx in (-1, 1):
    text3d(P, "decals_model", "PC1250", 0.32, (sx * 2.48, 1.55, -0.9 if sx > 0 else -0.55), (0, sx * math.pi / 2, 0), BK, depth=0.012)
# крыша, ограждения
box(P, "upper_hood_top", (4.4, 0.06, 4.0), (-0.1, HT + 0.02, -1.45), Y, bevel=0.03)
for x in (-2.35, 2.35):
    tube(P, "upper_rail", [(x, HT, -4.3), (x, HT + 1.0, -4.3), (x, HT + 1.0, 0.2), (x, HT, 0.2)], 0.03, Y)
    for z in (-3.0, -1.6):
        tube(P, "upper_rail", [(x, HT, z), (x, HT + 1.0, z)], 0.028, Y)
tube(P, "upper_rail", [(-2.35, HT + 1.0, -4.3), (2.35, HT + 1.0, -4.3)], 0.03, Y)
tube(P, "upper_rail", [(-2.35, HT + 0.5, -4.3), (2.35, HT + 0.5, -4.3)], 0.025, Y)
for x in (-1.0, -1.45):
    cyl(P, "upper_exhaust", 0.13, 0.75, (x, HT + 0.35, -2.4), ST, 'y', 16, 0.02)
# кабина слева спереди (верх 3,93 м над грунтом), защита FOPS, лестница
cxm, cz0, cz1 = 1.5, 0.9, 2.9
box(P, "cab_base", (1.85, 0.25, 2.1), (cxm, 0.55, (cz0 + cz1) / 2), BK, bevel=0.04)
cab = box(P, "cab_shell", (1.85, 1.5, cz1 - cz0), (cxm, 0.68 + 0.75, (cz0 + cz1) / 2), Y, bevel=0.08, seg=3)
cut(cab, box(P, "tmp", (1.55, 1.1, 0.5), (cxm, 1.6, cz1), Y, bevel=0))
cut(cab, box(P, "tmp", (0.5, 0.85, 1.55), (cxm + 0.93, 1.65, (cz0 + cz1) / 2), Y, bevel=0))
cut(cab, box(P, "tmp", (0.5, 0.85, 1.55), (cxm - 0.93, 1.65, (cz0 + cz1) / 2), Y, bevel=0))
box(P, "cab_glass", (1.53, 1.08, 0.03), (cxm, 1.6, cz1 - 0.07), M["glass"], bevel=0)
box(P, "cab_glass", (0.03, 0.83, 1.52), (cxm + 0.86, 1.65, (cz0 + cz1) / 2), M["glass"], bevel=0)
box(P, "cab_glass", (0.03, 0.83, 1.52), (cxm - 0.86, 1.65, (cz0 + cz1) / 2), M["glass"], bevel=0)
box(P, "cab_roof", (1.92, 0.07, 2.08), (cxm, 2.17, (cz0 + cz1) / 2), BK, bevel=0.03)
for i in range(6):
    tube(P, "cab_fops", [(cxm - 0.8 + i * 0.32, 0.95, cz1 + 0.16), (cxm - 0.8 + i * 0.32, 2.12, cz1 + 0.16)], 0.028, BK)
for yy in (2.12, 0.95):
    tube(P, "cab_fops", [(cxm - 0.9, yy, cz1 + 0.16), (cxm + 0.9, yy, cz1 + 0.16)], 0.04, BK)
box(P, "cab_seat", (0.55, 0.45, 0.55), (cxm, 1.0, 1.7), BK, bevel=0.05)
box(P, "cab_seat", (0.55, 0.65, 0.13), (cxm, 1.45, 1.45), BK, bevel=0.04)
for i in range(4):
    box(P, "upper_step", (0.6, 0.05, 0.28), (2.15, -0.75 + i * 0.36, 3.3), SL, bevel=0.01)
tube(P, "upper_step_rail", [(2.5, -0.8, 3.45), (2.5, 0.9, 3.45), (2.5, 1.4, 2.95)], 0.028, Y)
for p in ((1.05, 2.3, 2.95), (-0.55, 1.95, 1.2)):
    box(P, "lights_housing", (0.3, 0.24, 0.2), p, BK, bevel=0.03)
    cyl(P, "lights_lens", 0.09, 0.04, (p[0], p[1], p[2] + 0.11), M["light"], 'z', 16, 0.01)
cyl(P, "cab_beacon", 0.1, 0.16, (cxm, 2.3, 1.3), M["amber"], 'y', 16, 0.01)
for sx in (-1.05, 0.45):
    box(P, "upper_boom_lug", (0.22, 1.2, 1.1), (sx, 0.95, 1.2), BK, bevel=0.04)
for sx in (-0.85, 0.25):
    box(P, "upper_cyl_lug", (0.4, 0.4, 0.5), (sx, 0.75, 2.4), BK, bevel=0.03)

# ======================= СТРЕЛА (начало — пята) =======================
Bm = collection("boom")
bp = [(-0.35, -0.55), (0.5, -0.75), (3.6, 2.2), (7.4, 1.55), (7.95, 1.85), (7.6, 2.65), (3.6, 3.35), (0.1, 0.7), (-0.5, 0.3)]
profile(Bm, "boom_main", bp, 1.15, 0, Y, bevel=0.06, seg=3)
for sx in (-1, 1):   # боковые накладки и рёбра
    profile(Bm, "boom_plate", [(1.0, 0.05), (3.6, 2.35), (6.8, 1.75), (6.8, 2.4), (3.6, 3.05), (1.0, 0.9)], 0.03, sx * 0.6, YW, bevel=0.01)
cyl(Bm, "boom_pin", 0.36, 1.45, (0, 0, 0), ST, 'x', 24, 0.03)
cyl(Bm, "boom_pin_tip", 0.3, 1.3, BOOM_TIP, ST, 'x', 24, 0.03)
for sx in (-0.66, 0.66):
    box(Bm, "boom_cyl_lug", (0.16, 0.55, 0.6), (sx, 1.55, 3.4), BK, bevel=0.03)
box(Bm, "boom_arm_lug", (0.5, 0.5, 0.6), (0, 3.25, 3.7), BK, bevel=0.04)
for x in (-0.22, 0.22):
    tube(Bm, "boom_hose", [(x, 0.75, 0.6), (x, 3.45, 3.7), (x, 2.95, 7.0), (x, 2.4, 7.6)], 0.055, M["hose"])
box(Bm, "lights_housing", (0.3, 0.25, 0.2), (0.45, 2.9, 3.0), BK, bevel=0.03)

# ======================= РУКОЯТЬ (начало — шарнир на стреле) =======================
Sk = collection("stick")
profile(Sk, "stick_main", [(-0.95, 0.75), (-0.1, 0.98), (0.38, -0.1), (0.36, -3.42), (0.02, -3.66), (-0.32, -3.38), (-0.4, -0.3), (-0.98, 0.32)], 0.9, 0, Y, bevel=0.05, seg=3)
cyl(Sk, "stick_pin", 0.28, 1.15, STICK_TIP, ST, 'x', 24, 0.02)
box(Sk, "stick_cyl_lug", (0.4, 0.4, 0.5), (0, 0.85, -1.0), BK, bevel=0.04)
box(Sk, "stick_link_lug", (0.4, 0.4, 0.4), (0, 0.6, -0.5), BK, bevel=0.04)
tube(Sk, "stick_hose", [(0.3, 0.9, -0.9), (0.3, -0.3, 0.32), (0.3, -2.8, 0.52)], 0.05, M["hose"])
# рычажный механизм ковша (тяги)
for sx in (-0.42, 0.42):
    box(Sk, "stick_link", (0.12, 0.9, 0.22), (sx, -3.0, 0.55), BK, rot=(0.5, 0, 0), bevel=0.02)

# ======================= КОВШ (начало — шарнир на рукояти) =======================
Bk = collection("bucket")
BW = 2.6
# сечение ковша: плавная дуга спинки и днища (внешняя и внутренняя поверхности)
def arc(cz, cy, r, a0, a1, n):
    return [(cz + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
outer = [(0.0, 0.3), (0.6, 0.42)] + arc(0.95, -0.95, 1.3, math.radians(70), math.radians(-115), 16) + [(0.45, -2.12)]
inner = [(0.62, -1.92)] + arc(0.95, -0.95, 1.13, math.radians(-112), math.radians(68), 16) + [(0.55, 0.22), (0.05, 0.12)]
shell = outer + inner
profile(Bk, "bucket_shell", shell, BW, 0, YW, bevel=0.025)
side_pts = [(0.0, 0.32), (0.6, 0.44)] + arc(0.95, -0.95, 1.32, math.radians(70), math.radians(-115), 12) + [(0.45, -2.14), (0.0, -1.0)]
for sx in (-1, 1):
    profile(Bk, "bucket_side", side_pts, 0.12, sx * BW / 2, YW, bevel=0.02)
    profile(Bk, "bucket_sidecutter", [(0.55, -2.0), (1.0, -2.25), (1.4, -2.1), (1.2, -1.9)], 0.1, sx * (BW / 2 + 0.02), ST, bevel=0.01)
box(Bk, "bucket_lip", (BW + 0.1, 0.13, 0.4), (0, -2.06, 0.5), ST, bevel=0.02)
for i in range(6):
    x = -1.1 + i * 0.44
    box(Bk, "bucket_adapter", (0.24, 0.17, 0.5), (x, -2.1, 0.2), ST, rot=(0.1, 0, 0), bevel=0.02)
    profile(Bk, "bucket_tooth", [(0.0, -2.03), (0.0, -2.2), (-0.42, -2.16), (-0.55, -2.11)], 0.2, x, DG, bevel=0.015)
for i in range(4):
    box(Bk, "bucket_wear", (0.12, 0.06, 0.9), (-0.9 + i * 0.6, -1.25, 2.27), ST, rot=(-1.25, 0, 0), bevel=0.01)
for sx in (-0.5, 0.5):
    box(Bk, "bucket_ear", (0.12, 0.6, 0.45), (sx * 1.1, 0.35, 0.35), ST, bevel=0.02)

# ======================= запекание (в рабочей позе) и экспорт =======================
def place(coll, mtx):
    for o in coll.objects: o.matrix_world = mtx @ o.matrix_world
up_m = Matrix.Translation(B(0, UP_Y, 0))
boom_m = up_m @ Matrix.Translation(B(*BOOM_PIV)) @ Matrix.Rotation(-0.15, 4, 'X')   # транспортная поза, как set_pose(-0.15, 0.35, 0.5) в Godot
stick_m = boom_m @ Matrix.Translation(B(*BOOM_TIP)) @ Matrix.Rotation(0.35, 4, 'X')
bucket_m = stick_m @ Matrix.Translation(B(*STICK_TIP)) @ Matrix.Rotation(0.5, 4, 'X')
mats = {P: up_m, Bm: boom_m, Sk: stick_m, Bk: bucket_m}
for c, m in mats.items(): place(c, m)
AO = int(os.environ.get("AO_SAMPLES", "16"))
for c in (U, P, Bm, Sk, Bk):
    bake_ao_and_dirt(c, samples=AO, dirt_height=1.8, dirt_amount=0.5 if c in (U, Bk) else 0.3)
def wpt(m, p):
    v = m @ B(*p); return (v.x, v.z, -v.y)   # Blender → координаты Godot
if os.environ.get("PREVIEW", "1") == "1":
    PV = collection("preview_only")
    def hcyl(a, b, r):
        import mathutils
        A, Bq = mathutils.Vector(a), mathutils.Vector(b); u = (Bq - A).normalized(); L = (Bq - A).length
        tube(PV, "hyd_barrel", [tuple(A), tuple(A + u * L * 0.58)], r * 1.35, Y, seg=16)
        tube(PV, "hyd_rod", [tuple(A + u * L * 0.5), tuple(Bq)], r * 0.72, CH, seg=12)
    for xa, xb in ((-0.85, -0.55), (0.25, 0.55)):
        hcyl(wpt(up_m, (xa, 0.75, 2.4)), wpt(boom_m, (xb, 1.6, 3.4)), 0.21)
    hcyl(wpt(boom_m, (0, 3.25, 3.7)), wpt(stick_m, (0, 0.85, -1.0)), 0.2)
    hcyl(wpt(stick_m, (0, 0.75, -0.55)), wpt(bucket_m, (0, 0.35, 0.6)), 0.16)
    s = int(os.environ.get("PREVIEW_SAMPLES", "32"))
    preview(os.path.join(OUT, "preview_pc_front_left.png"), (0, 3.5, 3.5), (15, 7, 17), samples=s)
    preview(os.path.join(OUT, "preview_pc_side.png"), (0, 4.0, 4.0), (25, 4.5, 4), samples=s)
    preview(os.path.join(OUT, "preview_pc_rear.png"), (0, 2.6, -1.0), (-13, 6, -15), samples=s)
for c, m in mats.items(): place(c, m.inverted())
for name, c in (("under", U), ("upper", P), ("boom", Bm), ("stick", Sk), ("bucket", Bk)):
    export_glb(c, os.path.join(OUT, "pc1250_%s.glb" % name))
print("EXPORT OK", OUT)
