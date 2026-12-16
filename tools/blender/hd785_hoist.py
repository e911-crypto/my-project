# -*- coding: utf-8 -*-
"""Гидроцилиндры подъёма кузова HD785-7 — по каталогу LinkOne: T3130-005001A (Hoist Cylinder L.H., рисунок 696),
T3130-005003A (R.H., тот же рисунок), обвязка T3130-005002A / 005004A (Related Parts 1/2 и 2/2, рисунки 697 / 698).
Каждая конечная позиция каталога — отдельный объект «метка@номер@рисунок» со свойством mass (кг, объём × плотность).

ИСТОЧНИКИ
  [К] каталог: состав и количества (строки «•» — детали сборки 707-09-00102 «Cylinder Assembly», сама сборка — не деталь).
  [К] рисунок 697 (обвязка, цилиндр показан в сборе на машине): ГИЛЬЗА (Cylinder No.1, проушина на донышке) — ВВЕРХУ, к кузову;
      ГОЛОВКА 16 (широкий пояс) — внизу гильзы, на ней блок подвода масла 1; ниже — проушина ШТОКА 10 с фланцем подвода 12
      (полый шток) — к раме. Ступени выдвигаются вниз. (Прежняя заготовка в hd785.py стояла наоборот — гильзой вниз.)
  [К] рисунок 696 (разнесённый вид): порядок деталей вдоль оси — гильза 1 → цилиндр 2-й ступени 2 (на верхнем конце
      кольцо 3, стопор 4, винт 31; на нижнем — втулка 6, манжета 7, грязесъёмник 5, стопоры 8, 9) → головка 16 (втулка 19,
      манжета 20, грязесъёмник 17, стопор 25, уплотнение по гильзе 21 + защитное кольцо 22), пластина 18, болты 23 с шайбами 24
      → шток 10 с поршнем 27 (кольца 28, 30, уплотнение 29 и защитные кольца 26 ×2), втулки проушин 11 / 14 со стопорами 12 / 15,
      маслёнка 13. Этот же порядок — порядок разборки (снаружи внутрь).
  [М] Shop Manual HD785-7 SRU05905 «Цилиндр подъемника»: 2-ступенчатый, Ø1-й ступени × ход 215 × 1045, Ø2-й ступени × ход
      180 × 1040; SRU05914-00 стр. 13: подвижный цилиндр (втулка головки) Ø200, шток Ø130, пальцы проушин Ø80; таблица масс:
      «Цилиндр подъемника (с одной стороны) — 340 кг».
ОЦЕНКИ (размеров в источниках нет): стенка гильзы 14,5 мм (наружный Ø244 — рисунок 696: гильза 66,7 px при ступени Ø200
  = 54,6 px; было Ø256); канал полого штока Ø90 — подобран под массу 340 кг [М] (при сплошном штоке и гильзе Ø256 после
  удлинения деталей под ход [М] цилиндр весил 458 кг); пояс головки Ø310 × 60 мм, проушины
  R 0,09 м, ширина 0,18 (гильза, по просвету вилки кузова 0,20) и 0,16 (шток, между щёк кронштейна рамы), уплотнения — сечения
  по номерам (07000-55220 — ID 219,3; 07000-55130 — ID 129), блок 1 — 0,12 × 0,10 × 0,08 м.
МЕСТО (пункт 4.1, 15.12.2026; было (±1,035; 2,265; −0,47) и (±1,2; 1,05; −0,31) — пальцы через 1,2365 м, внутренняя длина
  гильзы 0,74 м — меньше паспортного хода 1045 мм): верхний палец (кузов) TOP = (±1,035; 2,58; −0,66), нижний (рама)
  BOT = (±1,2; 0,985; −0,32); между пальцами 1,639 м. Цилиндр в модели — втянутый (кузов опущен).
  Источники и расчёт:
  [Ф] фото заказчика 2_left (2016 × 1512): камера подобрана по ободьям обоих колёс левого борта (обод r 0,7175, центр y 1,29;
      f 1450 px ≈ 24…26 мм экв., ошибка 1,7 px), проверена по низу рёбер кузова (1–2 px). Пальцы на фото (по IMG_2338:
      проушина штока у кронштейна рамы, верхний палец с болтом между рёбрами): нижний (1058; 972) px → (1,2; 0,985; −0,32),
      верхний (1099; 765) px → при x 1,035: y 2,52…2,60, z −0,62…−0,66.
  [К] рисунки каталога 696/697 (масштаб по ступени Ø200): длина сложенного цилиндра между пальцами ≈ 1,62…1,67 м.
  [М] ход 1045 + 1040 = 2085 мм; угол подъёма 48° — чертёж Komatsu; ось кузова PIV (0; 2,709; −3,235).
  Условия: длина в сложенном виде в пределах [К], удлинение до 48° ≤ 2,085 м. При нижнем пальце по [Ф] второе выполняется
  только при z верхнего ≤ −0,66 (z −0,55 → нужно 2,158 м, кузов встал бы лишь на 46°). Принято z −0,66, y 2,58 (ось пальца на
  0,14 м ниже днища): длина 1,639 м, удлинение до 48° — 2,081 м (запас 4 мм), предельный угол по ходу 48,1°.
  РАСХОЖДЕНИЕ: на фото 2_left торцы рёбер 3–4 кузова — на 0,08…0,10 м дальше назад, чем в модели (рёбра стоят по фото кузова
  снизу, «1 в 1» по решению заказчика); рёбра не сдвигались. Палец кузова на z −0,66 приходится на 3-е ребро (z −0,63…−0,93) —
  ребро разрезано на ширину вилки (hd785_body_build.rib_cuts).
  ПОИСК В ИНТЕРНЕТЕ (15.12.2026): межпальцевого размера и монтажной длины цилиндра в открытых источниках Komatsu нет
  (komatsu.jp CEN00136-08, komatsu.com.au, kcsj.komatsu 202604).
ДЛИНЫ ДЕТАЛЕЙ (от оси верхнего пальца s = 0 вниз): торец гильзы sF = L − 0,29 — ход 1-й ступени до головки 1,048 м
  (≥ 1045 мм [М]); ход штока в ступени 1,091 м (≥ 1040 мм [М]); труба гильзы 1,15 м (рисунок 696: ≈ 1,20 м).
"""
import math
import os
import sys

import bpy  # noqa: F401  (bmesh доступен только после bpy)
import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import B  # noqa: E402

STEEL, RUBBER = 7850.0, 1150.0
TINY = 1e-4
FIG_L, FIG_R = "T3130-005001A", "T3130-005003A"
REL_L, REL_R = "T3130-005002A", "T3130-005004A"
TOP = (1.035, 2.58, -0.66)           # палец верхней проушины (кузов), |x| — см. заголовок «МЕСТО»
BOT = (1.2, 0.985, -0.32)            # палец проушины штока (рама), |x|

# радиусы (м): [М] и ОЦЕНКА (см. заголовок)
R_BORE1, R_BAR = 0.1075, 0.122       # гильза: расточка Ø215, наружный Ø244 (рисунок 696)
R_CB, R_FL = 0.1155, 0.155           # выточка под головку, фланец гильзы
R2_OUT, R2_IN = 0.100, 0.090         # цилиндр 2-й ступени: Ø200 / расточка Ø180
R_ROD, R_ROD_IN = 0.065, 0.045       # шток Ø130 [М], полый (рисунок 697: подвод масла через проушину), канал Ø90 — ОЦЕНКА
R_PIN, R_BUSH, R_EYE = 0.0406, 0.0425, 0.090   # втулка проушины: палец Ø79,8 с зазором 0,6 мм (предел по мануалу 1,0 мм)


def _basis(a):
    a = Vector(a).normalized()
    h = Vector((1, 0, 0)) if abs(a.x) < 0.9 else Vector((0, 1, 0))
    u = a.cross(h).normalized()
    return a, u, a.cross(u).normalized()


def _rev(bm, c, a, prof, seg=32):
    """Тело вращения: замкнутый контур [(r, s)] вокруг оси a через c (машинные координаты)."""
    a, e1, e2 = _basis(a)
    c = Vector(c)
    rings = []
    for r, s in prof:
        r = max(r, TINY)
        rings.append([bm.verts.new(Vector(B(*(c + a * s + (e1 * math.cos(2 * math.pi * k / seg) + e2 * math.sin(2 * math.pi * k / seg)) * r))))
                      for k in range(seg)])
    for i in range(len(rings)):
        A, Bq = rings[i], rings[(i + 1) % len(rings)]
        for k in range(seg):
            bm.faces.new((A[k], A[(k + 1) % seg], Bq[(k + 1) % seg], Bq[k]))


def _torus(bm, c, a, R, cs, seg=40):
    _rev(bm, c, a, [(R + cs * math.cos(2 * math.pi * i / 12), cs * math.sin(2 * math.pi * i / 12)) for i in range(12)], seg)


def _box(bm, c, ex, ey, ez):
    """Параллелепипед: центр c, полные векторы рёбер ex, ey, ez (машинные координаты)."""
    c = Vector(c)
    vs = [bm.verts.new(Vector(B(*(c + ex * (i - 0.5) + ey * (j - 0.5) + ez * (k - 0.5))))) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([vs[t] for t in f])


def _bolt(bm, base, d, dia, L, head=None):
    """Болт: головка от base наружу (вдоль d), стержень длиной L от base внутрь (−d)."""
    Rc = 1.5 * dia / math.sqrt(3)
    hh = head if head else 0.7 * dia
    _rev(bm, base, d, [(TINY, 0.0), (Rc, 0.0), (Rc, hh), (TINY, hh)], 6)
    _rev(bm, base, -d, [(TINY, 0.0), (dia / 2, 0.0), (dia / 2, L), (TINY, L)], 12)


def _emit(coll, M, name, bm, mat, rho, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    vol = abs(bm.calc_volume())
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(M[mat])
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    o["mass"] = float(vol * rho)
    return o


def build_hoist(coll, M):
    """Оба цилиндра с обвязкой; возвращает список объектов."""
    objs = []
    for sx in (1, -1):
        F = FIG_L if sx > 0 else FIG_R
        R = REL_L if sx > 0 else REL_R
        T = Vector((sx * TOP[0], TOP[1], TOP[2]))
        A = Vector((sx * BOT[0], BOT[1], BOT[2]))
        L = (A - T).length
        u = (A - T) / L                                    # ось сверху вниз (от проушины гильзы к проушине штока)
        X = Vector((1.0, 0.0, 0.0))
        e1 = (X - u * X.dot(u)).normalized()               # поперёк — почти по оси пальцев
        e2 = u.cross(e1).normalized()
        rear = e2 if e2.z < 0 else -e2                     # поперёк оси назад (−z); e1 — поперёк оси по пальцу (≈ x)
        tang = e1
        P = lambda s: T + u * s
        sF = L - 0.29                                      # торец гильзы (стык с головкой): ход 1-й ступени sF + 0,004 − 0,305 ≥ 1,045
        s2b = L - 0.17                                     # нижний торец цилиндра 2-й ступени
        out = []

        def part(label, pn, fig, build, mat="steel", rho=STEEL, smooth=True):
            bm = bmesh.new(); build(bm)
            out.append(_emit(coll, M, "%s@%s@%s" % (label, pn, fig), bm, mat, rho, smooth))

        def ann(label, pn, fig, ri, ro, s0, s1, mat="steel", rho=STEEL):
            part(label, pn, fig, lambda bm: _rev(bm, T, u, [(ri, s0), (ro, s0), (ro, s1), (ri, s1)], 40), mat, rho)

        # ---- 1 гильза (Cylinder No.1 707-18-21020): проушина на донышке, донышко, труба, выточка и фланец у головки
        def b1(bm):
            _rev(bm, T, X * sx, [(R_BUSH, -0.09), (R_EYE, -0.09), (R_EYE, 0.09), (R_BUSH, 0.09)], 40)          # проушина (ось пальца x)
            _box(bm, P(0.125), e1 * 0.14, rear * 0.12, u * 0.17)                                               # шейка проушины (между щёк вилки кузова)
            _rev(bm, T, u, [(TINY, 0.20), (R_BAR, 0.20), (R_BAR, sF - 0.03), (R_FL, sF - 0.03), (R_FL, sF), (R_CB, sF),
                            (R_CB, sF - 0.03), (R_BORE1, sF - 0.03), (R_BORE1, 0.23), (TINY, 0.23)], 48)
        part("cylinder_no1", "707-18-21020", F, b1, "yellow")
        # втулка проушины гильзы 14 и стопорные кольца 15 ×2 (в расточке проушины, по краям втулки)
        part("bushing", "569-63-22880", F, lambda bm: _rev(bm, T, X * sx, [(R_PIN, -0.085), (R_BUSH, -0.085), (R_BUSH, 0.085), (R_PIN, 0.085)], 32))
        for s0 in (-0.0885, 0.0855):
            part("ring_snap", "04071-00130", F, lambda bm, s0=s0: _rev(bm, T, X * sx, [(R_PIN + 0.0005, s0), (R_BUSH - 0.0001, s0), (R_BUSH - 0.0001, s0 + 0.003), (R_PIN + 0.0005, s0 + 0.003)], 32))
        # ---- 16 головка: хвостовик в выточке гильзы, пояс Ø310; 21 O-ring и 22 защитное кольцо — на хвостовике
        part("head", "707-27-21020", F, lambda bm: _rev(bm, T, u, [(0.108, sF - 0.025), (0.1095, sF - 0.025), (0.1095, sF), (R_FL, sF),
                                                                     (R_FL, sF + 0.0598), (0.108, sF + 0.0598)], 48), "yellow")
        part("oring", "07000-55220", F, lambda bm: _torus(bm, P(sF - 0.015), u, 0.1095 + 0.00285, 0.0028, 48), "rubber", RUBBER)
        ann("ring_backup", "07001-05220", F, 0.1096, 0.1154, sF - 0.0085, sF - 0.007, "rubber", RUBBER)
        # уплотнения головки по цилиндру 2-й ступени (зазор 0,1002…0,108)
        ann("bushing", "707-52-15920", F, 0.1002, 0.1078, sF + 0.004, sF + 0.029)
        ann("packing", "707-51-20730", F, 0.1002, 0.1078, sF + 0.031, sF + 0.041, "rubber", RUBBER)
        ann("seal_dust", "581-63-92670", F, 0.1002, 0.1078, sF + 0.043, sF + 0.051, "rubber", RUBBER)
        ann("ring_snap", "707-75-20040", F, 0.104, 0.1078, sF + 0.053, sF + 0.056)
        # 18 пластина, 23 болты M20×40 ×8 с шайбами 24 (снизу, через пластину и головку в фланец гильзы)
        ann("plate", "707-88-34620", F, 0.104, R_FL, sF + 0.06, sF + 0.072)
        for k in range(8):
            a = 2 * math.pi * (k + 0.5) / 8
            rad = e1 * math.cos(a) + rear * math.sin(a)
            base = P(sF + 0.072) + rad * 0.135
            part("washer", "01643-32060", F, lambda bm, base=base: _rev(bm, base, u, [(0.011, 0.0), (0.0195, 0.0), (0.0195, 0.0045), (0.011, 0.0045)], 20))
            part("bolt", "01011-82040", F, lambda bm, base=base: _bolt(bm, base + u * 0.0045, u, 0.020, 0.0445, 0.013))
        # ---- 2 цилиндр 2-й ступени (707-18-18031) с кольцами верхнего конца и уплотнениями нижнего (вокруг штока)
        ann("cylinder_no2", "707-18-18031", F, R2_IN, R2_OUT, 0.26, s2b, "chrome")
        ann("ring_wear", "581-63-22581", F, 0.1002, 0.1074, 0.27, 0.30, "rubber", RUBBER)
        ann("ring_snap", "561-63-22770", F, 0.1002, 0.106, 0.302, 0.305)
        part("screw", "01310-01216", F, lambda bm: _rev(bm, P(0.315) + rear * R2_IN, rear, [(TINY, 0.0), (0.006, 0.0), (0.006, 0.0095), (TINY, 0.0095)], 12))
        for lab, pn, s0, s1, mat in (("ring_snap", "07179-13136", -0.058, -0.055, "steel"), ("bushing", "707-52-11321", -0.054, -0.034, "steel"),
                                     ("packing", "707-51-13730", -0.033, -0.023, "rubber"), ("seal_dust", "707-56-13740", -0.022, -0.014, "rubber"),
                                     ("ring_snap", "07179-14146", -0.013, -0.010, "steel")):
            ann(lab, pn, F, R_ROD + 0.0002, R2_IN - 0.0005, s2b + s0, s2b + s1, mat, RUBBER if mat == "rubber" else STEEL)
        # ---- 10 шток с проушиной (полый шток — подвод масла через проушину), 27 поршень с кольцами
        def b10(bm):
            _rev(bm, T, u, [(R_ROD_IN, 0.26), (R_ROD, 0.26), (R_ROD, L - 0.085), (R_ROD_IN, L - 0.085)], 40)
            _box(bm, P(L - 0.095), e1 * 0.14, rear * 0.10, u * 0.04)
            _rev(bm, A, X * sx, [(R_BUSH, -0.08), (R_EYE, -0.08), (R_EYE, 0.08), (R_BUSH, 0.08)], 40)
        part("rod", "707-61-13080", F, b10, "chrome")
        part("bushing", "569-63-22880", F, lambda bm: _rev(bm, A, X * sx, [(R_PIN, -0.075), (R_BUSH, -0.075), (R_BUSH, 0.075), (R_PIN, 0.075)], 32))
        for s0 in (-0.0785, 0.0755):
            part("ring_snap", "04071-00130", F, lambda bm, s0=s0: _rev(bm, A, X * sx, [(R_PIN + 0.0005, s0), (R_BUSH - 0.0001, s0), (R_BUSH - 0.0001, s0 + 0.003), (R_PIN + 0.0005, s0 + 0.003)], 32))
        fwd = -rear
        part("fitting_grease", "07020-00900", F, lambda bm: _rev(bm, A + fwd * (R_EYE - 0.002), fwd, [(TINY, 0.0), (0.006, 0.0), (0.006, 0.025), (TINY, 0.025)], 12))
        ann("piston", "707-36-18661", F, 0.0705, 0.085, 0.26, 0.32)
        ann("ring_wear", "07155-01845", F, 0.0851, 0.0899, 0.262, 0.282, "rubber", RUBBER)
        ann("ring_piston", "707-44-18070", F, 0.0851, 0.0899, 0.284, 0.292, "rubber", RUBBER)
        part("oring", "07000-55130", F, lambda bm: _torus(bm, P(0.290), u, R_ROD + 0.00278, 0.0027, 40), "rubber", RUBBER)
        for s0 in (0.2840, 0.2945):
            ann("ring_backup", "707-35-31300", F, R_ROD + 0.0001, 0.0704, s0, s0 + 0.0015, "rubber", RUBBER)

        # ---- обвязка (рисунок 697/698): блок 1 на поясе головки сзади, порт штока — фланец 12 на проушине штока сзади
        sb = sF + 0.03
        c_blk = P(sb) + rear * (R_FL + 0.04)
        part("block", "561-61-83510", R, lambda bm: _box(bm, c_blk, u * 0.0598, tang * 0.10, rear * 0.08))
        part("oring", "07000-B3035", R, lambda bm: _torus(bm, P(sb) + rear * R_FL, rear, 0.0193, 0.0017, 24), "rubber", RUBBER)
        for du in (-0.018, 0.018):
            for dt in (-0.036, 0.036):
                base = c_blk + u * du + tang * dt + rear * 0.04
                part("washer", "01643-31032", R, lambda bm, base=base: _rev(bm, base, rear, [(0.0055, 0.0), (0.010, 0.0), (0.010, 0.003), (0.0055, 0.003)], 16))
                part("bolt", "01010-81080", R, lambda bm, base=base: _bolt(bm, base + rear * 0.003, rear, 0.010, 0.095))
        # пробка 5 с кольцом 6 — на боковой грани блока (+tang), пластина 7 с кольцом 8 — на противоположной (−tang)
        part("plug", "07040-11007", R, lambda bm: _rev(bm, c_blk + tang * 0.05, tang, [(TINY, 0.0), (0.012, 0.0), (0.012, 0.012), (TINY, 0.012)], 6))
        part("oring", "07002-61023", R, lambda bm: _torus(bm, c_blk + tang * 0.05, tang, 0.0062, 0.0011, 20), "rubber", RUBBER)
        part("plate", "569-95-91140", R, lambda bm: _box(bm, c_blk - tang * 0.056, u * 0.07, tang * 0.012, rear * 0.06))
        part("oring", "07000-B3038", R, lambda bm: _torus(bm, c_blk - tang * 0.05, tang, 0.020, 0.0017, 24), "rubber", RUBBER)
        # разъёмные фланцы 9 ×2 на наружной грани блока (порт шланга), болты 10 ×4 с шайбами 11
        for du in (-0.017, 0.017):
            cf = c_blk + rear * 0.0475 + u * du
            part("flange_split", "07371-31255", R, lambda bm, cf=cf: _box(bm, cf, u * 0.014, tang * 0.050, rear * 0.015))
            for dt in (-0.019, 0.019):
                base = cf + tang * dt + rear * 0.0075
                part("washer", "01643-51032", R, lambda bm, base=base: _rev(bm, base, rear, [(0.0055, 0.0), (0.0075, 0.0), (0.0075, 0.002), (0.0055, 0.002)], 16))
                part("bolt", "07372-21050", R, lambda bm, base=base: _bolt(bm, base + rear * 0.002, rear, 0.010, 0.040))
        # фланец 12 с кольцом 13 на проушине штока сзади, разъёмные фланцы 14 ×2, болты 15 ×4 с шайбами 16
        cr = A + rear * (R_EYE + 0.0065)
        part("flange", "21K-62-15313", R, lambda bm: _box(bm, cr, X * 0.07, u * 0.06, rear * 0.015))
        part("oring", "07000-B3030", R, lambda bm: _torus(bm, A + rear * (R_EYE - 0.0005), rear, 0.0165, 0.0016, 24), "rubber", RUBBER)
        up_ = u
        for dv in (-0.015, 0.015):
            cf = cr + rear * 0.0135 + up_ * dv
            part("flange_split", "07371-30638", R, lambda bm, cf=cf: _box(bm, cf, X * 0.05, up_ * 0.014, rear * 0.012))
            for dx in (-0.018, 0.018):
                base = cf + X * dx + rear * 0.006
                part("washer", "01643-30823", R, lambda bm, base=base: _rev(bm, base, rear, [(0.0045, 0.0), (0.0065, 0.0), (0.0065, 0.002), (0.0045, 0.002)], 16))
                part("bolt", "01010-80835", R, lambda bm, base=base: _bolt(bm, base + rear * 0.002, rear, 0.008, 0.030))
        m = sum(o["mass"] for o in out)
        print("ЦИЛИНДР ПОДЪЁМА %s: деталей %d, масса %.0f кг (мануал: 340 кг с одной стороны), пальцы через %.3f м"
              % ("L.H." if sx > 0 else "R.H.", len(out), m, L))
        objs += out
    return objs


def build_frame_bracket(coll, M, hc_frame=BOT):
    """Кронштейн нижней опоры цилиндра подъёма на лонжероне рамы и палец Ø80 (без номеров каталога).
    Кронштейн нижней опоры (без номера; в каталоге рамы J3100-118001/2 отдельной позицией нет — часть сварной рамы, форма — НЕТ
    ДАННЫХ, ОЦЕНКА). 15.12.2026: лонжерон поднят по линии кузова (низ у z −0,31 — y 1,77), прежний брусок (y 0,93…1,48) висел
    в 0,29 м под рамой. Теперь: передняя плита (z −0,160…−0,125, перед цилиндром — он при подъёме кузова уходит назад),
    приварена к наружной грани лонжерона (x 0,89) до y низ лонжерона + 0,25; от неё назад — две щеки вокруг проушины цилиндра
    (x 1,02…1,05 и 1,35…1,38; между ними проушина штока ширины 0,16 — цилиндр стоит гильзой вверх, рисунок 697), отверстия
    под палец. Палец Ø80 — мануал
    SRU05914-00 стр. 13 («опорный палец цилиндра 80»; было Ø180).
    16.12.2026: по каталогу рамы J3100-118001, деталь D — опора консольная: ОДНА щека (x 1,065…1,115) с расточкой Ø140 под
    бобышку 561-46-61390, проушина штока сидит на цапфе бобышки Ø81,2 и держится держателем 04080-08018 (hd785_frame.py).
    Наружная щека (x 1,35…1,38) и безномерной палец Ø80 удалены — в каталоге их нет.
    """
    import hd785_frame as HF
    from mlib import cyl
    from mathutils.geometry import convex_hull_2d as _ch2
    for sx in (-1, 1):
        _zp, _yp = hc_frame[2], hc_frame[1]
        _zf0, _zf1 = -0.160, -0.125
        _bm = bmesh.new()
        _x0, _x1 = sorted((sx * (HF.XO), sx * 1.115))
        # высоты — от оси пальца (было при пальце y 1,05: плита от 0,93, щёки 0,95…1,15)
        HF._prism_zy(_bm, [(_zf0, _yp - 0.12), (_zf1, _yp - 0.12), (_zf1, HF.RAIL_BOT(_zf1) + 0.25), (_zf0, HF.RAIL_BOT(_zf0) + 0.25)], _x0, _x1)
        _pts = [Vector((_zf1 - 0.035, _yp - 0.10)), Vector((_zf1 - 0.035, _yp + 0.10))]
        _pts += [Vector((_zp + 0.10 * math.cos(2 * math.pi * k / 32), _yp + 0.10 * math.sin(2 * math.pi * k / 32))) for k in range(32)]
        _hull = [(_pts[i].x, _pts[i].y) for i in _ch2(_pts)]
        if sum(_hull[i - 1][0] * _hull[i][1] - _hull[i][0] * _hull[i - 1][1] for i in range(len(_hull))) < 0: _hull = _hull[::-1]
        _hole = [(_zp + 0.070 * math.cos(-2 * math.pi * k / 40), _yp + 0.070 * math.sin(-2 * math.pi * k / 40)) for k in range(40)]
        for _ca, _cb in ((1.065, 1.115),):
            _xa, _xb = sorted((sx * _ca, sx * _cb))
            HF._prism_zy(_bm, _hull, _xa, _xb, [_hole])
        _me = bpy.data.meshes.new("frame_hoist_bracket"); _bm.to_mesh(_me); _bm.free()
        _o = bpy.data.objects.new("frame_hoist_bracket", _me); _o.data.materials.append(M['steel']); coll.objects.link(_o)


if __name__ == "__main__":
    from mlib import reset, std_mats, collection, write_parts, export_detail_glb, export_glb
    OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/hd785_hoist'
    os.makedirs(OUT, exist_ok=True)
    reset(); M = std_mats(); C = collection("hoist")
    objs = build_hoist(C, M)
    write_parts(objs, os.path.join(OUT, "hd785_hoist.glb.parts.json"))
    export_glb(C, os.path.join(OUT, "hd785_hoist.glb"))
    print("EXPORT OK", OUT, len(objs))
