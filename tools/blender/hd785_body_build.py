"""Komatsu HD785-7 — сборщик только кузова (без шасси, кабины и колёс; быстрая итерация).
Запуск:
  PYTHONPATH=<scratchpad>/bpy_site:<scratchpad>/mp_site AO_SAMPLES=4 python3 tools/blender/hd785_body_build.py -- <папка_вывода>
  BODY_NOAO=1 — без запекания затенения (быстрее всего).
Выход: <папка_вывода>/hd785_body.glb и hd785_body.glb.parts.json (через mlib.export_glb).
Начало координат выгрузки — ось опрокидывания кузова PIV (как в hd785.py, строка «экспорт»).
Система координат Godot: x — левый борт (кабина), y — вверх, z — вперёд; y = 0 — грунт.

Источники размеров (все сверяются числом, см. комментарии у каждого блока):
  • чертёж габаритов Komatsu: docs/reference/hd785_dimensions_komatsu.png (борт сверху 4295 мм, габарит по высоте 5050 мм,
    ширина 5480 мм, наклон 48°, база 4950, свесы 2150 и 3190);
  • фото заказчика: docs/reference/hd785_site/2_left_IMG_1621.jpg, 4_right_IMG_1619.jpg, 3_rear_IMG_1620.jpg,
    1_front_IMG_1618.jpg (главный источник при расхождении);
  • каталог T3110-098001 (рисунок 689, 45 позиций): tools/hd785_catalog/nodes/body_t3110.json.
Печать прогресса — с flush=True, чтобы долгий запуск не выглядел зависшим."""
import sys, os, math, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *          # bpy, bmesh, Vector, Matrix, B, reset, std_mats, box, cyl, profile, loft, tube, text3d, join, bake_ao_and_dirt, export_glb, mat, collection
from mathutils import Matrix

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/hd785_body'
os.makedirs(OUT, exist_ok=True)
T0 = time.time()


def log(*a):
    print('[%6.1f с]' % (time.time() - T0), *a, flush=True)


# ---- константы (из hd785.py; здесь — то, что нужно кузову) ----
R, TW = 1.345, 0.749                              # шина 27.00R49: радиус 1345 мм
FZ, RZ = 2.85, -2.10                              # оси: передняя и задняя (база 4950 мм, чертёж)
FRONT_END = FZ + 2.15                             # передний свес 2150 мм
TAIL_Z = RZ - 3.19                                # задний свес 3190 мм → хвост кузова на z = −5,29
DECK = 3.20
BW = 5.18                                         # центры бортовых листов; наружная ширина 5480 мм (чертёж, с рёбрами)
XS, XE, XF = BW / 2, 2.0, 1.55                    # борт / промежуточная точка скоса / полуширина днища
PIV = (0.0, 2.709, -3.235)                        # ось опрокидывания кузова (за задним мостом)
P = PIV
HC_BODY = (1.2, 2.50 - PIV[1], -0.47 - PIV[2])    # верхний шарнир гидроцилиндра (относительно PIV)
BODY_TOP = 4.295                                  # верх борта (высота погрузки 4295 мм)
CANOPY_U, CANOPY_TOP = 4.794, 5.05                # козырёк: низ 4794 мм, габарит по высоте 5050 мм
DW = 3.18
RX = (1.75 - 0.446, 1.75 + 0.446)                 # задняя колея 3500 мм (центры пар сдвоенных колёс)

# ---- нижняя кромка борта (E) — по боковым фото (левый борт, фото 2_left_IMG_1621.jpg) ----
# Масштаб фото: диаметр шины 2,69 м = 2 × радиус; грунт на y_px ≈ 1138; 150,5 пикс/м; z от центров колёс
# (x_px 590 ↔ z = 2,85; x_px 1330 ↔ z = −2,07 — проверка по базе 4950 мм).
# Замеры (пара z → y, м): 1,0→2,60; −1,5→3,06; −3,0→3,39; −4,1→3,60; −5,05→3,97 (левый); хвост: −5,2→3,83 (правый борт).
# Правый борт на хвосте глубже (фото 4_right: верх-низ у кормы ≈0,46 м против 0,32 м на левом). Разрешено так:
# угол кормы для обоих бортов — 3,86 на z = −5,29 (нижний угол видно на левом фото: y_px 555 → 3,87);
# симметричная модель. Точная картина — только при прямом боковом снимке (см. open_issues).
# Контроль по зуму (фото 2_left, нижний край, узлы-рёбра): y у рёбер при z = 0,39 / −0,80 / −2,20 совпадает с замером
# в пределах 0,03 м.
E_PTS = [(1.00, 2.60), (-1.50, 3.06), (-3.00, 3.39), (-4.10, 3.60), (-5.05, 3.95), (-5.29, 3.86)]
F0, F1 = (0.781, 2.19), (-5.289, 3.62)            # днище (старые замеры, сохранены)


def lin(a, b, z):
    return a[1] + (b[1] - a[1]) * (z - a[0]) / (b[0] - a[0])


def Ey(z):
    for (z0, y0), (z1, y1) in zip(E_PTS[:-1], E_PTS[1:]):
        if z1 <= z <= z0:
            return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    return E_PTS[0][1] if z > E_PTS[0][0] else E_PTS[-1][1]


def Fy(z):
    return lin(F0, F1, z)


# ============ ЧАСТИ КУЗОВА (всё — в коллекцию Bc; декор — с префиксом decals_) ============
log('старт: кузов HD785-7 (только кузов)')
reset()                                            # сначала сброс сцены, затем материалы (кэш mlib привязан к сцене)
M = std_mats()
Y, YW, BK, ST, SL, CH = M["yellow"], M["yellow_worn"], M["black"], M["steel"], M["steel_light"], M["chrome"]
BLUE = mat("komatsu_blue", (0.02, 0.07, 0.38), 0.4)
Bc = collection("body")                            # один коллектор: экспорт берёт все меши Bc (декор — с префиксом decals_)

# ---- бортовые стенки: силуэт (z, y): верх 4,295 от перед-верх до хвоста, низ — по E_PTS ----
# Фото 2_left: верхний пояс горизонтален; борт глубже у кабины (≈1,7 м) и тонеет к корме (≈0,4 м).
SIDE_PTS = [(1.19, BODY_TOP), (TAIL_Z, BODY_TOP)] + E_PTS[::-1]
for sx in (-1, 1):
    profile(Bc, "body_sides", SIDE_PTS, 0.10, sx * XS, Y, bevel=0.025)

# ---- нижний скос борта к днищу (E → середина → F), короткими секциями по вершинам E ----
for (za, _), (zb, _) in zip(E_PTS[:-1], E_PTS[1:]):
    for sx in (-1, 1):
        rows = [[(sx * XS, Ey(z), z), (sx * XE, (Ey(z) + Fy(z)) / 2, z), (sx * XF, Fy(z), z)] for z in (za, zb)]
        loft(Bc, "body_lowrail", rows, Y, thickness=0.08)

# ---- днище: плоская плита от F0 до F1 ----
NF = 8
for i in range(NF):
    za = F0[0] + (F1[0] - F0[0]) * i / NF; zb = F0[0] + (F1[0] - F0[0]) * (i + 1) / NF
    loft(Bc, "body_floor", [[(-XF, Fy(z), z), (XF, Fy(z), z)] for z in (za, zb)], Y, thickness=0.1)
log('борта, скосы и днище: готово')

# ---- передняя стенка кузова (за кабиной): V-образный профиль по фото сзади, по ширине от днища до борта ----
FW = [(0.781, 2.19, XF), (0.975, 2.521, XE), (1.146, 2.817, XS), (1.436, 3.272, XS), (1.916, 4.104, XS), (2.216, 4.625, XS), (2.476, 4.759, XS)]
for a, b in zip(FW[:-1], FW[1:]):
    loft(Bc, "body_front", [[(-x, y, z), (x, y, z)] for (z, y, x) in (a, b)], Y, thickness=0.1)
for x in (-1.6, -0.725, 0.0, 0.7, 1.575):   # рёбра переднего борта (фото 1_front: вертикальные рёбра)
    profile(Bc, "body_front_rib", [(1.486, 3.272), (2.266, 4.625), (2.386, 4.625), (1.606, 3.272)], 0.14, x, Y, bevel=0.02)
# ОТКРЫТО (см. open_issues): наружный угол стенки при x −2,7…−1,2 проходит сквозь поручень палубы (hd785.py rail_run,
# z 1,95; y 3,70 и 4,20), 100 пар. Попытки исправить здесь отклонены: сдвиг стенки назад меняет силуэт борта у верхнего угла
# (просвет между козырьком и стенкой); вырез в стенке даёт сквозной проём. Решение — в шасси (поручень), см. integration_call.

# ---- козырёк над кабиной: габарит 5050 мм (чертёж), низ 4794 мм; скат от кромки кузова до козырька ----
profile(Bc, "canopy", [(2.476, CANOPY_TOP), (4.461, CANOPY_TOP - 0.01), (4.45, CANOPY_U), (2.476, 4.759)], 2 * XS + 0.3, 0, Y, bevel=0.03, seg=2)
profile(Bc, "canopy", [(1.80, CANOPY_TOP), (2.5, CANOPY_TOP), (2.5, 4.76), (2.216, 4.625), (1.9, 4.75)], 2 * XS + 0.3, 0, Y, bevel=0.02, seg=2)
profile(Bc, "canopy", [(2.3, 4.93), (4.4, 4.93), (4.4, 4.97), (2.3, 4.97)], 0.47, XS + 0.15 + 0.235, Y, bevel=0.01)   # козырёк над проходом (470 мм)
# скат от верха борта (z 1,19; y 4,29) к козырьку (z 1,85; y 5,05): фото 2_left — сплошная наклонная полоса ≈0,3 м
# в профиль (видна слева под козырьком); по ширине — плита на всю ширину кузова (ОЦЕНКА толщины 0,12 м)
for sx in (-1, 1):
    profile(Bc, "body_headside", [(1.19, BODY_TOP), (1.85, CANOPY_TOP), (2.05, CANOPY_TOP), (1.40, BODY_TOP)], 0.12, sx * (XS - 0.02), Y, bevel=0.015)
loft(Bc, "body_headboard", [[(-XS, BODY_TOP - 0.05, 1.19), (XS, BODY_TOP - 0.05, 1.19)], [(-XS, CANOPY_TOP - 0.05, 1.85), (XS, CANOPY_TOP - 0.05, 1.85)]], Y, thickness=0.10)   # толщина 0,10 симметрично: ряды на −0,05, чтобы верх листа = 5,05 м

for sx in (-1, 1):
    xo = sx * (XS + 0.07)
    # верхний пояс борта: горизонтальная кромка на 4,29 м от переда до кормы (фото 2_left: прямая линия)
    profile(Bc, "body_toprail", [(1.19, BODY_TOP - 0.05), (TAIL_Z, BODY_TOP - 0.05), (TAIL_Z, BODY_TOP + 0.05), (1.19, BODY_TOP + 0.05)], 0.16, xo, Y, bevel=0.015)
    # нижний пояс (полоса под панелью) — фото 2_left, по диапазону y 3,2…3,4 у кабины
    profile(Bc, "body_ribs", [(-0.452, 3.258), (1.4, 3.258), (1.596, 3.598), (-0.452, 3.598)], 0.04, sx * (XS + 0.07), Y, bevel=0.01)

# ---- рёбра-подпятники под нижней кромкой (фото 2_left, зум): блоки 0,30 м по z, выступают ≈0,30 м вниз ----
# Шаг: 0,55 / 0,64 / 0,70 / 0,70 / 0,70 м (зум по фото), далее 0,70 м — ОЦЕНКА; число по левому борту: 9.
GUSSET_Z = [0.39, -0.16, -0.80, -1.50, -2.20, -2.90, -3.60, -4.30, -5.00]
for sx in (-1, 1):
    for z in GUSSET_Z:
        yt = Ey(z)
        box(Bc, "body_gusset", (0.14, 0.30, 0.30), (sx * (XS + 0.06), yt - 0.15, z), Y, bevel=0.02)   # окрашены, как борт (фото 2_left)

# ---- днище: продольные балки, поперечные рёбра за задними колёсами (фото 3_rear: видна нижняя часть) ----
for x in (-0.25, 0.25, -1.45, 1.45):
    z0, z1 = (F0[0] - 0.2 if abs(x) < 1 else -3.55), F1[0] + 0.05
    dep = 0.25 if abs(x) < 1 else 0.14
    nseg = max(1, int(round((z0 - z1) / 0.8)))
    for i in range(nseg):
        za = z0 + (z1 - z0) * i / nseg; zb = z0 + (z1 - z0) * (i + 1) / nseg
        profile(Bc, "body_under", [(za, Fy(za) - 0.02), (zb, Fy(zb) - 0.02), (zb, Fy(zb) - dep), (za, Fy(za) - dep)], 0.18, x, Y, bevel=0.02)
for x in (-0.2, 0.2):                   # патрубки обогрева кузова выхлопом
    cyl(Bc, "body_under_exhaust", 0.11, 0.16, (x, Fy(-4.35) - 0.07, -4.35), ST, 'y', 20, 0.01)
for z in (-3.7, -4.2, -4.7, -5.15):
    box(Bc, "body_under", (2 * XF - 0.1, 0.2, 0.1), (0, Fy(z) - 0.1, z), Y, bevel=0.015)

# ---- задний борт (хвост): V-образный срез по фото сзади — углы у борта выше центра ----
TAILR = [(-(XS + 0.1), 4.293, -5.17), (-XS, 4.149, -5.152), (-XE, 3.86, -5.205), (-XF, 3.62, -5.289),
         (XF, 3.62, -5.289), (XE, 3.86, -5.205), (XS, 4.149, -5.152), (XS + 0.1, 4.293, -5.17)]
loft(Bc, "body_tail", [[(x, y, z) for (x, y, z) in TAILR], [(x, y + 0.02, z + 0.24) for (x, y, z) in TAILR]], YW, thickness=0.12, bevel=0.02)

# ---- ось опрокидывания и проушины (фото 3_rear / чертёж: шарнир за задним мостом) ----
for sx in (-1, 1):
    box(Bc, "body_under", (0.12, Fy(P[2]) - P[1] + 0.2, 0.5), (sx * 0.8, (Fy(P[2]) + P[1] - 0.2) / 2 + 0.05, P[2]), ST, bevel=0.02)
# шарнир укорочен до зазора 2 мм от проушины опоры кузова рамы (hd785_frame.py, _weldment: x 0,89…0,95; бобышки и палец — дальше)
FRAME_LUG_X = 0.89
HINGE_HALF = FRAME_LUG_X - 0.002
cyl(Bc, "body_under_hinge", 0.13, 2 * HINGE_HALF, (0, P[1], P[2]), CH, 'x', 16, 0.01)
for sx in (-1, 1):
    for dx in (0.17, -0.17):
        box(Bc, "body_under_hoist_lug", (0.12, 0.34, 0.38), (sx * (HC_BODY[0] + dx), P[1] + HC_BODY[1] + 0.12, P[2] + HC_BODY[2]), ST, bevel=0.02)

# ---- камнеотбойники (два на ось, за задними колёсами): J-образные пластины, как в прежней версии ----
EZ = -2.55
for sx in (-1, 1):
    xg = sx * (RX[0] + RX[1]) / 2                  # между центрами сдвоенных колёс
    ytop = Fy(EZ) - 0.1
    for dx in (-0.06, 0.06):
        box(Bc, "body_under_ejector_bracket", (0.03, 0.2, 0.16), (xg + dx, ytop + 0.02, EZ), ST, bevel=0.005)
    cyl(Bc, "body_under_ejector_pin", 0.025, 0.18, (xg, ytop - 0.03, EZ), CH, 'x', 12, 0.003)
    profile(Bc, "body_under_ejector", [(EZ - 0.05, ytop + 0.02), (EZ + 0.05, ytop + 0.02), (EZ + 0.05, 2.2), (EZ + 0.22, 2.32), (EZ + 0.28, 2.25),
                                       (EZ + 0.04, 1.99), (EZ - 0.03, 1.99), (EZ - 0.05, 2.03)], 0.035, xg, ST, bevel=0.008)
log('рёбра, днище, хвост, шарнир: готово')

# ---- декор (не входит в ведомость, имена decals_*): отверстия, надпись, синие полосы (как на фото 2_left / 4_right) ----
for sx in (-1, 1):
    for z in (-0.15, -2.30):    # два круглых отверстия на верхнем поясе (фото 2_left: y ≈ 4,04)
        cyl(Bc, "decals_hole", 0.06, 0.03, (sx * (XS + 0.06), 4.05, z), BK, 'x', 16, 0.003)
    xo = sx * (XS + 0.056)
    box(Bc, "decals_model", (0.012, 0.25, 1.296), (xo, 3.745, 0.081), BK, bevel=0)
    text3d(Bc, "decals_model", "HD785", 0.22, (sx * (XS + 0.064), 3.745, 0.081), (0, sx * math.pi / 2, 0), M["white"], depth=0.006)
    zc = 0.957 if sx > 0 else -0.795
    for (y0, y1) in ((3.826, 3.87), (3.733, 3.801), (3.62, 3.708)):
        box(Bc, "decals_stripe", (0.012, y1 - y0, 0.4), (xo, (y0 + y1) / 2, zc), BLUE, bevel=0)

# ============ ВЕДОМОСТЬ (каталог T3110-098001, body_t3110.json) ============
# Подтверждено по рисунку 689: позиция 1 — «Body Subassembly» 561-74-8B101 (1 шт.): весь сварной корпус кузова
# (борта, днище, передняя стенка, козырёк, хвост, рёбра, днищевые балки, шарнир). Остальные 44 позиции (футеровка,
# накладки, кронштейны, болты) сюда не ставятся: их положение по рисунку не подтверждено (см. open_issues).
BODY_FIG = "T3110-098001"


T_SHEET = 0.016          # реальная толщина листов кузова, м (ОЦЕНКА: борт и днище 12–16 мм; в модели 0,10 м — условно, для вида)
RHO = 7850.0             # плотность стали, кг/м³


def _geom_vol(o):
    """Геометрический объём детали, м³ (знаковые объёмы тетраэдров относительно начала координат)."""
    me = o.data; Mx = o.matrix_world; vol = 0.0
    for p in me.polygons:
        vs = [Mx @ me.vertices[i].co for i in p.vertices]
        for k in range(1, len(vs) - 1):
            vol += vs[0].dot(vs[k].cross(vs[k + 1])) / 6.0
    return abs(vol)


def _face_area(o):
    """Полная площадь граней детали, м²."""
    me = o.data; Mx = o.matrix_world; area = 0.0
    for p in me.polygons:
        vs = [Mx @ me.vertices[i].co for i in p.vertices]
        for k in range(1, len(vs) - 1):
            area += (vs[k] - vs[0]).cross(vs[k + 1] - vs[0]).length * 0.5
    return area


struct = [o for o in Bc.objects if o.type == 'MESH' and not o.name.startswith('decals_')]
# Вес (ОЦЕНКА): листовые детали — площадь/2 × реальная толщина листа × ρ. Объём по модели с условной толщиной
# (0,10 м) завышает вес в ~6 раз (проверено: объём даёт ≈94 т на один кузов) — поэтому в ведомость идёт листовая оценка,
# геометрический вес сохраняется рядом (mass_geom) для сверки.
struct_mass_sheet = sum(_face_area(o) / 2.0 * T_SHEET * RHO for o in struct)
struct_mass_geom = sum(_geom_vol(o) * RHO for o in struct)
body_sub = join(Bc, "body_struct@561-74-8B101@" + BODY_FIG, struct)
body_sub["mass"] = float(struct_mass_sheet)
body_sub["mass_geom"] = float(struct_mass_geom)
log('ведомость: 1 позиция каталога (561-74-8B101): вес ≈ %.0f кг по листам (t=%.3f м), геометрический объём дал %.0f кг (ОЦЕНКА)'
    % (struct_mass_sheet, T_SHEET, struct_mass_geom))

# ============ ЗАТЕНЕНИЕ (необязательно; BODY_NOAO=1 — пропустить) ============
AO = int(os.environ.get("AO_SAMPLES", "4"))
if not os.environ.get("BODY_NOAO"):
    log('запекание затенения (AO_SAMPLES=%d; без шасси — затенение от кабины и рамы не учтено)' % AO)
    # дистанция лучей AO 0,8 м (по умолчанию 10 м: борт затеняется собственным противоположным бортом, всё уходит в 0,25)
    if bpy.context.scene.world is None:
        bpy.context.scene.world = bpy.data.worlds.new("ao_world")
    bpy.context.scene.world.light_settings.distance = 0.8
    bake_ao_and_dirt(Bc, samples=AO, dirt_height=2.2, dirt_amount=0.12)
    log('затенение: готово')
else:
    log('затенение пропущено (BODY_NOAO)')

# ---- сводка размеров (Godot), для сверки с чертежом ----
xs, ys, zs = [], [], []
for o in Bc.objects:
    if o.type != 'MESH': continue
    for v in o.data.vertices:
        w = o.matrix_world @ v.co
        xs.append(w.x); zs.append(-w.y); ys.append(w.z)
log('ГАБАРИТ (Godot): x %.3f…%.3f (ширина %.3f) | y %.3f…%.3f | z %.3f…%.3f' % (min(xs), max(xs), max(xs) - min(xs), min(ys), max(ys), min(zs), max(zs)))

# ---- экспорт: кузов — с началом координат на оси опрокидывания ----
for o in Bc.objects:
    o.matrix_world = Matrix.Translation(-B(*PIV)) @ o.matrix_world
export_glb(Bc, os.path.join(OUT, "hd785_body.glb"))
for o in Bc.objects:
    o.matrix_world = Matrix.Translation(B(*PIV)) @ o.matrix_world
log('EXPORT OK', OUT)
