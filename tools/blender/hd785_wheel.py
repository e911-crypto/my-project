"""Колёса Komatsu HD785-7 — по деталям каталога. Ось колеса — X Godot, наружная сторона — +X.
Каждая позиция каталога — отдельный объект «<метка>@<номер детали>» со свойством mass (кг); состав и количество
сверяются скриптом tools/hd785_catalog/check_node.py (узел tools/hd785_catalog/nodes/wheels.json).

ИСТОЧНИКИ (каждый размер и число деталей — отсюда, не «на глаз»):
  [Ч]  габаритный чертёж Komatsu (docs/reference/hd785_dimensions_komatsu.png): 892 мм — расстояние между центрами
       сдвоенных задних колёс (не ширина шины); колея 4325 / 3500 мм.
  [Ш]  шина 27.00R49 Bridgestone VRLS (брошюра производителя): наружный диаметр 105,8" = 2687 мм, ширина 29,5" = 749 мм,
       вес 3007 фунтов ≈ 1364 кг; на фото заказчика — Bridgestone, 36 грунтозацепов на сторону (шаг 10,1–10,5°).
  [О]  обод 19.50-49/4.0: посадочный диаметр 49" = 1244,6 мм, ширина между закраинами 19,5" = 495,3 мм, высота закраины
       4,0" = 101,6 мм → наружный диаметр закраины 1447,8 мм (по фото заказчика 0,54 диаметра шины = 1452 мм — сходится).
  [К]  каталог деталей HD785-7 (docs/reference/hd785_catalog):
       S0110-008001 — обод переднего колеса 561-30-91103: обод 561-30-91113, бортовое кольцо 561-30-91120 ×2,
                      посадочное кольцо 561-30-11521, замочное кольцо 561-30-81541; вентиль 561-30-81601 (4 детали);
       S0110-008002 — обод заднего колеса 561-30-91104 ×4: обод 561-30-91114, кольца те же, посадочное 561-30-11520;
                      вентиль 561-84-89100 ×2 и 561-30-81601 ×2, удлинитель 561-30-81121 ×2 с креплением;
       S0110-008003 — гайка 569-22-72870 ×120 и шайба 569-22-72840 ×120 на 6 колёс → 20 на колесо; фланец обода
                      с волнистой кромкой, 10 выступов по 2 отверстия;
       S0120-001001 — шина 561-30-19510 ×6, уплотнительное кольцо 561-30-11250 ×6;
       F4400-029014 — передняя ступица 561-27-71212, шпильки 561-27-71861 ×20, крышка 561-27-71220 на 6 болтах М16
                      01010-61635 с шайбами 01643-31645, пробка 07044-12412;
       F3500-011004 — ступица редуктора 561-22-72715, шпильки 569-22-72860 ×20 и 569-22-72850 ×20, водило 561-22-72613
                      на 39 болтах М24 01010-62465 с шайбами 581-22-14680, пробка 07044-12412;
       F3500-011005 — крышка 561-22-72622 на 14 болтах М12 01010-61235 с шайбами 01643-31232, кнопка 562-22-12630,
                      пробка 07044-13620.
  [Ф]  фото заказчика (docs/reference/hd785_site), масштаб — по закраине обода: центры пар гаек r ≈ 0,505 м, шаг в паре
       ≈ 70 мм, гайка ≈ 60 мм; кромка фланца у пары r ≈ 0,455 м, между парами ≈ 0,525 м; бобышки тарелки ступицы 6 шт.
       на r ≈ 0,345 м; болты крышки на r ≈ 0,215 м, купол r ≈ 0,20 м; крышка редуктора r ≈ 0,33 м, венец болтов r ≈ 0,45 м.
  [М]  заводская инструкция SRU05900-01 (docs/reference/hd785_manual), стр. 153–154: разрезы переднего и заднего колеса —
       фланец обода на ≈ 0,08 м от середины обода (у переднего и внутреннего заднего — к наружной стороне, у наружного
       заднего — к внутренней); фланец ступицы тоже с выступами под шпильки, между выступами — сквозные просветы; вентиль
       переднего колеса выходит наружу через просвет; удлинитель (поз. 4) идёт от вентиля внутреннего колеса вдоль ступицы
       между колёсами и через просвет наружного колеса к кронштейну у водила; водило утоплено в обод; бортовой редуктор:
       солнечная шестерня 18 зубьев, сателлит 37, коронная 96, передаточное отношение 6,333; колесо в сборе — 1200 кг
       (стр. 1838), момент затяжки гаек колеса в игре не используется.
  ОЦЕНКИ (в источниках размера нет): сечения колец обода и толщины стенок; радиусы трассы вентилей и удлинителя.
  Вес стальных деталей — объём × 7850 кг/м³."""
import math
import bmesh
from mathutils import Vector
import bpy
import mlib
from mlib import *

IN = 0.0254
R_TIRE, W_TIRE, M_TIRE = 2.687 / 2, 0.749, 1364.0      # [Ш]
RSEAT = 49 * IN / 2                        # [О] посадочный радиус 0,6223
XF = 19.5 * IN / 2                         # [О] полуширина между закраинами 0,2477
RF = RSEAT + 4.0 * IN                      # [О] наружный радиус закраины 0,7239
RB = 0.59                                  # внутренняя поверхность обода (стенка 32 мм — оценка)
XFACE = XF + 0.048                         # наружный торец бортового кольца
# [М] фланец обода смещён от середины обода на ≈ 0,08 м (разрезы 9JY03188/9JY03189, масштаб — по ширине обода 0,65 м)
XT = 0.094                                 # плоскость фланца под гайки (в осях обода: фланец со стороны, обращённой к наружному краю)
XB = 0.062                                 # плоскость прилегания к ступице (толщина фланца 32 мм по разрезу)
XCAR = (0.15, 0.19)                        # [М] водило бортового редуктора утоплено в обод: торец на 0,19 м от середины колеса
TREAD = 84 / 32 * IN                       # [Ш] глубина протектора VRLS E-4: 84/32" = 66,7 мм (то же — r_base в shaders/tire.gdshader)
NLUG = 36                                  # [Ш]
NPAIR = 10                                 # [К]
R_STUD, D_PAIR = 0.505, 0.07               # [Ф]
STEEL, RUBBER = 7850.0, 1150.0

FIG = [""]                                 # текущий рисунок каталога: имя детали — «метка@номер@рисунок»
def _fig(no): FIG[0] = no

def _mark(o, tag, pn, mass):
    o.name = "%s@%s@%s" % (tag, pn, FIG[0]); o["mass"] = float(mass)
    return o

def _vrev(pts):
    """Объём тела вращения замкнутого контура (r, x) — теорема Паппа."""
    s = 0.0
    for i in range(len(pts)):
        r0, x0 = pts[i]; r1, x1 = pts[(i + 1) % len(pts)]
        s += (r0 + r1) * (r0 * x1 - r1 * x0)
    return abs(s) * math.pi / 3

def _solid(coll, tag, pn, pts, mat, sx=1, seg=72, smooth=40, rho=STEEL, mass=None):
    """Деталь — тело вращения замкнутого контура; sx = −1 — зеркально по оси (внутреннее колесо)."""
    q = [(r, sx * x) for (r, x) in pts]
    return _mark(revolve(coll, tag, q + [q[0]], (0, 0, 0), mat, seg=seg, smooth=smooth), tag, pn, _vrev(q) * rho if mass is None else mass)

def _cylm(r, h, hexa=False): return math.pi * r * r * h * (0.83 if hexa else 1.0) * STEEL

def _ring(n, r, a0=0.0):
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        yield a, math.cos(a) * r, math.sin(a) * r

BRAND, MARK = "YOSHLIK", "ROCK E4   27.00R49"       # своя марка шины (просьба заказчика 14.12.2026: не копировать марку с фото)

def _arc_text(coll, M, txt, size, step, a_c, sd, x):
    """Выпуклая надпись по дуге боковины: буквы верхом к протектору, читаются снаружи слева направо (как на оригинале)."""
    from mathutils import Matrix
    out = []
    wd = [{"I": 0.5, ".": 0.45, "1": 0.65, " ": 0.6, "M": 1.2, "W": 1.25}.get(ch, 1.0) for ch in txt]      # ширина знака в долях шага
    pos = [sum(wd[:i]) + wd[i] / 2 for i in range(len(txt))]; mid = sum(wd) / 2
    for i, ch in enumerate(txt):
        if ch == " ": continue
        a = a_c - sd * (pos[i] - mid) * step                # с наружной стороны (+X) вправо для зрителя — к −Z
        cu = bpy.data.curves.new("t", 'FONT'); cu.body = ch; cu.size = size; cu.extrude = 0.003; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
        cu.resolution_u = 2                                  # буквы мелкие — грубая дуга контура, чтобы не утяжелять шину
        o = bpy.data.objects.new("t", cu); coll.objects.link(o)
        o.matrix_world = (Matrix.Rotation(a, 4, 'X') @ Matrix.Translation(B(sd * x, 0.995, 0)) @ mlib._rot_matrix((0, sd * math.pi / 2, 0))
                          @ Matrix.Rotation(math.pi / 2, 4, 'X'))
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.object.convert(target='MESH'); o = bpy.context.view_layer.objects.active
        o.data.materials.append(M["rubber"]); o.select_set(False)
        out.append(o)
    return out

def _tire(coll, M, R, TW):
    _fig("S0120-001001")
    hw = TW / 2
    ri, rt = RF - 0.024, R - TREAD
    rc, hh = (rt + ri) / 2, (rt - ri) / 2
    def sg(v, p): return (abs(v) ** p) * (1 if v >= 0 else -1)
    pts = [(ri, -XF + 0.012)]
    for i in range(41):
        t = -0.8 * math.pi + 1.6 * math.pi * i / 40
        c, s = math.cos(t), math.sin(t)
        p = 0.32 if c > 0 else 0.55          # плечи протектора — почти прямые, боковина к борту — скруглённая
        pts.append((rc + hh * sg(c, p), hw * sg(s, p)))
    pts.append((ri, XF - 0.012))
    objs = [revolve(coll, "wheel_tire", pts, (0, 0, 0), M["rubber"], seg=72, smooth=50)]
    # протектор E4: косые грунтозацепы от плеча за середину беговой дорожки, стороны — в шахматном порядке;
    # на плече грунтозацеп заходит на боковину; наружная ширина по плечам — 749 мм [Ш]
    for i in range(NLUG):
        for sd in (-1, 1):
            a = 2 * math.pi * (i + (0.5 if sd > 0 else 0.0)) / NLUG
            ca, sa = math.cos(a), math.sin(a)
            objs.append(box(coll, "wheel_lug", (TW * 0.5, TREAD + 0.02, 0.135), (sd * TW * 0.215, ca * (R - (TREAD + 0.02) / 2), sa * (R - (TREAD + 0.02) / 2)), M["rubber"],
                            rot=(a, 0, 0), local_ry=sd * 0.35, bevel=0.014, seg=1))
            objs.append(box(coll, "wheel_lug", (0.07, 0.2, 0.135), (sd * (hw - 0.035), ca * (R - 0.115), sa * (R - 0.115)), M["rubber"], rot=(a, 0, 0), bevel=0.014, seg=1))
    # надписи на боковинах (плоский пояс боковины r 0,955–1,035 м): марка — сверху, обозначение и размер — снизу, с обеих сторон
    for sd in (-1, 1):
        objs += _arc_text(coll, M, BRAND, 0.095, 0.072, 0.0, sd, hw - 0.001)
        objs += _arc_text(coll, M, MARK, 0.07, 0.052, math.pi, sd, hw - 0.001)
    _mark(join(coll, "wheel_tire", objs), "wheel_tire", "561-30-19510", M_TIRE)

def _flange_mesh(coll, M, xt, xb):
    """Фланец обода с волнистой внутренней кромкой [К S0110-008003]: 10 выступов под пары шпилек. Возвращает (объект, объём)."""
    N = 240
    def rin(a):
        c = math.cos(NPAIR * a)
        return 0.49 - 0.035 * math.copysign(abs(c) ** 0.6, c)                   # [Ф] у пары 0,455, между парами 0,525
    bm = bmesh.new(); ring = []; area = 0.0
    for i in range(N):
        a = 2 * math.pi * i / N
        ro, ri = RB + 0.002, rin(a)
        area += 0.5 * (ro * ro - ri * ri) * (2 * math.pi / N)
        def v(r, x): return bm.verts.new(Vector((x, -r * math.sin(a), r * math.cos(a))))
        ring.append((v(ro, xt), v(ri, xt), v(ri, xb), v(ro, xb)))
    for i in range(N):
        A, Bn = ring[i], ring[(i + 1) % N]
        for j in range(3): bm.faces.new((A[j], A[j + 1], Bn[j + 1], Bn[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mlib._finish(mlib._mesh_obj("wheel_rim_flange", bm), coll, M["yellow"], 0, smooth_angle=40), area * abs(xt - xb)

def _rim_assy(coll, M, sx, xt, xb, rear):
    """Обод в сборе [К S0110-008001/2]. Замочная сторона — +X при sx = 1; xt, xb — плоскости фланца в осях колеса.
    Сечения колец — оценка; детали не пересекаются: бортовые кольца надеты на посадочные поверхности с зазором 2 мм,
    посадочное кольцо держится замочным кольцом в канавке обода."""
    Y = M["yellow"]
    _fig("S0110-008002" if rear else "S0110-008001")
    xe, xk = XF + 0.085, -(XF + 0.075)                 # торцы обода: замочный и глухой (с неразъёмной закраиной)
    rim = [(RB, xk), (RB, xe), (RSEAT - 0.02, xe), (RSEAT - 0.02, XF + 0.079), (RSEAT - 0.028, XF + 0.079), (RSEAT - 0.028, XF + 0.063),
           (RSEAT - 0.02, XF + 0.063), (RSEAT - 0.02, XF - 0.03), (RSEAT, XF - 0.05), (RSEAT, -(XF + 0.05)), (RSEAT + 0.04, -(XF + 0.05)), (RSEAT + 0.04, xk)]
    o = _solid(coll, "wheel_rim", "x", rim, Y, sx)
    f, vf = _flange_mesh(coll, M, xt, xb)
    m = o["mass"] + vf * STEEL
    _mark(join(coll, "wheel_rim", [o, f]), "wheel_rim", "561-30-91114" if rear else "561-30-91113", m)
    side = [(RF - 0.024, XF - 0.01), (RF, XF), (RF + 0.002, XF + 0.025), (RF - 0.011, XF + 0.043), (RF - 0.036, XF + 0.048), (RF - 0.071, XF + 0.043),
            (RSEAT + 0.002, XF + 0.03), (RSEAT + 0.002, XF)]
    _solid(coll, "wheel_side_ring", "561-30-91120", side, Y, sx)                                   # бортовое кольцо, замочная сторона
    _solid(coll, "wheel_side_ring", "561-30-91120", [(r, -x) for (r, x) in side], Y, sx)           # бортовое кольцо, глухая сторона
    band = [(RSEAT - 0.018, XF - 0.028), (RSEAT, XF - 0.048), (RSEAT, XF + 0.05), (RSEAT + 0.03, XF + 0.05), (RSEAT + 0.03, XF + 0.061),
            (RSEAT - 0.018, XF + 0.061)]
    _solid(coll, "wheel_band", "561-30-11520" if rear else "561-30-11521", band, Y, sx)             # посадочное кольцо
    lock = [(RSEAT - 0.027, XF + 0.064), (RSEAT - 0.004, XF + 0.064), (RSEAT - 0.004, XF + 0.078), (RSEAT - 0.027, XF + 0.078)]
    _solid(coll, "wheel_lock_ring", "561-30-81541", lock, Y, sx)                                   # замочное кольцо
    oring = [(RSEAT - 0.019 + 0.004 * math.cos(t), XF + 0.02 + 0.004 * math.sin(t)) for t in [i * math.pi / 4 for i in range(8)]]
    _fig("S0120-001001")
    _solid(coll, "wheel_oring", "561-30-11250", oring, M["rubber"], sx, seg=96, rho=RUBBER)         # уплотнение посадочного кольца

def _nuts(coll, M, xt, stud_pn, stud_fig, painted=False):
    """Гайки 569-22-72870 с шайбами 569-22-72840 на шпильках ступицы — 10 пар [К], размеры [Ф]."""
    Z = M["yellow"] if painted else M["zinc"]     # на фото [Ф]: у передних колёс гайки светлые, оцинкованные; у задних — окрашены вместе с ободом
    for a, y, z in _ring(NPAIR, R_STUD):
        for dt in (-D_PAIR / 2, D_PAIR / 2):
            q = (y - math.sin(a) * dt, z + math.cos(a) * dt)
            _fig("S0110-008003")
            _mark(cyl(coll, "w", 0.037, 0.008, (xt + 0.004, q[0], q[1]), Z, 'x', 48, 0.002), "wheel_nut_washer", "569-22-72840", _cylm(0.037, 0.008) * 0.8)
            _mark(cyl(coll, "n", 0.03, 0.036, (xt + 0.026, q[0], q[1]), Z, 'x', 6, 0.004, rot=(a, 0, 0)), "wheel_nut", "569-22-72870", _cylm(0.03, 0.036, True) * 0.75)
            _fig(stud_fig)
            _mark(cyl(coll, "s", 0.014, 0.016, (xt + 0.052, q[0], q[1]), Z, 'x', 32, 0.003), "wheel_stud", stud_pn, _cylm(0.014, 0.14))

def _valve(coll, M, a, xseat, xtip, r_ax, pn_valve, pn_core, fig, cap_x=None, tag="wheel_valve"):
    """Вентиль (координаты — в осях колеса): седло на ободе, трубка к радиусу r_ax и вдоль оси до xtip, золотник, колпачок
    (cap_x — колпачок на конце удлинителя). Положение — оценка: в каталоге только состав."""
    _fig(fig)
    ca, sa = math.cos(a), math.sin(a)
    def P(r, x): return (x, ca * r, sa * r)
    ST = M["steel_light"]
    _mark(cyl(coll, "v", 0.02, 0.02, P(RB - 0.01, xseat), ST, 'y', 32, 0.003, rot=(a, 0, 0)), tag + "_seat", "09283-00000", _cylm(0.02, 0.02) * 0.6)
    _mark(tube(coll, "v", [P(RB - 0.02, xseat), P(r_ax, xseat), P(r_ax, xtip)], 0.008, ST, seg=32), tag, pn_valve, _cylm(0.008, RB - r_ax + abs(xtip - xseat)) * 0.6)
    _mark(cyl(coll, "v", 0.005, 0.02, P(r_ax, xtip + 0.011), ST, 'x', 24, 0.0), tag + "_core", pn_core, 0.01)
    _mark(cyl(coll, "v", 0.011, 0.016, P(r_ax, (xtip + 0.029) if cap_x is None else cap_x), M["black"], 'x', 32, 0.002), tag + "_cap", "09282-00022", 0.02)

def _hub_flange(coll, M, x0, x1, a_notch):
    """Фланец ступицы под шпильки: сплошной диск (на фото [Ф] между парами гаек видна жёлтая ступица) с одним вырезом под
    вентиль (на фото — тёмный просвет с вентилем на 7 часов; на разрезе [М стр. 154] вентиль проходит сквозь фланцы).
    Возвращает (объект, объём)."""
    N = 240
    def rout(a):
        d = abs((a - a_notch + math.pi) % (2 * math.pi) - math.pi) / (math.pi / NPAIR)     # 0 — середина выреза, 1 — соседние пары
        return 0.545 - 0.09 * max(0.0, 1.0 - (d / 0.62) ** 4)                   # вырез до r = 0,455 шириной около половины шага
    bm = bmesh.new(); ring = []; area = 0.0
    for i in range(N):
        a = 2 * math.pi * i / N
        ro, ri = rout(a), 0.455                       # фланец — кольцо от наружного радиуса тарелки ступицы (0,455) до выступа
        area += 0.5 * (ro * ro - ri * ri) * (2 * math.pi / N)
        def v(r, x): return bm.verts.new(Vector((x, -r * math.sin(a), r * math.cos(a))))
        ring.append((v(ri, x1), v(ro, x1), v(ro, x0), v(ri, x0)))
    for i in range(N):
        A, Bn = ring[i], ring[(i + 1) % N]
        for j in range(3): bm.faces.new((A[j], A[j + 1], Bn[j + 1], Bn[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mlib._finish(mlib._mesh_obj("wheel_hub_flange", bm), coll, M["yellow"], 0, smooth_angle=40), area * abs(x1 - x0)

# ---------- зубчатая передача бортового редуктора (зацепление проверяется в _gear_check) ----------
M_GEAR = 0.0092            # модуль, м: из коронной шестерни 96 зубьев и радиуса венца 0,4416 м
N_SUN, N_PL, N_RING = 18, 39, 96   # сателлиты 39 — условие зацепления 96 = 18 + 2·39 (в мануале 37 — расхождение, см. коммит)
RP_SUN = N_SUN * M_GEAR / 2        # 0,0828
RP_PL = N_PL * M_GEAR / 2          # 0,1794
RP_RING = N_RING * M_GEAR / 2      # 0,4416
D_PL = RP_SUN + RP_PL              # радиус расположения осей сателлитов, 0,2622

def _gear_profile(N, rp, m, internal=False, K=8, phase=0.0):
    """Венец с N зубьями: трапецеидальный профиль с округлением, точки (радиус, угол) по возрастанию угла.
    Наружный зуб: основание на rp − 1,25m, вершина на rp + m. Внутренний (коронная): основание на rp + 1,25m, вершина на rp − m.
    phase — угол центра первого зуба: задаёт фазу зацепления (см. _rear_drive)."""
    rb, rt = (rp + 1.25 * m, rp - m) if internal else (rp - 1.25 * m, rp + m)
    p = 2 * math.pi / N; hb, ht = 0.27 * p, 0.17 * p
    pts = []
    for k in range(N):
        c = k * p + phase
        for i in range(K):
            s_ = i / K; pts.append((rb + (rt - rb) * s_, c - hb + (hb - ht) * s_))
        for i in range(4):
            s_ = i / 4; pts.append((rt, c - ht + 2 * ht * s_))
        for i in range(K):
            s_ = i / K; pts.append((rt + (rb - rt) * s_, c + ht + (hb - ht) * s_))
        for i in range(4):
            s_ = i / 4; pts.append((rb, c + hb + (p - 2 * hb) * s_))
    # углы не приводятся по модулю 2π: _zipper требует монотонной развёртки, иначе крышка коронной
    # превращается в веер треугольников через центр (найдено замером 14.12.2026)
    return pts

def _circle(r, n=96):
    return [(r, 2 * math.pi * i / n) for i in range(n)]

def _loop_area(loop):
    xy = [(r * math.cos(a), r * math.sin(a)) for r, a in loop]
    return abs(sum(xy[i][0] * xy[(i + 1) % len(xy)][1] - xy[(i + 1) % len(xy)][0] * xy[i][1] for i in range(len(xy)))) / 2

def _tri(bm, a, b, c):
    try: bm.faces.new((a, b, c))
    except ValueError: pass

def _zipper(bm, A, ta, B, tb):
    """Кольцо между двумя замкнутыми контурами: треугольники по возрастанию угла (ta, tb — развёрнутые углы, длина n+1)."""
    na, nb = len(A), len(B); i = j = 0
    while i < na or j < nb:
        an = ta[i + 1] if i < na else float("inf")
        bn = tb[j + 1] if j < nb else float("inf")
        if an <= bn: _tri(bm, A[i % na], A[(i + 1) % na], B[j % nb]); i += 1
        else: _tri(bm, B[j % nb], B[(j + 1) % nb], A[i % na]); j += 1

def _unwrap(loop):
    out = [loop[0][1]]
    for _, a in loop[1:]:
        while a < out[-1]: a += 2 * math.pi
        out.append(a)
    out.append(out[0] + 2 * math.pi)
    return out

def _start_at(loop, ref):
    """Тот же контур, список начинается с вершины, ближайшей по углу к ref. Положения вершин не меняются:
    все углы сдвигаются на одно и то же кратное 2π, чтобы развёртка _unwrap стартовала в той же ветке, что ref.
    Без этого _zipper строит веер треугольников (полоса от отверстия до венца)."""
    k = min(range(len(loop)), key=lambda i: abs(math.remainder(loop[i][1] - ref, 2 * math.pi)))
    out = loop[k:] + loop[:k]
    s = 2 * math.pi * round((out[0][1] - ref) / (2 * math.pi))
    return [(r, a - s) for r, a in out]

def _ring_prism(coll, M, tag, pn, outer, inner, x0, x1, cy=0.0, cz=0.0, mat=None, fig=None):
    """Призма с кольцевым сечением вдоль оси X: outer — внешний контур, inner — внутренний, (радиус, угол),
    центр в (cy, cz). Возвращает объект с массой (объём × плотность стали, вычитается внутренняя полость)."""
    inner = _start_at(inner, outer[0][1])
    bm = bmesh.new(); V = {}
    def vtx(r, a, x): return bm.verts.new(Vector((x, cy - r * math.sin(a), cz + r * math.cos(a))))
    for nm, loop in (("o", outer), ("i", inner)):
        for xx in (x0, x1): V[(nm, xx)] = [vtx(r, a, xx) for r, a in loop]
        n = len(loop)
        for k in range(n):
            A0, A1 = V[(nm, x0)][k], V[(nm, x0)][(k + 1) % n]
            B0, B1 = V[(nm, x1)][k], V[(nm, x1)][(k + 1) % n]
            _tri(bm, A0, A1, B1); _tri(bm, A0, B1, B0)
    for xx in (x0, x1):
        _zipper(bm, V[("o", xx)], _unwrap(outer), V[("i", xx)], _unwrap(inner))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # ориентация: у замкнутой сетки знак объёма положителен, если нормали смотрят наружу; иначе грани переворачиваются
    vol = sum(f.calc_area() * f.normal.dot(f.calc_center_median()) for f in bm.faces)
    if vol < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    obj = mlib._finish(mlib._mesh_obj(tag, bm), coll, mat or M["steel"], 0, smooth_angle=30)
    m = (_loop_area(outer) - _loop_area(inner)) * (x1 - x0) * STEEL
    return _mark(obj, tag, pn, m)

def _roller_bearing(coll, M, tag, pn, rc, x0, x1, n=20, rr=0.0025, cy=0.0, cz=0.0):
    """Игольчатый подшипник: ролики по окружности радиуса rc — один объект каталожной позиции."""
    parts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        parts.append(cyl(coll, "roller", rr, (x1 - x0) * 0.9, ((x0 + x1) / 2, cy - rc * math.sin(a), cz + rc * math.cos(a)), M["steel"], 'x', 24, 0.0002))
    m = n * math.pi * rr * rr * (x1 - x0) * 0.9 * STEEL
    return _mark(join(coll, tag, parts), tag, pn, m)

def _gear_check():
    """Зацепление по геометрии: коронная = солнечная + 2·сателлит (радиусы), радиальный зазор = 0,25·m (стандарт).
    Если не сходится — сборка останавливается, а не выводится модель с непрогрызаемыми шестернями."""
    ring_pitch_from_planets = RP_SUN + 2 * RP_PL
    assert abs(ring_pitch_from_planets - RP_RING) < 1e-9, "зацепление: коронная %d не равна солнечной %d + 2·сателлит %d" % (N_RING, N_SUN, N_PL)
    tip_sun, root_pl = RP_SUN + M_GEAR, RP_PL - 1.25 * M_GEAR
    clearance = (D_PL - (tip_sun + root_pl))
    assert abs(clearance - 0.25 * M_GEAR) < 1e-9, "зазор солнечная–сателлит должен быть 0,25·m = %.4f м, а не %.4f м" % (0.25 * M_GEAR, clearance)
    planet_tip_ring = D_PL + RP_PL + M_GEAR
    assert planet_tip_ring <= RP_RING + 1.25 * M_GEAR, "вершина сателлита задевает коронную"
    print("ЗАЦЕПЛЕНИЕ OK: коронная %d = %d + 2·%d; зазор солнечная–сателлит %.2f мм" % (N_RING, N_SUN, N_PL, clearance * 1000))

def _rear_drive(coll, M, xa, gap):
    """Бортовой редуктор заднего колеса (зона зацепления у водила, x от xa−0,10 до xa−0,05):
    солнечная 18 (561-22-72420), три сателлита 39 (561-22-72531) на осях (561-22-72511) с игольчатыми подшипниками
    (561-22-72520) и стопорными кольцами (04071-00180) и шариками фиксации (04260-01905), коронная 96 (561-22-72542).
    Зубья — трапецеидальный профиль с округлением, сегментов на зуб 24: зацепление по геометрии, см. _gear_check."""
    _gear_check()
    ST = M["steel"]
    GX0, GX1 = xa - 0.10, xa - 0.05
    _fig("F3500-011005")
    _ring_prism(coll, M, "rear_sun", "561-22-72420", _gear_profile(N_SUN, RP_SUN, M_GEAR), _circle(0.03, 64), GX0, GX1, mat=ST)
    _fig("F3500-011004")
    # фаза зацепления: в направлении осей сателлитов (углы 0°, 120°, 240° = 32 шага коронной) впадина коронной,
    # зуб сателлита; без этого зубья сателлитов входят в зубья коронной (замер глубины: до 59 мм)
    _ring_prism(coll, M, "rear_ring", "561-22-72542", _circle(0.47, 192), _gear_profile(N_RING, RP_RING, M_GEAR, internal=True, phase=math.pi / N_RING), GX0, GX1, mat=ST)
    for phi in (0.0, 2 * math.pi / 3, 4 * math.pi / 3):
        # центр оси сателлита: в Blender (Y, Z) — для _ring_prism (сателлит, стопорное кольцо) — и в Godot (y, z) — для cyl/sphere
        cy, cz = -D_PL * math.sin(phi), D_PL * math.cos(phi)
        gy, gz = cz, -cy                  # тот же центр в Godot: B(x, y, z) = (x, −z, y), значит y = Z_blender, z = −Y_blender
        _ring_prism(coll, M, "rear_planet", "561-22-72531", _gear_profile(N_PL, RP_PL, M_GEAR, phase=phi), _circle(0.0175, 64), GX0, GX1, cy, cz, mat=ST)
        _roller_bearing(coll, M, "rear_needle", "561-22-72520", 0.015, GX0, GX1, cy=gy, cz=gz)
        pin = cyl(coll, "rear_pin", 0.012, xa - GX0, ((GX0 + xa) / 2, gy, gz), ST, 'x', 64, 0.0005)
        _mark(pin, "rear_pin", "561-22-72511", _cylm(0.012, xa - GX0))
        _ring_prism(coll, M, "rear_snap", "04071-00180", _circle(0.016, 48), _circle(0.012, 48), GX0 - 0.003, GX0, cy, cz, mat=ST)
        ball = sphere(coll, "rear_ball", 0.004, (xa - 0.006, gy * (1 + 0.02 / D_PL), gz * (1 + 0.02 / D_PL)), ST, seg=24)
        _mark(ball, "rear_ball", "04260-01905", _cylm(0.004, 0.008) * 0.5)

def _rv_ring(coll, M, tag, pn, fig, r0, r1, x0, x1, rho=None, mat=None):
    """Кольцо/диск вдоль оси X: каталожная позиция fig/pn."""
    _fig(fig)
    return _solid(coll, tag, pn, [(r0, x0), (r1, x0), (r1, x1), (r0, x1)], mat or M["steel"], 1, seg=96, smooth=40, rho=rho or STEEL)

def _rv_bearing(coll, M, pn, fig, r0, r1, x0, x1, n=24, tr=0.008):
    """Подшипник с обоймами и роликами — один объект каталожной позиции."""
    _fig(fig)
    rr = (r1 - r0 - 2 * tr) / 2; rm = r0 + tr + rr; L = (x1 - x0) * 0.72
    parts = [_solid(coll, "brg_race", pn, [(r1 - tr, x0), (r1, x0), (r1, x1), (r1 - tr, x1)], M["steel"], 1, seg=96),
             _solid(coll, "brg_race", pn, [(r0, x0), (r0 + tr, x0), (r0 + tr, x1), (r0, x1)], M["steel"], 1, seg=96)]
    for a, y, z in _ring(n, rm):
        parts.append(cyl(coll, "roller", rr, L, ((x0 + x1) / 2, y, z), M["steel"], 'x', 32, 0.0003))
    m = math.pi * (r1 * r1 - r0 * r0) * (x1 - x0) * STEEL * 0.5
    return _mark(join(coll, "bearing", parts), "bearing", pn, m)

def _rear_drive_rest(coll, M, xa, xbb):
    """Остальные позиции бортового редуктора (схема F3500-011004/5): внутренняя ступица, подшипники, держатели, крепёж,
    уплотнения, вал, стопорные и регулировочные кольца, крышка с торца моста, трубка смазки.
    Расположение — по схеме каталога (ориентировочно), размеры — оценка. Зазоры между деталями заданы явно."""
    ST, Y, BK = M["steel"], M["yellow"], M["black"]
    # --- F3500-011004 ---
    _rv_ring(coll, M, "hub_inner", "561-22-72314", "F3500-011004", 0.30, 0.455, -0.01, 0.02)               # ступица внутренняя, поз. 7
    _rv_bearing(coll, M, "561-22-72961", "F3500-011004", 0.26, 0.30, -0.06, -0.04)                          # подшипник наружный, поз. 4
    _rv_bearing(coll, M, "561-22-62990", "F3500-011004", 0.20, 0.26, -0.04, -0.02)                          # подшипник внутренний, поз. 5
    for a, y, z in _ring(8, 0.43):                                                                          # 8 держателей, поз. 8
        _fig("F3500-011004")
        _mark(box(coll, "holder", (0.025, 0.03, 0.02), (0.0325, -0.43 * math.sin(a), 0.43 * math.cos(a)), ST, rot=(a, 0, 0), bevel=0.003, seg=2),
              "holder", "285-22-12341", 0.025 * 0.03 * 0.02 * STEEL * 0.8)
    for a, y, z in _ring(16, 0.38):                                                                         # 16 болтов со шайбами, поз. 9–10
        _fig("F3500-011004")
        _mark(cyl(coll, "w", 0.0115, 0.002, (-0.026, y, z), ST, 'x', 32, 0.0005), "washer", "01643-31232", _cylm(0.0115, 0.002) * 0.7)
        _mark(cyl(coll, "b", 0.008, 0.015, (-0.0175, y, z), ST, 'x', 6, 0.002, rot=(a, 0, 0)), "bolt", "01010-61225", _cylm(0.008, 0.015, True))
    _fig("F3500-011004")
    _mark(cyl(coll, "p", 0.012, 0.02, (0.0, 0.0, 0.51), ST, 'z', 32, 0.0005), "plug", "07044-12412", _cylm(0.012, 0.02))        # пробка, поз. 16 (наружу от обечайки)
    _rv_ring(coll, M, "oring", "07002-52434", "F3500-011004", 0.46, 0.47, 0.142, 0.144, rho=RUBBER, mat=M["rubber"])   # поз. 17
    _rv_ring(coll, M, "oring", "07000-52025", "F3500-011004", 0.46, 0.47, 0.144, 0.146, rho=RUBBER, mat=M["rubber"])   # поз. 20
    _rv_ring(coll, M, "oring", "562-22-19920", "F3500-011004", 0.46, 0.47, 0.146, 0.148, rho=RUBBER, mat=M["rubber"])  # поз. 21
    # --- F3500-011005 ---
    _fig("F3500-011005")
    _mark(cyl(coll, "shaft", 0.03, 0.35, (-0.055, 0.0, 0.0), ST, 'x', 96, 0.0005), "shaft", "561-22-72410", _cylm(0.03, 0.35))  # вал, поз. 16
    _rv_ring(coll, M, "retainer", "561-22-72143", "F3500-011005", 0.03, 0.11, -0.23, -0.22)                # поз. 1
    _rv_ring(coll, M, "oring", "07000-55320", "F3500-011005", 0.11, 0.114, -0.2285, -0.2265, rho=RUBBER, mat=M["rubber"])   # поз. 2
    x = -0.22
    for thk, nm, cnt in ((1.0, "1.0", 3), (0.3, "0.3", 3), (0.2, "0.2", 2), (0.05, "0.05", 1)):            # регулировочные шайбы, поз. 3 (9 шт.)
        for _ in range(cnt):
            _rv_ring(coll, M, "shim", "(без номера) Shim,T=%smm" % nm, "F3500-011005", 0.03, 0.075, x, x + thk / 1000.0)
            x += thk / 1000.0
    _rv_ring(coll, M, "retainer", "561-22-72210", "F3500-011005", 0.03, 0.10, x, x + 0.01)                  # поз. 4
    _rv_ring(coll, M, "oring", "41E-14-11110", "F3500-011005", 0.10, 0.104, x + 0.0, x + 0.002, rho=RUBBER, mat=M["rubber"])  # поз. 11
    xb2 = x + 0.01
    for a, y, z in _ring(16, 0.088):                                                                        # 16 болтов, поз. 5
        _fig("F3500-011005")
        _mark(cyl(coll, "b", 0.008, 0.01, (xb2 + 0.005, y, z), ST, 'x', 6, 0.002, rot=(a, 0, 0)), "bolt", "01010-62090", _cylm(0.008, 0.01, True))
    _rv_ring(coll, M, "spacer", "568-22-12442", "F3500-011005", 0.03, 0.055, xb2, xb2 + 0.01)              # поз. 6
    _rv_ring(coll, M, "ring", "561-22-62810", "F3500-011005", 0.33, 0.37, 0.025, 0.03)                     # поз. 8
    _rv_ring(coll, M, "cover", "561-22-72891", "F3500-011005", 0.0, 0.46, -0.52, -0.50)                    # поз. 23, с торца моста
    for a, y, z in _ring(4, 0.40):                                                                          # 4 болта со шайбами, поз. 24–25
        _fig("F3500-011005")
        _mark(cyl(coll, "w", 0.0125, 0.002, (-0.521, y, z), ST, 'x', 32, 0.0005), "washer", "01643-31645", _cylm(0.0125, 0.002) * 0.7)
        _mark(cyl(coll, "b", 0.0105, 0.018, (-0.531, y, z), ST, 'x', 6, 0.002), "bolt", "01010-61650", _cylm(0.0105, 0.018, True))
    _fig("F3500-011005")
    _rv_ring(coll, M, "oring", "561-22-78290", "F3500-011005", 0.44, 0.46, -0.50, -0.498, rho=RUBBER, mat=M["rubber"])   # поз. 19
    _rv_ring(coll, M, "oring", "07000-55405", "F3500-011005", 0.36, 0.364, -0.4595, -0.4575, rho=RUBBER, mat=M["rubber"])  # поз. 18
    _mark(tube(coll, "tube", [(-0.45, 0.0, 0.35), (-0.25, 0.0, 0.35)], 0.008, ST, seg=32), "tube", "561-22-73212", _cylm(0.008, 0.2) * 0.5)   # трубка смазки, поз. 17
    _ring_prism(coll, M, "oring", "07002-53634", _circle(0.029, 48), _circle(0.027, 48), xbb + 0.014, xbb + 0.0142, -0.07, -0.07, mat=M["rubber"])  # поз. 15

# ---------------- тормоз левый (F4400-029015…017) ----------------
# Состав и количества — каталог [К]. Устройство: мануал стр. 163–192 (передний тормоз — многодисковый, с масляным
# охлаждением; поршень 7 прижимает диск 6 и пластину 5; пружина 10 отжимает). Толщины по мануалу: диск 5,1 мм,
# пластина 2,4 мм, демпфер 6,9 мм, пластина 4,4 мм; сборка 63,8 мм. Каталожные позиции, которых нет в таблице мануала
# (диск 561-32-71260, пластины 569-33-71760), берутся как диск 5,1 мм и пластина 4,4 мм — оценка; при этом сумма стопки
# по каталогу больше 63,8 мм (расхождение записано в узле, мануал не даёт сборки по всем позициям).
# Размещение: стопка и поршни — по поясам внутри корпуса (как в мануале); крепёж — головками на торце крышки;
# штуцеры, пробки и уплотнения — на наружной поверхности корпуса (r 0,44 м); гидролинии, кронштейн и бачок —
# приблизительно, трасса не задана источником (нет данных), касаются корпуса, без зазоров и пересечений.
def _cylr(r, h, rho, hexa=False): return math.pi * r * r * h * (0.83 if hexa else 1.0) * rho

FACE_X = -0.260                                   # наружный торец крышки корпуса (x)
FACE_RINGS = ((0.41, 60), (0.37, 55), (0.33, 50))  # окружности мест крепежа на торце: (радиус, мест)
RADIAL_X = (-0.245, -0.200, -0.180)               # осевые места штуцеров на наружной поверхности корпуса
RADIAL_N = 24                                     # мест на каждом осевом месте (через 15°)
RADIAL_R = 0.44                                   # радиус наружной поверхности корпуса
_brake_pos = {"face": 0, "radial": 0}

def _brake_face_slot():
    k = _brake_pos["face"]; _brake_pos["face"] += 1
    for R, N in FACE_RINGS:
        if k < N: return R, 2 * math.pi * k / N
        k -= N
    raise RuntimeError("мест на торце корпуса тормоза не хватает")

def _brake_radial_slot():
    k = _brake_pos["radial"]; _brake_pos["radial"] += 1
    if k >= len(RADIAL_X) * RADIAL_N: raise RuntimeError("мест на наружной поверхности корпуса не хватает")
    return RADIAL_X[k // RADIAL_N], 2 * math.pi * (k % RADIAL_N) / RADIAL_N

def _brake_bolts(coll, pn_bolt, n, pn_washer, n_washer, head_r, hexa=True):
    """n болтов с головкой на торце крышки; шайба — между головкой и торцом, если есть (n_washer штук)."""
    for i in range(n):
        R, a = _brake_face_slot(); y, z = R * math.cos(a), R * math.sin(a)
        _mark(cyl(coll, "brake_bolt", head_r, 0.013, (FACE_X - 0.0085, y, z), M_BRAKE["steel"], 'x', 6 if hexa else 16, 0.0),
              "brake_bolt", pn_bolt, _cylr(head_r, 0.013, STEEL, hexa))
        if pn_washer and i < n_washer:
            _mark(cyl(coll, "brake_washer", 0.0105, 0.0015, (FACE_X - 0.00075, y, z), M_BRAKE["steel"], 'x', 24, 0.0),
                  "brake_washer", pn_washer, _cylr(0.0105, 0.0015, STEEL))

def _brake_radial(coll, tag, pn, n, r_len, rr, mat, rho=STEEL):
    """n штуцеров/пробок/уплотнений на наружной поверхности корпуса: цилиндр от r = 0,44 м наружу длиной r_len."""
    for i in range(n):
        x, a = _brake_radial_slot()
        p0 = (x, RADIAL_R * math.cos(a), RADIAL_R * math.sin(a))
        p1 = (x, (RADIAL_R + r_len) * math.cos(a), (RADIAL_R + r_len) * math.sin(a))
        _mark(tube(coll, tag, [p0, p1], rr, mat, seg=12), tag, pn, math.pi * rr * rr * r_len * rho)

def _brake_line(coll, tag, pn, p0, p1, rr, mat, rho=STEEL):
    """Трубка/деталь между двумя точками (Godot, м): масса — объём × плотность."""
    L = math.dist(p0, p1)
    _mark(tube(coll, tag, [p0, p1], rr, mat, seg=12), tag, pn, math.pi * rr * rr * L * rho)

M_BRAKE = {}

def _front_brake_lh(coll, M):
    """Тормоз левый [К F4400-029015…017]: 84 позиции каталога, одна единица — один объект. Размеры — оценка
    (по мануалу и по расположению на рисунке каталога); точная трасса гидролиний и крепление кронштейна — нет данных."""
    ST, RB = M["steel"], M["rubber"]
    M_BRAKE.update({"steel": ST, "rubber": RB})
    _brake_pos.update({"face": 0, "radial": 0})
    def ring(r0, r1, x0, x1): return [(r0, x0), (r1, x0), (r1, x1), (r0, x1)]
    # --- F4400-029015 (1/3): корпус, поршни, уплотнения, пружины
    _fig("F4400-029015")
    _solid(coll, "brake_cylinder", "561-32-71115", ring(0.300, 0.440, -0.220, -0.170), ST, 1, seg=96)
    _solid(coll, "brake_cylinder", "561-34-72114", ring(0.300, 0.440, -0.260, -0.220), ST, 1, seg=96)
    _solid(coll, "brake_piston", "561-34-72124", ring(0.200, 0.290, -0.215, -0.195), ST, 1, seg=96)
    _solid(coll, "brake_piston", "561-32-71123", ring(0.200, 0.290, -0.195, -0.175), ST, 1, seg=96)
    _solid(coll, "brake_seal", "561-34-71610", ring(0.290, 0.297, -0.215, -0.195), RB, 1, seg=96, rho=RUBBER)
    _solid(coll, "brake_seal", "561-34-71530", ring(0.290, 0.297, -0.195, -0.175), RB, 1, seg=96, rho=RUBBER)
    _solid(coll, "brake_ring", "561-34-71661", ring(0.190, 0.198, -0.215, -0.195), ST, 1, seg=96)
    _solid(coll, "brake_ring", "561-34-71580", ring(0.190, 0.198, -0.195, -0.175), ST, 1, seg=96)
    _solid(coll, "brake_seal", "561-33-71430", ring(0.185, 0.193, -0.170, -0.160), RB, 1, seg=96, rho=RUBBER)
    _solid(coll, "brake_seal", "561-33-71440", ring(0.185, 0.193, -0.160, -0.150), RB, 1, seg=96, rho=RUBBER)
    _solid(coll, "brake_ring", "561-33-71471", ring(0.165, 0.175, -0.150, -0.140), ST, 1, seg=96)
    _solid(coll, "brake_ring", "561-33-71480", ring(0.165, 0.175, -0.140, -0.130), ST, 1, seg=96)
    _solid(coll, "brake_oring", "07000-55360", ring(0.175, 0.183, -0.167, -0.163), RB, 1, seg=96, rho=RUBBER)
    for a, y, z in _ring(31, 0.262):
        _mark(cyl(coll, "brake_spring", 0.007, 0.030, (-0.240, y, z), ST, 'x', 16, 0.0), "brake_spring", "561-34-72230", _cylr(0.007, 0.030, STEEL))
    for a, y, z in _ring(31, 0.232):
        _mark(cyl(coll, "brake_spring", 0.007, 0.030, (-0.240, y, z), ST, 'x', 16, 0.0), "brake_spring", "561-34-72210", _cylr(0.007, 0.030, STEEL))
    _brake_bolts(coll, "01010-62075", 8, "708-8F-11260", 8, 0.0085)
    _brake_radial(coll, "brake_oring", "07000-52025", 5, 0.002, 0.004, RB, RUBBER)
    _brake_radial(coll, "brake_oring", "428-22-11920", 1, 0.002, 0.003, RB, RUBBER)
    _brake_radial(coll, "brake_plug", "07040-10807", 2, 0.020, 0.008, ST)
    _brake_radial(coll, "brake_oring", "07002-50823", 2, 0.002, 0.003, RB, RUBBER)
    _brake_radial(coll, "brake_plug", "07040-12012", 8, 0.015, 0.008, ST)
    _brake_radial(coll, "brake_oring", "07002-52034", 8, 0.002, 0.003, RB, RUBBER)
    _brake_radial(coll, "brake_plug", "07040-11209", 2, 0.012, 0.008, ST)
    _brake_radial(coll, "brake_oring", "07002-51223", 2, 0.002, 0.003, RB, RUBBER)
    _brake_radial(coll, "brake_pin", "569-33-71980", 1, 0.040, 0.008, ST)
    _brake_radial(coll, "brake_plug", "07040-11409", 2, 0.012, 0.008, ST)
    _brake_radial(coll, "brake_oring", "07002-51423", 2, 0.002, 0.003, RB, RUBBER)
    # --- F4400-029016 (2/3): стопка дисков, шестерня, демпфер, крепёж
    _fig("F4400-029016")
    for j in range(7):
        _solid(coll, "brake_disc", "585-33-21240", ring(0.225, 0.400, -0.168 + 0.008 * j, -0.165 + 0.008 * j), ST, 1, seg=96)
        _solid(coll, "brake_plate", "561-33-61230", ring(0.225, 0.400, -0.164 + 0.008 * j, -0.161 + 0.008 * j), ST, 1, seg=96)
    _solid(coll, "brake_disc", "561-32-71260", ring(0.225, 0.400, -0.112, -0.109), ST, 1, seg=96)
    _solid(coll, "brake_plate", "569-33-71760", ring(0.225, 0.400, -0.108, -0.105), ST, 1, seg=96)
    _solid(coll, "brake_plate", "569-33-71760", ring(0.225, 0.400, -0.104, -0.101), ST, 1, seg=96)
    _solid(coll, "brake_damper", "561-33-62260", ring(0.160, 0.300, -0.101, -0.089), ST, 1, seg=96)
    _solid(coll, "brake_spacer", "569-33-71280", ring(0.130, 0.220, -0.089, -0.082), ST, 1, seg=96)
    _solid(coll, "brake_gear", "561-32-71210", ring(0.100, 0.210, -0.082, -0.070), ST, 1, seg=96)
    _solid(coll, "brake_retainer", "561-32-71320", ring(0.100, 0.250, -0.070, -0.066), ST, 1, seg=96)
    _solid(coll, "brake_seal", "428-33-11970", ring(0.100, 0.120, -0.066, -0.063), RB, 1, seg=96, rho=RUBBER)
    _solid(coll, "brake_oring", "568-22-19810", ring(0.090, 0.100, -0.063, -0.061), RB, 1, seg=96, rho=RUBBER)
    _brake_radial(coll, "brake_oring", "07000-52020", 3, 0.002, 0.003, RB, RUBBER)
    _brake_bolts(coll, "01010-61230", 12, "01643-31232", 12, 0.0085)
    _brake_bolts(coll, "01010-60820", 4, None, 0, 0.0085)
    _brake_bolts(coll, "01011-62060", 38, "01643-32060", 38, 0.0085)
    _brake_bolts(coll, "01010-62070", 30, "708-8F-11260", 30, 0.0085)
    _brake_radial(coll, "brake_plug", "07040-11209", 4, 0.012, 0.008, ST)
    _brake_radial(coll, "brake_oring", "07002-51223", 4, 0.002, 0.003, RB, RUBBER)
    _brake_radial(coll, "brake_oring", "428-22-11920", 1, 0.002, 0.003, RB, RUBBER)
    _brake_radial(coll, "brake_plug", "07040-11612", 1, 0.014, 0.010, ST)
    _brake_radial(coll, "brake_oring", "07002-51623", 1, 0.002, 0.003, RB, RUBBER)
    _brake_radial(coll, "brake_seal", "(без номера) Seal", 2, 0.002, 0.012, RB, RUBBER)           # уплотнение плавающее: 2 шт.
    _brake_radial(coll, "brake_oring", "(без номера) O-ring", 2, 0.002, 0.004, RB, RUBBER)         # кольцо плавающего уплотнения: 2 шт.
    # --- F4400-029017 (3/3): гидролинии, бачок, датчик, кронштейн
    _fig("F4400-029017")
    _brake_radial(coll, "brake_cap", "232-32-11350", 2, 0.010, 0.010, ST)
    _brake_radial(coll, "brake_bleeder", "566-32-11431", 2, 0.015, 0.006, ST)
    _brake_radial(coll, "brake_joint", "569-33-72140", 2, 0.030, 0.010, ST)
    _brake_radial(coll, "brake_oring", "07002-51223", 4, 0.002, 0.003, RB, RUBBER)                  # 4 шт.: поз. 4, 17, 22 рисунка
    _brake_radial(coll, "brake_oring", "07002-52034", 1, 0.002, 0.003, RB, RUBBER)                  # поз. 14
    _brake_radial(coll, "brake_oring", "07000-52018", 1, 0.002, 0.003, RB, RUBBER)                  # поз. 15
    _brake_radial(coll, "brake_plug", "07040-11209", 2, 0.012, 0.008, ST)                           # поз. 16, 21
    _brake_radial(coll, "brake_oring", "07000-51005", 1, 0.002, 0.003, RB, RUBBER)
    _brake_radial(coll, "brake_oring", "07002-52434", 1, 0.002, 0.004, RB, RUBBER)
    _brake_bolts(coll, "01010-62090", 4, "01643-32060", 4, 0.0085)
    _brake_bolts(coll, "01010-61035", 12, "01643-31032", 12, 0.0085)
    _brake_bolts(coll, "01010-81225", 1, "01643-31232", 1, 0.0085)
    # бачок и датчик — на верхней части корпуса (касаются кронштейна), кронштейн — на поверхности корпуса
    _brake_line(coll, "brake_bracket", "195-49-37150", (-0.200, 0.0, RADIAL_R), (-0.200, 0.0, 0.490), 0.020, ST)
    _brake_line(coll, "brake_clip", "04434-51012", (-0.200, 0.030, 0.452), (-0.200, 0.030, 0.472), 0.006, ST)
    _brake_line(coll, "brake_tank", "561-32-71921", (-0.250, 0.0, 0.530), (-0.150, 0.0, 0.530), 0.040, ST)
    _brake_line(coll, "brake_gauge", "561-32-71742", (-0.200, 0.040, 0.530), (-0.200, 0.070, 0.530), 0.012, ST)
    _brake_line(coll, "brake_guide", "569-33-71720", (-0.230, 0.040, 0.530), (-0.230, 0.070, 0.530), 0.012, ST)
    _brake_line(coll, "brake_cap", "569-33-71730", (-0.250, 0.0, 0.530), (-0.270, 0.0, 0.530), 0.020, ST)
    _brake_line(coll, "brake_adapter", "569-33-81242", (-0.150, 0.0, 0.530), (-0.130, 0.0, 0.530), 0.020, ST)
    _brake_line(coll, "brake_cover", "561-32-71251", (-0.200, -0.040, 0.530), (-0.200, -0.070, 0.530), 0.012, ST)
    _brake_line(coll, "brake_elbow", "07834-00617", (-0.200, 0.030, RADIAL_R), (-0.200, 0.030, 0.452), 0.010, ST)
    _brake_line(coll, "brake_tube", "07822-00608", (-0.200, 0.030, 0.452), (-0.270, 0.0, 0.520), 0.004, ST)
    _brake_line(coll, "brake_sleeve", "07831-00612", (-0.270, 0.0, 0.520), (-0.268, 0.0, 0.527), 0.008, ST)
    _brake_line(coll, "brake_nut", "07832-00614", (-0.268, 0.0, 0.527), (-0.262, 0.0, 0.530), 0.009, ST)

def build_wheel(coll, kind, M, R, TW):
    """kind: front — переднее; rear — заднее наружное; inner — заднее внутреннее.
    Сдвоенные задние колёса [М стр. 154]: обод один и тот же (561-30-91104 ×4); у внутреннего колеса фланец смещён к наружной
    стороне, у наружного — к внутренней (гайки наружного колеса — в глубине обода, как на фото [Ф 4_right])."""
    Y, ST, BK, ZN = M["yellow"], M["steel"], M["black"], M["steel_light"]
    sx = -1 if kind == "inner" else 1
    xt, xb = (XT, XB) if kind != "rear" else (-XB, -XT)          # плоскости фланца обода: под гайки и к ступице (в осях колеса)
    _tire(coll, M, R, TW)
    _rim_assy(coll, M, sx, xt, xb, kind != "front")
    _nuts(coll, M, xt, {"front": "561-27-71861", "rear": "569-22-72850", "inner": "569-22-72860"}[kind], "F4400-029014" if kind == "front" else "F3500-011004", painted=kind != "front")
    gap = 2 * math.pi * 5.5 / NPAIR                               # просвет между выступами: вентиль переднего/внутреннего колеса, удлинитель
    gap2 = 2 * math.pi * 6.5 / NPAIR                              # соседний просвет: вентиль наружного колеса
    ca, sa = math.cos(gap), math.sin(gap)
    def P(r, x, t=0.0): return (x, ca * r - sa * t, sa * r + ca * t)
    if kind == "front":
        # вентиль: седло на ободе, трубка сквозь просвет фланцев наружу (на фото виден в просвете на 7 часов) [М]
        _valve(coll, M, gap, -0.05, xt + 0.03, 0.50, "561-30-81611", "561-30-81440", "S0110-008001")
        _fig("F4400-029014")
        # ступица 561-27-71212: фланец с выступами под шпильки, выпуклая тарелка с 6 бобышками, посадка крышки
        hub = [(0.455, xb - 0.03), (0.455, xb - 0.001), (0.45, xb + 0.012), (0.43, xb + 0.022), (0.36, xb + 0.05), (0.29, xb + 0.07),
               (0.25, xb + 0.08), (0.237, xb + 0.085), (0.20, xb + 0.085), (0.20, xb - 0.03)]
        objs = [_solid(coll, "wheel_hub", "x", hub, Y, 1)]; m = objs[0]["mass"]
        f, vf = _hub_flange(coll, M, xb - 0.03, xb - 0.001, gap); objs.append(f); m += vf * STEEL
        for a, y, z in _ring(6, 0.345, math.pi / 6):                                                              # бобышки тарелки [Ф]
            objs.append(cyl(coll, "b", 0.021, 0.022, (xb + 0.062, y, z), Y, 'x', 32, 0.004))
            objs.append(cyl(coll, "b", 0.009, 0.004, (xb + 0.0735, y, z), BK, 'x', 24, 0.0))
        _mark(join(coll, "wheel_hub", objs), "wheel_hub", "561-27-71212", m)
        _front_brake_lh(coll, M)                                                                                  # тормоз левый, узел F4400-029015…017 [К]
        _fig("F4400-029014")                                                                                      # вернуть рисунок ступицы для деталей ниже
        xc = xb + 0.085                                                                                           # крышка 561-27-71220 [К]
        cover = [(0.235, xc), (0.235, xc + 0.012), (0.205, xc + 0.014), (0.20, xc + 0.027), (0.197, xc + 0.06), (0.18, xc + 0.085), (0.14, xc + 0.10),
                 (0.07, xc + 0.108), (0.0, xc + 0.11), (0.0, xc + 0.10), (0.13, xc + 0.09), (0.185, xc + 0.05), (0.19, xc)]
        _solid(coll, "wheel_hub_cover", "561-27-71220", cover, Y, 1, seg=96)
        for a, y, z in _ring(6, 0.218, math.pi / 6):
            _mark(cyl(coll, "b", 0.016, 0.003, (xc + 0.0135, y, z), Y, 'x', 32, 0.0), "wheel_hub_cover_washer", "01643-31645", _cylm(0.016, 0.003) * 0.7)
            _mark(cyl(coll, "b", 0.014, 0.011, (xc + 0.0205, y, z), Y, 'x', 6, 0.003), "wheel_hub_cover_bolt", "01010-61635", _cylm(0.008, 0.035) + _cylm(0.014, 0.011, True))
        _mark(cyl(coll, "b", 0.016, 0.012, (xc + 0.018, 0.218, 0.0), Y, 'x', 6, 0.003), "wheel_hub_cover_plug", "07044-12412", _cylm(0.016, 0.03, True))
        # --- внутренние детали ступицы по рисунку F4400-029014 (поз. 1–19): подшипники, стопорные и регулировочные кольца,
        # крепежные болты и штифты, уплотнения. Положение — от рисунка и замыкания по каталогу; размеры — оценка.
        # Внутренности находятся в расточке ступицы (r < 0,20) и не видны снаружи: механик видит их при разборке (detail/).
        _fig("F4400-029014")
        def _ring_part(tag, pn, r0, r1, x0, x1, mat, rho=STEEL):
            return _solid(coll, tag, pn, [(r0, x0), (r1, x0), (r1, x1), (r0, x1)], mat, 1, seg=96, smooth=40, rho=rho)
        def _bearing(tag, pn, r0, r1, x0, x1, n=22, tr=0.008):
            """Подшипник: наружная и внутренняя обоймы и ролики в сепараторе — один объект каталожной позиции."""
            rr = (r1 - r0 - 2 * tr) / 2; rm = r0 + tr + rr; L = (x1 - x0) * 0.72
            parts = [_solid(coll, tag, pn, [(r1 - tr, x0), (r1, x0), (r1, x1), (r1 - tr, x1)], ST, 1, seg=96),
                     _solid(coll, tag, pn, [(r0, x0), (r0 + tr, x0), (r0 + tr, x1), (r0, x1)], ST, 1, seg=96)]
            for a, y, z2 in _ring(n, rm):
                parts.append(cyl(coll, "roller", rr, L, ((x0 + x1) / 2, y, z2), ST, 'x', 32, 0.0003))
            m = math.pi * (r1 * r1 - r0 * r0) * (x1 - x0) * STEEL * 0.5
            return _mark(join(coll, tag, parts), tag, pn, m)
        _bearing("hub_bearing", "561-27-61940", 0.135, 0.19, 0.047, 0.066)              # подшипник наружный, поз. 3
        _bearing("hub_bearing", "561-27-71960", 0.12, 0.165, 0.086, 0.102)               # подшипник внутренний, поз. 4
        _ring_part("hub_retainer", "561-27-71130", 0.135, 0.19, 0.036, 0.046, ST)              # уплотнительное кольцо, поз. 2
        _ring_part("hub_retainer", "561-27-71151", 0.12, 0.19, 0.102, 0.108, ST)               # стопорное кольцо, поз. 5
        zs = 0.108
        for thk, nm, cnt in ((0.2, "0.2", 2), (0.3, "0.3", 3), (1.0, "1.0", 2), (0.05, "0.05", 1)):   # регулировочные шайбы, поз. 6 (8 шт.) — названия как в каталоге
            for _ in range(cnt):
                _ring_part("hub_shim", "(без номера) Shim,T=%smm" % nm, 0.12, 0.165, zs, zs + thk / 1000.0, ZN)
                zs += thk / 1000.0
        zr = zs + 0.0002                                                                        # стопорное кольцо болтов, поз. 7
        _ring_part("hub_retainer", "561-27-71141", 0.12, 0.19, zs + 0.0002, zr + 0.002, ST)
        for a, y, z2 in _ring(8, 0.175):                                                       # 8 болтов с шайбами, поз. 8–9
            _mark(cyl(coll, "w", 0.0105, 0.002, (zr + 0.003, y, z2), ST, 'x', 48, 0.0005), "hub_washer", "01643-32460", _cylm(0.0105, 0.002) * 0.7)
            _mark(cyl(coll, "b", 0.0085, 0.009, (zr + 0.0085, y, z2), ST, 'x', 6, 0.002, rot=(a, 0, 0)), "hub_bolt", "01011-62405", _cylm(0.0085, 0.009, True))
        for a, y, z2 in _ring(2, 0.175):                                                       # 2 штифта, поз. 10 (в отверстиях, не видны)
            _mark(cyl(coll, "d", 0.004, 0.006, (zr - 0.001, y, z2), ST, 'x', 32, 0.0), "dowel_pin", "04020-01842", _cylm(0.004, 0.006))
        _mark(cyl(coll, "c", 0.09, 0.02, (xc + 0.03, 0.0, 0.0), ST, 'x', 64, 0.001), "hub_cap", "561-27-71160", _cylm(0.09, 0.02))   # крышка-заглушка, поз. 12
        _ring_part("hub_oring", "07000-52090", 0.186, 0.19, xc, xc + 0.003, M["rubber"], RUBBER)   # уплотнение в расточке, поз. 13
        _ring_part("hub_oring", "07000-55375", 0.09, 0.1, xc + 0.024, xc + 0.026, M["rubber"], RUBBER)   # уплотнение крышки, поз. 17
        _ring_part("hub_oring", "07002-52434", 0.09, 0.1, xc + 0.02, xc + 0.024, M["rubber"], RUBBER)   # уплотнение крышки, поз. 19
    elif kind == "rear":
        xa, xbb = XCAR
        # вентиль наружного колеса: седло на ободе, трубка к водилу [М]
        _valve(coll, M, gap2, 0.05, xbb - 0.02, 0.52, "561-84-89110", "565-30-11191", "S0110-008002")
        _fig("F3500-011004")
        # бортовой редуктор: ступица 561-22-72715 проходит сквозь фланец обода, водило 561-22-72613 на 39 болтах М24 [К]
        hub = [(0.50, -0.50), (0.50, xa), (0.47, xa), (0.47, -0.50)]               # ступица: полая, расточка 0,47 м под коронную шестерню
        _solid(coll, "wheel_final_hub", "561-22-72715", hub, Y, 1)
        _rear_drive(coll, M, xa, gap)                                              # шестерни, оси, подшипники, стопорные кольца, шарики
        _rear_drive_rest(coll, M, xa, xbb)                                         # ступица, подшипники, держатели, крепёж, уплотнения, вал, крышка
        _fig("F3500-011004")                                                       # водило и болты — по рисунку 011004 (вспомогательные вызовы сменили рисунок)
        car = [(0.49, xa), (0.49, xbb), (0.24, xbb), (0.24, xa)]                  # водило: пластина с осями сателлитов (r 0,24…0,49)
        objs = [_solid(coll, "wheel_final_carrier", "x", car, Y, 1)]; m = objs[0]["mass"]
        # венец: 40 мест с шагом 9°, 39 болтов; на 40-м месте — кронштейн удлинителя вентиля (замечание заказчика по фото
        # 6_rear_wheel_bracket_marked: планка на торце водила у края обода)
        for a, y, z in _ring(40, 0.48):                                                                          # 39 болтов по окружности r 0,48 — на наружной грани водила
            if abs(a - gap) < 1e-6: continue
            _mark(cyl(coll, "b", 0.023, 0.004, (xbb + 0.002, y, z), Y, 'x', 32, 0.0), "wheel_final_washer", "581-22-14680", _cylm(0.023, 0.004) * 0.7)
            _mark(cyl(coll, "b", 0.021, 0.015, (xbb + 0.0115, y, z), Y, 'x', 6, 0.003, rot=(a, 0, 0)), "wheel_final_bolt", "01010-62465", _cylm(0.012, 0.065) + _cylm(0.021, 0.015, True))
        _mark(join(coll, "wheel_final_carrier", objs), "wheel_final_carrier", "561-22-72613", m)
        _fig("F3500-011005")
        cov = [(0.33, xbb), (0.33, xbb + 0.014), (0.0, xbb + 0.014), (0.0, xbb)]                                # крышка 561-22-72622: диск на наружной грани
        _solid(coll, "wheel_final_cover", "561-22-72622", cov, Y, 1, seg=96)
        btn = [(0.05, xbb + 0.014), (0.05, xbb + 0.024), (0.045, xbb + 0.03), (0.0, xbb + 0.03), (0.0, xbb + 0.014)]
        _solid(coll, "wheel_final_button", "562-22-12630", btn, Y, 1, seg=64)
        for a, y, z in _ring(14, 0.315):
            _mark(cyl(coll, "b", 0.012, 0.002, (xbb + 0.015, y, z), Y, 'x', 32, 0.0), "wheel_final_cover_washer", "01643-31232", _cylm(0.012, 0.002) * 0.7)
            _mark(cyl(coll, "b", 0.0105, 0.010, (xbb + 0.021, y, z), Y, 'x', 6, 0.002), "wheel_final_cover_bolt", "01010-61235", _cylm(0.006, 0.035) + _cylm(0.0105, 0.010, True))
        _mark(cyl(coll, "b", 0.027, 0.014, (xbb + 0.021, -0.07, -0.07), M["red"], 'x', 6, 0.003), "wheel_final_plug", "07044-13620", _cylm(0.027, 0.03, True))
        # кронштейн удлинителя вентиля 561-30-71621 (поз. 20) — планка на торце водила, выступает за его край к ободу;
        # два болта М12 01010-81245 с шайбами 01643-31232 (поз. 21, 22); в отверстии наружного конца — конец удлинителя
        _mark(box(coll, "b", (0.012, 0.17, 0.08), P(0.44, xbb + 0.006), Y, rot=(gap, 0, 0), bevel=0.003, seg=1), "wheel_valve_bracket", "561-30-71621", 0.012 * 0.17 * 0.08 * STEEL)
        for rq in (0.425, 0.465):
            _mark(cyl(coll, "b", 0.012, 0.0025, P(rq, xbb + 0.01325), Y, 'x', 32, 0.0), "wheel_valve_bracket_washer", "01643-31232", _cylm(0.012, 0.0025) * 0.7)
            _mark(cyl(coll, "b", 0.0105, 0.008, P(rq, xbb + 0.0185), Y, 'x', 6, 0.002), "wheel_valve_bracket_bolt", "01010-81245", _cylm(0.006, 0.045) + _cylm(0.0105, 0.008, True))
    else:
        # внутреннее колесо: вентиль 561-30-81611 у наружного края обода; удлинитель 561-30-81121 идёт вдоль ступицы между колёсами
        # и через просвет фланца наружного колеса к кронштейну у водила [М стр. 154, поз. 4]; центр наружного колеса — +0,892 м [Ч]
        XO = 0.892; xe = XO + XCAR[1] + 0.016                      # конец удлинителя проходит сквозь отверстие планки кронштейна на торце водила
        _valve(coll, M, gap, 0.25, 0.30, 0.50, "561-30-81611", "561-30-81440", "S0110-008002", cap_x=xe + 0.008)
        _mark(tube(coll, "v", [P(0.50, 0.325), P(0.45, 0.39), P(0.45, 0.62), P(0.50, 0.68), P(0.50, xe)], 0.009, ZN, seg=32), "wheel_valve_extension", "561-30-81121", _cylm(0.009, xe - 0.3) * 0.5)
        for xq in (0.45, 0.57):                                    # два хомута с подкладками на ступице [К поз. 14–18]
            _mark(cyl(coll, "v", 0.014, 0.022, P(0.45, xq), M["rubber"], 'x', 32, 0.002), "wheel_valve_cushion", "07095-30213", 0.01)
            o1 = box(coll, "v", (0.018, 0.005, 0.066), P(0.4665, xq, 0.013), ZN, rot=(gap, 0, 0), bevel=0.001, seg=1)
            o2 = box(coll, "v", (0.018, 0.033, 0.022), P(0.4475, xq, 0.035), ZN, rot=(gap, 0, 0), bevel=0.001, seg=1)
            _mark(join(coll, "wheel_valve_clip", [o1, o2]), "wheel_valve_clip", "04434-51912", 0.06)
            _mark(cyl(coll, "v", 0.013, 0.002, P(0.470, xq, 0.035), ZN, 'y', 32, 0.0, rot=(gap, 0, 0)), "wheel_valve_clip_flat_washer", "01640-21223", 0.005)
            _mark(cyl(coll, "v", 0.011, 0.002, P(0.472, xq, 0.035), ZN, 'y', 32, 0.0, rot=(gap, 0, 0)), "wheel_valve_clip_washer", "01643-31232", 0.004)
            _mark(cyl(coll, "v", 0.0105, 0.008, P(0.477, xq, 0.035), ZN, 'y', 6, 0.002, rot=(gap, 0, 0)), "wheel_valve_clip_bolt", "01010-81220", _cylm(0.006, 0.02) + _cylm(0.0105, 0.008, True))
        # ступица моста между колёсами и корпус тормоза (узлы F3500-011004/6 — сдаются отдельно)
        revolve(coll, "wheel_back", [(RB, xb - 0.006), (0.43, xb - 0.006), (0.43, 0.39), (0.36, 0.39)], (0, 0, 0), ST, seg=96, smooth=40)
        revolve(coll, "wheel_brake", [(RB - 0.02, -(XF + 0.02)), (0.5, -(XF - 0.05)), (0.5, xb - 0.01), (RB, xb - 0.01)], (0, 0, 0), ST, seg=96, smooth=40)
