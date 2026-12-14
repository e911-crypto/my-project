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
        revolve(coll, "wheel_back", [(0.47, -0.26), (0.47, 0.02), (0.3, 0.02), (0.0, 0.02)], (0, 0, 0), ST, seg=96, smooth=40)   # корпус тормоза (узел F4400-029015)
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
        _valve(coll, M, gap2, 0.05, xbb - 0.02, 0.50, "561-84-89110", "565-30-11191", "S0110-008002")
        _fig("F3500-011004")
        # бортовой редуктор: ступица 561-22-72715 проходит сквозь фланец обода, водило 561-22-72613 на 39 болтах М24 [К]
        hub = [(0.43, -0.50), (0.43, xa), (0.36, xa), (0.36, -0.50)]               # ступица идёт внутрь до зоны внутреннего колеса
        _solid(coll, "wheel_final_hub", "561-22-72715", hub, Y, 1)
        car = [(0.425, xa), (0.425, xbb), (0.40, xbb), (0.395, xbb - 0.01), (0.335, xbb - 0.01), (0.335, xa)]
        objs = [_solid(coll, "wheel_final_carrier", "x", car, Y, 1)]; m = objs[0]["mass"]
        # венец: 40 мест с шагом 9°, 39 болтов; на 40-м месте — кронштейн удлинителя вентиля (замечание заказчика по фото
        # 6_rear_wheel_bracket_marked: планка на торце водила у края обода)
        for a, y, z in _ring(40, 0.432):                                                                          # наружный радиус венца 0,453 [Ф]
            if abs(a - gap) < 1e-6: continue
            objs.append(cyl(coll, "b", 0.025, xbb - xa, ((xa + xbb) / 2, y, z), Y, 'x', 24, 0.003))
            _mark(cyl(coll, "b", 0.023, 0.004, (xbb + 0.002, y, z), Y, 'x', 32, 0.0), "wheel_final_washer", "581-22-14680", _cylm(0.023, 0.004) * 0.7)
            _mark(cyl(coll, "b", 0.021, 0.015, (xbb + 0.0115, y, z), Y, 'x', 6, 0.003, rot=(a, 0, 0)), "wheel_final_bolt", "01010-62465", _cylm(0.012, 0.065) + _cylm(0.021, 0.015, True))
        _mark(join(coll, "wheel_final_carrier", objs), "wheel_final_carrier", "561-22-72613", m)
        _fig("F3500-011005")
        cov = [(0.33, xbb - 0.01), (0.33, xbb + 0.002), (0.0, xbb + 0.004), (0.0, xbb - 0.01)]                  # крышка 561-22-72622
        _solid(coll, "wheel_final_cover", "561-22-72622", cov, Y, 1, seg=96)
        btn = [(0.05, xbb + 0.004), (0.05, xbb + 0.012), (0.045, xbb + 0.022), (0.0, xbb + 0.024), (0.0, xbb + 0.004)]
        _solid(coll, "wheel_final_button", "562-22-12630", btn, Y, 1, seg=64)
        for a, y, z in _ring(14, 0.315):
            _mark(cyl(coll, "b", 0.012, 0.0025, (xbb + 0.00325, y, z), Y, 'x', 32, 0.0), "wheel_final_cover_washer", "01643-31232", _cylm(0.012, 0.0025) * 0.7)
            _mark(cyl(coll, "b", 0.0105, 0.008, (xbb + 0.0085, y, z), Y, 'x', 6, 0.002), "wheel_final_cover_bolt", "01010-61235", _cylm(0.006, 0.035) + _cylm(0.0105, 0.008, True))
        _mark(cyl(coll, "b", 0.027, 0.014, (xbb + 0.011, -0.07, -0.07), M["red"], 'x', 6, 0.003), "wheel_final_plug", "07044-13620", _cylm(0.027, 0.03, True))
        # кронштейн удлинителя вентиля 561-30-71621 (поз. 20) — планка на торце водила, выступает за его край к ободу;
        # два болта М12 01010-81245 с шайбами 01643-31232 (поз. 21, 22); в отверстии наружного конца — конец удлинителя
        _mark(box(coll, "b", (0.012, 0.17, 0.08), P(0.44, xbb + 0.006), Y, rot=(gap, 0, 0), bevel=0.003, seg=1), "wheel_valve_bracket", "561-30-71621", 0.012 * 0.17 * 0.08 * STEEL)
        for rq in (0.375, 0.415):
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
