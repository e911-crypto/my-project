"""Komatsu PC1250SP-7 — модель для игры (Blender bpy). Запуск: python tools/blender/pc1250.py -- <папка>
Узлы экспортируются отдельно, каждый с началом координат на своём шарнире (как в game/scripts/sim/excavator.gd):
  pc1250_under.glb  — ходовая (начало — центр на грунте)
  pc1250_upper.glb  — поворотная платформа (начало — ось поворота на высоте 1,75 м = верх опорно-поворотного круга)
  pc1250_boom.glb   — стрела (начало — пята стрелы; вершина — BOOM_TIP)
  pc1250_stick.glb  — рукоять (начало — шарнир на стреле; низ — STICK_TIP)
  pc1250_bucket.glb — ковш (начало — шарнир на рукояти)
Гидроцилиндры не запекаются (их рисует игра, точки — CYLS ниже).
Система координат Godot: x — левый борт (кабина), y — вверх, z — вперёд.

Размеры (Komatsu PC1250SP-7, спецификация RitchieSpecs по данным Komatsu):
  ширина по гусеницам 4600 мм (15'1"), колея 3910 мм (12'10"), башмак 700 мм, 48 башмаков на сторону,
  длина опорной поверхности 5000 мм (16'5"), 8 опорных и 3 поддерживающих катка на сторону,
  высота до верха кабины 3940 мм (12'11"), просвет под противовесом 1780 мм (5'10"),
  радиус поворота хвоста 4880 мм (16'), стрела 7,8 м / рукоять 3,4 м (SP), транспортная высота ≈ 6,3 м.
Обводы платформы, кабины, стрелы и ковша — по фото docs/reference/pc1250_*.jpg."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *
import bpy
from mathutils import Matrix, Vector

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/pc1250'
os.makedirs(OUT, exist_ok=True)
reset()
M = std_mats()
Y, YW, BK, ST, SL, CH = M["yellow"], M["yellow_worn"], M["black"], M["steel"], M["steel_light"], M["chrome"]
DG = mat("dark_grey", (0.06, 0.062, 0.066), 0.6, 0.4)
TRACK = mat("track_steel", (0.075, 0.07, 0.065), 0.8, 0.6)
BLUE = mat("komatsu_blue", (0.012, 0.04, 0.3), 0.4)
GL = M["glass"]

# ---- интерфейс с игрой (excavator.gd / pc1250.gd) ----
UP_Y = 1.75                      # ось поворота: верх опорно-поворотного круга над грунтом
BOOM_PIV = (-0.3, 1.5, 0.9)      # пята стрелы в системе платформы
BOOM_TIP = (0.0, 2.05, 7.7)      # шарнир рукояти в системе стрелы (стрела 7,97 м по осям)
STICK_TIP = (0.0, -3.5, 0.15)    # шарнир ковша в системе рукояти (рукоять 3,4 м)
# гидроцилиндры: (узел A, точка A, узел B, точка B, радиус) — как HydCyl.new(...) в excavator.gd
CYLS = [("upper", (-0.85, 0.75, 2.4), "boom", (-0.55, 1.6, 3.4), 0.21),
        ("upper", (0.25, 0.75, 2.4), "boom", (0.55, 1.6, 3.4), 0.21),
        ("boom", (0.0, 3.25, 3.7), "stick", (0.0, 0.85, -1.0), 0.2),
        ("stick", (0.0, -0.1, 0.98), "bucket", (0.0, 0.35, 0.6), 0.16)]

# ---- ходовая ----
GAUGE = 1.955                    # половина колеи 3910 мм
SHOE = 0.7
TL = 2.515                       # оси ленивца/звёздочки: ±2,515 (опорная длина 5,03 м)
R_ = 0.66                        # радиус огибания ленты (по середине башмака)
SY = R_ + 0.10                   # высота осей: низ грунтозацепа ровно на грунте
NSHOE = 48

def arc(cz, cy, r, a0, a1, n):
    return [(cz + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]

def pin(coll, name, p, r, w, m=ST):
    cyl(coll, name, r, w, p, m, 'x', 24, 0.015)

# ======================= ХОДОВАЯ ЧАСТЬ =======================
U = collection("under")
for sx in (-1, 1):
    x = sx * GAUGE
    # рама гусеницы: коробка с наклонными торцами, щитки катков
    profile(U, "under_trackframe", [(-TL + 0.55, 0.58), (TL - 0.55, 0.58), (TL - 0.15, 0.78), (TL - 0.35, 1.02), (-TL + 0.35, 1.02), (-TL + 0.15, 0.78)], 0.62, x, BK, bevel=0.04, seg=2)
    profile(U, "under_trackframe_guard", [(-TL + 0.7, 0.4), (TL - 0.7, 0.4), (TL - 0.6, 0.62), (-TL + 0.6, 0.62)], 0.05, x + sx * 0.33, BK, bevel=0.015)
    for k in range(5):
        box(U, "under_trackframe_rib", (0.07, 0.4, 0.08), (x + sx * 0.335, 0.8, -1.6 + k * 0.8), BK, bevel=0.01)
    # ленивец (спереди) и звёздочка (сзади)
    cyl(U, "under_idler", 0.47, 0.6, (x, SY, TL), DG, 'x', 40, 0.03)
    cyl(U, "under_idler_flange", 0.53, 0.2, (x, SY, TL), DG, 'x', 40, 0.02)
    cyl(U, "under_idler_hub", 0.22, 0.7, (x, SY, TL), ST, 'x', 24, 0.02)
    box(U, "under_idler_yoke", (0.5, 0.3, 0.9), (x, SY, TL - 0.5), BK, bevel=0.03)
    cyl(U, "under_sprocket", 0.5, 0.18, (x, SY, -TL), DG, 'x', 40, 0.02)
    cyl(U, "under_sprocket_drive", 0.42, 0.42, (x - sx * 0.3, SY, -TL), BK, 'x', 32, 0.03)
    cyl(U, "under_sprocket_cap", 0.28, 0.12, (x - sx * 0.56, SY, -TL), ST, 'x', 24, 0.02)
    for i in range(11):
        a = 2 * math.pi * (i + 0.5) / 11
        rr = 0.53
        box(U, "under_sprocket_tooth", (0.17, 0.12, 0.16), (x, SY + math.cos(a) * rr, -TL + math.sin(a) * rr), ST, rot=(a, 0, 0), bevel=0.02)
    # 8 опорных катков на звеньях цепи, 3 поддерживающих
    for i in range(8):
        z = -TL + 0.62 + i * (2 * TL - 1.24) / 7
        cyl(U, "under_roller", 0.19, 0.4, (x, 0.47, z), DG, 'x', 24, 0.02)
        for s2 in (-1, 1):
            cyl(U, "under_roller_flange", 0.25, 0.06, (x + s2 * 0.3, 0.47, z), ST, 'x', 24, 0.01)
        box(U, "under_roller_bracket", (0.66, 0.1, 0.24), (x, 0.62, z), BK, bevel=0.01)
    for z in (-1.35, 0.0, 1.35):
        cyl(U, "under_carrier", 0.15, 0.32, (x, 1.09, z), DG, 'x', 20, 0.02)
        box(U, "under_carrier_bracket", (0.12, 0.3, 0.22), (x - sx * 0.25, 1.05, z), BK, bevel=0.01)
    # лента: 48 башмаков 700 мм с грунтозацепом и двумя рельсами звеньев
    straight = 2 * TL; per = 2 * straight + 2 * math.pi * R_
    for i in range(NSHOE):
        d = per * (i + 0.5) / NSHOE
        if d < straight: z, y, a = -TL + d, SY - R_, 0.0
        elif d < straight + math.pi * R_: q = (d - straight) / R_; z, y, a = TL + math.sin(q) * R_, SY - math.cos(q) * R_, q
        elif d < 2 * straight + math.pi * R_: z, y, a = TL - (d - straight - math.pi * R_), SY + R_, math.pi
        else: q = (d - 2 * straight - math.pi * R_) / R_; z, y, a = -TL - math.sin(q) * R_, SY + math.cos(q) * R_, math.pi + q
        ny, nz = math.cos(a), -math.sin(a)          # нормаль внутрь (к оси обвода)
        L = per / NSHOE
        box(U, "track_shoe", (SHOE, 0.08, L - 0.03), (x, y, z), TRACK, rot=(-a, 0, 0), bevel=0.015)
        box(U, "track_grouser", (SHOE - 0.03, 0.06, 0.07), (x, y - ny * 0.07, z - nz * 0.07 - math.cos(a) * 0.06), TRACK, rot=(-a, 0, 0), bevel=0.012)
        for s2 in (-1, 1):
            box(U, "track_link", (0.11, 0.14, L - 0.02), (x + s2 * 0.2, y + ny * 0.11, z + nz * 0.11), DG, rot=(-a, 0, 0), bevel=0.015)
        box(U, "track_bushing", (0.3, 0.09, 0.09), (x, y + ny * 0.12, z + nz * 0.12 + math.cos(a) * L * 0.5), ST, rot=(-a, 0, 0), bevel=0.02)
# центральная рама (X-образная) и опорно-поворотный круг
box(U, "under_center", (2.4, 0.62, 2.6), (0, 1.17, 0), BK, bevel=0.08, seg=3)
box(U, "under_center_belly", (1.6, 0.25, 1.8), (0, 0.85, 0), BK, bevel=0.06)
for sx in (-1, 1):
    for sz in (-1, 1):
        profile(U, "under_center_leg", [(sz * 0.45, 0.72), (sz * 1.55, 0.62), (sz * 1.55, 1.02), (sz * 0.45, 1.45)], 0.5, sx * 1.42, BK, bevel=0.04)
cyl(U, "under_swing_base", 1.42, 0.12, (0, 1.53, 0), BK, 'y', 56, 0.02)
cyl(U, "under_swing_ring", 1.48, 0.14, (0, 1.66, 0), DG, 'y', 56, 0.02)
for i in range(24):
    a = 2 * math.pi * i / 24
    cyl(U, "under_swing_bolt", 0.035, 0.05, (math.cos(a) * 1.36, 1.615, math.sin(a) * 1.36), SL, 'y', 8, 0.0)

# ======================= ПОВОРОТНАЯ ПЛАТФОРМА (начало — ось поворота) =======================
P = collection("upper")
W2 = 2.3                         # половина ширины платформы
DECK = 0.62                      # верх настила (≈2,37 м над грунтом)
HT = 1.95                        # верх капота (≈3,7 м)
ZR, ZF = -3.55, 2.6              # от противовеса до передней кромки
# поворотная рама и настил
profile(P, "upper_frame", [(-3.6, 0.0), (2.2, 0.0), (2.75, 0.25), (2.75, 0.55), (-3.6, 0.55)], 2.0, -0.35, BK, bevel=0.05)
box(P, "upper_deck", (2 * W2, 0.1, ZF - ZR), (0, DECK - 0.05, (ZF + ZR) / 2), BK, bevel=0.02)
box(P, "upper_deck_skirt", (2 * W2 + 0.04, 0.2, ZF - ZR - 0.1), (0, DECK - 0.17, (ZF + ZR) / 2), DG, bevel=0.02)
for sx in (-1, 1):
    profile(P, "upper_deck_side", [(ZR, 0.25), (ZF - 0.3, 0.25), (ZF, DECK - 0.1), (ZR, DECK - 0.1)], 0.6, sx * (W2 - 0.3), BK, bevel=0.03)
# противовес: скруглённая корма (радиус хвоста 4,88 м), плоский центр под надпись
cw = [(-W2, ZR), (W2, ZR), (W2, -4.05)] + [(1.55 + 0.75 * math.cos(math.radians(a)), -4.05 + 0.65 * math.sin(math.radians(a))) for a in range(-15, -91, -15)] + \
     [(-1.55 - 0.75 * math.cos(math.radians(a)), -4.05 + 0.65 * math.sin(math.radians(a))) for a in range(-90, -14, 15)] + [(-W2, -4.05)]
plan(P, "upper_cw", cw, 0.03, 1.72, Y, bevel=0.07)
plan(P, "upper_cw_cap", [(x * 0.97, z + 0.03) for x, z in cw], 1.72, 1.8, Y, bevel=0.03)
text3d(P, "upper_cw_text", "KOMATSU", 0.36, (0, 1.12, -4.705), (0, math.pi, 0), BLUE, depth=0.015)
for sx in (-1, 1):
    box(P, "lights_tail", (0.26, 0.12, 0.04), (sx * 1.85, 1.45, -4.33), M["tail"], rot=(0, sx * 0.55, 0), bevel=0.01)
# моторный капот (по всей ширине от противовеса до середины)
profile(P, "upper_hood", [(ZR, DECK), (-0.35, DECK), (-0.35, HT - 0.12), (-0.5, HT), (ZR, HT)], 2 * W2 - 0.05, 0, Y, bevel=0.06, seg=3)
box(P, "upper_hood_top", (2 * W2 - 0.4, 0.04, 2.9), (0, HT + 0.02, -2.05), YW, bevel=0.015)
for i in range(5):     # продольные швы панелей капота
    box(P, "upper_hood_seam", (0.04, 0.02, 2.9), (-1.6 + i * 0.8, HT + 0.045, -2.05), BK, bevel=0.005)
# радиатор: большой чёрный кожух с решёткой на правом борту (как на фото)
box(P, "upper_rad", (1.3, HT + 0.32 - DECK, 1.55), (-W2 + 0.62, (HT + 0.32 + DECK) / 2, -2.75), BK, bevel=0.05, seg=2)
box(P, "upper_rad_grille", (0.04, 1.35, 1.32), (-W2 - 0.04, 1.42, -2.75), M["grille"], bevel=0.005)
for i in range(16):
    box(P, "upper_rad_louver", (0.08, 0.035, 1.32), (-W2 - 0.05, 0.82 + i * 0.08, -2.75), DG, rot=(0, 0, 0.35), bevel=0.004)
box(P, "upper_rad_top", (1.3, 0.04, 1.55), (-W2 + 0.62, HT + 0.33, -2.75), DG, bevel=0.01)
# боковые панели правого борта: жалюзи, полосы, табличка PC1250
box(P, "upper_panel_louvers", (0.02, 0.85, 0.6), (-W2 - 0.005, 1.25, -1.6), YW, bevel=0.004)
for i in range(12):
    box(P, "upper_louver", (0.04, 0.03, 0.56), (-W2 - 0.02, 0.88 + i * 0.065, -1.6), DG, bevel=0.004)
for sx in (-1, 1):
    xs = sx * (W2 + 0.005)
    zc = -0.85 if sx < 0 else -1.6
    for j in range(3):
        box(P, "upper_stripe", (0.012, 0.07, 0.9), (xs, 1.62 - j * 0.12, zc), BLUE, bevel=0.0)
    box(P, "upper_plate", (0.012, 0.55, 0.9), (xs, 1.0, zc), M["black"], bevel=0.0)
    text3d(P, "upper_decal", "PC1250", 0.22, (sx * (W2 + 0.012), 1.08, zc), (0, sx * math.pi / 2, 0), mat("decal_yellow", (0.95, 0.6, 0.02), 0.4), depth=0.006)
    text3d(P, "upper_decal", "SP", 0.16, (sx * (W2 + 0.012), 0.86, zc), (0, sx * math.pi / 2, 0), M["white"], depth=0.006)
    for z in (-3.4, -0.5):    # петли/замки дверей
        box(P, "upper_hinge", (0.03, 0.06, 0.12), (sx * (W2 + 0.01), 1.6, z), DG, bevel=0.005)
text3d(P, "upper_decal", "KOMATSU", 0.12, (-(W2 + 0.012), 0.75, -0.3), (0, -math.pi / 2, 0), BLUE, depth=0.006)
# правый передний отсек: топливный бак и площадка под стрелой
profile(P, "upper_fuel", [(-0.35, DECK), (1.1, DECK), (1.1, 1.55), (0.95, 1.7), (-0.35, 1.7)], 1.15, -W2 + 0.58, Y, bevel=0.05, seg=2)
cyl(P, "upper_fuel_cap", 0.1, 0.08, (-W2 + 0.55, 1.74, 0.3), ST, 'y', 16, 0.01)
# левый передний: гидробак за кабиной
profile(P, "upper_tank", [(-0.35, DECK), (0.45, DECK), (0.45, 1.85), (0.3, 2.0), (-0.35, 2.0)], 1.5, W2 - 0.76, Y, bevel=0.05, seg=2)
for z in (-0.1, 0.2):
    box(P, "upper_tank_gauge", (0.015, 0.25, 0.08), (W2 + 0.0, 1.35, z), CH, bevel=0.004)
# кронштейны пяты стрелы и цилиндров стрелы (на передней части рамы)
for dx in (-0.76, 0.76):
    profile(P, "upper_boom_lug", [(0.0, 0.0), (1.55, 0.0), (1.55, 1.25), (1.2, 1.95), (0.55, 1.95), (0.15, 1.3)], 0.18, BOOM_PIV[0] + dx, BK, bevel=0.03)
    cyl(P, "upper_boom_boss", 0.36, 0.24, (BOOM_PIV[0] + dx, BOOM_PIV[1], BOOM_PIV[2]), BK, 'x', 32, 0.02)
for xc in (-0.85, 0.25):
    for dx in (-0.2, 0.2):
        profile(P, "upper_cyl_lug", [(1.9, 0.3), (2.75, 0.3), (2.75, 0.62), (2.62, 1.0), (2.18, 1.0), (1.9, 0.62)], 0.08, xc + dx, BK, bevel=0.015)
        cyl(P, "upper_cyl_boss", 0.2, 0.12, (xc + dx, 0.75, 2.4), BK, 'x', 24, 0.01)
    pin(P, "upper_cyl_pin", (xc, 0.75, 2.4), 0.08, 0.6)
# площадка у правого борта перед баком, ступени
box(P, "upper_walk", (1.1, 0.05, 1.45), (-W2 + 0.55, DECK + 0.02, 1.85), SL, bevel=0.01)
# кабина: нижний пьедестал жёлтый, верх — чёрный каркас с большим остеклением
CX0, CX1 = 0.42, W2 - 0.02
cxm, cw_ = (CX0 + CX1) / 2, CX1 - CX0
CZ0, CZ1 = 0.55, 2.62
CAB_Y1 = 2.19                    # верх кабины 3,94 м над грунтом
box(P, "cab_base", (cw_ + 0.04, 0.32, CZ1 - CZ0 + 0.04), (cxm, DECK + 0.16, (CZ0 + CZ1) / 2), Y, bevel=0.04)
CAB = [(CZ0, 0.94), (CZ1, 0.94), (CZ1 + 0.06, 1.25), (CZ1 - 0.1, CAB_Y1), (CZ0 + 0.1, CAB_Y1), (CZ0, CAB_Y1 - 0.1)]
shell = profile(P, "cab_shell", CAB, cw_, cxm, BK, bevel=0.05, seg=3)
CAB_FL = 1.0                     # пол кабины (салон по фото брошюры PC1250-11R)
cut(shell, box(P, "tmp", (cw_ - 0.12, CAB_Y1 - CAB_FL - 0.06, CZ1 - CZ0 - 0.12), (cxm, (CAB_Y1 - 0.06 + CAB_FL) / 2, (CZ0 + CZ1) / 2), BK, bevel=0))
lp = box(P, "cab_lower_panel", (cw_ + 0.01, 0.3, CZ1 - CZ0 - 0.1), (cxm, 1.1, (CZ0 + CZ1) / 2), Y, bevel=0.03)
cut(lp, box(P, "tmp", (cw_ - 0.1, 0.4, CZ1 - CZ0 - 0.2), (cxm, 1.1, (CZ0 + CZ1) / 2), Y, bevel=0))
box(P, "cab_roof", (cw_ + 0.08, 0.08, CZ1 - CZ0 + 0.08), (cxm, CAB_Y1 + 0.03, (CZ0 + CZ1) / 2 - 0.02), Y, bevel=0.03)
# остекление (рамы — чёрные стойки корпуса)
ang = math.atan2(0.16, CAB_Y1 - 1.25)
box(P, "cab_glass_front", (cw_ - 0.16, CAB_Y1 - 1.38, 0.03), (cxm, (CAB_Y1 + 1.25) / 2 + 0.01, CZ1 - 0.02 + 0.012), GL, rot=(-ang, 0, 0), bevel=0.0)
box(P, "cab_glass_front_low", (cw_ - 0.16, 0.22, 0.03), (cxm, 1.1, CZ1 + 0.012), GL, bevel=0.0)
for sx, xx in ((1, CX1), (-1, CX0)):
    # переднее боковое (на левом борту — дверь), заднее боковое
    profile(P, "cab_glass_side", [(CZ1 - 0.12, 1.3), (CZ1 - 0.2, CAB_Y1 - 0.08), (CZ0 + 1.05, CAB_Y1 - 0.08), (CZ0 + 1.05, 1.3)], 0.03, xx + sx * 0.008, GL, bevel=0.0)
    profile(P, "cab_glass_side", [(CZ0 + 0.95, 1.05 if sx > 0 else 1.3), (CZ0 + 0.95, CAB_Y1 - 0.08), (CZ0 + 0.15, CAB_Y1 - 0.08), (CZ0 + 0.1, 1.3)], 0.03, xx + sx * 0.008, GL, bevel=0.0)
box(P, "cab_glass_rear", (cw_ - 0.3, 0.75, 0.03), (cxm, 1.72, CZ0 - 0.008), GL, bevel=0.0)
# оконные проёмы прорезаны в корпусе: изнутри видно наружу (как на фото салона в брошюре, стр. 7)
cut(shell, box(P, "tmp", (cw_ - 0.16, CAB_Y1 - 1.38, 0.3), (cxm, (CAB_Y1 + 1.25) / 2 + 0.01, CZ1 - 0.02), GL, rot=(-ang, 0, 0), bevel=0))
for _o in (shell, lp): cut(_o, box(P, "tmp", (cw_ - 0.16, 0.22, 0.3), (cxm, 1.1, CZ1), GL, bevel=0))
for xx in (CX1, CX0):
    cut(shell, box(P, "tmp", (0.3, CAB_Y1 - 0.08 - 1.3, CZ1 - 0.2 - (CZ0 + 1.05)), (xx, (CAB_Y1 - 0.08 + 1.3) / 2, (CZ1 - 0.2 + CZ0 + 1.05) / 2), GL, bevel=0))
    cut(shell, box(P, "tmp", (0.3, CAB_Y1 - 0.08 - 1.3, 0.8), (xx, (CAB_Y1 - 0.08 + 1.3) / 2, CZ0 + 0.55), GL, bevel=0))
cut(shell, box(P, "tmp", (cw_ - 0.3, 0.75, 0.3), (cxm, 1.72, CZ0), GL, bevel=0))
# дверь на левом борту: контур, ручка
for (a, b) in (((CZ0 + 0.1, 0.96), (CZ0 + 0.1, CAB_Y1 - 0.05)), ((CZ0 + 1.0, 0.96), (CZ0 + 1.0, CAB_Y1 - 0.05)), ((CZ0 + 0.1, 0.97), (CZ0 + 1.0, 0.97))):
    tube(P, "cab_door_seam", [(CX1 + 0.012, a[1], a[0]), (CX1 + 0.012, b[1], b[0])], 0.012, DG, seg=6)
box(P, "cab_door_handle", (0.04, 0.04, 0.2), (CX1 + 0.03, 1.2, CZ0 + 0.85), CH, bevel=0.01)
# интерьер: кресло, пульты
from cab_int import pc1250_interior
SEAT_PT = pc1250_interior(P, M, CX0, CX1, CZ0, CZ1, CAB_FL, CAB_Y1, BK)
# огни и маячок на крыше кабины
for xx in (CX0 + 0.25, CX1 - 0.25):
    box(P, "lights_cab", (0.26, 0.16, 0.14), (xx, CAB_Y1 + 0.15, CZ1 - 0.15), BK, bevel=0.02)
    box(P, "lights_cab_lens", (0.2, 0.11, 0.02), (xx, CAB_Y1 + 0.15, CZ1 - 0.07), M["light"], bevel=0.005)
    box(P, "lights_cab_stand", (0.06, 0.06, 0.06), (xx, CAB_Y1 + 0.08, CZ1 - 0.15), BK, bevel=0.0)
cyl(P, "cab_beacon", 0.08, 0.14, (cxm, CAB_Y1 + 0.14, CZ0 + 0.4), M["amber"], 'y', 16, 0.01)
cyl(P, "cab_beacon_base", 0.1, 0.04, (cxm, CAB_Y1 + 0.09, CZ0 + 0.4), BK, 'y', 16, 0.0)
# выхлоп и воздухозаборник на капоте
for x in (-0.9, -1.25):
    cyl(P, "upper_exhaust", 0.12, 0.55, (x, HT + 0.3, -1.4), ST, 'y', 16, 0.01)
    cyl(P, "upper_exhaust_tip", 0.13, 0.06, (x, HT + 0.58, -1.4), DG, 'y', 16, 0.0)
cyl(P, "upper_airfilter", 0.2, 0.55, (0.6, HT + 0.27, -1.0), DG, 'y', 20, 0.02)
cyl(P, "upper_airfilter_cap", 0.24, 0.08, (0.6, HT + 0.58, -1.0), BK, 'y', 20, 0.02)
# поручни по периметру капота (жёлтые трубы, стойки на капоте)
RH = 1.0
def rail_path(pts, posts=True, base=HT + 0.04):
    for yy in (RH, RH * 0.5):
        tube(P, "rails_run", [(x, base + yy, z) for x, z in pts], 0.026, Y)
    if posts:
        for i, (x, z) in enumerate(pts):
            tube(P, "rails_post", [(x, base, z), (x, base + RH, z)], 0.03, Y)
            box(P, "rails_foot", (0.1, 0.03, 0.1), (x, base + 0.01, z), Y, bevel=0.005)
rail_path([(W2 - 0.12, -0.45), (W2 - 0.12, -1.7), (W2 - 0.12, -3.3), (0.9, -3.3)])
rail_path([(-W2 + 1.4, -3.3), (-W2 + 1.4, -2.0), (-W2 + 0.15, -1.75), (-W2 + 0.15, -0.5)])
# поручень у площадки и перед кабиной
for x0, x1, z0, z1 in ((-W2 + 0.08, -W2 + 0.08, 1.2, ZF - 0.08), (-W2 + 0.08, -1.0, ZF - 0.08, ZF - 0.08)):
    for yy in (1.0, 0.5):
        tube(P, "rails_walk", [(x0, DECK + yy, z0), (x1, DECK + yy, z1)], 0.026, Y)
    for t in (0.0, 0.5, 1.0):
        tube(P, "rails_walk_post", [(x0 + (x1 - x0) * t, DECK, z0 + (z1 - z0) * t), (x0 + (x1 - x0) * t, DECK + 1.0, z0 + (z1 - z0) * t)], 0.03, Y)
for sx in (1,):
    pts = [(CX0 + 0.05, ZF + 0.05), (W2 + 0.05, ZF + 0.05)]
    box(P, "rails_cab_landing", (W2 - CX0 + 0.1, 0.05, 0.4), (cxm + 0.02, DECK + 0.02, ZF - 0.12 + 0.2), SL, bevel=0.01)
# лестница доступа у левого переднего угла (откидная), поручни к двери кабины
for xr in (W2 - 0.6, W2 - 0.05):
    box(P, "stairs_stringer", (0.05, DECK + 0.32, 0.08), (xr, (DECK - 0.32) / 2, ZF + 0.3), Y, bevel=0.01)
    tube(P, "stairs_rail", [(xr, DECK, ZF + 0.3), (xr, DECK + 1.0, ZF + 0.3), (xr, DECK + 1.0, ZF - 0.2)], 0.025, Y)
box(P, "stairs_bracket", (0.6, 0.08, 0.35), (W2 - 0.32, DECK - 0.08, ZF + 0.15), Y, bevel=0.01)
for k in range(3):
    box(P, "stairs_tread", (0.52, 0.03, 0.18), (W2 - 0.32, -0.25 + k * 0.3, ZF + 0.3), SL, bevel=0.005)
tube(P, "rails_cab", [(CX1 + 0.12, DECK + 0.1, CZ1 - 0.2), (CX1 + 0.12, 1.95, CZ1 - 0.2)], 0.022, Y)
for zz in (CZ1 - 0.2,):
    for yy in (DECK + 0.1, 1.95):
        tube(P, "rails_cab", [(CX1 + 0.12, yy, zz), (CX1 - 0.01, yy, zz)], 0.02, Y)
# фара на гидробаке
box(P, "lights_tank", (0.28, 0.2, 0.16), (W2 - 0.45, 2.1, 0.28), BK, bevel=0.02)
box(P, "lights_tank_lens", (0.22, 0.14, 0.02), (W2 - 0.45, 2.1, 0.37), M["light"], bevel=0.005)
box(P, "lights_tank_stand", (0.08, 0.1, 0.08), (W2 - 0.45, 2.02, 0.28), BK, bevel=0.0)

# ======================= СТРЕЛА (начало — пята) =======================
Bm = collection("boom")
BT = [(-0.15, 0.42), (0.35, 0.82), (2.9, 3.0), (3.75, 2.92), (7.0, 2.55)]        # верхний пояс
BB = [(7.2, 1.48), (3.65, 1.86), (0.45, -0.42), (-0.1, -0.42)]                     # нижний пояс
profile(Bm, "boom_main", BT + [(7.2, 2.52), (7.2, 1.48)] + BB[1:], 0.92, 0, Y, bevel=0.05, seg=3)
nose = [(6.9, 2.58)] + arc(7.7, 2.05, 0.48, math.radians(120), math.radians(-70), 10) + [(7.0, 1.5)]
profile(Bm, "boom_nose", nose, 0.6, 0, Y, bevel=0.04, seg=2)
cyl(Bm, "boom_tip_boss", 0.44, 0.62, BOOM_TIP, Y, 'x', 32, 0.03)
pin(Bm, "boom_tip_pin", BOOM_TIP, 0.16, 1.12)
def band(poly, th):
    return poly + [(z, y + th) for z, y in reversed(poly)]
profile(Bm, "boom_flange_top", band(BT[1:], 0.045), 1.0, 0, YW, bevel=0.01)
profile(Bm, "boom_flange_bot", band([BB[2], BB[1], BB[0]], -0.045), 1.0, 0, YW, bevel=0.01)
for sx in (-1, 1):   # накладки-усиления на боковых стенках
    profile(Bm, "boom_plate", [(1.2, 0.65), (3.1, 2.18), (3.9, 2.08), (3.9, 2.62), (3.2, 2.7), (1.2, 1.55)], 0.03, sx * 0.47, Y, bevel=0.01)
    text3d(Bm, "boom_text", "KOMATSU", 0.34, (sx * 0.488, 2.2, 5.0), (0, sx * math.pi / 2, 0), BLUE, depth=0.01)
# пята: проушина с бобышкой
cyl(Bm, "boom_foot_boss", 0.42, 1.22, (0, 0, 0), Y, 'x', 32, 0.03)
pin(Bm, "boom_foot_pin", (0, 0, 0), 0.17, 1.9)
# кронштейны цилиндров стрелы под нижним поясом
for sx in (-1, 1):
    for dx in (-0.12, 0.12):
        profile(Bm, "boom_cyl_lug", [(3.05, 1.6), (3.0, 1.62), (3.15, 1.85), (3.85, 1.8), (3.7, 1.55), (3.4, 1.38)], 0.07, sx * 0.55 + dx, BK, bevel=0.012)
    cyl(Bm, "boom_cyl_boss", 0.2, 0.32, (sx * 0.55, 1.6, 3.4), BK, 'x', 24, 0.01)
box(Bm, "boom_cyl_web", (1.2, 0.12, 0.6), (0, 1.84, 3.45), BK, bevel=0.02)
pin(Bm, "boom_cyl_pin", (0, 1.6, 3.4), 0.07, 1.4)
# кронштейн цилиндра рукояти на верхнем поясе
for dx in (-0.24, 0.24):
    profile(Bm, "boom_arm_lug", [(3.25, 2.95), (4.15, 2.88), (3.95, 3.25), (3.75, 3.48), (3.5, 3.45), (3.3, 3.2)], 0.1, dx, BK, bevel=0.015)
cyl(Bm, "boom_arm_boss", 0.22, 0.58, (0, 3.25, 3.7), BK, 'x', 24, 0.01)
# шланги по стреле
for x in (-0.25, 0.25):
    tube(Bm, "boom_hose", [(x, 1.0, 0.6), (x, 2.95, 2.75), (x, 3.12, 3.25), (x, 3.02, 4.6), (x, 2.73, 6.6), (x, 2.4, 7.25)], 0.05, M["hose"])
for z in (1.6, 4.4, 6.0):
    box(Bm, "boom_hose_clamp", (0.7, 0.05, 0.1), (0, 0.0 + (0.82 + (3.0 - 0.82) * (z - 0.35) / 2.55 if z < 2.9 else 2.92 - (z - 3.75) * 0.114) + 0.06, z), DG, bevel=0.01)
box(Bm, "lights_boom", (0.3, 0.22, 0.18), (0.62, 1.9, 1.9), BK, bevel=0.02)
box(Bm, "lights_boom_lens", (0.24, 0.16, 0.02), (0.62, 1.9, 2.0), M["light"], bevel=0.005)
box(Bm, "lights_boom_stand", (0.18, 0.08, 0.08), (0.5, 1.9, 1.85), BK, bevel=0.0)

# ======================= РУКОЯТЬ (начало — шарнир на стреле) =======================
Sk = collection("stick")
# корпус (под вилкой, в которую входит нос стрелы)
STK = [(-0.75, -0.48), (-0.2, -0.6), (0.4, -0.5), (0.68, -0.1), (0.5, -1.2), (0.44, -3.25), (0.35, -3.5), (-0.15, -3.55), (-0.38, -3.25), (-0.5, -1.0)]
profile(Sk, "stick_main", STK, 0.86, 0, Y, bevel=0.05, seg=3)
# вилка: две щеки вокруг носа стрелы до проушины цилиндра рукояти
FORK = [(-1.32, 0.9), (-1.05, 1.18), (-0.3, 0.62), (0.4, 0.45), (0.7, -0.05), (0.45, -0.7), (-0.6, -0.7), (-0.95, 0.35)]
for sx in (-1, 1):
    profile(Sk, "stick_fork", FORK, 0.14, sx * 0.4, Y, bevel=0.03)
    cyl(Sk, "stick_fork_boss", 0.48, 0.16, (sx * 0.43, 0, 0), Y, 'x', 32, 0.02)
    cyl(Sk, "stick_arm_boss", 0.24, 0.18, (sx * 0.4, 0.85, -1.0), BK, 'x', 24, 0.01)
pin(Sk, "stick_arm_pin", (0, 0.85, -1.0), 0.08, 1.0)
box(Sk, "stick_fork_web", (0.66, 0.1, 0.5), (0, 0.6, -0.42), Y, rot=(0.3, 0, 0), bevel=0.02)
# нижняя часть: бобышка шарнира ковша (уже, чем проушины ковша)
cyl(Sk, "stick_tip_boss", 0.32, 0.86, STICK_TIP, Y, 'x', 32, 0.02)
pin(Sk, "stick_tip_pin", STICK_TIP, 0.13, 1.42)
# кронштейн цилиндра ковша на передней стенке
for dx in (-0.2, 0.2):
    profile(Sk, "stick_bkt_lug", [(0.45, -0.55), (0.62, 0.05), (0.95, 0.25), (1.2, -0.05), (1.0, -0.4), (0.6, -0.9)], 0.08, dx, BK, bevel=0.015)
cyl(Sk, "stick_bkt_boss", 0.2, 0.48, (0, -0.1, 0.98), BK, 'x', 24, 0.01)
# накладки, шланги
for sx in (-1, 1):
    profile(Sk, "stick_plate", [(0.4, -1.3), (0.36, -3.0), (-0.28, -3.0), (-0.36, -1.3)], 0.025, sx * 0.44, YW, bevel=0.008)
    tube(Sk, "stick_hose", [(sx * 0.48, -0.55, -0.45), (sx * 0.48, -1.4, -0.42), (sx * 0.48, -3.0, -0.25)], 0.045, M["hose"])

# ======================= КОВШ (начало — шарнир на рукояти) =======================
Bk = collection("bucket")
BW = 2.8
TH = 0.08
# контур боковины: прямая кромка зева от режущей кромки вверх, скруглённая спинка и днище
back = arc(0.55, -0.85, 0.95, math.radians(80), math.radians(-30), 8) + arc(0.25, -1.35, 0.95, math.radians(-30), math.radians(-100), 6)
SIDE = [(-0.62, -0.05), (-0.25, 0.32), (0.4, 0.42)] + back[1:] + [(-0.45, -2.27)]
shell_out = [(0.15, 0.36)] + back + [(-0.45, -2.27)]
def offset_line(pts, d):
    out = []
    for i, (z, y) in enumerate(pts):
        a = pts[max(0, i - 1)]; b = pts[min(len(pts) - 1, i + 1)]
        dz, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dz, dy)
        out.append((z - dy / L * d, y + dz / L * d))
    return out
wrap_in = offset_line(shell_out, TH)
profile(Bk, "bucket_wrap", shell_out + list(reversed(wrap_in)), BW - 0.02, 0, YW, bevel=0.02)
for sx in (-1, 1):
    profile(Bk, "bucket_side", SIDE, TH, sx * (BW / 2 - TH / 2), YW, bevel=0.02)
    profile(Bk, "bucket_side_edge", [(-0.66, -0.02), (-0.3, -2.18), (-0.45, -2.3), (-0.82, -0.05)], 0.12, sx * (BW / 2 - 0.02), ST, bevel=0.015)
    profile(Bk, "bucket_sidecutter", [(-0.3, -1.9), (-0.42, -2.3), (0.1, -2.36), (0.2, -2.05)], 0.06, sx * (BW / 2 + 0.03), ST, bevel=0.01)
# верхняя балка зева и усиления спинки
profile(Bk, "bucket_topbeam", [(-0.7, -0.08), (-0.25, 0.36), (0.15, 0.4), (0.0, 0.05), (-0.45, -0.15)], BW - 0.05, 0, YW, bevel=0.03)
for i in range(4):
    x = -0.9 + i * 0.6
    profile(Bk, "bucket_wear_strip", offset_line(back[3:] + [(-0.45, -2.27)], -0.035)[:-1] + list(reversed(offset_line(back[3:] + [(-0.45, -2.27)], 0.0)[:-1])), 0.1, x, ST, bevel=0.008)
# режущая кромка, адаптеры, 6 зубьев
box(Bk, "bucket_lip", (BW + 0.02, 0.1, 0.42), (0, -2.24, -0.4), ST, rot=(0.12, 0, 0), bevel=0.02)
for i in range(6):
    x = -1.1 + i * 0.44
    profile(Bk, "bucket_adapter", [(-0.25, -2.16), (-0.25, -2.34), (-0.72, -2.32), (-0.78, -2.25)], 0.2, x, ST, bevel=0.02)
    profile(Bk, "bucket_tooth", [(-0.76, -2.22), (-0.74, -2.36), (-1.12, -2.31), (-1.2, -2.27)], 0.17, x, DG, bevel=0.012)
# проушины: шарнир рукояти (снаружи бобышки рукояти) и тяга цилиндра
for sx in (-1, 1):
    profile(Bk, "bucket_ear", [(-0.4, 0.3), (-0.3, 0.05), (0.3, 0.0), (0.45, 0.4), (0.15, 0.55), (-0.25, 0.5)], 0.11, sx * 0.535, ST, bevel=0.015)
    cyl(Bk, "bucket_ear_boss", 0.3, 0.13, (sx * 0.54, 0, 0), ST, 'x', 28, 0.015)
    profile(Bk, "bucket_link_lug", [(0.25, 0.38), (0.85, 0.42), (0.85, 0.2), (0.45, 0.16)], 0.08, sx * 0.2, ST, bevel=0.012)
    cyl(Bk, "bucket_link_boss", 0.17, 0.1, (sx * 0.2, 0.35, 0.6), ST, 'x', 24, 0.01)
pin(Bk, "bucket_link_pin", (0, 0.35, 0.6), 0.07, 0.55)

# ======================= сборка в рабочей позе, проверка зазоров, запекание, экспорт =======================
def place(coll, mtx):
    for o in coll.objects: o.matrix_world = mtx @ o.matrix_world
def rx(a): return Matrix.Rotation(a, 4, 'X')
def pose_mats(b, s, k):
    up = Matrix.Translation(B(0, UP_Y, 0))
    bm = up @ Matrix.Translation(B(*BOOM_PIV)) @ rx(b)
    sm = bm @ Matrix.Translation(B(*BOOM_TIP)) @ rx(s)
    km = sm @ Matrix.Translation(B(*STICK_TIP)) @ rx(k)
    return {"under": Matrix.Identity(4), "upper": up, "boom": bm, "stick": sm, "bucket": km}
COLL = {"under": U, "upper": P, "boom": Bm, "stick": Sk, "bucket": Bk}

def aabb(o, m):
    vs = [m @ o.matrix_world @ v.co for v in o.data.vertices]
    return [min(v[i] for v in vs) for i in range(3)], [max(v[i] for v in vs) for i in range(3)]
def check_poses():
    poses = {"transport": (-0.15, 0.35, 0.5), "dig": (0.2, -0.6, -0.75), "scoop": (0.32, 0.35, 0.95), "lift": (-0.45, 0.15, 1.0), "dump": (-0.38, -0.2, -0.95)}
    for pn, p in poses.items():
        pm = pose_mats(*p)
        fixed = [(o.name, aabb(o, pm[cn])) for cn in ("under", "upper") for o in COLL[cn].objects if o.type == 'MESH']
        hits = set(); low = 1e9
        for cn in ("stick", "bucket"):
            for o in COLL[cn].objects:
                if o.type != 'MESH': continue
                a = aabb(o, pm[cn])
                if cn == "bucket": low = min(low, a[0][2])
                for n, b in fixed:
                    if all(a[0][i] < b[1][i] - 0.02 and b[0][i] < a[1][i] - 0.02 for i in range(3)): hits.add((o.name, n))
        print("POSE", pn, "bucket low %.2f" % low, "hits:", sorted(hits)[:8])
check_poses()

mats = pose_mats(-0.15, 0.35, 0.5)
for n, c in COLL.items(): place(c, mats[n])
AO = int(os.environ.get("AO_SAMPLES", "16"))
for c in (U, P, Bm, Sk, Bk):
    bake_ao_and_dirt(c, samples=AO, dirt_height=1.8, dirt_amount=0.5 if c in (U, Bk) else 0.25)
def wpt(m, p):
    v = m @ B(*p); return (v.x, v.z, -v.y)   # Blender → координаты Godot
if os.environ.get("PREVIEW", "1") == "1":
    PV = collection("preview_only")
    def hcyl(a, b, r):
        A, Bq = Vector(a), Vector(b); u = (Bq - A).normalized(); L = (Bq - A).length
        tube(PV, "hyd_barrel", [tuple(A), tuple(A + u * L * 0.58)], r * 1.35, Y, seg=16)
        tube(PV, "hyd_rod", [tuple(A + u * L * 0.5), tuple(Bq)], r * 0.72, CH, seg=12)
    for na, pa, nb, pb, r in CYLS:
        hcyl(wpt(mats[na], pa), wpt(mats[nb], pb), r)
    s = int(os.environ.get("PREVIEW_SAMPLES", "32"))
    views = os.environ.get("VIEWS", "front_left,side,rear").split(",")
    V = {"front_left": ((0, 3.5, 3.5), (15, 7, 17)), "side": ((0, 4.0, 3.0), (-24, 4.5, 3)), "rear": ((0, 2.6, -1.0), (-13, 6, -15)),
         "right34": ((0, 3.2, 1.0), (-15, 5, 12)), "close_cab": ((1.3, 3.0, 2.0), (8, 4.5, 8))}
    if os.environ.get("CABONLY"):
        sx_, sy_, sz_ = SEAT_PT; um = mats["upper"]
        lts = []
        for (lp_, e) in (((cxm, CAB_Y1 - 0.2, (CZ0 + CZ1) / 2), 50.0), ((CX1 + 1.2, 1.6, CZ0 + 0.8), 250.0), ((cxm, 1.8, CZ1 + 1.5), 250.0)):
            ld = bpy.data.lights.new("cablight", 'POINT'); ld.energy = e; o_ = bpy.data.objects.new("cablight", ld); o_.location = B(*wpt(um, lp_))
            bpy.context.scene.collection.objects.link(o_); lts.append(o_)
        # как фото брошюры (стр. 7): от двери слева-сзади на кресло и правую переднюю стойку
        preview(os.path.join(OUT, "cab_pc.png"), wpt(um, (CX0 + 0.35, sy_ + 0.2, CZ1 - 0.4)), wpt(um, (CX1 - 0.14, sy_ + 0.6, sz_ - 0.1)), samples=s)   # от двери внутрь
        preview(os.path.join(OUT, "cab_pc_front.png"), wpt(um, (sx_ - 0.05, sy_ + 0.25, CZ1 - 0.1)), wpt(um, (sx_ + 0.02, sy_ + 0.58, sz_ + 0.02)), samples=s)   # глаза оператора (ниже потолка)
        sys.exit(0)
    for v in views:
        preview(os.path.join(OUT, "preview_pc_%s.png" % v), V[v][0], V[v][1], samples=s)
    bpy.data.collections.remove(PV)
for n, c in COLL.items(): place(c, mats[n].inverted())
for name, c in COLL.items():
    export_glb(c, os.path.join(OUT, "pc1250_%s.glb" % name))
print("EXPORT OK", OUT)
