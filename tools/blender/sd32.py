"""Shantui SD32 (с отвалом Semi-U и рыхлителем) — модель для игры (Blender bpy).
Запуск: python tools/blender/sd32.py -- <папка_вывода>
Выход (каждый узел — в системе своего шарнира):
  sd32_body.glb   — рама, ходовая, капот, кабина (начало — центр опорной поверхности на грунте)
  sd32_blade.glb  — отвал с толкающими брусьями (начало — ось шаровых опор брусьев на рамах гусениц, BL_PIV)
  sd32_ripper.glb — рыхлитель (начало — нижний шарнир на задней раме, RP_PIV)
Гидроцилиндры не входят в модель: игра рисует их между точками *_CYL_* (см. ниже).
Система координат Godot: x — левый борт, y — вверх, z — вперёд, y = 0 — грунт.

Размеры (паспорт Shantui SD32, тип D155A): длина с отвалом без рыхлителя 6880 мм, ширина отвала 4130 мм,
высота по кабине 3640 мм, колея 2140 мм, длина опорной поверхности 3150 мм, башмак 560 мм, шаг звена 228,6 мм,
7 опорных и 2 поддерживающих катка на борт, отвал Semi-U 4130×1590 мм, рыхлитель (заглубление ≈1250 мм).
Ходовая — как на фото (docs/reference/sd32_2..4): овальный обвод, звёздочка сзади приподнята над ленивцем."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *
import bpy
from mathutils import Matrix, Vector

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/sd32'
os.makedirs(OUT, exist_ok=True)

# ---------------- основные размеры ----------------
GAUGE = 2.14 / 2          # половина колеи
SHOE = 0.56               # ширина башмака
PITCH = 0.2286
TL = 3.15 / 2             # половина длины опорной поверхности
IDL = (1.98, 0.64, 0.40)  # ленивец (z, y, r)
SPR = (-1.98, 0.80, 0.40) # звёздочка (z, y, r делительный), приподнята
LINK = 0.06               # от поверхности колеса до оси звеньев
TRACK_TOP = 1.14          # верх ленты (ось звеньев)
CAB_TOP = 3.64
FENDER_Y = 1.24           # палуба (крылья над гусеницами)
BL_W, BL_H = 4.13, 1.59   # отвал
BL_Z0 = 3.45              # базовая плоскость отвала (центр отвала)
PA_X = 1.52               # толкающие брусья (ось по x)
BL_PIV = (0.0, 0.62, -0.55)            # шаровые опоры брусьев на рамах гусениц (оси x = ±PA_X)
BL_CYL_FRAME = (1.15, 2.05, 1.15)      # цилиндр подъёма отвала, проушина на раме (и зеркально −x)
BL_CYL_BLADE = (1.15, 1.22, 3.12)      # проушина на отвале (координаты машины, транспортное положение)
RP_PIV = (0.0, 0.62, -2.98)            # нижний шарнир рыхлителя на задней раме
RP_CYL_FRAME = (0.48, 1.62, -2.86)     # цилиндр рыхлителя на раме (и −x)
RP_CYL_RIPPER = (0.48, 1.18, -3.78)    # проушина на балке рыхлителя

reset()
M = std_mats()
Y = mat("paint_shantui", (0.90, 0.47, 0.0), 0.38, 0.0, clearcoat=0.3)   # жёлтый Shantui
YW = mat("paint_shantui_worn", (0.72, 0.37, 0.02), 0.55)
BK, ST, SL, CH = M["black"], M["steel"], M["steel_light"], M["chrome"]
CABG = mat("cab_grey", (0.035, 0.037, 0.04), 0.45, 0.1, clearcoat=0.2)
DG = mat("dark_grey", (0.06, 0.062, 0.066), 0.6, 0.4)
TRK = mat("track_steel", (0.07, 0.065, 0.06), 0.75, 0.6)
GL, GR = M["glass"], M["grille"]

def beam(coll, name, a, b, w, h, material, bevel=0.02, ext=0.0):
    """Брус прямоугольного сечения w×h между точками a, b (Godot)."""
    A, Bp = Vector(a), Vector(b); d = Bp - A; L = d.length; u = d / L
    rx = -math.asin(max(-1, min(1, u.y))); ry = math.atan2(u.x, u.z)
    c = (A + Bp) / 2
    return box(coll, name, (w, h, L + ext), tuple(c), material, rot=(rx, ry, 0), bevel=bevel)

def lug(coll, name, p, gap, material, h=0.26, l=0.30, t=0.05, pin_r=0.055, down=0.0, back=0.0):
    """Проушина: две щеки по x вокруг точки p (зазор gap), палец вдоль x."""
    for s in (-1, 1):
        profile(coll, name, [(p[2] - l / 2 + back, p[1] - h / 2 - down), (p[2] + l / 2 + back, p[1] - h / 2 - down),
                             (p[2] + l / 2, p[1] + 0.02), (p[2] + 0.05, p[1] + h * 0.42), (p[2] - 0.05, p[1] + h * 0.42), (p[2] - l / 2, p[1] + 0.02)],
                t, p[0] + s * (gap / 2 + t / 2), material, bevel=0.01)
    cyl(coll, name + "_pin", pin_r, gap + 2 * t + 0.06, p, SL, 'x', 16, 0.008)

# ===================================== КОРПУС =====================================
Bd = collection("body")

# ---------- ходовая ----------
def track_path():
    """Ось звеньев: выпуклая оболочка окружностей (звёздочка, ленивец, опорные катки, поддерживающие)."""
    circles = [(SPR[0], SPR[1], SPR[2] + 0.0), (IDL[0], IDL[1], IDL[2] + LINK),
               (-TL + 0.12, 0.29, 0.12), (TL - 0.12, 0.29, 0.12), (-0.62, TRACK_TOP - 0.1, 0.1), (0.62, TRACK_TOP - 0.1, 0.1)]
    pts = []
    for (cz, cy, r) in circles:
        for i in range(180):
            a = 2 * math.pi * i / 180; pts.append((cz + r * math.cos(a), cy + r * math.sin(a)))
    pts = sorted(set(pts))
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    hull = lo[:-1] + up[:-1]          # против часовой стрелки в плоскости (z, y)
    seg = [math.dist(hull[i], hull[(i + 1) % len(hull)]) for i in range(len(hull))]
    per = sum(seg)
    return hull, seg, per

hull, segl, per = track_path()
NSH = round(per / PITCH)
def at(d):
    d %= per
    for i, L in enumerate(segl):
        if d <= L:
            a, b = hull[i], hull[(i + 1) % len(hull)]; t = d / L if L else 0
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), math.atan2(b[1] - a[1], b[0] - a[0])
        d -= L
    return hull[0], 0.0

for sx in (-1, 1):
    x = sx * GAUGE
    # рама гусеницы
    profile(Bd, "under_frame", [(-1.62, 0.44), (1.55, 0.44), (1.72, 0.6), (1.72, 0.86), (1.3, 0.95), (-1.5, 0.95), (-1.75, 0.82), (-1.75, 0.56)], 0.42, x, Y, bevel=0.04, seg=2)
    profile(Bd, "under_guard", [(-1.55, 0.3), (1.5, 0.3), (1.55, 0.46), (-1.6, 0.46)], 0.5, x, YW, bevel=0.015)
    for z in (-1.0, 0.0, 1.0):
        box(Bd, "under_frame_rib", (0.46, 0.4, 0.05), (x, 0.69, z), YW, bevel=0.01)
    # опоры катков (крышки на торцах осей)
    # ленивец с натяжным механизмом
    revolve(Bd, "under_idler", [(0.0, -0.17), (IDL[2] - 0.08, -0.17), (IDL[2] - 0.02, -0.15), (IDL[2] - 0.02, -0.06), (IDL[2] + 0.035, -0.04),
                                (IDL[2] + 0.035, 0.04), (IDL[2] - 0.02, 0.06), (IDL[2] - 0.02, 0.15), (IDL[2] - 0.08, 0.17), (0.0, 0.17)], (x, IDL[1], IDL[0]), Y, seg=48, smooth=40)
    cyl(Bd, "under_idler_hub", 0.14, 0.42, (x, IDL[1], IDL[0]), YW, 'x', 24, 0.02)
    for i in range(6):
        a = 2 * math.pi * i / 6
        cyl(Bd, "under_idler_bolt", 0.025, 0.46, (x, IDL[1] + 0.09 * math.cos(a), IDL[0] + 0.09 * math.sin(a)), ST, 'x', 8, 0.004)
    box(Bd, "under_idler_yoke", (0.47, 0.2, 0.42), (x, IDL[1], IDL[0] - 0.42), Y, bevel=0.03)
    # звёздочка: сегменты зубьев + ступица с бортовым редуктором
    sz, sy, sr = SPR
    cyl(Bd, "under_sprocket_disc", sr - 0.08, 0.12, (x, sy, sz), Y, 'x', 40, 0.02)
    for i in range(23):
        a = 2 * math.pi * (i + 0.5) / 23
        box(Bd, "under_sprocket_tooth", (0.11, 0.15, 0.1), (x, sy + math.cos(a) * (sr - 0.04), sz + math.sin(a) * (sr - 0.04)), ST, rot=(a, 0, 0), bevel=0.025)
    cyl(Bd, "under_final_drive", 0.33, 0.28, (x + sx * 0.02, sy, sz), Y, 'x', 40, 0.04)
    cyl(Bd, "under_final_drive_cap", 0.2, 0.36, (x + sx * 0.02, sy, sz), YW, 'x', 32, 0.03)
    for i in range(10):
        a = 2 * math.pi * i / 10
        cyl(Bd, "under_final_drive_bolt", 0.022, 0.4, (x + sx * 0.02, sy + 0.25 * math.cos(a), sz + 0.25 * math.sin(a)), ST, 'x', 8, 0.004)
    # бортовой редуктор связан с рамой (корпус редуктора)
    box(Bd, "under_final_case", (0.5, 0.5, 0.35), (sx * (GAUGE - 0.42), sy, sz + 0.05), Y, bevel=0.05)
    # опорные катки (7) и поддерживающие (2)
    for i in range(7):
        z = -TL + 0.12 + i * (2 * TL - 0.24) / 6
        revolve(Bd, "under_roller", [(0.0, -0.2), (0.105, -0.2), (0.105, -0.15), (0.14, -0.13), (0.14, -0.07), (0.115, -0.05), (0.115, 0.05), (0.14, 0.07),
                                     (0.14, 0.13), (0.105, 0.15), (0.105, 0.2), (0.0, 0.2)], (x, 0.37, z), YW, seg=28, smooth=40)
        box(Bd, "under_roller_cap", (0.5, 0.12, 0.2), (x, 0.4, z), Y, bevel=0.02)
    for z in (-0.62, 0.62):
        cyl(Bd, "under_carrier", 0.1, 0.24, (x, TRACK_TOP - 0.1, z), YW, 'x', 24, 0.02)
        box(Bd, "under_carrier_bracket", (0.12, 0.2, 0.16), (x - sx * 0.17, TRACK_TOP - 0.18, z), Y, bevel=0.02)
    # гусеничная лента: башмак с грунтозацепом, звенья и пальцы
    for i in range(NSH):
        (z, y), a = at(per * i / NSH)
        nz, ny = math.sin(a), -math.cos(a)        # наружная нормаль (для обхода против часовой)
        rot = (-a, 0, 0)
        box(Bd, "track_shoe", (SHOE, 0.035, PITCH - 0.02), (x, y + ny * 0.1, z + nz * 0.1), TRK, rot=rot, bevel=0.01)
        box(Bd, "track_grouser", (SHOE - 0.01, 0.055, 0.035), (x, y + ny * 0.14, z + nz * 0.14 - 0.0), TRK, rot=rot, bevel=0.008)
        for lx in (-0.13, 0.13):
            box(Bd, "track_link", (0.06, 0.1, PITCH - 0.03), (x + lx, y + ny * 0.035, z + nz * 0.035), DG, rot=rot, bevel=0.012)
        (pz, py), _ = at(per * (i + 0.5) / NSH)
        cyl(Bd, "track_pin", 0.035, 0.36, (x, py + ny * 0.03, pz + nz * 0.03), DG, 'x', 10, 0.005)
    # шаровая опора толкающего бруса (кронштейн с рамы наружу)
    cyl(Bd, "under_trunnion", 0.1, PA_X - GAUGE - 0.05, (sx * (GAUGE + 0.21 + (PA_X - GAUGE - 0.21) / 2 - 0.05), BL_PIV[1], BL_PIV[2]), SL, 'x', 20, 0.01)
    box(Bd, "under_trunnion_base", (0.06, 0.32, 0.36), (sx * (GAUGE + 0.23), BL_PIV[1], BL_PIV[2]), Y, bevel=0.015)
    # ось качания рамы гусеницы и диагональная тяга
    cyl(Bd, "under_pivot_shaft", 0.13, 2 * GAUGE - 0.3, (0, 0.72, -1.25), ST, 'x', 24, 0.02)
for s in (-1, 1):
    cyl(Bd, "under_pivot_cap", 0.18, 0.12, (s * (GAUGE - 0.27), 0.72, -1.25), Y, 'x', 24, 0.02)
# балансирная балка (поперечная, спереди)
box(Bd, "under_equalizer", (2 * GAUGE - 0.4, 0.2, 0.28), (0, 0.92, 0.75), Y, bevel=0.03)

# ---------- основная рама, палуба, крылья ----------
box(Bd, "frame_main", (1.24, 0.62, 4.9), (0, 0.84, -0.1), Y, bevel=0.05)
box(Bd, "frame_belly", (1.1, 0.06, 4.2), (0, 0.52, 0.0), YW, bevel=0.015)        # защита днища
box(Bd, "frame_front", (1.5, 0.56, 0.3), (0, 0.86, 2.42), Y, bevel=0.04)          # передняя балка
box(Bd, "frame_hook", (0.12, 0.24, 0.24), (0, 0.72, 2.62), ST, bevel=0.02)
for sx in (-1, 1):
    # крыло над гусеницей с отбортовкой
    profile(Bd, "frame_fender", [(-2.42, FENDER_Y - 0.06), (1.05, FENDER_Y - 0.06), (1.85, 1.08), (1.85, 1.12), (1.05, FENDER_Y), (-2.42, FENDER_Y)],
            2 * GAUGE * 0 + 0.86, sx * (0.62 + 0.43), Y, bevel=0.012)
    profile(Bd, "frame_fender_lip", [(-2.42, FENDER_Y - 0.16), (1.05, FENDER_Y - 0.16), (1.85, 0.98), (1.85, 1.12), (1.05, FENDER_Y), (-2.42, FENDER_Y)],
            0.05, sx * 1.46, YW, bevel=0.008)
    for z in (-1.7, -0.6, 0.5):
        box(Bd, "frame_fender_rib", (0.8, 0.14, 0.05), (sx * 1.05, FENDER_Y - 0.13, z), YW, bevel=0.01)
    # рифлёные проходы
    for i in range(14):
        box(Bd, "frame_tread", (0.6, 0.012, 0.03), (sx * 1.1, FENDER_Y + 0.006, -2.3 + i * 0.17), DG, bevel=0.004)

# ---------- капот, облицовка радиатора ----------
HZ0, HZ1, HTOP = 0.0, 2.22, 2.36
profile(Bd, "hood_body", [(HZ0, FENDER_Y), (HZ1, FENDER_Y), (HZ1, HTOP - 0.12), (HZ1 - 0.12, HTOP), (HZ0, HTOP + 0.05)], 1.3, 0, Y, bevel=0.05, seg=3)
box(Bd, "hood_top", (1.18, 0.04, HZ1 - HZ0 - 0.2), (0, HTOP + 0.035, (HZ0 + HZ1) / 2 - 0.05), YW, rot=(-0.022, 0, 0), bevel=0.012)
for sx in (-1, 1):
    # боковые дверцы моторного отсека с жалюзи
    for zc in (0.55, 1.45):
        box(Bd, "hood_door", (0.03, 0.82, 0.8), (sx * 0.66, 1.78, zc), YW, bevel=0.012)
        for j in range(8):
            box(Bd, "hood_louver", (0.035, 0.03, 0.62), (sx * 0.685, 1.5 + j * 0.075, zc), BK, rot=(0, 0, 0), bevel=0.008)
        box(Bd, "hood_handle", (0.04, 0.04, 0.14), (sx * 0.69, 2.08, zc + 0.3), ST, bevel=0.01)
# облицовка радиатора: каркас, решётка, табличка
RZ = 2.22
gf = box(Bd, "hood_grille_frame", (1.62, 1.36, 0.32), (0, 1.88, RZ + 0.16), Y, bevel=0.05, seg=3)
cut(gf, box(Bd, "tmp", (1.36, 0.92, 0.6), (0, 1.76, RZ + 0.3), Y, bevel=0))
box(Bd, "hood_grille_core", (1.38, 0.94, 0.05), (0, 1.76, RZ + 0.12), GR, bevel=0.005)
for i in range(11):
    box(Bd, "hood_grille_bar", (1.36, 0.022, 0.05), (0, 1.33 + i * 0.086, RZ + 0.2), BK, bevel=0.004)
for x in (-0.45, 0.0, 0.45):
    box(Bd, "hood_grille_bar", (0.04, 0.92, 0.06), (0, 1.76, RZ + 0.22), BK, bevel=0.006) if x == 0 else box(Bd, "hood_grille_bar", (0.03, 0.92, 0.06), (x, 1.76, RZ + 0.22), BK, bevel=0.006)
box(Bd, "hood_badge", (1.1, 0.2, 0.03), (0, 2.38, RZ + 0.325), BK, bevel=0.01)
text3d(Bd, "decals_brand", "SHANTUI", 0.15, (0, 2.38, RZ + 0.345), (0, 0, 0), M["white"], depth=0.01)
box(Bd, "hood_guard_lower", (1.62, 0.32, 0.3), (0, 1.12, RZ + 0.15), Y, bevel=0.04)
for sx in (-1, 1):
    # стойки облицовки и фары на верхних углах
    box(Bd, "lights_post", (0.18, 0.22, 0.18), (sx * 0.68, 2.67, RZ + 0.12), Y, bevel=0.03)
    box(Bd, "lights_housing", (0.24, 0.2, 0.2), (sx * 0.68, 2.86, RZ + 0.14), Y, bevel=0.04)
    box(Bd, "lights_bezel", (0.18, 0.14, 0.03), (sx * 0.68, 2.86, RZ + 0.245), BK, bevel=0.01)
    box(Bd, "lights_lens", (0.14, 0.1, 0.02), (sx * 0.68, 2.86, RZ + 0.26), M["light"], bevel=0.005)
    # кронштейн цилиндра подъёма отвала: стойка на крыле + проушина
    fx, fy, fz = BL_CYL_FRAME
    profile(Bd, "frame_cyl_tower", [(fz - 0.42, FENDER_Y), (fz + 0.38, FENDER_Y), (fz + 0.16, fy - 0.08), (fz - 0.16, fy - 0.08)], 0.07, sx * (fx - 0.13), Y, bevel=0.012)
    profile(Bd, "frame_cyl_tower", [(fz - 0.42, FENDER_Y), (fz + 0.38, FENDER_Y), (fz + 0.16, fy - 0.08), (fz - 0.16, fy - 0.08)], 0.07, sx * (fx + 0.13), Y, bevel=0.012)
    box(Bd, "frame_cyl_tower_web", (0.19, 0.5, 0.05), (sx * fx, FENDER_Y + 0.25, fz - 0.22), YW, rot=(0.45, 0, 0), bevel=0.01)
    lug(Bd, "frame_cyl_lug", (sx * fx, fy, fz), 0.19, Y, h=0.22, l=0.3, t=0.03)
    box(Bd, "frame_cyl_brace", (sx * 0 + (fx - 0.13 - 0.66), 0.12, 0.18), (sx * (0.66 + (fx - 0.13 - 0.66) / 2), fy - 0.16, fz), Y, bevel=0.02)
# выхлопная труба (хромированный глушитель) и воздухоочиститель
cyl(Bd, "hood_exhaust_base", 0.11, 0.14, (0.3, HTOP + 0.11, 0.35), BK, 'y', 20, 0.02)
cyl(Bd, "hood_exhaust", 0.085, 1.1, (0.3, HTOP + 0.7, 0.35), CH, 'y', 24, 0.01)
cyl(Bd, "hood_exhaust_muffler", 0.13, 0.55, (0.3, HTOP + 0.55, 0.35), SL, 'y', 24, 0.03)
cyl(Bd, "hood_exhaust_tip", 0.09, 0.06, (0.3, HTOP + 1.27, 0.35), BK, 'y', 24, 0.01)
cyl(Bd, "hood_precleaner_tube", 0.07, 0.4, (-0.3, HTOP + 0.24, 0.45), BK, 'y', 20, 0.01)
cyl(Bd, "hood_precleaner", 0.14, 0.22, (-0.3, HTOP + 0.52, 0.45), BK, 'y', 24, 0.03)
cyl(Bd, "hood_precleaner_cap", 0.16, 0.05, (-0.3, HTOP + 0.65, 0.45), DG, 'y', 24, 0.015)
# ---------- кабина ROPS ----------
CX, CZ0, CZ1 = 0.8, -1.62, -0.08
CB = FENDER_Y + 0.02
box(Bd, "cab_base", (1.62, 0.36, CZ1 - CZ0 + 0.04), (0, CB + 0.18, (CZ0 + CZ1) / 2), CABG, bevel=0.03)
cab = box(Bd, "cab_shell", (2 * CX, CAB_TOP - 0.1 - CB - 0.36, CZ1 - CZ0), (0, (CB + 0.36 + CAB_TOP - 0.1) / 2, (CZ0 + CZ1) / 2), CABG, bevel=0.06, seg=3, taper=(0.96, 0.97))
WY0, WY1 = CB + 0.66, CAB_TOP - 0.24
wyc, wh = (WY0 + WY1) / 2, WY1 - WY0
cut(cab, box(Bd, "tmp", (1.3, wh, 0.6), (0, wyc, CZ1), CABG, bevel=0))                                  # переднее
cut(cab, box(Bd, "tmp", (1.3, wh - 0.1, 0.6), (0, wyc + 0.05, CZ0), CABG, bevel=0))                      # заднее
cut(cab, box(Bd, "tmp", (0.6, wh, 0.62), (CX, wyc, CZ0 + 0.42), CABG, bevel=0))                          # левое заднее
cut(cab, box(Bd, "tmp", (0.6, wh + 0.32, 0.56), (CX, wyc - 0.16, CZ1 - 0.42), CABG, bevel=0))            # окно двери (левой)
cut(cab, box(Bd, "tmp", (0.6, wh, 1.2), (-CX, wyc, (CZ0 + CZ1) / 2), CABG, bevel=0))                    # правое
box(Bd, "cab_glass", (1.3, wh, 0.02), (0, wyc, CZ1 - 0.03), GL, bevel=0)
box(Bd, "cab_glass", (1.3, wh - 0.1, 0.02), (0, wyc + 0.05, CZ0 + 0.03), GL, bevel=0)
box(Bd, "cab_glass", (0.02, wh, 0.62), (CX - 0.035, wyc, CZ0 + 0.42), GL, bevel=0)
box(Bd, "cab_glass", (0.02, wh + 0.32, 0.56), (CX - 0.035, wyc - 0.16, CZ1 - 0.42), GL, bevel=0)
box(Bd, "cab_glass", (0.02, wh, 1.2), (-CX + 0.035, wyc, (CZ0 + CZ1) / 2), GL, bevel=0)
box(Bd, "cab_roof", (2 * CX + 0.08, 0.1, CZ1 - CZ0 + 0.1), (0, CAB_TOP - 0.05, (CZ0 + CZ1) / 2), CABG, bevel=0.035, seg=3)
box(Bd, "cab_visor", (1.4, 0.03, 0.12), (0, CAB_TOP - 0.14, CZ1 + 0.06), CABG, bevel=0.01)
# дверь: контур, ручка, петли
dz0, dz1 = CZ1 - 0.74, CZ1 - 0.1
for (a, b) in (((CX + 0.005, CB + 0.4, dz0), (CX + 0.005, WY1 + 0.02, dz0)), ((CX + 0.005, CB + 0.4, dz1), (CX + 0.005, WY1 + 0.02, dz1))):
    beam(Bd, "cab_door_seam", a, b, 0.012, 0.018, BK, bevel=0.003)
beam(Bd, "cab_door_seam", (CX + 0.005, CB + 0.4, dz0), (CX + 0.005, CB + 0.4, dz1), 0.012, 0.018, BK, bevel=0.003)
box(Bd, "cab_door_handle", (0.04, 0.04, 0.16), (CX + 0.02, CB + 0.95, dz0 + 0.1), SL, bevel=0.01)
for yy in (CB + 0.6, WY1 - 0.2):
    box(Bd, "cab_door_hinge", (0.04, 0.1, 0.05), (CX + 0.02, yy, dz1 + 0.01), BK, bevel=0.008)
# интерьер: кресло, пульт, рычаги
box(Bd, "cab_seat", (0.55, 0.16, 0.5), (0, CB + 0.6, -0.95), BK, bevel=0.05)
box(Bd, "cab_seat_back", (0.52, 0.65, 0.12), (0, CB + 1.0, -1.22), BK, bevel=0.04, rot=(-0.12, 0, 0))
box(Bd, "cab_console", (1.2, 0.3, 0.3), (0, CB + 0.5, -0.3), DG, bevel=0.03)
for sx in (-0.32, 0.32):
    box(Bd, "cab_armrest", (0.18, 0.45, 0.45), (sx, CB + 0.58, -0.92), DG, bevel=0.03)
    cyl(Bd, "cab_lever", 0.015, 0.25, (sx, CB + 0.9, -0.78), BK, 'y', 8, 0.003)
# зеркала, проблесковый маяк, фары на крыше
box(Bd, "lights_roof", (0.22, 0.13, 0.15), (0.55, CAB_TOP + 0.065, CZ1 - 0.06), BK, bevel=0.03)
box(Bd, "lights_roof_lens", (0.17, 0.08, 0.02), (0.55, CAB_TOP + 0.065, CZ1 + 0.02), M["light"], bevel=0.005)
box(Bd, "lights_roof", (0.22, 0.13, 0.15), (-0.55, CAB_TOP + 0.065, CZ1 - 0.06), BK, bevel=0.03)
box(Bd, "lights_roof_lens", (0.17, 0.08, 0.02), (-0.55, CAB_TOP + 0.065, CZ1 + 0.02), M["light"], bevel=0.005)
box(Bd, "lights_roof", (0.22, 0.13, 0.15), (0.45, CAB_TOP + 0.065, CZ0 + 0.06), BK, bevel=0.03)
box(Bd, "lights_roof_lens", (0.17, 0.08, 0.02), (0.45, CAB_TOP + 0.065, CZ0 - 0.02), M["light"], bevel=0.005)
cyl(Bd, "cab_beacon", 0.08, 0.14, (-0.4, CAB_TOP + 0.07, -1.05), M["amber"], 'y', 16, 0.01)
tube(Bd, "cab_mirror_arm", [(CX + 0.02, WY1 - 0.1, CZ1 - 0.03), (CX + 0.28, WY1 - 0.05, CZ1 + 0.05)], 0.015, BK)
box(Bd, "cab_mirror", (0.04, 0.24, 0.16), (CX + 0.3, WY1 - 0.15, CZ1 + 0.06), BK, bevel=0.015)
box(Bd, "cab_wiper", (0.55, 0.02, 0.015), (0.15, WY0 + 0.12, CZ1 + 0.008), BK, rot=(0, 0, 0.5), bevel=0.003)
# эмблема и модель на панели под кабиной
for sx in (-1, 1):
    text3d(Bd, "decals_model", "SD32", 0.17, (sx * (CX + 0.005), CB + 0.3, -1.25 if sx > 0 else -0.45), (0, sx * math.pi / 2, 0), M["white"], depth=0.008)
    box(Bd, "decals_logo", (0.01, 0.16, 0.2), (sx * (CX + 0.004), CB + 0.3, -0.7 if sx > 0 else -1.0), M["white"], bevel=0.003)
# поручни на кабине у двери
tube(Bd, "rails_cab", [(CX + 0.02, CB + 0.55, CZ1 - 0.8), (CX + 0.09, CB + 0.6, CZ1 - 0.8), (CX + 0.09, CB + 1.45, CZ1 - 0.8), (CX + 0.02, CB + 1.5, CZ1 - 0.8)], 0.018, Y)
tube(Bd, "rails_cab", [(CX + 0.02, CB + 0.55, CZ1 + 0.02), (CX + 0.09, CB + 0.6, CZ1 + 0.02), (CX + 0.09, CB + 1.45, CZ1 + 0.02), (CX + 0.02, CB + 1.5, CZ1 + 0.02)], 0.018, Y)
# ---------- за кабиной: топливный бак, задняя рама ----------
box(Bd, "frame_fuel_tank", (1.95, 0.72, 0.8), (0, FENDER_Y + 0.36, -2.08), Y, bevel=0.06, seg=3)
cyl(Bd, "frame_fuel_cap", 0.07, 0.06, (0.6, FENDER_Y + 0.75, -2.08), BK, 'y', 16, 0.01)
box(Bd, "frame_fuel_strap", (1.97, 0.73, 0.04), (0, FENDER_Y + 0.36, -1.85), YW, bevel=0.01)
box(Bd, "frame_fuel_strap", (1.97, 0.73, 0.04), (0, FENDER_Y + 0.36, -2.3), YW, bevel=0.01)
for sx in (-1, 1):
    box(Bd, "lights_rear", (0.2, 0.16, 0.12), (sx * 0.75, FENDER_Y + 0.62, -2.52), BK, bevel=0.03)
    box(Bd, "lights_rear_lens", (0.15, 0.1, 0.02), (sx * 0.75, FENDER_Y + 0.62, -2.585), M["light"], bevel=0.004)
    box(Bd, "lights_rear_bracket", (0.12, 0.38, 0.08), (sx * 0.75, FENDER_Y + 0.35, -2.5), Y, bevel=0.01)
# задняя рама под рыхлитель (кронштейн с проушинами)
box(Bd, "frame_rear_bracket", (1.3, 1.08, 0.38), (0, 1.08, -2.7), Y, bevel=0.05)
box(Bd, "frame_rear_plate", (1.4, 0.06, 0.5), (0, 1.62, -2.72), YW, bevel=0.015)
for sx in (-1, 1):
    profile(Bd, "frame_rear_cheek", [(-2.55, 0.42), (-3.12, 0.42), (-3.12, 0.82), (-2.9, 1.0), (-2.9, 1.78), (-2.55, 1.78)], 0.08, sx * 0.62, Y, bevel=0.015)
    lug(Bd, "frame_ripper_cyl_lug", (sx * RP_CYL_FRAME[0], RP_CYL_FRAME[1], RP_CYL_FRAME[2] - 0.02), 0.17, Y, h=0.24, l=0.24, t=0.04, back=0.12)
cyl(Bd, "frame_ripper_pin", 0.07, 1.4, RP_PIV, SL, 'x', 20, 0.008)
box(Bd, "frame_drawbar", (0.3, 0.12, 0.2), (0, 0.6, -2.95), ST, bevel=0.02)
# ---------- ступени и поручни (левый борт, у кабины) ----------
for (zz, yy) in ((-2.2, 0.98), (-2.2, 0.68)):
    pass
box(Bd, "stairs_step", (0.28, 0.035, 0.24), (1.52, FENDER_Y - 0.3, -1.95), SL, bevel=0.008)
for sz in (-2.06, -1.84):
    box(Bd, "stairs_hanger", (0.03, 0.32, 0.03), (1.65, FENDER_Y - 0.15, sz), Y, bevel=0.005)
    box(Bd, "stairs_hanger", (0.14, 0.03, 0.03), (1.56, FENDER_Y - 0.3, sz), Y, bevel=0.005)
for sx in (-1, 1):
    tube(Bd, "rails_fender", [(sx * 1.42, FENDER_Y, -2.36), (sx * 1.42, FENDER_Y + 0.85, -2.36), (sx * 1.42, FENDER_Y + 0.85, -1.7), (sx * 1.42, FENDER_Y, -1.7)], 0.022, Y)
    tube(Bd, "rails_fender", [(sx * 1.42, FENDER_Y + 0.45, -2.36), (sx * 1.42, FENDER_Y + 0.45, -1.7)], 0.018, Y)
    tube(Bd, "rails_hood", [(sx * 0.66, HTOP - 0.06, 0.25), (sx * 0.72, HTOP + 0.04, 0.3), (sx * 0.72, HTOP + 0.04, 1.6), (sx * 0.66, HTOP - 0.06, 1.65)], 0.018, Y)
# ящик АКБ / инструмент на правом крыле
box(Bd, "frame_toolbox", (0.6, 0.42, 0.7), (-1.05, FENDER_Y + 0.21, -2.0), Y, bevel=0.03)
# гидробак справа от кабины
box(Bd, "frame_hyd_tank", (0.48, 0.9, 0.7), (-1.13, FENDER_Y + 0.45, -0.75), Y, bevel=0.05)
cyl(Bd, "frame_hyd_cap", 0.06, 0.05, (-1.13, FENDER_Y + 0.92, -0.75), BK, 'y', 16, 0.01)
for i in range(3):
    tube(Bd, "frame_hose", [(-0.89, FENDER_Y + 0.25 + i * 0.12, -0.5), (-0.7, FENDER_Y + 0.3 + i * 0.12, -0.2), (-0.66, FENDER_Y + 0.25 + i * 0.12, 0.2)], 0.022, M["hose"])

# ===================================== ОТВАЛ (собирается в координатах машины) =====================================
Bl = collection("blade")
CW = 1.45     # половина ширины центральной части
def moldboard_profile(n=14):
    out = []
    R, cz, cy = 1.32, 1.2, 0.80
    for i in range(n + 1):
        t = math.radians(-37 + 74 * i / n)
        out.append((cz - R * math.cos(t), cy + R * math.sin(t)))
    return out
MP = moldboard_profile()
XS = [-BL_W / 2, -1.85, -CW, -0.7, 0.0, 0.7, CW, 1.85, BL_W / 2]
def wing(x): return 0.42 * max(0.0, abs(x) - CW)
rows = [[(x, y, BL_Z0 + z + wing(x)) for x in XS] for (z, y) in MP]
loft(Bl, "blade_moldboard", rows, Y, thickness=0.05, bevel=0.0, smooth=40)
# торцевые щёки (боковины) на крыльях
for sx in (-1, 1):
    xe = sx * (BL_W / 2 + 0.02)
    sp = [(BL_Z0 + z + wing(BL_W / 2), y) for (z, y) in MP] + [(BL_Z0 - 0.5 + wing(BL_W / 2), 1.2), (BL_Z0 - 0.45 + wing(BL_W / 2), 0.05)]
    profile(Bl, "blade_endplate", sp, 0.04, xe, Y, bevel=0.01)
# нож и угловые ножи (сталь)
for sx in (-1, 1):
    box(Bl, "blade_cutedge", (BL_W / 2 - CW + 0.02, 0.2, 0.05), (sx * (CW + (BL_W / 2 - CW) / 2), 0.11, BL_Z0 + MP[0][0] + wing(1.78) + 0.02), ST, rot=(-0.3, sx * -0.40, 0), bevel=0.008)
box(Bl, "blade_cutedge", (2 * CW, 0.2, 0.05), (0, 0.11, BL_Z0 + MP[0][0] - 0.0), ST, rot=(-0.3, 0, 0), bevel=0.008)
for i in range(14):
    x = -CW + 0.1 + i * (2 * CW - 0.2) / 13
    cyl(Bl, "blade_bolt", 0.018, 0.03, (x, 0.15, BL_Z0 + MP[0][0] + 0.03 - 0.0), ST, 'z', 8, 0.003, rot=(-0.3, 0, 0))
# козырёк сверху
box(Bl, "blade_spill", (2 * CW, 0.05, 0.28), (0, BL_H + 0.0, BL_Z0 + MP[-1][0] - 0.1), Y, rot=(0.15, 0, 0), bevel=0.012)
for sx in (-1, 1):
    box(Bl, "blade_spill", (BL_W / 2 - CW + 0.02, 0.05, 0.28), (sx * (CW + (BL_W / 2 - CW) / 2), BL_H, BL_Z0 + MP[-1][0] - 0.1 + wing(1.78)), Y, rot=(0.15, sx * -0.40, 0), bevel=0.012)
# тыльная сторона: коробчатые балки и вертикальные рёбра
bz = lambda y: BL_Z0 + min(z for (z, yy) in MP if abs(yy - y) < 0.2)   # передняя поверхность на высоте y (прибл.)
for (y, h) in ((0.3, 0.26), (1.28, 0.24)):
    zf = BL_Z0 + [z for (z, yy) in sorted(MP, key=lambda p: abs(p[1] - y))][0]
    box(Bl, "blade_backbeam", (2 * CW + 0.1, h, 0.3), (0, y, zf - 0.17), YW, bevel=0.03)
for x in (-1.3, -0.85, -0.4, 0.4, 0.85, 1.3):
    pts = [(BL_Z0 + z - 0.02, y) for (z, y) in MP[1:-1]]
    pts = pts + [(BL_Z0 - 0.42, MP[-2][1] - 0.05), (BL_Z0 - 0.42, MP[1][1] + 0.05)]
    profile(Bl, "blade_rib", pts, 0.05, x, Y, bevel=0.01)
# проушины цилиндров подъёма (на тыльной стороне)
for sx in (-1, 1):
    bx, by, bzz = BL_CYL_BLADE
    lug(Bl, "blade_cyl_lug", (sx * bx, by, bzz), 0.19, Y, h=0.3, l=0.32, t=0.04, down=0.1)
    box(Bl, "blade_cyl_pad", (0.36, 0.42, 0.12), (sx * bx, by - 0.02, bzz + 0.2), YW, bevel=0.02)
# толкающие брусья (С-рама): от шаровой опоры до нижних кронштейнов отвала
PZ0, PZ1 = BL_PIV[2], BL_Z0 - 0.42
for sx in (-1, 1):
    x = sx * PA_X
    profile(Bl, "blade_pusharm", [(PZ0 - 0.18, BL_PIV[1] - 0.12), (PZ0 + 0.35, BL_PIV[1] - 0.17), (PZ1 - 0.3, 0.25), (PZ1 + 0.1, 0.2), (PZ1 + 0.1, 0.62),
                                  (PZ1 - 0.5, 0.66), (PZ0 + 0.35, BL_PIV[1] + 0.17), (PZ0 - 0.18, BL_PIV[1] + 0.12)], 0.2, x, Y, bevel=0.025, seg=2)
    box(Bl, "blade_pusharm_cap", (0.22, 0.03, 2.2), (x, 0.69, 1.6), YW, rot=(0.06, 0, 0), bevel=0.008)
    # шаровая опора (чашка) на конце бруса
    sphere(Bl, "blade_trunnion_cap", 0.14, (x, BL_PIV[1], BL_PIV[2]), YW, (1.0, 0.95, 0.95))
    # нижний кронштейн бруса на отвале
    for dx in (-0.14, 0.14):
        profile(Bl, "blade_arm_bracket", [(PZ1, 0.12), (BL_Z0 + MP[1][0] - 0.03, 0.1), (BL_Z0 + MP[4][0] - 0.03, 0.6), (PZ1, 0.75)], 0.05, x + dx, YW, bevel=0.01)
    cyl(Bl, "blade_arm_pin", 0.06, 0.4, (x, 0.42, PZ1 + 0.1), SL, 'x', 16, 0.006)
    # верхний раскос (подкос/перекос): от середины бруса к верху отвала
    beam(Bl, "blade_brace", (x * 0.98, 0.72, 1.9), (sx * 1.25, 1.3, BL_Z0 - 0.3), 0.14, 0.14, Y, bevel=0.015)
    for (p, gap) in (((x * 0.98, 0.74, 1.9), 0.18), ((sx * 1.25, 1.3, BL_Z0 - 0.3), 0.18)):
        cyl(Bl, "blade_brace_pin", 0.05, 0.28, p, SL, 'x', 14, 0.005)
    box(Bl, "blade_brace_lug", (0.24, 0.2, 0.16), (x * 0.98, 0.74, 1.9), YW, bevel=0.015)
    box(Bl, "blade_brace_lug", (0.24, 0.2, 0.2), (sx * 1.25, 1.3, BL_Z0 - 0.4), YW, bevel=0.015)
    # горизонтальный раскос (в плане): от бруса к центру отвала
    beam(Bl, "blade_strut", (x - sx * 0.1, 0.45, 1.75), (sx * 0.55, 0.36, BL_Z0 - 0.3), 0.12, 0.12, Y, bevel=0.015)
box(Bl, "blade_strut_hub", (1.3, 0.22, 0.22), (0, 0.36, BL_Z0 - 0.38), YW, bevel=0.02)

# ===================================== РЫХЛИТЕЛЬ (в координатах машины) =====================================
Rp = collection("ripper")
pz, py = RP_PIV[2], RP_PIV[1]
for sx in (-1, 1):
    # рычаги от нижнего шарнира к балке
    profile(Rp, "ripper_arm", [(pz + 0.14, py - 0.14), (pz - 0.2, py - 0.18), (-3.95, 0.6), (-4.15, 0.62), (-4.15, 1.12), (-3.85, 1.2), (pz - 0.2, py + 0.16), (pz + 0.14, py + 0.12)],
            0.1, sx * 0.48, Y, bevel=0.02)
    cyl(Rp, "ripper_arm_boss", 0.12, 0.14, (sx * 0.48, py, pz), YW, 'x', 20, 0.01)
    lug(Rp, "ripper_cyl_lug", (sx * RP_CYL_RIPPER[0], RP_CYL_RIPPER[1], RP_CYL_RIPPER[2]), 0.17, YW, h=0.22, l=0.26, t=0.035, down=0.08)
# поперечная балка (держатель стоек)
box(Rp, "ripper_beam", (2.0, 0.4, 0.34), (0, 0.9, -4.0), Y, bevel=0.04)
box(Rp, "ripper_beam_top", (2.02, 0.04, 0.36), (0, 1.11, -4.0), YW, bevel=0.01)
box(Rp, "ripper_crossbar", (0.86, 0.22, 0.2), (0, 0.9, -3.45), Y, bevel=0.02)
# три стойки с наконечниками
for x in (-0.75, 0.0, 0.75):
    profile(Rp, "ripper_shank", [(-3.9, 1.62), (-4.08, 1.6), (-4.14, 0.35), (-4.02, 0.0), (-3.82, -0.12), (-3.74, -0.05), (-3.86, 0.3), (-3.86, 0.62)], 0.09, x, YW, bevel=0.012)
    profile(Rp, "ripper_tip", [(-3.82, -0.12), (-3.6, -0.17), (-3.58, -0.12), (-3.74, -0.01), (-3.81, -0.05)], 0.1, x, ST, bevel=0.01)
    box(Rp, "ripper_shank_guard", (0.11, 0.24, 0.06), (x, 0.08, -3.9), ST, rot=(0.5, 0, 0), bevel=0.01)
    for dx in (-0.08, 0.08):
        box(Rp, "ripper_pocket", (0.03, 0.72, 0.3), (x + dx, 1.06, -4.0), YW, bevel=0.008)
    cyl(Rp, "ripper_shank_pin", 0.04, 0.24, (x, 1.3, -3.99), SL, 'x', 12, 0.004)

# ===================================== запекание, превью, экспорт =====================================
AO = int(os.environ.get("AO_SAMPLES", "16"))
for c in (Bd, Bl, Rp):
    bake_ao_and_dirt(c, samples=AO, dirt_height=1.4, dirt_amount=0.45 if c is not Bd else 0.35)

if os.environ.get("PREVIEW", "1") == "1":
    PV = collection("preview_only")
    def hcyl(a, b, r):
        A, Bq = Vector(a), Vector(b); u = (Bq - A).normalized(); L = (Bq - A).length
        tube(PV, "hyd_barrel", [tuple(A + u * 0.08), tuple(A + u * L * 0.6)], r, Y, seg=16)
        tube(PV, "hyd_rod", [tuple(A + u * L * 0.55), tuple(Bq - u * 0.06)], r * 0.55, CH, seg=12)
    for sx in (-1, 1):
        hcyl((sx * BL_CYL_FRAME[0], *BL_CYL_FRAME[1:]), (sx * BL_CYL_BLADE[0], *BL_CYL_BLADE[1:]), 0.1)
        hcyl((sx * RP_CYL_FRAME[0], *RP_CYL_FRAME[1:]), (sx * RP_CYL_RIPPER[0], *RP_CYL_RIPPER[1:]), 0.085)
    s = int(os.environ.get("PREVIEW_SAMPLES", "32"))
    views = os.environ.get("VIEWS", "fl,side,rr").split(",")
    if "fl" in views: preview(os.path.join(OUT, "preview_sd32_front_left.png"), (0, 1.5, 0.3), (9.5, 4.2, 10.5), samples=s)
    if "side" in views: preview(os.path.join(OUT, "preview_sd32_side.png"), (0, 1.7, 0.0), (15.0, 2.2, 0.2), samples=s)
    if "rr" in views: preview(os.path.join(OUT, "preview_sd32_rear_right.png"), (0, 1.5, -1.0), (-9.0, 4.0, -9.5), samples=s)
    if "fr" in views: preview(os.path.join(OUT, "preview_sd32_front.png"), (0, 1.6, 0.5), (3.5, 2.4, 11.0), samples=s)
    if "ortho" in views: preview(os.path.join(OUT, "ortho_side.png"), (0, 1.8, 0.0), (40.0, 1.8, 0.0), samples=8, ortho=9.5, res=(1600, 900))
    bpy.data.collections.remove(PV)

for c, piv in ((Bl, BL_PIV), (Rp, RP_PIV)):
    for o in c.objects: o.matrix_world = Matrix.Translation(-B(*piv)) @ o.matrix_world
export_glb(Bd, os.path.join(OUT, "sd32_body.glb"))
export_glb(Bl, os.path.join(OUT, "sd32_blade.glb"))
export_glb(Rp, os.path.join(OUT, "sd32_ripper.glb"))

def bbox(c):
    vs = [o.matrix_world @ v.co for o in c.objects if o.type == 'MESH' for v in o.data.vertices]
    lo = [min(v[i] for v in vs) for i in range(3)]; hi = [max(v[i] for v in vs) for i in range(3)]
    return "x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f" % (lo[0], hi[0], lo[2], hi[2], -hi[1], -lo[1])
print("BBOX body", bbox(Bd)); print("BBOX blade(local)", bbox(Bl)); print("BBOX ripper(local)", bbox(Rp))
print("TRACK shoes per side", NSH, "perimeter %.2f" % per)
print("EXPORT OK", OUT)
