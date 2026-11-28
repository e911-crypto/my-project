"""XCMG ZL50GN (ZL50G) — фронтальный погрузчик для игры (Blender bpy). Запуск:
   python tools/blender/zl50.py -- <папка_вывода>
Выход (каждый узел — в системе своего шарнира):
  zl50_rear.glb   — задняя полурама с кабиной, капотом, противовесом и задними крыльями (начало — центр машины на грунте)
  zl50_front.glb  — передняя полурама с передним мостом и крыльями (начало — шарнир сочленения ART)
  zl50_boom.glb   — стрела (начало — шарнир стрелы BOOM_P на передней раме)
  zl50_rocker.glb — коромысло Z-кинематики (начало — его ось RK_P на стреле)
  zl50_link.glb   — тяга коромысло→ковш (начало — нижний палец коромысла RK_B)
  zl50_bucket.glb — ковш 3,0 м³ (начало — шарнир ковша BKT_P на конце стрелы)
  zl50_wheel.glb  — колесо 23.5-25 (центр в начале координат, ось вдоль x, наружная сторона +x)
Система координат Godot: x — левый борт, y — вверх, z — вперёд, y = 0 — грунт.
Модель собрана в позе «ковш на грунте». Гидроцилиндры не запекаются — их рисует игра (точки ниже).

Размеры XCMG ZL50GN (проспект XCMG / паспорт): габарит 8165 × 3016 × 3485 мм (с ковшом на грунте, по ковшу, по кабине),
база 3300 мм, колея 2250 мм, шины 23.5-25 (Ø≈1615, ширина ≈597 мм), ковш 3,0 м³ шириной 3016 мм,
высота разгрузки 3090 мм, вылет 1130 мм, высота шарнира ковша макс. ≈4150 мм, дорожный просвет ≈450 мм,
угол складывания рамы ±38°. Сочленение — посередине базы."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *
import bpy
from mathutils import Matrix, Vector
from mlib import preview as _preview

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/zl50'
os.makedirs(OUT, exist_ok=True)

# ------------------------------- размеры -------------------------------
R, TW = 0.805, 0.60              # шина 23.5-25
AXY = 0.79                       # высота осей (шина под нагрузкой)
WZF, WZR = 1.65, -1.65           # база 3300 мм, сочленение посередине
TX = 1.125                       # половина колеи 2250 мм
ART = (0.0, 1.05, 0.0)           # шарнир сочленения (вертикальная ось, пальцы на y 1.50 и 0.70)
BOOM_P = (0.0, 2.10, 0.95)       # шарнир стрелы на передней раме (рычаги стрелы x = ±BAX)
BAX = 0.56                       # центр рычага стрелы по x
BKT_P = (0.0, 0.60, 3.35)        # шарнир ковша на конце стрелы (x = ±BAX)
RK_P = (0.0, 2.12, 2.15)         # ось коромысла на поперечине стрелы
RK_T = (0.0, 2.82, 1.88)         # верхний палец коромысла — шток цилиндра ковша
RK_B = (0.0, 1.30, 2.48)         # нижний палец коромысла — тяга
LINK_E = (0.0, 1.15, 3.20)       # проушина тяги на ковше
BC_BASE = (0.0, 2.30, 0.62)      # цилиндр ковша: основание на передней раме
BM_BASE = (0.56, 1.15, 0.55)     # цилиндры стрелы (±x): основание на передней раме
BM_ROD = (0.56, 1.66, 1.75)      #   шток — проушина под рычагом стрелы
ST_BASE = (0.62, 1.20, -0.80)    # цилиндры поворота (±x): основание на задней раме
ST_ROD = (0.56, 1.20, 0.45)      #   шток — проушина на передней раме
CAB_Z0, CAB_Z1, CAB_X = -1.15, 0.15, 0.72
CAB_FL, CAB_TOP = 1.70, 3.485    # пол кабины, верх крыши (габаритная высота 3485 мм)
HOOD_Z0, HOOD_Z1, HOOD_X, HOOD_TOP = -1.22, -3.08, 0.95, 2.42
TAIL_Z = -3.40                   # задний край противовеса → длина 8165 мм с ковшом (зубья до z 4.765)

reset()
M = std_mats()
YX = mat("paint_xcmg_yellow", (0.96, 0.56, 0.015), 0.34, 0.0, clearcoat=0.3)   # XCMG yellow sRGB≈(250,196,10)
GR = mat("paint_graphite", (0.032, 0.034, 0.038), 0.42, 0.15, clearcoat=0.2)     # тёмно-серые стрела/рама/кабина (как на фото)
BK, ST, SL, CH, GL = M["black"], M["steel"], M["steel_light"], M["chrome"], M["glass"]
RB = M["rubber"]
WEAR = mat("wear_steel", (0.32, 0.31, 0.3), 0.45, 0.85)

# ------------------------------- помощники 2D -------------------------------
def _n(a, b):
    dz, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dz, dy) or 1.0
    return (-dy / L, dz / L)

def arc(c, r, a0, sweep, n=8):
    return [(c[0] + r * math.cos(a0 + sweep * i / n), c[1] + r * math.sin(a0 + sweep * i / n)) for i in range(n + 1)]

def strip(pts, rads, n=8):
    """Контур полосы вдоль ломаной (z, y) с полуширинами rads и скруглёнными концами вокруг крайних точек."""
    k = len(pts); L, Rr = [], []
    for i in range(k):
        a = pts[max(0, i - 1)]; b = pts[min(k - 1, i + 1)]
        nz, ny = _n(a, b)
        L.append((pts[i][0] + nz * rads[i], pts[i][1] + ny * rads[i]))
        Rr.append((pts[i][0] - nz * rads[i], pts[i][1] - ny * rads[i]))
    ne = _n(pts[-2], pts[-1]); ns = _n(pts[0], pts[1])
    cap_e = arc(pts[-1], rads[-1], math.atan2(ne[1], ne[0]), -math.pi, n)[1:-1]
    cap_s = arc(pts[0], rads[0], math.atan2(-ns[1], -ns[0]), -math.pi, n)[1:-1]
    return L + cap_e + Rr[::-1] + cap_s

def offset_line(pts, d):
    out = []
    for i in range(len(pts)):
        a = pts[max(0, i - 1)]; b = pts[min(len(pts) - 1, i + 1)]
        nz, ny = _n(a, b); out.append((pts[i][0] + nz * d, pts[i][1] + ny * d))
    return out

def lug(coll, name, c, x, t, r, mount, mat_, hole=True):
    """Плоская проушина: круг радиуса r вокруг пальца c (z, y), переходящий в основание в точке mount (z, y)."""
    dz, dy = mount[0] - c[0], mount[1] - c[1]; a = math.atan2(dy, dz)
    nz, ny = -math.sin(a), math.cos(a)
    pts = arc(c, r, a + math.pi / 2, math.pi, 10)
    w = r * 1.05
    pts += [(mount[0] - nz * w, mount[1] - ny * w), (mount[0] + nz * w, mount[1] + ny * w)]
    profile(coll, name, pts, t, x, mat_, bevel=0.008)

def pin(coll, name, c3, length, r, mat_=None):
    cyl(coll, name, r, length, c3, mat_ or CH, 'x', 16, 0.006)

def clevis(coll, name, c3, gap, t, r, mount, mat_, pin_len=None):
    """Вилка из двух проушин вокруг пальца (ось x) с центром c3 = (x, y, z); mount — точка основания (z, y)."""
    x, y, z = c3
    for s in (-1, 1):
        lug(coll, name, (z, y), x + s * (gap / 2 + t / 2), t, r, mount, mat_)
    pin(coll, name + "_pin", c3, pin_len or (gap + 2 * t + 0.06), r * 0.45)

def steer_lug(coll, name, sx, xface, c, dy):
    """Горизонтальная проушина цилиндра поворота (палец вертикальный) от боковины рамы xface до пальца c."""
    xs, z = abs(c[0]), c[2]
    pts = [(xface - 0.01, z - 0.10), (xs, z - 0.10)] + [(xs + 0.10 * math.cos(a), z + 0.10 * math.sin(a)) for a in [(-math.pi / 2 + math.pi * i / 8) for i in range(1, 8)]] + [(xs, z + 0.10), (xface - 0.01, z + 0.10)]
    if sx < 0: pts = [(-x, zz) for (x, zz) in pts][::-1]
    plan(coll, name, pts, c[1] + dy - 0.02, c[1] + dy + 0.02, GR, bevel=0.005)

# =============================== КОЛЕСО ===============================
def build_wheel(W):
    rr = 0.3175                                   # обод 25"
    rc, hh, hw = (R - 0.05 + 0.33) / 2, (R - 0.05 - 0.33) / 2, TW / 2
    pw = 0.2
    sg = lambda v: (abs(v) ** pw) * (1 if v >= 0 else -1)
    pts = [(0.33, -hw * 0.8)]
    for i in range(41):
        t = -0.92 * math.pi + 1.84 * math.pi * i / 40
        pts.append((rc + hh * sg(math.cos(t)), hw * sg(math.sin(t))))
    pts.append((0.33, hw * 0.8))
    revolve(W, "wheel_tire", pts, (0, 0, 0), RB, seg=72, smooth=50)
    # протектор L3: крупные косые грунтозацепы, вразбежку слева и справа
    n = 20
    for i in range(n):
        for sd in (-1, 1):
            a = 2 * math.pi * (i + (0.5 if sd > 0 else 0)) / n
            rr_ = R - 0.04
            box(W, "wheel_lug", (0.25, 0.08, 0.13), (sd * 0.15, math.cos(a) * rr_, math.sin(a) * rr_), RB,
                rot=(a, 0, 0), local_ry=sd * 0.42, bevel=0.018)
    for i in range(n):            # плечевые выступы на боковине
        for sd in (-1, 1):
            a = 2 * math.pi * (i + (0.5 if sd > 0 else 0)) / n
            box(W, "wheel_lug", (0.05, 0.08, 0.12), (sd * (hw - 0.025), math.cos(a) * (R - 0.11), math.sin(a) * (R - 0.11)), RB,
                rot=(a, 0, 0), bevel=0.015)
    # обод с закраинами и диск (жёлтые, как на фото)
    revolve(W, "wheel_rim", [(0.30, -0.27), (0.355, -0.265), (0.355, -0.245), (rr, -0.235), (0.30, -0.20), (0.30, 0.20),
                             (rr, 0.235), (0.355, 0.245), (0.355, 0.265), (0.30, 0.27)], (0, 0, 0), YX, seg=64, smooth=40)
    revolve(W, "wheel_disc", [(0.30, -0.05), (0.285, -0.03), (0.22, 0.0), (0.16, 0.0), (0.13, 0.02), (0.0, 0.02)], (0, 0, 0), YX, seg=64, smooth=35)
    revolve(W, "wheel_disc", [(0.0, -0.05), (0.30, -0.05)], (0, 0, 0), YX, seg=64)
    for i in range(8):
        a = 2 * math.pi * (i + 0.5) / 8
        cyl(W, "wheel_disc_hole", 0.035, 0.02, (0.002, math.cos(a) * 0.25, math.sin(a) * 0.25), BK, 'x', 12, 0.004)
    for i in range(18):
        a = 2 * math.pi * i / 18
        cyl(W, "wheel_nut", 0.018, 0.05, (0.04, math.cos(a) * 0.19, math.sin(a) * 0.19), ST, 'x', 6, 0.003)
    cyl(W, "wheel_hubcap", 0.11, 0.08, (0.06, 0, 0), ST, 'x', 24, 0.015)
    cyl(W, "wheel_hubcap", 0.05, 0.03, (0.11, 0, 0), SL, 'x', 16, 0.008)

W = collection("wheel"); build_wheel(W)

# =============================== ПЕРЕДНЯЯ ПОЛУРАМА ===============================
F = collection("front")
FR_SIDE = [(0.20, 1.00), (2.40, 1.00), (2.60, 1.22), (2.60, 1.55), (1.42, 1.62), (1.22, 2.02), (1.14, 2.26), (0.95, 2.36),
           (0.72, 2.30), (0.48, 2.20), (0.36, 2.10), (0.30, 1.58), (0.20, 1.55)]
for sx in (-1, 1):
    profile(F, "frame_front_side", FR_SIDE, 0.08, sx * 0.44, GR, bevel=0.02)
    # усиление пояса и пята стрелы
    profile(F, "frame_front_flange", [(0.30, 1.00), (2.40, 1.00), (2.40, 1.05), (0.30, 1.05)], 0.16, sx * 0.44, GR, bevel=0.01)
    cyl(F, "frame_front_boss", 0.17, 0.10, (sx * 0.45, BOOM_P[1], BOOM_P[2]), GR, 'x', 28, 0.015)
# поперечины
box(F, "frame_front_cross", (0.80, 0.30, 0.30), (0, 2.05, 0.58), GR, bevel=0.02)
box(F, "frame_front_cross", (0.80, 0.55, 0.16), (0, 1.28, 2.50), GR, bevel=0.02)
box(F, "frame_front_cross", (0.80, 0.10, 0.80), (0, 1.05, 1.65), GR, bevel=0.015)
box(F, "frame_front_cross", (0.88, 0.96, 0.10), (0, 1.10, 0.30), GR, bevel=0.015)
box(F, "frame_front_cross", (0.80, 0.30, 0.25), (0, 1.75, 0.95), GR, bevel=0.02)
# шарнир сочленения: проушины передней рамы (между вилками задней)
for yy in (1.50, 0.70):
    # контур в плане (x, z): полукруг вокруг пальца + прямоугольник до поперечины
    ptsxz = [(0.25, 0.30)] + [(0.25 * math.cos(a), 0.25 * math.sin(a)) for a in [math.pi * i / 12 for i in range(0, -13, -1)]] + [(-0.25, 0.30)]
    plan(F, "frame_front_hinge", ptsxz, yy - 0.04, yy + 0.04, GR, bevel=0.01)
    box(F, "frame_front_hinge_web", (0.12, 0.30 if yy > 1 else 0.30, 0.12), (0, yy + (-0.19 if yy > 1 else 0.19), 0.24), GR, bevel=0.01)
# нижняя проушина опускается ниже пояса — связь с поперечиной
box(F, "frame_front_cross", (0.60, 0.10, 0.10), (0, 0.70, 0.30), GR, bevel=0.01)
box(F, "frame_front_cross", (0.10, 0.40, 0.10), (0.25, 0.85, 0.30), GR, bevel=0.01)
box(F, "frame_front_cross", (0.10, 0.40, 0.10), (-0.25, 0.85, 0.30), GR, bevel=0.01)
# вилка цилиндра ковша на верхней поперечине
clevis(F, "lugs_bucketcyl_frame", BC_BASE, 0.13, 0.04, 0.11, (BC_BASE[2], 2.20), GR)
for sx in (-1, 1):
    # вилки цилиндров стрелы: внутренняя проушина на боковине, наружная — на кронштейне
    x = sx * BM_BASE[0]
    for s in (-1, 1):
        lug(F, "lugs_boomcyl_frame", (BM_BASE[2], BM_BASE[1]), x + s * 0.085, 0.04, 0.11, (BM_BASE[2] - 0.02, BM_BASE[1] - 0.17), GR)
    box(F, "lugs_boomcyl_frame", (abs(x) + 0.105 - 0.48, 0.12, 0.26), (sx * (0.48 + abs(x) + 0.105) / 2, BM_BASE[1] - 0.19, BM_BASE[2] - 0.02), GR, bevel=0.01)
    pin(F, "lugs_boomcyl_frame_pin", (x, BM_BASE[1], BM_BASE[2]), 0.25, 0.05)
    # проушины цилиндров поворота
    xs = sx * ST_ROD[0]
    for dy in (-0.07, 0.07):
        steer_lug(F, "lugs_steer_front", sx, 0.48, ST_ROD, dy)
    cyl(F, "lugs_steer_front_pin", 0.04, 0.22, (xs, ST_ROD[1], ST_ROD[2]), CH, 'y', 12, 0.005)
# передний мост
cyl(F, "axle_front_housing", 0.17, 1.60, (0, AXY, WZF), ST, 'x', 28, 0.02)
sphere(F, "axle_front_diff", 0.36, (0, AXY, WZF), ST, (0.9, 0.95, 1.0))
cyl(F, "axle_front_diff_nose", 0.17, 0.35, (0, AXY + 0.02, WZF - 0.45), ST, 'z', 24, 0.02)
for sx in (-1, 1):
    cyl(F, "axle_front_hub", 0.28, 0.22, (sx * 0.91, AXY, WZF), ST, 'x', 32, 0.03)
    cyl(F, "axle_front_hub", 0.22, 0.06, (sx * 1.045, AXY, WZF), ST, 'x', 32, 0.01)
    cyl(F, "axle_front_brake", 0.22, 0.10, (sx * 0.75, AXY, WZF), BK, 'x', 28, 0.015)
    box(F, "axle_front_pad", (0.22, 0.10, 0.40), (sx * 0.44, 0.97, WZF), ST, bevel=0.01)
# передние крылья (на кронштейнах к боковинам рамы): дуга над передним верхом шины
def fender(coll, name, zc, th0, th1, x0, x1, rf, n=12, skirt=True):
    rows_o, rows_i = [], []
    for i in range(n + 1):
        th = math.radians(th0 + (th1 - th0) * i / n)
        z, y = zc + rf * math.sin(th), AXY + rf * math.cos(th)
        rows_o.append((x1, y, z)); rows_i.append((x0, y, z))
    rows = [[a, b] for a, b in zip(rows_i, rows_o)]
    loft(coll, name, rows, YX, thickness=0.025, smooth=40)
    if skirt:
        for sx_ in (1,):
            sk = []
            for i in range(n + 1):
                th = math.radians(th0 + (th1 - th0) * i / n)
                sk.append([(x1, AXY + (rf + 0.012) * math.cos(th), zc + (rf + 0.012) * math.sin(th)),
                           (x1, AXY + (rf - 0.10) * math.cos(th), zc + (rf - 0.10) * math.sin(th))])
            loft(coll, name + "_skirt", sk, YX, thickness=0.02, smooth=40)
for sx in (-1, 1):
    xa, xb = (0.80, 1.47) if sx > 0 else (-1.47, -0.80)
    rows = []
    n = 12
    for i in range(n + 1):
        th = math.radians(-25 + 100 * i / n)
        rf = 0.91
        rows.append([(xa, AXY + rf * math.cos(th), WZF + rf * math.sin(th)), (xb, AXY + rf * math.cos(th), WZF + rf * math.sin(th))])
    loft(F, "fender_front", rows, YX, thickness=0.025, smooth=40)
    xo = sx * 1.47
    sk = [[(xo, AXY + 0.922 * math.cos(math.radians(-25 + 100 * i / n)), WZF + 0.922 * math.sin(math.radians(-25 + 100 * i / n))),
           (xo, AXY + 0.80 * math.cos(math.radians(-25 + 100 * i / n)), WZF + 0.80 * math.sin(math.radians(-25 + 100 * i / n)))] for i in range(n + 1)]
    loft(F, "fender_front_skirt", sk, YX, thickness=0.02, smooth=40)
    # кронштейн крыла к раме (впереди, под рычагом стрелы)
    th = math.radians(48); zb, yb = WZF + 0.90 * math.sin(th), AXY + 0.90 * math.cos(th)
    box(F, "fender_front_bracket", (0.34, 0.08, 0.20), (sx * 0.65, yb - 0.02, zb - 0.01), GR, bevel=0.01, rot=(-th, 0, 0))
    # фара на крыле
    box(F, "lights_front_housing", (0.16, 0.12, 0.10), (sx * 1.30, AXY + 0.93 * math.cos(math.radians(30)) + 0.07, WZF + 0.93 * math.sin(math.radians(30))), BK, bevel=0.01)
    box(F, "lights_front_amber", (0.12, 0.07, 0.02), (sx * 1.30, AXY + 0.93 * math.cos(math.radians(30)) + 0.07, WZF + 0.93 * math.sin(math.radians(30)) + 0.055), M["amber"], bevel=0.005)

# =============================== СТРЕЛА ===============================
Bm = collection("boom")
BOOM_C = [(BOOM_P[2], BOOM_P[1]), (1.55, 2.08), (2.10, 1.98), (2.75, 1.33), (BKT_P[2], BKT_P[1])]
BOOM_W = [0.21, 0.25, 0.27, 0.22, 0.17]
for sx in (-1, 1):
    x = sx * BAX
    profile(Bm, "boom_arm", strip(BOOM_C, BOOM_W, 10), 0.11, x, GR, bevel=0.025, seg=2)
    # накладки (пояс) вдоль верхней кромки
    top = offset_line(BOOM_C[1:4], 1.0)
    cyl(Bm, "boom_boss", 0.20, 0.14, (x, BOOM_P[1], BOOM_P[2]), GR, 'x', 28, 0.02)
    cyl(Bm, "boom_boss", 0.15, 0.13, (x, BKT_P[1], BKT_P[2]), GR, 'x', 28, 0.02)
    cyl(Bm, "boom_pin", 0.065, 0.32, (sx * 0.52, BOOM_P[1], BOOM_P[2]), CH, 'x', 16, 0.006)
    cyl(Bm, "boom_pin", 0.06, 0.34, (x, BKT_P[1], BKT_P[2]), CH, 'x', 16, 0.006)
    cyl(Bm, "boom_pin_cap", 0.09, 0.03, (sx * (BAX + 0.085), BOOM_P[1], BOOM_P[2]), ST, 'x', 20, 0.006)
    # вилка штока цилиндра стрелы под рычагом
    for s in (-1, 1):
        lug(Bm, "lugs_boomcyl_boom", (BM_ROD[2], BM_ROD[1]), sx * BM_ROD[0] + s * 0.0725, 0.035, 0.10, (BM_ROD[2] + 0.02, BM_ROD[1] + 0.26), GR)
    pin(Bm, "lugs_boomcyl_boom_pin", (sx * BM_ROD[0], BM_ROD[1], BM_ROD[2]), 0.24, 0.045)
# поперечина с кронштейнами коромысла
box(Bm, "boom_cross", (2 * BAX - 0.10, 0.34, 0.30), (0, 1.88, 1.92), GR, bevel=0.03)
box(Bm, "boom_cross_plate", (2 * BAX - 0.10, 0.03, 0.42), (0, 2.06, 1.92), GR, bevel=0.008)
for s in (-1, 1):
    lug(Bm, "boom_rocker_bracket", (RK_P[2], RK_P[1]), s * 0.13, 0.04, 0.14, (1.98, 1.90), GR)
cyl(Bm, "boom_rocker_pin", 0.065, 0.36, RK_P, CH, 'x', 16, 0.006)
for s in (-1, 1):
    cyl(Bm, "boom_rocker_pin_cap", 0.085, 0.025, (s * 0.165, RK_P[1], RK_P[2]), ST, 'x', 16, 0.005)
text3d(Bm, "decals_boom", "ZL50GN", 0.20, (BAX + 0.058, 2.06, 1.70), (0, math.pi / 2, 0), M["white"], depth=0.006)
text3d(Bm, "decals_boom", "ZL50GN", 0.20, (-BAX - 0.058, 2.06, 1.70), (0, -math.pi / 2, 0), M["white"], depth=0.006)

# ------------------------------- коромысло -------------------------------
Rk = collection("rocker")
RKC = [(RK_T[2], RK_T[1]), (RK_P[2], RK_P[1]), (RK_B[2], RK_B[1])]
for s in (-1, 1):
    profile(Rk, "boom_rocker", strip(RKC, [0.11, 0.16, 0.11], 10), 0.045, s * 0.0825, GR, bevel=0.012)
cyl(Rk, "boom_rocker_hub", 0.11, 0.21, RK_P, GR, 'x', 24, 0.01)
for p in (RK_T, RK_B):
    for s in (-1, 1):
        cyl(Rk, "boom_rocker_boss", 0.08, 0.03, (s * 0.118, p[1], p[2]), GR, 'x', 20, 0.006)
cyl(Rk, "boom_rocker_spacer", 0.05, 0.12, (0, (RK_P[1] + RK_T[1]) / 2 + 0.05, (RK_P[2] + RK_T[2]) / 2), GR, 'x', 12, 0.005)
# проушины: в ступице верхнего пальца — палец для штока, в нижней — палец тяги (шток и тяга между щёк)
cyl(Rk, "boom_rocker_pin", 0.05, 0.26, RK_T, CH, 'x', 16, 0.005)
cyl(Rk, "boom_rocker_pin", 0.05, 0.26, RK_B, CH, 'x', 16, 0.005)

# ------------------------------- тяга -------------------------------
Lk = collection("link")
profile(Lk, "boom_link", strip([(RK_B[2], RK_B[1]), (LINK_E[2], LINK_E[1])], [0.09, 0.09], 10), 0.09, 0.0, GR, bevel=0.012)

# =============================== КОВШ ===============================
Bk = collection("bucket")
EDGE = (4.58, 0.06)
heel = arc((3.84, 0.32), 0.30, -math.pi / 2, -math.pi / 2, 7)        # от низа (3.84, 0.02) до задней точки (3.54, 0.32)
SHELL = [EDGE, (4.30, 0.04), (4.05, 0.025)] + heel + [(3.49, 0.80), (3.49, 1.15), (3.55, 1.38), (3.69, 1.52), (4.02, 1.58)]
BW = 1.47                                                             # полуширина ковша (3016 мм по боковинам с кромками)
outer = offset_line(SHELL, -0.03)
profile(Bk, "bucket_shell", SHELL + outer[::-1], 2 * BW - 0.02, 0.0, YX, bevel=0.01, seg=2)
# боковины: внутренний контур + полка к козырьку
SIDE = [EDGE, (4.30, 0.035), (4.05, 0.015)] + offset_line(heel, -0.02) + [(3.47, 0.80), (3.47, 1.15), (3.53, 1.40), (3.68, 1.56), (4.06, 1.62), (4.14, 1.56)]
for sx in (-1, 1):
    profile(Bk, "bucket_side", SIDE, 0.035, sx * (BW - 0.0), YX, bevel=0.01)
    # боковые ножи — наклонная передняя кромка боковины
    profile(Bk, "bucket_side_cutter", [(4.58, 0.06), (4.14, 1.56), (4.08, 1.54), (4.50, 0.08)], 0.06, sx * (BW - 0.005), WEAR, bevel=0.008)
    # усиливающие накладки на боковинах
    profile(Bk, "bucket_side_plate", [(3.72, 0.25), (4.12, 0.25), (4.05, 1.05), (3.68, 1.15)], 0.02, sx * (BW + 0.027), YX, bevel=0.006)
# режущая кромка и зубья
profile(Bk, "bucket_edge", [(4.30, 0.035), (4.60, 0.055), (4.62, 0.085), (4.30, 0.085)], 2 * BW - 0.04, 0.0, WEAR, bevel=0.01)
NT = 9
for i in range(NT):
    x = -BW + 0.18 + (2 * BW - 0.36) * i / (NT - 1)
    profile(Bk, "bucket_tooth_adapter", [(4.38, 0.10), (4.66, 0.09), (4.72, 0.07), (4.66, 0.02), (4.40, 0.005), (4.38, 0.03)], 0.12, x, ST, bevel=0.015)
    profile(Bk, "bucket_tooth", [(4.64, 0.095), (4.765, 0.06), (4.775, 0.045), (4.66, 0.012), (4.64, 0.03)], 0.10, x, WEAR, bevel=0.01)
# козырёк (защитный лист) над спинкой и ребро
profile(Bk, "bucket_spill", [(3.68, 1.52), (4.02, 1.58), (4.02, 1.65), (3.66, 1.59)], 2 * BW, 0.0, YX, bevel=0.01)
# спинка снаружи: усиливающая балка и износные полосы днища
profile(Bk, "bucket_back_beam", [(3.41, 1.02), (3.485, 1.02), (3.49, 1.28), (3.43, 1.26)], 2 * BW - 0.1, 0.0, YX, bevel=0.01)
for x in (-1.1, -0.55, 0.55, 1.1):
    profile(Bk, "bucket_wear_strip", [(3.85, 0.0), (4.35, 0.015), (4.35, 0.035), (3.85, 0.025)], 0.08, x, WEAR, bevel=0.006)
# проушины ковша: шарниры на стрелу (вилки вокруг конца рычага) и проушина тяги
for sx in (-1, 1):
    for s in (-1, 1):
        lug(Bk, "lugs_bucket_hinge", (BKT_P[2], BKT_P[1]), sx * BAX + s * 0.12, 0.05, 0.15, (3.48, BKT_P[1] + 0.02), YX)
    box(Bk, "lugs_bucket_hinge_web", (0.29, 0.40, 0.05), (sx * BAX, 0.62, 3.465), YX, bevel=0.01)
for s in (-1, 1):
    lug(Bk, "lugs_bucket_link", (LINK_E[2], LINK_E[1]), s * 0.075, 0.05, 0.12, (3.47, LINK_E[1] - 0.02), YX)
cyl(Bk, "lugs_bucket_link_pin", 0.05, 0.24, LINK_E, CH, 'x', 16, 0.005)

# =============================== ЗАДНЯЯ ПОЛУРАМА ===============================
Rr = collection("rear")
# рама
for sx in (-1, 1):
    profile(Rr, "frame_rear_side", [(-0.30, 0.95), (-3.10, 0.95), (-3.10, 1.45), (-0.30, 1.50)], 0.08, sx * 0.48, GR, bevel=0.02)
box(Rr, "frame_rear_cross", (1.04, 1.25, 0.10), (0, 1.10, -0.35), GR, bevel=0.015)
box(Rr, "frame_rear_cross", (0.88, 0.10, 0.60), (0, 1.00, WZR), GR, bevel=0.015)
box(Rr, "frame_rear_cross", (0.88, 0.40, 0.12), (0, 1.20, -2.40), GR, bevel=0.015)
# вилки шарнира сочленения (проушины передней рамы — между ними)
for yy in (1.50, 0.70):
    for dy in (-0.10, 0.10):
        ptsxz = [(-0.28, -0.40), (-0.28, 0.0)] + [(-0.28 * math.cos(a), 0.28 * math.sin(a)) for a in [math.pi * i / 12 for i in range(1, 12)]] + [(0.28, 0.0), (0.28, -0.40)]
        plan(Rr, "frame_rear_hinge", ptsxz, yy + dy - 0.04, yy + dy + 0.04, GR, bevel=0.01)
    cyl(Rr, "frame_rear_hinge_pin", 0.065, 0.36, (0, yy, 0), CH, 'y', 20, 0.006)
    cyl(Rr, "frame_rear_hinge_pin", 0.10, 0.03, (0, yy + 0.155, 0), ST, 'y', 20, 0.006)
box(Rr, "frame_rear_cross", (0.60, 0.20, 0.12), (0, 0.60, -0.35), GR, bevel=0.01)
# проушины цилиндров поворота
for sx in (-1, 1):
    xs = sx * ST_BASE[0]
    for dy in (-0.07, 0.07):
        steer_lug(Rr, "lugs_steer_rear", sx, 0.52, ST_BASE, dy)
    cyl(Rr, "lugs_steer_rear_pin", 0.04, 0.22, ST_BASE, CH, 'y', 12, 0.005)
# задний мост (качающийся) на балансире
cyl(Rr, "axle_rear_housing", 0.17, 1.60, (0, AXY, WZR), ST, 'x', 28, 0.02)
sphere(Rr, "axle_rear_diff", 0.36, (0, AXY, WZR), ST, (0.9, 0.95, 1.0))
cyl(Rr, "axle_rear_diff_nose", 0.17, 0.35, (0, AXY + 0.02, WZR + 0.45), ST, 'z', 24, 0.02)
box(Rr, "axle_rear_cradle", (0.80, 0.12, 0.50), (0, 0.97, WZR), ST, bevel=0.015)
for sx in (-1, 1):
    cyl(Rr, "axle_rear_hub", 0.28, 0.22, (sx * 0.91, AXY, WZR), ST, 'x', 32, 0.03)
    cyl(Rr, "axle_rear_hub", 0.22, 0.06, (sx * 1.045, AXY, WZR), ST, 'x', 32, 0.01)
    cyl(Rr, "axle_rear_brake", 0.22, 0.10, (sx * 0.75, AXY, WZR), BK, 'x', 28, 0.015)
# моторный отсек: нижняя часть (между колёсами), верхняя — капот над крыльями
profile(Rr, "hood_lower", [(HOOD_Z0, 1.05), (-2.70, 1.05), (-2.85, 1.45), (HOOD_Z1, 1.45), (HOOD_Z1, 1.78), (HOOD_Z0, 1.78)], 1.52, 0, YX, bevel=0.02)
HOOD_SIDE = [(HOOD_Z0, 1.76), (HOOD_Z1 + 0.02, 1.76), (HOOD_Z1, 1.80), (HOOD_Z1, HOOD_TOP - 0.12), (HOOD_Z1 + 0.12, HOOD_TOP), (HOOD_Z0, HOOD_TOP)]
hood = profile(Rr, "hood", HOOD_SIDE, 2 * HOOD_X, 0, YX, bevel=0.06, seg=3)
# боковые решётки радиатора (вертикальные жалюзи, чёрные — как на фото) и линии дверей
for sx in (-1, 1):
    xo = sx * (HOOD_X + 0.003)
    box(Rr, "hood_grille_side", (0.012, 0.50, 0.42), (xo, 2.06, -2.62), BK, bevel=0.004)
    for k in range(7):
        box(Rr, "hood_grille_slat", (0.03, 0.48, 0.025), (sx * (HOOD_X + 0.012), 2.06, -2.80 + k * 0.06), GR, bevel=0.004)
    for zz in (-1.78, -2.30):
        box(Rr, "hood_seam", (0.008, 0.56, 0.012), (xo, 2.06, zz), BK, bevel=0)
    for zz in (-1.95, -2.15):
        box(Rr, "hood_handle", (0.02, 0.03, 0.12), (sx * (HOOD_X + 0.01), 1.95, zz), SL, bevel=0.004)
    # логотип и модель
    box(Rr, "decals_maker_plate", (0.008, 0.20, 0.56), (sx * (HOOD_X + 0.004), 2.22, -1.55), M["white"], bevel=0)
    text3d(Rr, "decals_maker", "XCMG", 0.16, (sx * (HOOD_X + 0.010), 2.22, -1.55), (0, sx * math.pi / 2, 0), mat("xcmg_blue", (0.0, 0.12, 0.5), 0.4), depth=0.005)
    text3d(Rr, "decals_model", "ZL50GN", 0.075, (sx * (HOOD_X + 0.006), 2.06, -1.55), (0, sx * math.pi / 2, 0), BK, depth=0.004)
# крышка капота: продольные рёбра, лючок
for x in (-0.55, 0.55):
    box(Rr, "hood_rib", (0.04, 0.025, 1.65), (x, HOOD_TOP + 0.01, -2.10), YX, bevel=0.008)
box(Rr, "hood_hatch", (0.62, 0.02, 0.55), (0.0, HOOD_TOP + 0.005, -1.65), YX, bevel=0.01)
# задняя решётка радиатора
box(Rr, "hood_grille_rear_frame", (1.62, 0.70, 0.04), (0, 2.03, HOOD_Z1 - 0.015), GR, bevel=0.01)
box(Rr, "hood_grille_rear", (1.48, 0.58, 0.02), (0, 2.03, HOOD_Z1 - 0.035), M["grille"], bevel=0.003)
for k in range(10):
    box(Rr, "hood_grille_rear_bar", (1.48, 0.02, 0.04), (0, 1.77 + k * 0.058, HOOD_Z1 - 0.05), GR, bevel=0.004, rot=(0.6, 0, 0))
# противовес (чёрный), фонари, буксирная вилка
CW = [(HOOD_Z1 + 0.02, 0.62), (-3.26, 0.55), (TAIL_Z, 0.70), (TAIL_Z, 1.38), (-3.30, 1.60), (HOOD_Z1 + 0.02, 1.64)]
profile(Rr, "frame_counterweight", CW, 2.12, 0, BK, bevel=0.06, seg=3)
for sx in (-1, 1):
    box(Rr, "frame_counterweight_rib", (0.06, 0.55, 0.05), (sx * 0.45, 1.00, TAIL_Z - 0.02), BK, bevel=0.01)
for sx in (-1, 1):
    box(Rr, "lights_tail_housing", (0.30, 0.16, 0.03), (sx * 0.78, 1.20, TAIL_Z - 0.01), GR, bevel=0.006)
    box(Rr, "lights_tail", (0.12, 0.10, 0.02), (sx * 0.84, 1.20, TAIL_Z - 0.025), M["tail"], bevel=0.004)
    box(Rr, "lights_tail", (0.10, 0.10, 0.02), (sx * 0.71, 1.20, TAIL_Z - 0.025), M["amber"], bevel=0.004)
    box(Rr, "lights_reflector", (0.16, 0.05, 0.015), (sx * 0.85, 0.85, TAIL_Z - 0.01), M["red"], bevel=0.003)
for dy in (-0.07, 0.07):
    box(Rr, "frame_tow", (0.30, 0.04, 0.16), (0, 1.0 + dy, TAIL_Z - 0.07), ST, bevel=0.01)
cyl(Rr, "frame_tow_pin", 0.035, 0.26, (0, 1.0, TAIL_Z - 0.10), CH, 'y', 12, 0.004)
# рабочие фары на задних углах капота
for sx in (-1, 1):
    box(Rr, "lights_work_rear", (0.08, 0.10, 0.08), (sx * 0.75, HOOD_TOP + 0.05, HOOD_Z1 + 0.12), GR, bevel=0.01)
    box(Rr, "lights_work_rear_housing", (0.20, 0.14, 0.10), (sx * 0.75, HOOD_TOP + 0.17, HOOD_Z1 + 0.12), BK, bevel=0.015)
    box(Rr, "lights_work_rear_lens", (0.16, 0.10, 0.012), (sx * 0.75, HOOD_TOP + 0.17, HOOD_Z1 + 0.066), M["light"], bevel=0.003)
# выхлоп и воздухоочиститель
cyl(Rr, "hood_exhaust", 0.07, 0.55, (-0.42, HOOD_TOP + 0.27, -1.62), ST, 'y', 18, 0.008)
cyl(Rr, "hood_exhaust_base", 0.11, 0.05, (-0.42, HOOD_TOP + 0.025, -1.62), ST, 'y', 18, 0.006)
cyl(Rr, "hood_exhaust_cap", 0.075, 0.05, (-0.42, HOOD_TOP + 0.56, -1.60), BK, 'y', 18, 0.006, rot=(0.4, 0, 0))
cyl(Rr, "hood_precleaner", 0.05, 0.30, (0.42, HOOD_TOP + 0.15, -1.62), BK, 'y', 14, 0.006)
cyl(Rr, "hood_precleaner_bowl", 0.13, 0.20, (0.42, HOOD_TOP + 0.40, -1.62), BK, 'y', 20, 0.02, r2=0.10)
# задние крылья: дуга над колесом, переходит в капот
for sx in (-1, 1):
    xa, xb = (0.76, 1.47) if sx > 0 else (-1.47, -0.76)
    n = 14
    def fp(th, rf): return (AXY + rf * math.cos(math.radians(th)), WZR + rf * math.sin(math.radians(th)))
    rows = [[(xa, *fp(-62 + 124 * i / n, 0.91)), (xb, *fp(-62 + 124 * i / n, 0.91))] for i in range(n + 1)]
    loft(Rr, "fender_rear", rows, YX, thickness=0.025, smooth=40)
    xo = sx * 1.47
    sk = [[(xo, *fp(-62 + 124 * i / n, 0.922)), (xo, *fp(-62 + 124 * i / n, 0.81))] for i in range(n + 1)]
    loft(Rr, "fender_rear_skirt", sk, YX, thickness=0.02, smooth=40)
    # верхняя площадка крыла заподлицо с низом капота
    box(Rr, "fender_rear_deck", (0.53, 0.04, 0.80), (sx * (HOOD_X + 0.26), 1.735, WZR), YX, bevel=0.01)
    # опоры крыла к раме
    for zz in (WZR - 0.62, WZR + 0.62):
        box(Rr, "fender_rear_bracket", (abs(xa) - 0.52, 0.10, 0.10), (sx * (0.52 + abs(xa)) / 2, fp(math.degrees(math.asin((zz - WZR) / 0.91)), 0.91)[0] - 0.02, zz), GR, bevel=0.01)
# поручни на задних углах (высокие вертикальные)
for sx in (-1, 1):
    x = sx * (HOOD_X + 0.08)
    tube(Rr, "rails_rear", [(sx * (HOOD_X - 0.0), 1.95, -2.98), (x, 1.95, -2.98), (x, 2.75, -2.98), (sx * (HOOD_X - 0.05), 2.75, -2.98), (sx * (HOOD_X - 0.05), HOOD_TOP, -2.98)], 0.022, BK)
    tube(Rr, "rails_rear", [(sx * (HOOD_X - 0.0), 2.25, -2.98), (x, 2.25, -2.98)], 0.022, BK)
# ящики под кабиной: слева — аккумуляторный с жалюзи, справа — гидробак
for sx in (-1, 1):
    x0, x1 = 0.52, 0.98
    box(Rr, "tanks_side" if sx < 0 else "tanks_battery", (x1 - x0, 0.36, 0.53), (sx * (x0 + x1) / 2, 1.48, -0.565), YX, bevel=0.03)
    box(Rr, "tanks_support", (x1 - x0, 0.04, 0.06), (sx * (x0 + x1) / 2, 1.28, -0.565), GR, bevel=0.005)
    for k in range(3):
        box(Rr, "tanks_louver", (0.015, 0.035, 0.40), (sx * (x1 + 0.006), 1.40 + k * 0.08, -0.565), BK, bevel=0.004)
cyl(Rr, "tanks_cap", 0.07, 0.06, (-0.80, 1.68, -0.70), SL, 'y', 16, 0.006)
# кабина
CAB_BASE = [(CAB_Z0 + 0.05, 1.45), (-0.42, 1.45), (-0.42, CAB_FL), (CAB_Z0 + 0.05, CAB_FL)]
profile(Rr, "cab_mount", CAB_BASE, 1.04, 0, GR, bevel=0.02)
CAB = [(CAB_Z0, CAB_FL), (CAB_Z1, CAB_FL), (CAB_Z1, 2.10), (CAB_Z1 + 0.14, 3.28), (CAB_Z0 + 0.05, 3.28), (CAB_Z0, 2.10)]
cw = 2 * CAB_X
shell = profile(Rr, "cab_shell", CAB, cw, 0, GR, bevel=0.03, seg=2)
inner = [(z, max(y, CAB_FL + 0.06)) for (z, y) in inset_poly(CAB, 0.05)]
cut(shell, profile(Rr, "tmp", inner, cw - 0.10, 0, GR, bevel=0))
# окна: боковые (дверь слева + задняя четверть), лобовое, заднее
def fz(y): return CAB_Z1 + 0.14 * (y - 2.10) / 1.18
WIN_DOOR = [(-0.95, 2.02), (-0.30, 2.02), (-0.30, 3.20), (-0.95, 3.20)]
WIN_FRONT_SIDE = [(-0.22, 1.85), (CAB_Z1 - 0.06, 1.85), (CAB_Z1 - 0.06, 2.12), (fz(3.20) - 0.06, 3.20), (-0.22, 3.20)]
WIN_REAR_SIDE = [(-1.08, 2.20), (-1.02, 2.20), (-1.02, 3.20), (-1.06, 3.20)]
for w, sides in ((WIN_DOOR, (1, -1)), (WIN_FRONT_SIDE, (1, -1))):
    cut(shell, profile(Rr, "tmp", w, cw + 0.3, 0, GR, bevel=0))
    for sx in sides:
        profile(Rr, "cab_glass_side", w, 0.015, sx * (CAB_X - 0.03), GL, bevel=0)
cut(shell, box(Rr, "tmp", (cw - 0.14, 1.30, 0.40), (0, 2.58, CAB_Z1 + 0.06), GR, bevel=0, rot=(-0.118, 0, 0)))
profile(Rr, "cab_glass_front", [(CAB_Z1 - 0.025, 1.92), (CAB_Z1 + 0.115, 3.22), (CAB_Z1 + 0.10, 3.22), (CAB_Z1 - 0.04, 1.92)], cw - 0.12, 0, GL, bevel=0)
cut(shell, box(Rr, "tmp", (cw - 0.24, 0.95, 0.30), (0, 2.68, CAB_Z0 + 0.02), GR, bevel=0))
profile(Rr, "cab_glass_rear", [(CAB_Z0 + 0.02, 2.22), (CAB_Z0 + 0.04, 3.14), (CAB_Z0 + 0.055, 3.14), (CAB_Z0 + 0.035, 2.22)], cw - 0.20, 0, GL, bevel=0)
# крыша (жёлтая, с козырьком), фары, маяк
box(Rr, "cab_roof", (cw + 0.10, 0.20, CAB_Z1 - CAB_Z0 + 0.42), (0, 3.38, (CAB_Z0 + CAB_Z1) / 2 + 0.12), YX, bevel=0.05, seg=3, taper=(0.96, 0.96))
box(Rr, "cab_roof_lip", (cw + 0.04, 0.05, CAB_Z1 - CAB_Z0 + 0.34), (0, 3.26, (CAB_Z0 + CAB_Z1) / 2 + 0.11), GR, bevel=0.015)
for sx in (-1, 1):
    box(Rr, "lights_cab_front", (0.20, 0.12, 0.10), (sx * 0.52, 3.40, CAB_Z1 + 0.37), BK, bevel=0.015)
    box(Rr, "lights_cab_front_lens", (0.16, 0.085, 0.012), (sx * 0.52, 3.40, CAB_Z1 + 0.425), M["light"], bevel=0.003)
    box(Rr, "lights_cab_rear", (0.18, 0.11, 0.08), (sx * 0.52, 3.40, CAB_Z0 - 0.155), BK, bevel=0.015)
    box(Rr, "lights_cab_rear_lens", (0.14, 0.08, 0.012), (sx * 0.52, 3.40, CAB_Z0 - 0.20), M["light"], bevel=0.003)
cyl(Rr, "lights_beacon", 0.07, 0.03, (-0.40, CAB_TOP + 0.005, -0.80), BK, 'y', 16, 0.004)
cyl(Rr, "lights_beacon", 0.06, 0.12, (-0.40, CAB_TOP + 0.08, -0.80), M["amber"], 'y', 16, 0.01)
text3d(Rr, "decals_cab", "XCMG", 0.11, (0, 3.38, CAB_Z1 + 0.335), (0, 0, 0), mat("xcmg_blue", (0.0, 0.12, 0.5), 0.4), depth=0.004)
# дверь (левая сторона) — швы, ручка, петли
for zz in (-0.99, -0.26):
    box(Rr, "cab_door_seam", (0.01, 1.30, 0.02), (CAB_X + 0.003, 2.55, zz), BK, bevel=0)
box(Rr, "cab_door_seam", (0.01, 0.02, 0.73), (CAB_X + 0.003, 1.92, -0.625), BK, bevel=0)
box(Rr, "cab_handle", (0.04, 0.05, 0.18), (CAB_X + 0.025, 2.35, -0.40), SL, bevel=0.008)
for yy in (2.25, 2.95):
    cyl(Rr, "cab_hinge", 0.025, 0.10, (CAB_X + 0.02, yy, -0.98), SL, 'y', 10, 0.004)
# интерьер (виден через стёкла)
box(Rr, "cab_seat", (0.52, 0.12, 0.50), (0, CAB_FL + 0.40, -0.62), BK, bevel=0.04)
box(Rr, "cab_seat_back", (0.52, 0.62, 0.12), (0, CAB_FL + 0.75, -0.88), BK, bevel=0.04)
box(Rr, "cab_seat_base", (0.36, 0.34, 0.36), (0, CAB_FL + 0.17, -0.62), GR, bevel=0.02)
box(Rr, "cab_console", (0.50, 0.55, 0.22), (0, CAB_FL + 0.28, -0.02), GR, bevel=0.03)
cyl(Rr, "cab_steering", 0.18, 0.035, (0, CAB_FL + 0.78, -0.15), BK, 'z', 24, 0.008, rot=(0.55, 0, 0))
cyl(Rr, "cab_steering_col", 0.04, 0.45, (0, CAB_FL + 0.55, -0.05), BK, 'y', 12, 0.005, rot=(0.55, 0, 0))
box(Rr, "cab_levers", (0.18, 0.20, 0.30), (-0.42, CAB_FL + 0.40, -0.52), GR, bevel=0.02)
# дворник
box(Rr, "cab_wiper", (0.02, 0.62, 0.012), (0.15, 2.45, CAB_Z1 + 0.06), BK, bevel=0, rot=(-0.118, 0, 0.3))
# зеркала: на кронштейнах у передних стоек
for sx in (-1, 1):
    tube(Rr, "mirrors_arm", [(sx * CAB_X, 3.05, CAB_Z1 + 0.10), (sx * (CAB_X + 0.25), 3.12, CAB_Z1 + 0.20)], 0.015, BK)
    box(Rr, "mirrors_head", (0.10, 0.30, 0.20), (sx * (CAB_X + 0.30), 3.02, CAB_Z1 + 0.22), BK, bevel=0.02)
    box(Rr, "mirrors_glass", (0.08, 0.26, 0.012), (sx * (CAB_X + 0.30), 3.02, CAB_Z1 + 0.16), GL, bevel=0)
# лестница к двери (слева), площадка и поручни
SZ0, SZ1, SXL = -0.78, -0.36, 1.00
for zz in (SZ0, SZ1):
    box(Rr, "stairs_stringer", (0.06, 1.24, 0.05), (SXL, 1.06, zz), BK, bevel=0.008)
for k, yy in enumerate((0.55, 0.90, 1.25)):
    box(Rr, "stairs_tread", (0.20, 0.03, SZ1 - SZ0 - 0.05), (SXL + 0.02, yy, (SZ0 + SZ1) / 2), SL, bevel=0.005)
box(Rr, "stairs_landing", (0.40, 0.04, 0.60), (0.92, 1.68, -0.60), SL, bevel=0.006)
for zz in (-0.98, -0.26):
    tube(Rr, "rails_cab", [(CAB_X, 2.00, zz), (CAB_X + 0.07, 2.00, zz), (CAB_X + 0.07, 3.00, zz), (CAB_X, 3.00, zz)], 0.018, BK)
tube(Rr, "rails_stairs", [(SXL + 0.05, 1.05, SZ1), (SXL + 0.05, 1.95, SZ1 + 0.0), (CAB_X + 0.07, 2.35, -0.26)], 0.02, BK)

# =============================== ВРЕМЕННАЯ СБОРКА ===============================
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
wfl = place_wheel(TX, WZF, False)
for (x, z, fl) in ((-TX, WZF, True), (TX, WZR, False), (-TX, WZR, True)):
    place_wheel(x, z, fl)
for o in W.objects: o.hide_render = True
AO = int(os.environ.get("AO_SAMPLES", "20"))
for c, dh in ((Rr, 1.6), (F, 1.6), (Bm, 1.6), (Rk, 1.6), (Lk, 1.6), (Bk, 1.0)):
    bake_ao_and_dirt(c, samples=AO, dirt_height=dh, dirt_amount=0.4)
bake_ao_and_dirt(None, samples=AO, dirt_height=1.8, dirt_amount=0.35, objs=wfl)
# цвет вершин колеса-источника: копии делят данные меша — значит, исходник получил запечённое
for o in W.objects: o.hide_render = False

# ---- экспорт: каждый узел в системе своего шарнира ----
def shift(coll, p, sign):
    for o in coll.objects: o.matrix_world = Matrix.Translation(B(*p) * sign) @ o.matrix_world
NODES = ((F, ART, "zl50_front.glb"), (Bm, BOOM_P, "zl50_boom.glb"), (Rk, RK_P, "zl50_rocker.glb"),
         (Lk, RK_B, "zl50_link.glb"), (Bk, BKT_P, "zl50_bucket.glb"))
for c, p, _ in NODES: shift(c, p, -1)
export_glb(Rr, os.path.join(OUT, "zl50_rear.glb"))
for c, p, fn in NODES: export_glb(c, os.path.join(OUT, fn))
export_glb(W, os.path.join(OUT, "zl50_wheel.glb"))
for c, p, _ in NODES: shift(c, p, 1)
print("EXPORT OK", OUT)

def hcyl(coll, a, b, rb, rr):
    A, Bp = Vector(a), Vector(b); d = Bp - A; L = d.length; u = d / L
    def seg(name, r, t0, t1, m): tube(coll, name, [tuple(A + u * (L * t0)), tuple(A + u * (L * t1))], r, m, seg=16)
    seg("cyl_barrel", rb, 0.0, 0.58, YX); seg("cyl_rod", rr, 0.55, 1.0, CH)
if os.environ.get("PREVIEW", "1") == "1":
    PV = collection("preview_only")
    for sx in (-1, 1):
        hcyl(PV, (sx * BM_BASE[0], BM_BASE[1], BM_BASE[2]), (sx * BM_ROD[0], BM_ROD[1], BM_ROD[2]), 0.075, 0.045)
        hcyl(PV, (sx * ST_BASE[0], ST_BASE[1], ST_BASE[2]), (sx * ST_ROD[0], ST_ROD[1], ST_ROD[2]), 0.055, 0.03)
    hcyl(PV, BC_BASE, RK_T, 0.085, 0.05)
    for o in W.objects: o.hide_render = True
    s = int(os.environ.get("PREVIEW_SAMPLES", "40"))
    SEL = os.environ.get("PREVIEW_SET", "fl,rr,side,os,of,joint").split(",")
    def preview(path, *a, **k):
        tag = {"preview_front_left": "fl", "preview_rear_right": "rr", "preview_side": "side", "ortho_side": "os", "ortho_front": "of", "qa_close_joint": "joint"}[os.path.basename(path)[:-4]]
        if tag in SEL: _preview(path, *a, **k)
    preview(os.path.join(OUT, "preview_front_left.png"), (0, 1.6, 0.8), (9.0, 3.8, 9.5), samples=s)
    preview(os.path.join(OUT, "preview_rear_right.png"), (0, 1.6, -0.5), (-8.5, 4.2, -9.0), samples=s)
    preview(os.path.join(OUT, "preview_side.png"), (0, 1.7, 0.7), (14.0, 2.0, 0.7), samples=s)
    preview(os.path.join(OUT, "ortho_side.png"), (0, 1.8, 0.7), (40.0, 1.8, 0.7), samples=10, ortho=9.5, res=(1600, 900))
    preview(os.path.join(OUT, "ortho_front.png"), (0, 1.8, 0.0), (0.0, 1.8, 40.0), samples=10, ortho=4.2, res=(1000, 1000))
    preview(os.path.join(OUT, "qa_close_joint.png"), (0.5, 1.6, 0.4), (4.5, 2.6, 2.6), samples=s)
    print("PREVIEW OK")
