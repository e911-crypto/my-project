"""Автогрейдер СДМ-25 (ООО «СпецДорМаш», агрегаты К-744) — модель для игры (Blender bpy). Запуск:
   python tools/blender/sdm25.py -- <папка_вывода>
Выход (каждый узел — в системе своего шарнира), папка game/assets/models/sdm25/:
  sdm25_rear_{yellow,orange}.glb  — задняя полурама: двигатель, капот, кабина, балансирная тележка (без колёс); начало — центр машины на грунте
  sdm25_front_{yellow,orange}.glb — передняя рама-хобот с передним ведущим мостом; начало — шарнир сочленения ART
  sdm25_circle.glb   — тяговая рама + поворотный круг (начало — шаровой шарнир CIRC_BALL под носом хобота)
  sdm25_drawbar.glb  — только тяговая рама (начало CIRC_BALL)   } для игры, если круг надо вращать отдельно
  sdm25_ring.glb     — только поворотный круг с кронштейнами (начало — центр круга C0, ось вращения — y)
  sdm25_blade.glb    — грейдерный отвал 4,2 м (начало — центр крепления к кругу BLADE_P)
  sdm25_dozer.glb    — передний бульдозерный отвал 3,2 м (начало — ось рычагов DOZ_P)
  sdm25_ripper.glb   — задний рыхлитель (начало — ось рычагов RIP_P)
  sdm25_wheel.glb    — колесо 20.5-25 (центр в начале, ось вдоль x, наружная сторона +x)
Координаты Godot: x — левый борт, y — вверх, z — вперёд, y = 0 — грунт. Гидроцилиндры рисует игра (точки ниже).

Сведения: СДМ-25 — колёсная формула 1×3×3 (полный привод), масса 22,7–23,7 т, грейдерный отвал 4200 мм,
бульдозерный 3200 (2550) мм, КП К-744 (данные торговых площадок / пресс-релиза «СпецДорМаш»).
Габариты, база, колея, шины — СПРАВОЧНЫЕ для класса 25 т (сайты производителя недоступны):
база 6,9 м, тележка 1,70 м, колея 2,40 м, шины 20.5-25 (Ø1,50 м), длина ≈12 м с бульдозером и рыхлителем.
Рама принята шарнирно-сочленённой (шарнир перед кабиной), как у современных тяжёлых грейдеров."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *
import bpy, bmesh
from mathutils import Matrix, Vector
from mlib import preview as _preview

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/sdm25'
os.makedirs(OUT, exist_ok=True)

# ------------------------------- размеры -------------------------------
R, TW = 0.75, 0.52               # шина 20.5-25
AXY = 0.72                       # высота осей под нагрузкой
TX = 1.20                        # половина колеи
ZF = 3.70                        # передний мост
ZT, TSP = -3.20, 0.85            # центр тележки, половина шага колёс тележки
WZ = (ZT + TSP, ZT - TSP)        # -2.35, -4.05
ART = (0.0, 1.10, -0.70)         # шарнир сочленения (вертикальный палец)
FA_P = (0.0, 1.02, ZF)           # ось качания переднего моста (вдоль z)
CIRC_BALL = (0.0, 1.22, 3.05)    # шаровой шарнир тяговой рамы
C0 = (0.0, 0.92, 0.0)            # центр поворотного круга (кольцо y 0.86..0.98, R 0.90)
BLADE_P = (0.0, 0.46, -0.92)     # крепление отвала (направляющие на тыльной стороне)
LIFT_TOP = (0.62, 2.28, 1.65)    # цилиндры подъёма (±x): верх — кронштейн-седло на хоботе
LIFT_BOT = (1.05, 1.08, 0.40)    #   низ — шаровые пальцы на тяговой раме
SIDE_TOP = (0.34, 1.98, 1.65)    # цилиндр выноса тяговой рамы: седло слева
SIDE_BOT = (-1.05, 1.08, 0.78)   #   → тяговая рама справа
CDRV = (0.45, 1.12, 0.70)        # привод поворота круга: гидромотор + червячный редуктор на тяговой раме
BSS_A = (0.80, 0.55, -1.12)      # цилиндр бокового сдвига отвала: на кронштейне круга
BSS_B = (-1.50, 0.55, -1.12)     #   → проушина отвала
ARTC_R = (0.56, 1.05, -1.25)     # цилиндры складывания (±x): на задней раме
ARTC_F = (0.32, 1.10, -0.10)     #   → на хоботе
DOZ_P = (0.0, 1.05, 4.58)        # ось рычагов бульдозерного отвала (рычаги x = ±0.40)
DOZ_CA = (0.0, 1.78, 4.42)       # цилиндр бульдозера: верх на толкающей плите
DOZ_CB = (0.0, 0.98, 5.02)       #   низ на отвале
RIP_P = (0.0, 0.85, -5.69)       # ось рычагов рыхлителя (рычаги x = ±0.45)
RIP_CA = (0.30, 1.45, -5.66)     # цилиндры рыхлителя (±x): верх на задней плите
RIP_CB = (0.30, 1.10, -6.25)     #   низ на балке рыхлителя

reset()
M = std_mats()
PY = M["yellow"]
PO = mat("paint_orange", (0.83, 0.155, 0.007), 0.36, 0.0, clearcoat=0.3)   # sRGB≈(235,110,20)
PAINT = PY
GRF = mat("paint_graphite", (0.045, 0.047, 0.05), 0.45, 0.2, clearcoat=0.2)  # рабочее оборудование (общее для обеих машин)
RIMP = mat("paint_rim", (0.42, 0.43, 0.44), 0.4, 0.35)
BK, ST, SL, CH, GL, RB = M["black"], M["steel"], M["steel_light"], M["chrome"], M["glass"], M["rubber"]
WEAR = mat("wear_steel", (0.32, 0.31, 0.3), 0.45, 0.85)

# ------------------------------- помощники -------------------------------
def arc(c, r, a0, sweep, n=8):
    return [(c[0] + r * math.cos(a0 + sweep * i / n), c[1] + r * math.sin(a0 + sweep * i / n)) for i in range(n + 1)]

def beam(coll, name, a, b, w, h, m, bevel=0.015):
    """Брус сечением w×h от точки a до b."""
    d = Vector(b) - Vector(a); L = d.length
    ry = math.atan2(d.x, d.z); rx = -math.atan2(d.y, math.hypot(d.x, d.z))
    c = (Vector(a) + Vector(b)) / 2
    return box(coll, name, (w, h, L), tuple(c), m, rot=(rx, ry, 0), bevel=bevel)

def lugx(coll, name, c, x, t, r, mount, m):
    """Проушина с пальцем вдоль x: круг r вокруг c (z, y), основание в mount (z, y)."""
    dz, dy = mount[0] - c[0], mount[1] - c[1]; a = math.atan2(dy, dz)
    nz, ny = -math.sin(a), math.cos(a)
    pts = arc(c, r, a + math.pi / 2, math.pi, 10)
    w = r * 1.05
    pts += [(mount[0] - nz * w, mount[1] - ny * w), (mount[0] + nz * w, mount[1] + ny * w)]
    profile(coll, name, pts, t, x, m, bevel=0.008)

def ballstud(coll, name, p, m, dx=0.0, dy=0.0, dz=0.0, r=0.06):
    sphere(coll, name, r, p, CH, seg=16)

def hring(coll, name, r0, r1, y0, y1, pos, m, seg=64):
    """Кольцо вокруг вертикальной оси."""
    return revolve(coll, name, [(r0, y0), (r1, y0), (r1, y1), (r0, y1), (r0, y0)], pos, m, seg=seg, smooth=20, rot=(0, 0, math.pi / 2))

# =============================== КОЛЕСО ===============================
def build_wheel(W):
    rr = 0.3175
    rc, hh, hw = (R - 0.05 + 0.33) / 2, (R - 0.05 - 0.33) / 2, TW / 2
    sg = lambda v: (abs(v) ** 0.22) * (1 if v >= 0 else -1)
    pts = [(0.33, -hw * 0.8)]
    for i in range(41):
        t = -0.92 * math.pi + 1.84 * math.pi * i / 40
        pts.append((rc + hh * sg(math.cos(t)), hw * sg(math.sin(t))))
    pts.append((0.33, hw * 0.8))
    revolve(W, "wheel_tire", pts, (0, 0, 0), RB, seg=72, smooth=50)
    # грейдерный протектор G-2: шевронные грунтозацепы вразбежку
    n = 22
    for i in range(n):
        for sd in (-1, 1):
            a = 2 * math.pi * (i + (0.5 if sd > 0 else 0)) / n
            rr_ = R - 0.035
            box(W, "wheel_lug", (0.24, 0.07, 0.11), (sd * 0.13, math.cos(a) * rr_, math.sin(a) * rr_), RB,
                rot=(a, 0, 0), local_ry=sd * 0.5, bevel=0.016)
            box(W, "wheel_lug", (0.045, 0.07, 0.10), (sd * (hw - 0.03), math.cos(a) * (R - 0.10), math.sin(a) * (R - 0.10)), RB,
                rot=(a, 0, 0), bevel=0.012)
    revolve(W, "wheel_rim", [(0.30, -0.235), (0.35, -0.23), (0.35, -0.21), (rr, -0.20), (0.30, -0.17), (0.30, 0.17),
                             (rr, 0.20), (0.35, 0.21), (0.35, 0.23), (0.30, 0.235)], (0, 0, 0), RIMP, seg=64, smooth=40)
    revolve(W, "wheel_disc", [(0.30, -0.05), (0.285, -0.03), (0.22, 0.0), (0.16, 0.0), (0.13, 0.02), (0.0, 0.02)], (0, 0, 0), RIMP, seg=64, smooth=35)
    revolve(W, "wheel_disc", [(0.0, -0.05), (0.30, -0.05)], (0, 0, 0), RIMP, seg=64)
    for i in range(6):
        a = 2 * math.pi * (i + 0.5) / 6
        cyl(W, "wheel_disc_hole", 0.04, 0.02, (0.002, math.cos(a) * 0.25, math.sin(a) * 0.25), BK, 'x', 12, 0.004)
    for i in range(16):
        a = 2 * math.pi * i / 16
        cyl(W, "wheel_nut", 0.018, 0.05, (0.04, math.cos(a) * 0.19, math.sin(a) * 0.19), ST, 'x', 6, 0.003)
    cyl(W, "wheel_hubcap", 0.12, 0.10, (0.07, 0, 0), ST, 'x', 24, 0.015)
    cyl(W, "wheel_hubcap", 0.06, 0.03, (0.13, 0, 0), SL, 'x', 16, 0.008)

W = collection("wheel"); build_wheel(W)

# =============================== ПЕРЕДНЯЯ РАМА (ХОБОТ) ===============================
F = collection("front")
HOB = [(-0.30, 1.42), (0.10, 1.95), (0.55, 2.30), (1.20, 2.42), (2.40, 2.30), (3.10, 1.95), (3.60, 1.62), (4.35, 1.58),
       (4.35, 1.20), (3.95, 1.22), (3.40, 1.42), (2.60, 1.85), (1.40, 2.00), (0.55, 1.92), (0.15, 1.62), (-0.08, 0.95), (-0.30, 0.78)]
def hob_top(z):
    t = HOB[:8]
    for (z0, y0), (z1, y1) in zip(t[:-1], t[1:]):
        if z0 <= z <= z1: return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
def hob_bot(z):
    b = HOB[8:][::-1]
    for (z0, y0), (z1, y1) in zip(b[:-1], b[1:]):
        if z0 <= z <= z1: return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
profile(F, "frame_hobot", HOB, 0.44, 0, PAINT, bevel=0.045, seg=3)
# накладки-пояса по верху и низу хобота (сварной коробчатый профиль)
for sx in (-1, 1):
    top = [(z, y) for (z, y) in HOB[1:7]]
    tube(F, "frame_hobot_seam", [(sx * 0.222, y - 0.03, z) for (z, y) in top], 0.008, PAINT)
# язык шарнира сочленения между вилками задней рамы
ptsxz = [(0.26 * math.cos(a), ART[2] + 0.26 * math.sin(a)) for a in [-math.pi * i / 14 for i in range(15)]] + [(-0.26, -0.20), (0.26, -0.20)]
plan(F, "frame_hinge_tongue", ptsxz, 0.79, 1.41, PAINT, bevel=0.02)
cyl(F, "frame_hinge_boss", 0.14, 0.66, ART, ST, 'y', 24, 0.01)
# проушины цилиндров складывания на хоботе
for sx in (-1, 1):
    box(F, "frame_lug_artcyl", (0.12, 0.16, 0.16), (sx * 0.28, ARTC_F[1], ARTC_F[2]), PAINT, bevel=0.01)
    cyl(F, "frame_lug_artcyl_pin", 0.035, 0.24, (sx * 0.32, ARTC_F[1], ARTC_F[2]), CH, 'y', 12, 0.004)
# седло (кронштейн цилиндров подъёма) на хоботе
zs = LIFT_TOP[2]; yt = hob_top(zs)
box(F, "frame_saddle", (1.44, 0.22, 0.30), (0, yt + 0.11, zs), PAINT, bevel=0.03)
for sx in (-1, 1):
    profile(F, "frame_saddle_cheek", [(zs - 0.15, yt + 0.02), (zs + 0.15, yt + 0.02), (zs + 0.15, 1.84), (zs - 0.15, 1.84)], 0.05, sx * 0.245, PAINT, bevel=0.01)
    for s in (-1, 1):
        lugx(F, "frame_saddle_lug", (LIFT_TOP[2], LIFT_TOP[1]), sx * LIFT_TOP[0] + s * 0.075, 0.035, 0.08, (LIFT_TOP[2], yt + 0.02), PAINT)
    cyl(F, "frame_saddle_pin", 0.035, 0.22, (sx * LIFT_TOP[0], LIFT_TOP[1], LIFT_TOP[2]), CH, 'x', 12, 0.004)
for s in (-1, 1):
    box(F, "frame_saddle_lug", (0.10, 0.14, 0.035), (SIDE_TOP[0] - 0.04, SIDE_TOP[1], SIDE_TOP[2] + s * 0.07), PAINT, bevel=0.008)
cyl(F, "frame_saddle_pin", 0.03, 0.20, SIDE_TOP, CH, 'z', 12, 0.004)
# шаровая опора тяговой рамы
yb = hob_bot(CIRC_BALL[2])
cyl(F, "frame_ball_socket", 0.17, 0.10, (0, yb - 0.04, CIRC_BALL[2]), PAINT, 'y', 24, 0.02)
cyl(F, "frame_ball_stud", 0.065, yb - CIRC_BALL[1], (0, (yb + CIRC_BALL[1]) / 2, CIRC_BALL[2]), ST, 'y', 16, 0.005)
sphere(F, "frame_ball", 0.10, CIRC_BALL, CH, seg=20)
# люлька переднего моста
yb = hob_bot(ZF)
for dz in (-0.27, 0.27):
    profile(F, "frame_axle_cradle", [(ZF + dz - 0.03, yb + 0.02), (ZF + dz + 0.03, yb + 0.02), (ZF + dz + 0.03, 0.92), (ZF + dz - 0.03, 0.92)], 0.36, 0, PAINT, bevel=0.01)
cyl(F, "axle_front_pivot", 0.11, 0.58, FA_P, ST, 'z', 20, 0.01)
# передний ведущий мост (1×3×3): балка-картер, редуктор, поворотные кулаки, рулевая трапеция
box(F, "axle_front_beam", (1.70, 0.24, 0.26), (0, AXY + 0.04, ZF), ST, bevel=0.03)
cyl(F, "axle_front_diff", 0.29, 0.46, (0, AXY + 0.02, ZF), ST, 'z', 32, 0.04)
cyl(F, "axle_front_diff_cover", 0.22, 0.06, (0, AXY + 0.02, ZF + 0.25), ST, 'z', 28, 0.015)
cyl(F, "axle_front_input", 0.10, 0.30, (0, AXY + 0.02, ZF - 0.36), ST, 'z', 20, 0.01)
for sx in (-1, 1):
    x = sx * 0.98
    cyl(F, "axle_front_knuckle", 0.15, 0.46, (x, AXY, ZF), ST, 'y', 24, 0.02)
    cyl(F, "axle_front_kingpin", 0.08, 0.08, (x, AXY + 0.27, ZF), SL, 'y', 16, 0.01)
    cyl(F, "axle_front_hub", 0.25, 0.10, (sx * 1.10, AXY, ZF), ST, 'x', 32, 0.02)
    box(F, "axle_front_arm", (0.08, 0.06, 0.30), (x, AXY - 0.06, ZF + 0.27), ST, bevel=0.01)
tube(F, "axle_front_tierod", [(0.96, AXY - 0.06, ZF + 0.41), (-0.96, AXY - 0.06, ZF + 0.41)], 0.03, ST)
box(F, "axle_front_pivot_pad", (0.34, 0.10, 0.56), (0, 0.92, ZF), ST, bevel=0.015)
# толкающая плита и проушины бульдозера
box(F, "frame_push", (0.96, 0.72, 0.14), (0, 1.32, 4.40), PAINT, bevel=0.03)
for sx in (-1, 1):
    for s in (-1, 1):
        lugx(F, "frame_push_lug", (DOZ_P[2], DOZ_P[1]), sx * 0.40 + s * 0.07, 0.035, 0.09, (4.40, DOZ_P[1]), PAINT)
    cyl(F, "frame_push_pin", 0.04, 0.22, (sx * 0.40, DOZ_P[1], DOZ_P[2]), CH, 'x', 12, 0.004)
for s in (-1, 1):
    lugx(F, "frame_push_lug", (DOZ_CA[2], DOZ_CA[1]), s * 0.07, 0.035, 0.08, (DOZ_CA[2] - 0.05, DOZ_CA[1] - 0.10), PAINT)
cyl(F, "frame_push_pin", 0.035, 0.20, DOZ_CA, CH, 'x', 12, 0.004)
box(F, "frame_push_top", (0.30, 0.14, 0.20), (0, 1.69, 4.38), PAINT, bevel=0.02)
# фары на носу хобота, номерная/маркерная оснастка
for sx in (-1, 1):
    box(F, "lights_front_bracket", (0.06, 0.18, 0.06), (sx * 0.30, hob_top(4.0) + 0.09, 4.00), BK, bevel=0.01)
    box(F, "lights_front_housing", (0.22, 0.15, 0.12), (sx * 0.30, hob_top(4.0) + 0.24, 4.02), BK, bevel=0.02)
    box(F, "lights_front_lens", (0.18, 0.11, 0.012), (sx * 0.30, hob_top(4.0) + 0.24, 4.085), M["light"], bevel=0.004)
    box(F, "lights_front_amber", (0.08, 0.05, 0.012), (sx * 0.47, hob_top(4.0) + 0.24, 4.03), M["amber"], bevel=0.004)
    box(F, "lights_front_amber_arm", (0.08, 0.03, 0.03), (sx * 0.43, hob_top(4.0) + 0.24, 4.02), BK, bevel=0.005)
# =============================== ТЯГОВАЯ РАМА ===============================
Dr = collection("drawbar")
DPL = [(0.95, 1.05), (0.95, -0.30), (0.62, -0.62), (-0.62, -0.62), (-0.95, -0.30), (-0.95, 1.05), (-0.40, 1.75), (0.40, 1.75)]
pl = plan(Dr, "circle_drawbar_plate", DPL, 1.00, 1.12, GRF, bevel=0.025)
cut(pl, cyl(Dr, "tmp", 0.50, 0.5, (0, 1.06, 0.05), GRF, 'y', 40, 0))
for sx in (-1, 1):
    box(Dr, "circle_drawbar_rib", (0.04, 0.10, 2.0), (sx * 0.94, 1.17, 0.20), GRF, bevel=0.01)
# шаровые пальцы цилиндров подъёма и выноса
for sx in (-1, 1):
    box(Dr, "circle_drawbar_lug", (0.16, 0.10, 0.18), (sx * 1.02, 1.03, LIFT_BOT[2]), GRF, bevel=0.015)
    sphere(Dr, "circle_drawbar_ball", 0.055, (sx * LIFT_BOT[0], LIFT_BOT[1] + 0.03, LIFT_BOT[2]), CH, seg=16)
box(Dr, "circle_drawbar_lug", (0.16, 0.10, 0.16), (-1.02, 1.03, SIDE_BOT[2]), GRF, bevel=0.015)
sphere(Dr, "circle_drawbar_ball", 0.05, (SIDE_BOT[0], SIDE_BOT[1] + 0.03, SIDE_BOT[2]), CH, seg=16)
# привод поворота круга: червячный редуктор + гидромотор
box(Dr, "circle_drive_gearbox", (0.36, 0.20, 0.30), (CDRV[0], 1.22, CDRV[2]), ST, bevel=0.03)
cyl(Dr, "circle_drive_motor", 0.09, 0.22, (CDRV[0], 1.43, CDRV[2]), ST, 'y', 20, 0.01)
cyl(Dr, "circle_drive_worm", 0.07, 0.30, (CDRV[0] - 0.30, 1.22, CDRV[2]), ST, 'x', 16, 0.01)
tube(Dr, "hose_circle", [(CDRV[0] + 0.05, 1.54, CDRV[2]), (CDRV[0] + 0.05, 1.60, CDRV[2] + 0.4), (0.0, 1.32, 1.70)], 0.016, M["hose"])
# опорные башмаки круга (снизу пластины, скользят по кольцу)
for k in range(6):
    a = 2 * math.pi * (k + 0.5) / 6
    box(Dr, "circle_drawbar_shoe", (0.16, 0.018, 0.16), (math.sin(a) * 0.82, 0.991, math.cos(a) * 0.82), ST, rot=(0, a, 0), bevel=0.005)

# =============================== ПОВОРОТНЫЙ КРУГ ===============================
Rg = collection("ring")
hring(Rg, "circle_ring", 0.74, 0.90, -0.06, 0.06, C0, GRF)
for k in range(56):     # внутренний зубчатый венец
    a = 2 * math.pi * k / 56
    box(Rg, "circle_ring_tooth", (0.035, 0.10, 0.06), (math.sin(a) * 0.725, C0[1] + 0.0, math.cos(a) * 0.725), ST, rot=(0, a, 0), bevel=0.006)
# кронштейны отвала: от низа кольца назад над отвалом и вниз за отвал
for sx in (-1, 1):
    ARM = [(0.12, 0.86), (-0.40, 0.86), (-1.04, 0.86), (-1.04, 0.20), (-0.94, 0.20), (-0.94, 0.78), (-0.40, 0.78), (0.12, 0.80)]
    profile(Rg, "circle_arm", ARM, 0.07, sx * 0.80, GRF, bevel=0.012)
    profile(Rg, "circle_arm_gusset", [(-0.60, 0.79), (-0.94, 0.79), (-0.94, 0.71)], 0.03, sx * 0.80, GRF, bevel=0.005)
    for yy in (0.30, 0.62):   # башмаки на направляющих отвала
        box(Rg, "circle_arm_shoe", (0.14, 0.13, 0.05), (sx * 0.80, yy, -0.935), ST, bevel=0.01)
# проушина цилиндра бокового сдвига отвала на левом кронштейне
box(Rg, "circle_arm_lug", (0.06, 0.12, 0.10), (BSS_A[0], BSS_A[1], -1.085), GRF, bevel=0.008)

# =============================== ОТВАЛ ===============================
Bl = collection("blade")
BW = 2.10
CURVE = [(-0.38, 0.03), (-0.43, 0.12), (-0.50, 0.24), (-0.56, 0.38), (-0.58, 0.50), (-0.565, 0.62), (-0.53, 0.70), (-0.49, 0.74)]
def zc(y):
    for (z0, y0), (z1, y1) in zip(CURVE[:-1], CURVE[1:]):
        if y0 <= y <= y1: return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    return CURVE[-1][0]
rows = [[(x, y, z - 0.013) for (z, y) in CURVE] for x in (-BW, -1.2, -0.4, 0.4, 1.2, BW)]
loft(Bl, "blade_moldboard", rows, GRF, thickness=0.026, smooth=50)
# ножи (сменные, светлая сталь) и боковые ножи
box(Bl, "blade_edge", (2 * BW, 0.15, 0.03), (0, 0.075, -0.39), WEAR, rot=(-0.4, 0, 0), bevel=0.006)
for sx in (-1, 1):
    profile(Bl, "blade_endbit", [(-0.36, 0.0), (-0.50, 0.0), (-0.52, 0.18), (-0.44, 0.22), (-0.40, 0.12)], 0.035, sx * (BW + 0.01), WEAR, bevel=0.006)
    # торцевые щёки
    profile(Bl, "blade_endplate", [(z + 0.012, y) for (z, y) in CURVE[1:]] + [(-0.80, 0.70), (-0.80, 0.16)], 0.03, sx * (BW - 0.02), GRF, bevel=0.008)
# тыльные балки, рёбра, направляющие
box(Bl, "blade_back_beam", (2 * BW - 0.08, 0.10, 0.20), (0, 0.66, -0.67), GRF, bevel=0.02)
box(Bl, "blade_back_beam", (2 * BW - 0.08, 0.10, 0.18), (0, 0.20, -0.58), GRF, bevel=0.02)
for x in (-1.75, -1.25, -0.40, 0.40, 1.25, 1.75):
    rib = [(zc(y) - 0.02, y) for y in (0.14, 0.30, 0.45, 0.60, 0.70)] + [(-0.84, 0.70), (-0.84, 0.14)]
    profile(Bl, "blade_rib", rib, 0.03, x, GRF, bevel=0.006)
for yy in (0.30, 0.62):
    cyl(Bl, "blade_rail", 0.045, 2 * BW - 0.50, (0, yy, -0.86), SL, 'x', 18, 0.005)
# проушина цилиндра бокового сдвига
box(Bl, "blade_lug_shift", (0.06, 0.12, 0.30), (BSS_B[0], BSS_B[1], -0.98), GRF, bevel=0.008)
cyl(Bl, "blade_lug_shift_pin", 0.025, 0.16, BSS_B, CH, 'x', 12, 0.004)

# ---- круг, тяговая рама и отвал вынесены вперёд на SHZ (отвал впереди шарнира сочленения) ----
SHZ = 0.90
for c in (Dr, Rg, Bl):
    for o in c.objects: o.matrix_world = Matrix.Translation(B(0, 0, SHZ)) @ o.matrix_world
sz = lambda p: (p[0], p[1], p[2] + SHZ)
C0, BLADE_P, LIFT_BOT, SIDE_BOT, CDRV, BSS_A, BSS_B = map(sz, (C0, BLADE_P, LIFT_BOT, SIDE_BOT, CDRV, BSS_A, BSS_B))
for sx in (-1, 1):
    beam(Dr, "circle_drawbar_arm", (sx * 0.33, 1.07, 1.60 + SHZ), (sx * 0.10, 1.22, 2.92), 0.16, 0.18, GRF)
box(Dr, "circle_drawbar_nose", (0.34, 0.24, 0.32), (0, CIRC_BALL[1] - 0.02, CIRC_BALL[2] - 0.05), GRF, bevel=0.03)
box(Dr, "circle_drawbar_cross", (0.60, 0.12, 0.14), (0, 1.15, 1.30 + SHZ), GRF, bevel=0.015)

# =============================== БУЛЬДОЗЕРНЫЙ ОТВАЛ ===============================
Dz = collection("dozer")
DW = 1.60
DCURVE = [(5.42, 0.30), (5.37, 0.40), (5.31, 0.55), (5.29, 0.72), (5.31, 0.90), (5.36, 1.05), (5.41, 1.12)]
rows = [[(x, y, z) for (z, y) in DCURVE] for x in (-DW, -0.6, 0.6, DW)]
loft(Dz, "blade_dozer", rows, GRF, thickness=0.03, smooth=50)
box(Dz, "blade_dozer_edge", (2 * DW, 0.12, 0.03), (0, 0.36, 5.405), WEAR, rot=(-0.35, 0, 0), bevel=0.005)
for sx in (-1, 1):
    profile(Dz, "blade_dozer_end", [(z - 0.01, y) for (z, y) in DCURVE] + [(5.12, 1.05), (5.12, 0.38)], 0.03, sx * (DW - 0.015), GRF, bevel=0.008)
box(Dz, "blade_dozer_back", (2 * DW - 0.06, 0.12, 0.16), (0, 0.98, 5.20), GRF, bevel=0.02)
box(Dz, "blade_dozer_back", (2 * DW - 0.06, 0.12, 0.16), (0, 0.46, 5.24), GRF, bevel=0.02)
for x in (-1.1, -0.55, 0.55, 1.1):
    profile(Dz, "blade_dozer_rib", [(5.36, 0.40), (5.30, 0.60), (5.30, 0.85), (5.34, 1.02), (5.12, 1.02), (5.12, 0.40)], 0.03, x, GRF, bevel=0.006)
for sx in (-1, 1):
    profile(Dz, "blade_dozer_arm", [(DOZ_P[2] - 0.0, DOZ_P[1] + 0.07), (5.28, 0.86), (5.28, 0.56), (DOZ_P[2] + 0.12, DOZ_P[1] - 0.10)] + arc((DOZ_P[2], DOZ_P[1]), 0.07, -math.pi / 2, -math.pi, 6)[1:-1],
            0.06, sx * 0.40, GRF, bevel=0.01)
    cyl(Dz, "blade_dozer_arm_boss", 0.075, 0.06, (sx * 0.40, DOZ_P[1], DOZ_P[2]), GRF, 'x', 20, 0.006)
for s in (-1, 1):
    lugx(Dz, "blade_dozer_lug", (DOZ_CB[2], DOZ_CB[1]), s * 0.07, 0.035, 0.07, (5.16, DOZ_CB[1]), GRF)
cyl(Dz, "blade_dozer_pin", 0.03, 0.20, DOZ_CB, CH, 'x', 12, 0.004)

# =============================== РЫХЛИТЕЛЬ ===============================
Rp = collection("ripper")
for sx in (-1, 1):
    profile(Rp, "ripper_arm", [(RIP_P[2], RIP_P[1] + 0.08), (-6.30, 1.00), (-6.30, 0.70), (RIP_P[2], RIP_P[1] - 0.08)], 0.06, sx * 0.45, GRF, bevel=0.01)
    cyl(Rp, "ripper_arm_boss", 0.085, 0.07, (sx * 0.45, RIP_P[1], RIP_P[2]), GRF, 'x', 20, 0.006)
    for s in (-1, 1):
        lugx(Rp, "ripper_lug", (RIP_CB[2], RIP_CB[1]), sx * RIP_CB[0] + s * 0.06, 0.03, 0.07, (RIP_CB[2] - 0.08, 0.98), GRF)
    cyl(Rp, "ripper_pin", 0.03, 0.18, (sx * RIP_CB[0], RIP_CB[1], RIP_CB[2]), CH, 'x', 12, 0.004)
box(Rp, "ripper_beam", (1.70, 0.30, 0.30), (0, 0.85, -6.40), GRF, bevel=0.03)
for x in (-0.65, 0.0, 0.65):
    SH = [(-6.30, 0.95), (-6.50, 0.95), (-6.52, 0.55), (-6.42, 0.28), (-6.26, 0.18), (-6.30, 0.30), (-6.38, 0.55), (-6.36, 0.95)]
    profile(Rp, "ripper_shank", [(-6.28, 0.98), (-6.52, 0.98), (-6.54, 0.60), (-6.44, 0.36), (-6.30, 0.26), (-6.34, 0.40), (-6.40, 0.60), (-6.40, 0.70), (-6.28, 0.70)], 0.07, x, GRF, bevel=0.01)
    profile(Rp, "ripper_tip", [(-6.30, 0.26), (-6.44, 0.36), (-6.40, 0.40), (-6.26, 0.22)], 0.075, x, WEAR, bevel=0.005)
    box(Rp, "ripper_pocket_pin", (0.12, 0.04, 0.04), (x, 0.92, -6.53), CH, bevel=0.005)

# =============================== ЗАДНЯЯ ПОЛУРАМА ===============================
Rr = collection("rear")
# лонжероны и поперечины
for sx in (-1, 1):
    box(Rr, "frame_rear_rail", (0.14, 0.50, 4.20), (sx * 0.40, 1.05, (-1.25 - 5.45) / 2), PAINT, bevel=0.03)
for zz in (-1.30, -2.05, -4.40, -5.30):
    box(Rr, "frame_rear_cross", (0.66, 0.30, 0.16), (0, 1.10, zz), PAINT, bevel=0.02)
# вилка шарнира сочленения
for (y0, y1) in ((0.62, 0.76), (1.44, 1.58)):
    pts = [(0.47, -1.30)] + [(0.36 * math.cos(a) + (0.11 if math.cos(a) > 0 else -0.11) * 0 , ART[2] + 0.36 * math.sin(a)) for a in []]
    pts = [(0.47, -1.30), (0.47, -0.90)] + [(0.36 * math.cos(a), ART[2] + 0.36 * math.sin(a)) for a in [math.pi * i / 12 for i in range(0, 13)]] + [(-0.47, -0.90), (-0.47, -1.30)]
    pts[2] = (0.47, ART[2]); pts[-3] = (-0.47, ART[2])
    plan(Rr, "frame_hinge_yoke", pts, y0, y1, PAINT, bevel=0.015)
box(Rr, "frame_hinge_web", (0.94, 0.68, 0.10), (0, 1.10, -1.25), PAINT, bevel=0.02)
cyl(Rr, "frame_hinge_pin", 0.07, 1.04, (0, 1.10, ART[2]), CH, 'y', 16, 0.008)
for y in (0.60, 1.60):
    cyl(Rr, "frame_hinge_cap", 0.11, 0.04, (0, y, ART[2]), ST, 'y', 20, 0.006)
for sx in (-1, 1):
    box(Rr, "frame_lug_artcyl", (0.12, 0.18, 0.18), (sx * 0.53, ARTC_R[1], ARTC_R[2]), PAINT, bevel=0.01)
    cyl(Rr, "frame_lug_artcyl_pin", 0.035, 0.26, (sx * ARTC_R[0], ARTC_R[1], ARTC_R[2]), CH, 'y', 12, 0.004)
# двигатель и КП (видны снизу между лонжеронами)
box(Rr, "frame_engine_block", (0.60, 0.55, 1.50), (0, 1.15, -3.95), ST, bevel=0.05)
box(Rr, "frame_gearbox", (0.62, 0.50, 0.90), (0, 0.95, -2.75), ST, bevel=0.05)
cyl(Rr, "frame_rear_axle", 0.17, 0.96, (0, AXY, ZT), ST, 'x', 24, 0.02)
box(Rr, "frame_final_drive", (0.60, 0.36, 0.60), (0, 0.80, ZT), ST, bevel=0.05)
# балансирная тележка
TANDEM = [(WZ[0] + 0.18, 0.44), (WZ[0] + 0.18, 1.00)] + arc((WZ[0], AXY), 0.30, math.pi / 2 - 0.6, -2.0, 6)[1:-1]
TANDEM = [(WZ[1] - 0.10, 0.48), (WZ[0] + 0.10, 0.48)] + arc((WZ[0] + 0.10, AXY), 0.24, -math.pi / 2, math.pi, 8)[1:-1] + \
         [(WZ[0] + 0.10, 0.96), (ZT + 0.35, 1.04), (ZT - 0.35, 1.04), (WZ[1] - 0.10, 0.96)] + arc((WZ[1] - 0.10, AXY), 0.24, math.pi / 2, math.pi, 8)[1:-1]
for sx in (-1, 1):
    profile(Rr, "frame_tandem", TANDEM, 0.22, sx * 0.77, PAINT, bevel=0.035, seg=3)
    cyl(Rr, "frame_tandem_pivot", 0.21, 0.20, (sx * 0.57, AXY, ZT), ST, 'x', 28, 0.02)
    cyl(Rr, "frame_tandem_cap", 0.18, 0.04, (sx * 0.895, AXY, ZT), ST, 'x', 24, 0.01)
    for z in WZ:
        cyl(Rr, "frame_tandem_hub", 0.22, 0.27, (sx * 1.015, AXY, z), ST, 'x', 28, 0.02)
        cyl(Rr, "frame_tandem_brake", 0.26, 0.05, (sx * 0.91, AXY, z), BK, 'x', 28, 0.01)
    for z in (ZT - 0.55, ZT + 0.55):
        cyl(Rr, "frame_tandem_plug", 0.05, 0.02, (sx * 0.885, 0.62, z), SL, 'x', 6, 0.003)
# площадки-крылья над тележкой
for sx in (-1, 1):
    xa, xb = 0.88, 1.50
    box(Rr, "fender_rear_deck", (xb - xa, 0.04, 3.40), (sx * (xa + xb) / 2, 1.60, ZT), PAINT, bevel=0.012)
    box(Rr, "fender_rear_lip", (0.035, 0.14, 3.40), (sx * (xb - 0.0175), 1.53, ZT), PAINT, bevel=0.008)
    for z in (ZT - 1.70, ZT + 1.70):
        box(Rr, "fender_rear_end", (xb - xa, 0.20, 0.035), (sx * (xa + xb) / 2, 1.49, z - 0.0175 * (1 if z > ZT else -1)), PAINT, bevel=0.008)
    for z in (ZT - 1.30, ZT, ZT + 0.80):
        box(Rr, "fender_rear_bracket", (xa + 0.10 - 0.47, 0.08, 0.10), (sx * (0.47 + xa + 0.10) / 2, 1.54, z), PAINT, bevel=0.01)
        box(Rr, "fender_rear_bracket", (0.08, 0.27, 0.10), (sx * 0.51, 1.405, z), PAINT, bevel=0.01)
    box(Rr, "fender_rear_tread", (xb - xa - 0.06, 0.012, 3.30), (sx * (xa + xb) / 2, 1.626, ZT), ST, bevel=0.003)
# площадка кабины и её опоры
plan(Rr, "frame_cab_deck", rounded_rect(-1.05, -2.40, 1.05, -0.78, 0.08, 4), 1.80, 1.95, PAINT, bevel=0.02)
for sx in (-1, 1):
    for z in (-1.40, -2.20):
        box(Rr, "frame_cab_post", (0.14, 0.50, 0.14), (sx * 0.40, 1.55, z), PAINT, bevel=0.015)
    box(Rr, "frame_cab_post", (0.14, 0.22, 0.14), (sx * 0.40, 1.69, -0.95), PAINT, bevel=0.015)
# ящик АКБ / бак под площадкой
for sx in (-1, 1):
    box(Rr, "tanks_side" if sx > 0 else "tanks_battery", (0.34, 0.42, 0.62), (sx * 0.69, 1.56, -1.95), PAINT, bevel=0.03)
    for k in range(3):
        box(Rr, "tanks_louver", (0.012, 0.03, 0.46), (sx * 0.865, 1.46 + k * 0.08, -1.95), BK, bevel=0.003)
    box(Rr, "tanks_support", (0.40, 0.05, 0.08), (sx * 0.67, 1.325, -1.95), PAINT, bevel=0.005)
cyl(Rr, "tanks_cap", 0.07, 0.05, (0.69, 1.795, -2.10), SL, 'y', 16, 0.006)
# лестницы к кабине (обе стороны, перед тележкой)
for sx in (-1, 1):
    for z in (-1.05, -1.40):
        box(Rr, "stairs_side", (0.04, 1.12, 0.05), (sx * 1.07, 1.37, z), BK, bevel=0.008)
    for k, yy in enumerate((0.88, 1.24, 1.58)):
        box(Rr, "stairs_tread", (0.16, 0.03, 0.36), (sx * 1.07, yy, -1.225), SL, bevel=0.006)
    box(Rr, "stairs_mount", (0.12, 0.06, 0.44), (sx * 1.02, 1.775, -1.225), BK, bevel=0.006)
# капот
HOOD = [(-2.45, 1.30), (-5.30, 1.30), (-5.30, 2.18), (-5.16, 2.31), (-2.62, 2.50), (-2.45, 2.40)]
hood = profile(Rr, "hood", HOOD, 1.44, 0, PAINT, bevel=0.04, seg=3)
for sx in (-1, 1):
    # решётки жалюзи на боковых дверцах
    for k in range(7):
        box(Rr, "hood_louver", (0.02, 0.025, 0.95), (sx * 0.722, 1.62 + k * 0.08, -4.35), BK, bevel=0.004)
    box(Rr, "hood_louver_frame", (0.012, 0.62, 1.05), (sx * 0.716, 1.86, -4.35), BK, bevel=0.004)
    for z in (-2.90, -3.75, -4.95):
        box(Rr, "hood_seam", (0.008, 1.0, 0.012), (sx * 0.722, 1.85, z), BK, bevel=0)
    box(Rr, "hood_handle", (0.03, 0.04, 0.16), (sx * 0.735, 2.12, -3.35), SL, bevel=0.006)
    box(Rr, "hood_skirt", (0.04, 0.12, 2.85), (sx * 0.70, 1.26, -3.875), BK, bevel=0.006)
# задняя облицовка радиатора
box(Rr, "hood_grille", (1.24, 0.68, 0.03), (0, 1.80, -5.305), M["grille"], bevel=0.005)
for k in range(8):
    box(Rr, "hood_grille_bar", (1.24, 0.03, 0.04), (0, 1.50 + k * 0.09, -5.315), PAINT, bevel=0.006)
for sx in (-1, 1):
    box(Rr, "hood_grille_frame", (0.08, 0.72, 0.05), (sx * 0.66, 1.80, -5.31), PAINT, bevel=0.01)
# задняя плита (крепление рыхлителя), фонари
box(Rr, "frame_rear_plate", (1.30, 0.86, 0.13), (0, 1.12, -5.515), PAINT, bevel=0.03)
for sx in (-1, 1):
    for s in (-1, 1):
        lugx(Rr, "frame_rear_lug", (RIP_P[2], RIP_P[1]), sx * 0.45 + s * 0.065, 0.03, 0.09, (-5.56, RIP_P[1]), PAINT)
        lugx(Rr, "frame_rear_lug", (RIP_CA[2], RIP_CA[1]), sx * RIP_CA[0] + s * 0.06, 0.03, 0.07, (-5.56, RIP_CA[1]), PAINT)
    cyl(Rr, "frame_rear_pin", 0.04, 0.22, (sx * 0.45, RIP_P[1], RIP_P[2]), CH, 'x', 12, 0.004)
    cyl(Rr, "frame_rear_pin", 0.03, 0.18, (sx * RIP_CA[0], RIP_CA[1], RIP_CA[2]), CH, 'x', 12, 0.004)
    box(Rr, "lights_rear_housing", (0.22, 0.14, 0.06), (sx * 0.52, 1.36, -5.61), BK, bevel=0.01)
    box(Rr, "lights_rear_tail", (0.09, 0.10, 0.012), (sx * 0.57, 1.36, -5.645), M["tail"], bevel=0.003)
    box(Rr, "lights_rear_amber", (0.09, 0.10, 0.012), (sx * 0.47, 1.36, -5.645), M["amber"], bevel=0.003)
# выхлоп, воздухоочиститель, поручни на капоте
cyl(Rr, "hood_muffler", 0.13, 0.50, (-0.32, 2.62, -3.05), ST, 'z', 20, 0.02)
for z in (-2.90, -3.20):
    box(Rr, "hood_muffler_strap", (0.10, 0.12, 0.04), (-0.32, 2.53, z), BK, bevel=0.005)
cyl(Rr, "hood_exhaust", 0.065, 0.60, (-0.32, 2.95, -3.27), ST, 'y', 18, 0.008)
cyl(Rr, "hood_exhaust_cap", 0.07, 0.04, (-0.32, 3.27, -3.25), BK, 'y', 18, 0.006, rot=(0.35, 0, 0))
tube(Rr, "hood_exhaust_elbow", [(-0.32, 2.62, -3.30), (-0.32, 2.66, -3.27)], 0.066, ST)
cyl(Rr, "hood_precleaner", 0.06, 0.40, (0.38, 2.68, -2.85), BK, 'y', 14, 0.006)
cyl(Rr, "hood_precleaner_bowl", 0.14, 0.22, (0.38, 2.98, -2.85), BK, 'y', 20, 0.02, r2=0.11)
cyl(Rr, "hood_filler", 0.07, 0.04, (0.40, 2.36, -4.75), SL, 'y', 16, 0.006)
for sx in (-1, 1):
    tube(Rr, "rails_hood", [(sx * 0.62, 2.40, -2.80), (sx * 0.62, 2.62, -2.80), (sx * 0.62, 2.50, -5.05), (sx * 0.62, 2.25, -5.05)], 0.02, BK)
# кабина
CZ0, CZ1, CX, CFL, CTOP = -2.30, -0.90, 0.82, 1.95, 3.40
def fz(y): return CZ1 + 0.18 * (y - 2.30) / 1.10
CAB = [(CZ0, CFL), (CZ1 - 0.14, CFL), (CZ1, 2.30), (fz(CTOP), CTOP), (CZ0 - 0.05, CTOP)]
cw = 2 * CX
shell = profile(Rr, "cab_shell", CAB, cw, 0, PAINT, bevel=0.03, seg=2)
cut(shell, profile(Rr, "tmp", [(z, max(y, CFL + 0.06)) for (z, y) in inset_poly(CAB, 0.05)], cw - 0.10, 0, PAINT, bevel=0))
# стёкла: большие боковые (дверь + задняя часть), лобовое до пола, заднее
WS1 = [(-1.55, 2.05), (CZ1 - 0.17, 2.05), (CZ1 - 0.06, 2.30), (fz(3.30) - 0.06, 3.30), (-1.55, 3.30)]
WS2 = [(-2.22, 2.40), (-1.65, 2.40), (-1.65, 3.30), (-2.24, 3.30)]
for w in (WS1, WS2):
    cut(shell, profile(Rr, "tmp", w, cw + 0.3, 0, PAINT, bevel=0))
    for sx in (-1, 1):
        profile(Rr, "cab_glass_side", w, 0.015, sx * (CX - 0.03), GL, bevel=0)
ang = math.atan2(0.18, 1.10)
cut(shell, box(Rr, "tmp", (cw - 0.12, 1.06, 0.40), (0, 2.85, fz(2.85)), PAINT, bevel=0, rot=(ang, 0, 0)))
profile(Rr, "cab_glass_front", [(CZ1 - 0.03, 2.28), (fz(3.36) - 0.03, 3.36), (fz(3.36) - 0.045, 3.36), (CZ1 - 0.045, 2.28)], cw - 0.10, 0, GL, bevel=0)
# нижнее лобовое стекло (обзор отвала)
cut(shell, box(Rr, "tmp", (cw - 0.30, 0.22, 0.50), (0, 2.13, CZ1 - 0.07), PAINT, bevel=0, rot=(0.5, 0, 0)))
profile(Rr, "cab_glass_lower", [(CZ1 - 0.15, 2.00), (CZ1 - 0.035, 2.26), (CZ1 - 0.05, 2.26), (CZ1 - 0.165, 2.00)], cw - 0.28, 0, GL, bevel=0)
cut(shell, box(Rr, "tmp", (cw - 0.24, 0.85, 0.30), (0, 2.85, CZ0 + 0.0), PAINT, bevel=0))
profile(Rr, "cab_glass_rear", [(CZ0 + 0.02, 2.42), (CZ0 + 0.02, 3.28), (CZ0 + 0.035, 3.28), (CZ0 + 0.035, 2.42)], cw - 0.20, 0, GL, bevel=0)
# стойки (чёрные накладки) и дверь
for sx in (-1, 1):
    tube(Rr, "cab_pillar", [(sx * (CX + 0.005), CFL + 0.05, CZ1 - 0.14), (sx * (CX + 0.005), 2.30, CZ1), (sx * (CX + 0.005), CTOP - 0.02, fz(CTOP))], 0.03, BK)
    box(Rr, "cab_pillar", (0.02, 1.40, 0.05), (sx * (CX + 0.005), 2.65, -1.60), BK, bevel=0.005)
box(Rr, "cab_handle", (0.04, 0.05, 0.18), (CX + 0.03, 2.55, -1.72), SL, bevel=0.008)
box(Rr, "cab_door_seam", (0.01, 0.02, 0.70), (CX + 0.003, 2.03, -1.90), BK, bevel=0)
# дворники
box(Rr, "cab_wiper", (0.02, 0.70, 0.02), (0.30, 2.80, fz(2.80) + 0.005), BK, rot=(ang, 0, 0.15), bevel=0)
box(Rr, "cab_wiper", (0.02, 0.70, 0.02), (-0.35, 2.80, fz(2.80) + 0.005), BK, rot=(ang, 0, 0.15), bevel=0)
# крыша с козырьком, фары, маяк, зеркала
box(Rr, "cab_roof", (cw + 0.14, 0.16, CZ1 - CZ0 + 0.50), (0, CTOP + 0.07, (CZ0 + CZ1) / 2 + 0.17), PAINT, bevel=0.05, seg=3, taper=(0.96, 0.95))
box(Rr, "cab_roof_lip", (cw + 0.06, 0.04, CZ1 - CZ0 + 0.40), (0, CTOP - 0.01, (CZ0 + CZ1) / 2 + 0.16), BK, bevel=0.012)
box(Rr, "cab_ac_unit", (0.80, 0.12, 0.60), (0, CTOP + 0.20, -1.80), PAINT, bevel=0.04)
for sx in (-1, 1):
    for xx in (0.30, 0.62):
        box(Rr, "lights_cab_front", (0.16, 0.11, 0.09), (sx * xx, CTOP + 0.09, CZ1 + 0.44), BK, bevel=0.015)
        box(Rr, "lights_cab_front_lens", (0.13, 0.08, 0.012), (sx * xx, CTOP + 0.09, CZ1 + 0.49), M["light"], bevel=0.003)
    box(Rr, "lights_cab_rear", (0.16, 0.11, 0.08), (sx * 0.55, CTOP + 0.09, CZ0 - 0.10), BK, bevel=0.015)
    box(Rr, "lights_cab_rear_lens", (0.13, 0.08, 0.012), (sx * 0.55, CTOP + 0.09, CZ0 - 0.145), M["light"], bevel=0.003)
    # зеркала на кронштейнах от передних стоек
    tube(Rr, "cab_mirror_arm", [(sx * (CX + 0.02), 3.05, fz(3.05) - 0.02), (sx * (CX + 0.30), 3.05, fz(3.05) - 0.02), (sx * (CX + 0.30), 2.95, fz(3.05) - 0.02)], 0.015, BK)
    box(Rr, "cab_mirror", (0.18, 0.28, 0.04), (sx * (CX + 0.32), 2.80, fz(3.05) - 0.02), BK, bevel=0.012)
cyl(Rr, "lights_beacon", 0.075, 0.03, (-0.45, CTOP + 0.165, -1.20), BK, 'y', 16, 0.004)
cyl(Rr, "lights_beacon", 0.06, 0.13, (-0.45, CTOP + 0.245, -1.20), M["amber"], 'y', 16, 0.01)
cyl(Rr, "cab_antenna", 0.008, 0.50, (0.55, CTOP + 0.40, -2.10), BK, 'y', 6, 0)
# поручни у двери
for sx in (-1, 1):
    tube(Rr, "rails_cab", [(sx * (CX + 0.02), 2.15, -2.10), (sx * (CX + 0.08), 2.15, -2.10), (sx * (CX + 0.08), 3.05, -2.10), (sx * (CX + 0.02), 3.05, -2.10)], 0.018, BK)
    tube(Rr, "rails_deck", [(sx * 1.00, 1.95, -0.85), (sx * 1.00, 2.75, -0.85), (sx * (CX + 0.02), 2.75, -0.95)], 0.02, BK)

# ---- QA: пересечения между узлами (QA=1) ----
if os.environ.get("QA"):
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    groups = {"rear": Rr, "front": F, "drawbar": Dr, "ring": Rg, "blade": Bl, "dozer": Dz, "ripper": Rp}
    data = []
    for g, c in groups.items():
        for o in c.objects:
            if o.type != 'MESH': continue
            bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
            vs = [v.co for v in bm.verts]
            lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
            hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
            data.append((g, o.name, BVHTree.FromBMesh(bm), lo, hi)); bm.free()
    for i in range(len(data)):
        for j in range(i + 1, len(data)):
            a_, b_ = data[i], data[j]
            if a_[0] == b_[0]: continue
            if any(a_[3][k] > b_[4][k] or b_[3][k] > a_[4][k] for k in range(3)): continue
            if a_[2].overlap(b_[2]): print("QA OVERLAP", a_[0], a_[1], "<->", b_[0], b_[1])
    print("QA DONE"); sys.exit(0)

# =============================== ВРЕМЕННАЯ СБОРКА ===============================
WHEELS = [(TX, ZF, False), (-TX, ZF, True)] + [(sx * TX, z, sx < 0) for z in WZ for sx in (1, -1)]
inst = []
def place_wheel(x, z, flip):
    out = []
    for o in W.objects:
        d = o.copy(); d.data = o.data
        m = Matrix.Translation(B(x, AXY, z))
        if flip: m = m @ Matrix.Rotation(math.pi, 4, 'Z')
        d.matrix_world = m @ o.matrix_world
        bpy.context.scene.collection.objects.link(d); out.append(d)
    inst.extend(out); return out
wfl = place_wheel(*WHEELS[0])
for w in WHEELS[1:]: place_wheel(*w)
for o in W.objects: o.hide_render = True
AO = int(os.environ.get("AO_SAMPLES", "20"))
for c, dh in ((Rr, 1.6), (F, 1.4), (Dr, 1.4), (Rg, 1.2), (Bl, 1.0), (Dz, 1.2), (Rp, 1.2)):
    bake_ao_and_dirt(c, samples=AO, dirt_height=dh, dirt_amount=0.4)
bake_ao_and_dirt(None, samples=AO, dirt_height=1.8, dirt_amount=0.35, objs=wfl)
for o in W.objects: o.hide_render = False

# ---- экспорт ----
def shift(colls, p, sign):
    for c in colls:
        for o in c.objects: o.matrix_world = Matrix.Translation(B(*p) * sign) @ o.matrix_world
def recolor(colls, a, b):
    for c in colls:
        for o in c.objects:
            if o.type != 'MESH': continue
            for i, m_ in enumerate(o.data.materials):
                if m_ == a: o.data.materials[i] = b
def export_set(colls, path):
    bpy.ops.object.select_all(action='DESELECT')
    for c in colls:
        for o in c.objects: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_apply=True,
                              export_vertex_color='ACTIVE', export_normals=True, export_materials='EXPORT', export_yup=True)
G = lambda n: os.path.join(OUT, n)
shift([F], ART, -1)
for tag, pm in (("yellow", PY), ("orange", PO)):
    recolor([Rr, F], PY, pm)
    export_set([Rr], G(f"sdm25_rear_{tag}.glb")); export_set([F], G(f"sdm25_front_{tag}.glb"))
    recolor([Rr, F], pm, PY)
shift([F], ART, 1)
for colls, p, fn in (([Dr, Rg], CIRC_BALL, "sdm25_circle.glb"), ([Dr], CIRC_BALL, "sdm25_drawbar.glb"), ([Rg], C0, "sdm25_ring.glb"),
                     ([Bl], BLADE_P, "sdm25_blade.glb"), ([Dz], DOZ_P, "sdm25_dozer.glb"), ([Rp], RIP_P, "sdm25_ripper.glb")):
    shift(colls, p, -1); export_set(colls, G(fn)); shift(colls, p, 1)
export_set([W], G("sdm25_wheel.glb"))
print("EXPORT OK", OUT)

# =============================== ПРЕВЬЮ ===============================
def hcyl(coll, a, b, rb, rr, m=None):
    A, Bp = Vector(a), Vector(b); d = Bp - A; L = d.length; u = d / L
    def seg(name, r, t0, t1, mm): tube(coll, name, [tuple(A + u * (L * t0)), tuple(A + u * (L * t1))], r, mm, seg=16)
    seg("cyl_barrel", rb, 0.0, 0.58, m or PAINT); seg("cyl_rod", rr, 0.55, 1.0, CH)
if os.environ.get("PREVIEW", "1") == "1":
    PV = collection("preview_only")
    mx = lambda p, s: (s * p[0], p[1], p[2])
    for s in (-1, 1):
        hcyl(PV, mx(LIFT_TOP, s), mx(LIFT_BOT, s), 0.065, 0.04)
        hcyl(PV, mx(ARTC_R, s), mx(ARTC_F, s), 0.055, 0.032)
        hcyl(PV, mx(RIP_CA, s), mx(RIP_CB, s), 0.06, 0.035)
    hcyl(PV, SIDE_TOP, SIDE_BOT, 0.055, 0.032)
    hcyl(PV, BSS_A, BSS_B, 0.05, 0.03)
    hcyl(PV, DOZ_CA, DOZ_CB, 0.065, 0.04)
    if os.environ.get("ORANGE"): recolor([Rr, F, PV], PY, PO)
    for o in W.objects: o.hide_render = True
    s = int(os.environ.get("PREVIEW_SAMPLES", "40"))
    SEL = os.environ.get("PREVIEW_SET", "fl,rr,side,blade").split(",")
    for tag, fn, tgt, cam, kw in (
            ("fl", "preview_front_left.png", (0, 1.5, 0.0), (11.0, 4.5, 11.0), {}),
            ("rr", "preview_rear_right.png", (0, 1.5, -1.5), (-10.5, 4.8, -11.0), {}),
            ("side", "ortho_side.png", (0, 1.9, -0.4), (40.0, 1.9, -0.4), dict(ortho=12.8, res=(1600, 800))),
            ("top", "ortho_top.png", (0, 0, -0.4), (0.01, 40.0, -0.4), dict(ortho=12.8, res=(1600, 800))),
            ("blade", "qa_blade.png", (0, 0.9, 0.9), (4.2, 2.2, 4.6), {})):
        if tag in SEL: _preview(os.path.join(OUT, fn), tgt, cam, samples=s if "ortho" not in kw else 8, **kw)
    print("PREVIEW OK")
