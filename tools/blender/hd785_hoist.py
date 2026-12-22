# -*- coding: utf-8 -*-
"""Гидроцилиндры подъёма кузова HD785-7, каталог LinkOne:
  T3130-005001A Hoist Cylinder (L.H.) и T3130-005003A (R.H.) — сборка 707-09-00102, рисунок 696;
  обвязка T3130-005002A / 005004A (Related Parts 1/2 и 2/2) — рисунки 697 / 698.
Размеры — docs/measure/hoist_cylinder.md; ссылки «[т: …]» в комментариях указывают строку этой таблицы.

ИСТОЧНИКИ
  [Р] разрез мануала SRU05914-00 стр. 13, рис. A4H11308 (PDF стр. 261): 1,972 пкс/мм по Ø130 / 200 / 215; длина между пальцами
      в сложенном виде L0 = 1,530 м, все радиусы и осевые станции (таблица).
  [К] рис. 696 — порядок деталей (он же порядок разборки), рис. 697 — цилиндр на машине: гильза вверху (к кузову), проушина
      штока внизу (к раме); блок 1 — на поясе гильзы, фланец 12 — на грани лапы проушины штока; бобышки на гильзе.
  [М] мануал: ходы 1045 / 1040, Ø 215 / 180, шток Ø130, пальцы Ø80, масса 340 кг; моменты: болты 23 — 530 ± 78,5 Нм,
      поршень — 294 ± 29,4 Нм, винт 31 — 58,9…73,6 Нм.

МЕСТО (18.12.2026, по L0 из [Р]; было TOP (±1,035; 2,58; −0,66) — L0 1,639 по рисункам каталога, они не в масштабе).
  Нижний палец (рама) BOT — фото 2_left. Верхний палец TOP взят так, чтобы при BOT по фото длина в сложенном виде была 1,530,
  а при подъёме кузова на 48° (ось кузова (0; 2,709; −3,235)) — 1,530 + 2,085 (полный ход [М]).
  Получилось TOP (±1,035; 2,465; −0,673): по z совпадает с фото, по y — на 0,06…0,14 м ниже оценки по фото.

УСТРОЙСТВО (по [Р], детали — [К]). Ось s — от оси пальца штока (s = 0) к пальцу гильзы (s = L0).
  Шток 10 — сварной: кованая проушина (лапа с плоскими гранями, шейка Ø142), труба Ø130 с каналом Ø95, внутренняя трубка Ø34,5 × 4
  (номера нет, часть штока). На хвостовике Ø108 — поршень 27 (кольца 28, 30, уплотнение 29 и защитные кольца 26 ×2), винт 31
  стопорит резьбу поршня.
  Цилиндр 2-й ступени 2 — Ø200 / 180. Внизу грундбукса по штоку (стопоры 9 и 8, грязесъёмник 5, втулка 6, манжета 7), вверху
  бурт Ø207 с направляющим кольцом 3 и стопором 4.
  Гильза 1 — сварная: пояс Ø311 с расточкой под головку, труба Ø245 / 215, донышко с проушиной, прилив и бобышка под хомуты.
  Головка 16 сидит в расточке пояса (уплотнения по Ø200: 17, 20, 19, 25; по поясу: 21 и 22). Её прижимает плита 18:
  8 болтов 23 M20×40 с шайбами 24 вкручены в торец пояса.
  ОЦЕНКА: на разрезе линии на s 157 и 244 доходят до наружного Ø, но при болтах длиной 40 мм головку можно закрепить только так.
  Масло: фланец 12 → канал в лапе проушины → трубка в штоке → полость над поршнем (подъём). Блок 1 → отверстие в поясе →
  кольцевая полость между гильзой и ступенью 2 (опускание).

Цилиндр показан сложенным (кузов опущен). Пальцы — по машинной оси x, цилиндр наклонён к ней на 6,2°.
  РАСХОЖДЕНИЕ (ОЦЕНКА): расточки проушин сделаны по оси пальца. На машине перекос, вероятно, выбирает зазор во втулке.
Отдельный запуск: python tools/blender/hd785_hoist.py -- <папка_вывода>.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector, Matrix  # noqa: E402
from mlib import B  # noqa: E402
import mlib as ML  # noqa: E402
import hd785_sdf as SD  # noqa: E402
import hd785_frame_dims as FD  # noqa: E402  стыки рамы v3
import hd785_fastener as HF  # noqa: E402
import hd785_fastener_fix as HFX  # noqa: E402

STEEL, RUBBER, BRONZE, PTFE = 7850.0, 1150.0, 8800.0, 1400.0
FIG = {1: "T3130-005001A", -1: "T3130-005003A"}
REL = {1: "T3130-005002A", -1: "T3130-005004A"}
BOT = FD.HOIST_BOT       # рама v3: (1,03; 0,985; −0,29), было (1,20; 0,985; −0,32)
#              # палец проушины штока (рама) [т: место — нижний палец]
TOP = (FD.HOIST_TOP_X, 2.465, -0.673)         # палец проушины гильзы (кузов, опущен) [т: место — верхний палец]
L0 = 1.530                           # [т: ось пальца гильзы]
STROKE = (1.045, 1.040)              # [М] ходы 1-й и 2-й ступеней

# ---- радиусы, м [т: Радиусы]
R1_O, R1_I = 0.1225, 0.1075          # гильза 1: Ø245 / 215
R2_O, R2_I = 0.100, 0.090            # ступень 2: Ø200 / 180
R2_COL = 0.1035                      # бурт ступени 2: Ø207 (ОЦЕНКА)
RR_O, RR_I = 0.065, 0.0475           # шток: Ø130, канал Ø95
RT_O, RT_I = 0.01725, 0.01325        # трубка в штоке: Ø34,5 × 4
R_COL = 0.1555                       # пояс гильзы, плита 18: Ø311
R_CB = 0.1167                        # расточка пояса под головку 16 (ОЦЕНКА: Ø233 по линии y 240 разреза)
R_EYE = 0.100                        # проушины R100
R_BU_I, R_BU_O = 0.0407, 0.065       # втулки 11 / 14 — сферические подшипники: отверстие Ø80 + зазор 0,2 / наружный Ø130 [т: Подшипники]
R_SN = 0.0670                        # канавка стопорного кольца 12 / 15 (04071-00130 — кольцо в отверстие Ø130: канавка Ø134)
BRG_RS, BRG_B, BRG_C = 0.060, 0.035, 0.027   # сфера Ø120, полуширины внутреннего (70) и наружного (54) колец — ОЦЕНКА по серии GEG80
SN_S = BRG_C + 0.0021                # середина стопорного кольца (толщина 4 мм) от середины подшипника
R_PIS, R_TAIL = 0.0875, 0.054        # поршень Ø175, хвостовик штока Ø108
R_NECK, V_LUG = 0.071, 0.104         # шейка проушины штока Ø142; грани лапы — r 104 от оси
HW_ROD, HW_BAR = 0.070, 0.090        # полуширина проушин вдоль пальца (ОЦЕНКА, [т: Ширина проушин]); проушина штока 0,14 (было 0,16):
                                     # зазор 15 мм до щеки и держателя на перекос 3,6° сферы за ход
SDF_GAP = 0.0004                     # припуск расточек в сетках поля (шаг 1,2…1,5 мм — грани заходят внутрь на ≤ 0,3 мм)

# ---- станции по оси, м [т: Станции]
S_LUG = 0.108                        # конец лапы проушины штока
S_NECK = 0.136                       # стык штока с проушиной; торец пояса
S_CB = 0.245                         # дно расточки пояса (внутренний торец головки 16)
S_COLW = 0.293                       # шов пояса с трубой
S_BOT = 1.405                        # дно гильзы (внутренний торец донышка)
S2_0, S2_COL, S2_1 = 0.150, 1.330, 1.404      # ступень 2: нижний торец, начало бурта, верхний торец
SP0, SP_SH, SP1 = 1.3035, 1.322, 1.4030       # поршень: низ, уступ штока, верх
S_TUBE1 = 1.396                      # конец трубки в штоке


# ------------------------------ сетки ------------------------------
def _frame(a, u):
    """Правая тройка: столбцы (u, v, a), v = a × u (левая тройка выворачивает тела, см. ошибку карданов)."""
    a = Vector(a).normalized()
    u = (Vector(u) - a * a.dot(Vector(u))).normalized()
    v = a.cross(u)
    M = Matrix.Identity(4)
    for i in range(3):
        M[i][0], M[i][1], M[i][2] = u[i], v[i], a[i]
    return M


def _lathe(bm, prof, n=96, T=None, mi=0):
    """Тело вращения вокруг оси z матрицы T (локально): prof = [(r, s)…] замкнутый контур."""
    T = T or Matrix.Identity(4)
    rings = []
    for r, s in prof:
        if r < 1e-9:
            rings.append([bm.verts.new(T @ Vector((0.0, 0.0, s)))])
        else:
            rings.append([bm.verts.new(T @ Vector((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), s)))
                          for i in range(n)])
    m = len(rings)
    for k in range(m):
        A, B_ = rings[k], rings[(k + 1) % m]
        if len(A) == 1 and len(B_) == 1:
            continue
        for i in range(n):
            j = (i + 1) % n
            if len(A) == 1:
                f = bm.faces.new((A[0], B_[j], B_[i]))
            elif len(B_) == 1:
                f = bm.faces.new((A[i], A[j], B_[0]))
            else:
                f = bm.faces.new((A[i], A[j], B_[j], B_[i]))
            f.material_index = mi
    return bm


def _ax(base, a, ref=None):
    """Матрица: ось z → a, начало → base (локальные координаты цилиндра)."""
    a = Vector(a).normalized()
    ref = Vector(ref) if ref is not None else (Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0)))
    u = a.cross(ref).normalized()
    return Matrix.Translation(Vector(base)) @ _frame(a, u)


def _sph_bearing(base, a, n=96):
    """Втулка 569-63-22880 — сферический подшипник скольжения (ОЦЕНКА по серии GEG80: Ø80 × Ø130, B 70, C 54, сфера Ø120):
    наружное кольцо в расточке проушины (держат два кольца 04071-00130), внутреннее со сферой — на пальце. Сфера даёт
    перекос оси цилиндра поперёк пальца: наклон оси к x меняется с 6,2° до 2,6° за ход (пальцы рамы и кузова параллельны x)."""
    T = _ax(base, a)
    k = 24
    sph = lambda R, h: [(math.sqrt(R * R - z * z), z) for z in np.linspace(h, -h, k)]
    C, ch = BRG_C, 0.0008
    outer = [(math.sqrt((BRG_RS + 0.0002) ** 2 - C * C), -C), (R_BU_O - 0.0002 - ch, -C), (R_BU_O - 0.0002, -C + ch),
             (R_BU_O - 0.0002, C - ch), (R_BU_O - 0.0002 - ch, C)] + sph(BRG_RS + 0.0002, C)[:-1]
    bm = bmesh.new(); _lathe(bm, outer, n, T)
    Bh = BRG_B
    inner = [(R_BU_I + ch, -Bh), (math.sqrt((BRG_RS - 0.0002) ** 2 - Bh * Bh), -Bh)] + sph(BRG_RS - 0.0002, Bh)[::-1][1:-1] + \
            [(math.sqrt((BRG_RS - 0.0002) ** 2 - Bh * Bh), Bh), (R_BU_I + ch, Bh), (R_BU_I, Bh - ch), (R_BU_I, -Bh + ch)]
    bi = bmesh.new(); _lathe(bi, inner, n, T)
    _merge(bm, bi)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def _grease_angle(base, ay, ah):
    """Маслёнка 07020-00900 угловая 90° (на разрезе A4H11308 — колено с головкой вбок). Размеры по DIN 71412 C M10×1 — ОЦЕНКА:
    резьба M10×1 на 12,5 мм в отверстие лапы, шестигранник S11 × 7, колено: стойка Ø9 до 15,5 мм, вылет головки 13 мм вдоль ah;
    головка — шейка Ø5,2 и шар Ø6,5 (под наконечник шприца); внутри канал Ø2,5 по стойке и вылету, в головке — шарик Ø3,2
    обратного клапана и пружина. Одна деталь каталога (поз. 13)."""
    ay = Vector(ay).normalized(); ah = Vector(ah).normalized()
    bm = bmesh.new()
    HFX.stud(bm, base - ay * 0.0125, ay, 0.010, 0.0125)
    _cut(bm, [_cylbm(base - ay * 0.014, ay, 0.00125, 0.0, 0.016, 16)])       # канал Ø2,5 сквозь резьбовую часть
    # корпус (поле расстояний): шестигранник, стойка, колено, вылет, шейка, шар; минус каналы и камера клапана
    T = Matrix.Translation(base) @ _frame(ay, ah)          # локально: z = ay (вверх от грани), x = ah (вылет)
    st = 0.00022
    g = SD.Grid((0, 0, 0), np.eye(3), (-0.0075, -0.0075, -0.0002), (0.0245, 0.0075, 0.0205), st)
    P = g.P
    rh = 0.0055 / math.cos(math.pi / 6)
    hexd = np.max(np.stack([np.abs(P[:, 0] * math.cos(k * math.pi / 3) + P[:, 1] * math.sin(k * math.pi / 3)) for k in range(3)]), 0) - 0.0055
    hexf = np.maximum(np.maximum(hexd, -P[:, 2]), P[:, 2] - 0.007)
    hexf = np.maximum(hexf, np.hypot(P[:, 0], P[:, 1]) - 0.95 * rh)          # фаска углов шестигранника
    stem = SD.cyl(P, (0, 0, 0), 2, 0.0045, 0.0065, 0.0155, 0.0008)
    elbow = np.linalg.norm(P - np.array([0.0, 0.0, 0.0155]), axis=1) - 0.0045
    arm = SD.cyl(P, (0, 0, 0.0155), 0, 0.004, 0.0, 0.0100, 0.0006)
    neck = SD.cyl(P, (0, 0, 0.0155), 0, 0.0026, 0.0095, 0.0140, 0.0)
    ball = np.linalg.norm(P - np.array([0.0160, 0.0, 0.0155]), axis=1) - 0.00325
    F = np.minimum(np.minimum(hexf, SD.smin(stem, elbow, 0.001)), SD.smin(arm, elbow, 0.001))
    F = np.minimum(F, SD.smin(neck, ball, 0.0008)); F = SD.smin(F, neck, 0.0008)
    F = np.maximum(F, -SD.cyl(P, (0, 0, 0), 2, 0.00125, -0.01, 0.0155))                 # канал по стойке
    F = np.maximum(F, -SD.cyl(P, (0, 0, 0.0155), 0, 0.00125, 0.0, 0.0125))               # канал по вылету
    F = np.maximum(F, -SD.cyl(P, (0, 0, 0.0155), 0, 0.00185, 0.0125, 0.0178))            # камера клапана Ø3,7
    F = np.maximum(F, -SD.cyl(P, (0, 0, 0.0155), 0, 0.00100, 0.0170, 0.0200))            # выход в головке Ø2,0 (седло шарика)
    bb = g.mesh(F); bmesh.ops.transform(bb, matrix=T, verts=bb.verts[:])
    bmesh.ops.recalc_face_normals(bb, faces=bb.faces[:]); _merge(bm, bb)
    # шарик клапана Ø3,2 прижат к седлу Ø2,0 и пружина (3 витка проволоки Ø0,3, x 12,6…15,5 мм) под ним
    sb = bmesh.new(); bmesh.ops.create_uvsphere(sb, u_segments=16, v_segments=10, radius=0.0016)
    bmesh.ops.translate(sb, vec=T @ Vector((0.0165, 0, 0.0155)), verts=sb.verts[:]); _merge(bm, sb)
    sp = bmesh.new(); m = 10; turns = 3; R = 0.0014; rw = 0.00015; n = turns * 24
    rings = []
    for i in range(n + 1):
        th = 2 * math.pi * i / 24; x = 0.0128 + 0.0027 * i / n
        c = Vector((x, R * math.cos(th), 0.0155 + R * math.sin(th)))
        t = Vector((0.0027 / n, -R * math.sin(th) * 2 * math.pi / 24, R * math.cos(th) * 2 * math.pi / 24)).normalized()
        nn = (c - Vector((x, 0, 0.0155))).normalized(); bb_ = t.cross(nn)
        rings.append([sp.verts.new(T @ (c + (nn * math.cos(2 * math.pi * k / m) + bb_ * math.sin(2 * math.pi * k / m)) * rw)) for k in range(m)])
    for i in range(n):
        for k in range(m):
            sp.faces.new((rings[i][k], rings[i][(k + 1) % m], rings[i + 1][(k + 1) % m], rings[i + 1][k]))
    sp.faces.new(rings[0][::-1]); sp.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(sp, faces=sp.faces[:]); _merge(bm, sp)
    return bm


def _ring(bm, base, a, ri, ro, s0, s1, n=96, ch=0.0004, mi=0):
    c = min(ch, 0.25 * (ro - ri), 0.25 * (s1 - s0))
    return _lathe(bm, [(ri, s0 + c), (ri + c, s0), (ro - c, s0), (ro, s0 + c), (ro, s1 - c), (ro - c, s1), (ri + c, s1), (ri, s1 - c)],
                  n, _ax(base, a), mi)


def _torus(bm, base, a, R, r, n=96, m=16, mi=0):
    return _lathe(bm, [(R + r * math.cos(2 * math.pi * k / m), r * math.sin(2 * math.pi * k / m)) for k in range(m)], n, _ax(base, a), mi)


def _cylbm(base, a, r, s0, s1, n=32):
    bm = bmesh.new()
    _lathe(bm, [(0, s0), (r, s0), (r, s1), (0, s1)], n, _ax(base, a))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def _merge(dst, src):
    me = bpy.data.meshes.new("tmp_merge")
    src.to_mesh(me); dst.from_mesh(me)
    bpy.data.meshes.remove(me); src.free()
    return dst


def _cut(bm, cutters):
    """Вычесть набор непересекающихся тел (точная булева разность)."""
    cb = bmesh.new()
    for c in cutters:
        _merge(cb, c)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    SD.bool_bm(bm, cb, 'DIFFERENCE')
    cb.free()
    return bm


def _vol(bm):
    return abs(bm.calc_volume(signed=False))


def _emit(coll, T, bm, tag, pn, fig, rho, mats, smooth=40.0, note=None):
    """bm (локальные координаты цилиндра) → объект «tag@pn@fig» с массой; mats — материалы по material_index."""
    bm.transform(T)
    loose = [v for v in bm.verts if not v.link_faces]     # HF.bolt при резьбе на всю длину оставляет кольцо без граней
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mass = _vol(bm) * rho
    o = ML._mesh_obj("%s@%s@%s" % (tag, pn, fig), bm)
    ML._finish(o, coll, mats[0], 0.0, smooth_angle=smooth)
    for m in mats[1:]:
        o.data.materials.append(m)
    o.name = "%s@%s@%s" % (tag, pn, fig)
    o["mass"] = float(mass)
    o["pn"] = pn
    if note:
        o["note"] = note
    return o


# ------------------------------ поле расстояний ------------------------------
def _cyl_ax(P, c, a, R, h0, h1, r=0.0):
    """Цилиндр с осью a (единичный, локальные координаты) через c, высота h0…h1 вдоль a, кромки r."""
    d = P - np.asarray(c)
    h = d @ np.asarray(a)
    rad = np.linalg.norm(d - h[:, None] * np.asarray(a)[None, :], axis=1)
    hm, hh = 0.5 * (h0 + h1), 0.5 * (h1 - h0)
    w = np.stack([rad - (R - r), np.abs(h - hm) - (hh - r)], 1)
    return np.minimum(np.maximum(w[:, 0], w[:, 1]), 0) + np.linalg.norm(np.maximum(w, 0), axis=1) - r


def _seg(P, A, Bp, r):
    return SD.capsule(P, np.asarray(A), np.asarray(Bp), r)


# ------------------------------ шток 10 ------------------------------
def _rod_eye(p, ry):
    """Кованая проушина штока (локально; ry — знак стороны «назад» по v): лапа с плоскими гранями |v| ≤ 0,104 и |q| ≤ 0,08,
    шейка Ø142 до торца s 0,136; расточка втулки, канавки стопоров, канал подвода от грани (фланец 12) к трубке, канал смазки,
    4 резьбовых отверстия M8 под болты 15 — всё вычитанием в поле."""
    st = 0.0012
    g = SD.Grid((0, 0, 0), np.eye(3), (-0.095, -0.112, -0.105), (0.095, 0.112, S_NECK + 0.004), st)
    P = g.P.copy()
    P[:, 1] *= ry                                   # +v — сторона фланца 12 («назад»)
    pv = np.asarray(p)
    q = P @ pv
    Q = np.stack([q, P[:, 1], P[:, 2]], 1)          # (q — вдоль пальца, v, s): грани лапы параллельны торцам проушины
    eye = _cyl_ax(P, (0, 0, 0), pv, R_EYE, -HW_ROD, HW_ROD, 0.005)
    lug = SD.box(Q, (0, 0, S_LUG / 2), (HW_ROD, V_LUG, S_LUG / 2), 0.006)
    neck = SD.cyl(P, (0, 0, 0), 2, R_NECK, 0.080, S_NECK + 0.01, 0.002)
    F = SD.smin(eye, lug, 0.010)
    F = SD.smin(F, neck, 0.022)
    F = np.maximum(F, P[:, 2] - S_NECK)                                       # торец под шов с трубой
    # плоскость щеки кронштейна рамы (|x| ≤ 1,115): ось наклонена внутрь на 6,2°, галтель лапы с шейкой выходила за грань проушины
    # к щеке на 3 мм (2,2 см³) — срез по грани проушины вдоль x до s 0,12 (верх щеки — R 0,092 от пальца), дальше уклон до s 0,15
    sx = -1 if pv[2] > 0 else 1                       # X·a = −0,108·sx
    F = np.maximum(F, -sx * q - (HW_ROD + 0.001 + np.clip((P[:, 2] - 0.12) / 0.03, 0, 1) * 0.12))
    # расточка втулки и канавки стопорных колец 12
    F = np.maximum(F, -_cyl_ax(P, (0, 0, 0), pv, R_BU_O + SDF_GAP, -0.2, 0.2))      # зазор: сетка поля гранёная
    for sg in (1, -1):
        F = np.maximum(F, -_cyl_ax(P, (0, 0, 0), pv, R_SN + SDF_GAP, sg * SN_S - 0.0023, sg * SN_S + 0.0023))
        F = SD.smax(F, -_cyl_ax(P, (0, 0, 0), pv, R_BU_O + 0.002, sg * HW_ROD - 0.002, sg * HW_ROD + 0.01), 0.001)  # фаска входа
    # подвод: порт Ø16 соосно фланцу 12 (прямой, глубина 18 мм от грани, центр s 0,058), от дна порта — сверление Ø16 под 20° к оси
    # (разрез A4H11308: сверление выходит к грани под ≈20°, вершина осевого сверления на s ≈ 0,078), осевое отверстие Ø26,5 до трубки.
    # 18.12.2026 (IMG_2436 «почему криво»): было одно сверление под 28° прямо от грани — отверстие под фланцем входило косо
    _pd = V_LUG - 0.018
    F = np.maximum(F, -SD.cyl(P, (0, 0, 0.058), 1, 0.008 + SDF_GAP, _pd, V_LUG + 0.02))
    F = np.maximum(F, -_seg(P, (0, _pd, 0.058), (0, 0.004, 0.058 + (_pd - 0.004) * math.tan(math.radians(20))), 0.008))
    F = np.maximum(F, -SD.cyl(P, (0, 0, 0), 2, RT_I, 0.080, S_NECK + 0.01))
    # смазка: резьба M10 маслёнки 13 и канал Ø6 к втулке (s 0,012)
    F = np.maximum(F, -SD.cyl(P, (0, 0, 0.012), 1, 0.0050 + SDF_GAP, V_LUG - 0.013, V_LUG + 0.02))
    # цековка под шестигранник маслёнки: галтель проушины с лапой выпирает над гранью на 1…2 мм (маслёнка была «в металле», 34 мм³)
    F = np.maximum(F, -SD.cyl(P, (0, 0, 0.012), 1, 0.0105, V_LUG - 0.0003, V_LUG + 0.03))
    F = np.maximum(F, -SD.cyl(P, (0, 0, 0.012), 1, 0.003, 0.03, V_LUG))
    # резьбовые отверстия M8 болтов 15 (схема SAE 1/2" код 61: 38,1 × 17,5 — ОЦЕНКА по M8)
    for dq in (-0.01905, 0.01905):
        for ds in (-0.00875, 0.00875):
            c = pv * dq + np.array([0.0, 0.0, 0.058 + ds])
            F = np.maximum(F, -SD.cyl(P, c, 1, 0.0040 + 0.0007, V_LUG - 0.019, V_LUG + 0.02))   # огранка шага 1,2 мм: болт задевал (11 мм³)
    bm = g.mesh(F)                               # поле считалось в (u, ry·v, s): сетка уже на нужной стороне
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def _rod_tube(ry):
    bm = bmesh.new()
    _lathe(bm, [(RR_I, S_NECK), (RR_O, S_NECK), (RR_O, SP_SH - 0.002), (RR_O - 0.002, SP_SH), (R_TAIL, SP_SH),
                (R_TAIL, SP1 - 0.002), (R_TAIL - 0.002, SP1), (0.032, SP1), (0.030, SP1 - 0.002), (0.030, 1.300), (RR_I, 1.280)], 128)
    _lathe(bm, [(RT_I, S_NECK), (RT_O, S_NECK), (RT_O, S_TUBE1), (RT_I, S_TUBE1)], 48)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    a = math.radians(45)
    c = Vector((R_TAIL * math.cos(a), R_TAIL * math.sin(a), 0))
    return _cut(bm, [_cylbm(c, (0, 0, 1), 0.0061, 1.386, SP1 + 0.01, 24)])   # половина отверстия винта 31


def _ring_bead(bm, R, s, leg, mi=0, T=None):
    T = T or Matrix.Identity(4)
    n = max(64, int(2 * math.pi * R / 0.004))
    pts = [T @ Vector((R * math.cos(2 * math.pi * k / n), R * math.sin(2 * math.pi * k / n), s)) for k in range(n + 1)]
    b = SD.bead(bmesh.new(), pts, leg)
    for f in b.faces:
        f.material_index = mi
    return _merge(bm, b)


# ------------------------------ гильза 1 ------------------------------
def _barrel_end(p):
    """Донышко гильзы с проушиной (поковка): диск Ø245 от s 1,405, лапа |q| ≤ 0,09 и |v| ≤ 0,10, проушина R100 на s L0;
    галтели R 30 к донышку; расточка втулки 14 и канавки стопоров 15 — в поле."""
    st = 0.0015
    g = SD.Grid((0, 0, 0), np.eye(3), (-0.13, -0.13, S_BOT - 0.003), (0.13, 0.13, L0 + R_EYE + 0.004), st)
    P = g.P
    pv = np.asarray(p)
    q = P @ pv
    Q = np.stack([q, P[:, 1], P[:, 2]], 1)
    c = np.array([0, 0, L0])
    cap = SD.cyl(P, (0, 0, 0), 2, R1_O, S_BOT, S_BOT + 0.042, 0.005)
    lug = SD.box(Q, (0, 0, (S_BOT + 0.03 + L0) / 2), (HW_BAR, R_EYE, (L0 - S_BOT - 0.03) / 2), 0.006)
    eye = _cyl_ax(P, c, pv, R_EYE, -HW_BAR, HW_BAR, 0.005)
    F = SD.smin(SD.smin(lug, eye, 0.004), cap, 0.030)
    F = np.maximum(F, S_BOT - P[:, 2])
    F = np.maximum(F, -_cyl_ax(P, c, pv, R_BU_O + SDF_GAP, -0.2, 0.2))
    for sg in (1, -1):
        F = np.maximum(F, -_cyl_ax(P, c, pv, R_SN + SDF_GAP, sg * SN_S - 0.0023, sg * SN_S + 0.0023))
        F = SD.smax(F, -_cyl_ax(P, c, pv, R_BU_O + 0.002, sg * HW_BAR - 0.002, sg * HW_BAR + 0.01), 0.001)
    bm = g.mesh(F)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def _boss_lug(ry):
    """Прилив под хомут на трубе гильзы (рис. 697, [т: прилив]): брусок 31 × 40 мм, верх r 0,155, резьба M12."""
    st = 0.0008
    s0, s1 = 0.763, 0.794
    g = SD.Grid((0, 0, 0), np.eye(3), (-0.024, 0.112, s0 - 0.003), (0.024, 0.158, s1 + 0.003), st)
    P = g.P
    F = SD.box(P, (0, 0.1365, (s0 + s1) / 2), (0.020, 0.0185, (s1 - s0) / 2), 0.004)
    F = np.maximum(F, -(np.hypot(P[:, 0], P[:, 1]) - R1_I - 0.004))                  # не входит в расточку
    F = np.maximum(F, -SD.cyl(P, (0, 0, (s0 + s1) / 2), 1, 0.0061, 0.135, 0.16))     # M12 под хомут
    bm = g.mesh(F)
    if ry < 0:
        for v in bm.verts:
            v.co.y *= -1
            v.co.x *= -1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def _collar(fs):
    """Пояс гильзы (часть гильзы 1): расточка под головку, 8 резьбовых M20 под болты 23, площадка блока 1 спереди (fs),
    4 резьбовых M10 и канал Ø20 в полость гильзы."""
    bm = bmesh.new()
    _lathe(bm, [(R1_I, S_CB), (R_CB, S_CB), (R_CB, S_NECK + 0.001), (R_CB + 0.001, S_NECK), (R_COL - 0.002, S_NECK),
                (R_COL, S_NECK + 0.002), (R_COL, S_COLW - 0.002), (R_COL - 0.002, S_COLW), (R1_I, S_COLW)], 160)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    box = bmesh.new()
    bmesh.ops.create_cube(box, size=1.0)
    bmesh.ops.scale(box, vec=(0.12, 0.03, 0.06), verts=box.verts)
    bmesh.ops.translate(box, vec=(0, fs * (0.150 + 0.015), 0.2745 + 0.0005), verts=box.verts)
    _cut(bm, [box])
    cut = []
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        cut.append(_cylbm((0.135 * math.cos(a), 0.135 * math.sin(a), 0), (0, 0, 1), 0.0101, S_NECK - 0.002, 0.170, 24))
    for du in (-0.042, 0.042):
        for ds in (-0.014, 0.014):
            cut.append(_cylbm((du, 0, 0.271 + ds), (0, fs, 0), 0.0051, 0.128, 0.152, 16))
    cut.append(_cylbm((0, 0, 0.271), (0, fs, 0), 0.010, R1_I - 0.003, 0.152, 32))
    return _cut(bm, cut)


# ------------------------------ обвязка (рис. 697) ------------------------------
def _block(fs, uo):
    """Блок 1 561-61-83510 (ОЦЕНКА размеров: 110 × 50 × 65 мм): снизу — порт к поясу с канавкой кольца 2, сверху — порт
    фланца-плиты 7 (SAE 3/4" код 61, 4 × M10), сбоку (наружу, uo) — пробка 5, 4 отверстия болтов 3."""
    st = 0.0006
    v0, v1, s0, s1 = 0.150, 0.215, 0.246, 0.296
    ylo, yhi = (v0 - 0.002, v1 + 0.002) if fs > 0 else (-v1 - 0.002, -v0 + 0.002)
    g = SD.Grid((0, 0, 0), np.eye(3), (-0.057, ylo, s0 - 0.002), (0.057, yhi, s1 + 0.002), st)
    P = g.P.copy()
    P[:, 0] *= uo                                # поле — в (uo·u, fs·v, s): пробка наружу, верх блока от пояса
    P[:, 1] *= fs
    sc = 0.271
    F = SD.box(P, (0, (v0 + v1) / 2, sc), (0.055, (v1 - v0) / 2, (s1 - s0) / 2), 0.002)
    F = np.maximum(F, -SD.cyl(P, (0, 0, sc), 1, 0.010, v0 - 0.01, v1 + 0.01))                     # сквозной канал
    F = np.maximum(F, -SD.cyl(P, (0, 0.1825, sc), 0, 0.006, 0.0, 0.06))                            # к пробке
    F = np.maximum(F, -SD.cyl(P, (0, 0.1825, sc), 0, 0.0082, 0.055 - 0.014, 0.07))                # резьба пробки M16
    F = np.maximum(F, -SD.cyl(P, (0, 0.1825, sc), 0, 0.0105, 0.055 - 0.0025, 0.07))               # гнездо кольца 6
    rr = np.hypot(P[:, 0], P[:, 2] - sc)                                                           # канавка кольца 2
    F = np.maximum(F, -np.maximum(np.maximum(rr - 0.0209, 0.0171 - rr), P[:, 1] - (v0 + 0.0036)))
    for du in (-0.042, 0.042):
        for ds in (-0.014, 0.014):
            F = np.maximum(F, -SD.cyl(P, (du, 0, sc + ds), 1, 0.0055, v0 - 0.01, v1 + 0.01))
    for du in (-0.0238, 0.0238):
        for ds in (-0.0111, 0.0111):
            F = np.maximum(F, -SD.cyl(P, (du, 0, sc + ds), 1, 0.0050 + 0.0002, v1 - 0.028, v1 + 0.01))
    bm = g.mesh(F)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def _flange_head(r_disc, t_disc, r_hub, h_hub, r_bore, oring_r, oring_cs):
    """Фланцевая головка (SAE код 61): диск, ступица, отверстие (r_bore = 0 — глухая), канавка кольца в опорном торце."""
    bm = bmesh.new()
    gi, go = oring_r - oring_cs * 0.55, oring_r + oring_cs * 0.55
    d = oring_cs                                 # кольцо сечением 0,98·d лежит в канавке целиком
    prof = [(r_bore, 0.0), (gi, 0.0), (gi, d), (go, d), (go, 0.0), (r_disc - 0.0005, 0.0), (r_disc, 0.0005), (r_disc, t_disc),
            (r_hub, t_disc), (r_hub, h_hub - 0.0008), (r_hub - 0.0008, h_hub), (r_bore, h_hub)]
    _lathe(bm, prof, 64)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def _split_half(L, W, H, r_disc, t_disc, r_hub, pts, rb):
    """Половина разъёмного фланца: брусок L × W (от оси разъёма) высотой H, выемки под диск и ступицу, 2 отверстия."""
    st = 0.0005
    # узлы сетки сдвинуты на доли шага: грани бруска не совпадают с узлами (иначе вырожденные треугольники — 12…30 незамкнутых рёбер)
    g = SD.Grid((0, 0, 0), np.eye(3), (-L / 2 - 0.00017, -0.00013, -0.00011), (L / 2, W, H), st)
    P = g.P
    # низ на 0,3 мм выше плоскости прилегания: грань блока из поля гранёная (7,5 мм³ касания)
    F = SD.box(P, (0, W / 2 + 0.00025, H / 2 + 0.00015), (L / 2, W / 2 - 0.00025, H / 2 - 0.00015), 0.0015)
    rad = np.hypot(P[:, 0], P[:, 1])
    F = np.maximum(F, -np.maximum(rad - r_disc - 0.0003, P[:, 2] - t_disc - 0.0002))
    F = np.maximum(F, r_hub + 0.0004 - rad)                       # выемка под ступицу
    for x, y in pts:
        F = np.maximum(F, -SD.cyl(P, (x, y, 0), 2, rb, -0.01, H + 0.01))
    bm = g.mesh(F)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


# ------------------------------ сборка одной стороны ------------------------------
def build_side(coll, M, sx, verbose=True):
    F_ = FIG[sx]
    R_ = REL[sx]
    X = Vector((1, 0, 0))
    b = Vector((sx * BOT[0], BOT[1], BOT[2]))
    t = Vector((sx * TOP[0], TOP[1], TOP[2]))
    a = (t - b).normalized()
    L = (t - b).length
    Tm = _frame(a, X)                                         # машинные оси: u ≈ x, v = a × u, s = a
    u_m, v_m = Vector(Tm.col[0][:3]), Vector(Tm.col[1][:3])
    Bm = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # машина → Blender: (x, −z, y)
    T = Bm @ Matrix.Translation(b) @ Tm
    p = (X.dot(u_m), X.dot(v_m), X.dot(a))                   # ось пальца в локальных координатах
    ry = 1 if v_m.dot(Vector((0, 0, -1))) > 0 else -1         # +ry·v — назад (фланец 12, приливы)
    fs = -ry                                                  # вперёд — блок 1
    uo = sx                                                   # наружу от машины по u
    Y, R, Ch, Bz, Pn = M["yellow"], M["rubber"], M["chrome"], M["bronze"], M["steel"]
    out = []

    def put(bm, tag, pn, fig, rho, mats, note=None, smooth=40.0):
        out.append(_emit(coll, T, bm, tag, pn, fig, rho, mats, smooth, note))

    def lathe_part(prof, tag, pn, fig, rho, mats, base=(0, 0, 0), ax=(0, 0, 1), n=96, note=None):
        bm = bmesh.new(); _lathe(bm, prof, n, _ax(base, ax)); put(bm, tag, pn, fig, rho, mats, note)

    def ring_part(ri, ro, s0, s1, tag, pn, fig, rho, mats, base=(0, 0, 0), ax=(0, 0, 1), n=96, note=None):
        bm = bmesh.new(); _ring(bm, base, ax, ri, ro, s0, s1, n); put(bm, tag, pn, fig, rho, mats, note)

    def torus_part(Rc, r, s, tag, pn, fig, base=(0, 0, 0), ax=(0, 0, 1), n=96):
        bm = bmesh.new(); _torus(bm, Vector(base) + Vector(ax).normalized() * s, ax, Rc, r, n); put(bm, tag, pn, fig, RUBBER, [R])

    # ===== 10 шток: проушина + труба + трубка + шов (одна сварная деталь), проушина жёлтая, труба хромирована
    bm = _rod_eye(p, ry)
    tube = _rod_tube(ry)
    for f in tube.faces:
        f.material_index = 1
    _merge(bm, tube)
    _ring_bead(bm, RR_O, S_NECK, 0.0055, 0)
    put(bm, "rod", "707-61-13080", F_, STEEL, [Y, Ch], "проушина, труба Ø130/95, трубка Ø34,5×4 (без номера), шов — одна деталь")
    # 11 втулка, 12 стопорные кольца ×2, 13 маслёнка
    bm = _sph_bearing((0, 0, 0), p)
    _cut(bm, [_cylbm((0, 0, 0.012), (0, 1, 0), 0.003, ry * 0.055 if ry > 0 else -0.07, ry * 0.07 if ry > 0 else -0.055, 16)])   # смазка к сфере
    put(bm, "bushing", "569-63-22880", F_, STEEL, [Pn], "сферический подшипник: наружное и внутреннее кольца (ОЦЕНКА по GEG80)")
    for sg in (1, -1):
        ring_part(0.0605, R_SN - 0.0002, sg * SN_S - 0.0019, sg * SN_S + 0.0019, "ring_snap", "04071-00130", F_, STEEL, [Pn], ax=p)
    base = Vector((0, ry * V_LUG, 0.012)); ay = Vector((0, ry, 0))
    put(_grease_angle(base, ay, Vector((0, 0, -1))), "fitting_grease", "07020-00900", F_, STEEL, [Pn],
        "угловая 90° (разрез A4H11308), M10×1, головка Ø6,5 наружу от цилиндра, внутри шарик и пружина клапана — размеры ОЦЕНКА по DIN 71412 C")

    # ===== 1 гильза: пояс + труба + донышко с проушиной + прилив + бобышка + швы
    bm = _collar(fs)
    _lathe(bm, [(R1_I, S_COLW), (R1_O - 0.003, S_COLW), (R1_O, S_COLW + 0.003), (R1_O, S_BOT - 0.003), (R1_O - 0.003, S_BOT),
                (R1_I, S_BOT)], 160)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    _merge(bm, _barrel_end(p))
    _merge(bm, _boss_lug(ry))
    bb = bmesh.new(); _lathe(bb, [(0.0042, R1_O - 0.004), (0.008, R1_O - 0.004), (0.008, 0.129), (0.0042, 0.129)], 32,
                             _ax((0, 0, 1.079), (0, ry, 0)))
    _merge(bm, bb)
    put(bm, "cylinder_no1", "707-18-21020", F_, STEEL, [Y], "пояс, труба, донышко с проушиной, прилив и бобышка — сварная деталь")
    w = bmesh.new()
    _ring_bead(w, R1_O, S_COLW, 0.008)
    _ring_bead(w, R1_O, S_BOT, 0.007)
    base_l = [(x, ry * R1_O, s) for x, s in ((-0.020, 0.763), (0.020, 0.763), (0.020, 0.794), (-0.020, 0.794), (-0.020, 0.763))]
    pts = []
    for (x0, y0, s0), (x1, y1, s1) in zip(base_l[:-1], base_l[1:]):
        for k in range(12):
            tt = k / 12
            x, s = x0 + (x1 - x0) * tt, s0 + (s1 - s0) * tt
            pts.append(Vector((x, ry * math.sqrt(R1_O ** 2 - x * x), s)))
    pts.append(pts[0])
    SD.bead(w, pts, 0.004)
    tb = Matrix.Translation(Vector((0, 0, 1.079))) @ _frame(Vector((0, ry, 0)), Vector((1, 0, 0)))
    nb = 40
    _ring_bead_pts = [tb @ Vector((0.008 * math.cos(2 * math.pi * k / nb), 0.008 * math.sin(2 * math.pi * k / nb), R1_O - 0.0003))
                      for k in range(nb + 1)]
    SD.bead(w, _ring_bead_pts, 0.003)
    put(w, "weld", "707-18-21020", F_, STEEL, [Y], "сварные швы гильзы: пояс–труба, труба–донышко, прилив, бобышка")
    # 14 втулка, 15 стопоры ×2 (проушина гильзы)
    cB = Vector((0, 0, L0))
    put(_sph_bearing(cB, p), "bushing", "569-63-22880", F_, STEEL, [Pn], "сферический подшипник: наружное и внутреннее кольца (ОЦЕНКА по GEG80)")
    for sg in (1, -1):
        ring_part(0.0605, R_SN - 0.0002, sg * SN_S - 0.0019, sg * SN_S + 0.0019, "ring_snap", "04071-00130", F_, STEEL, [Pn], base=cB, ax=p)

    # ===== 16 головка с уплотнениями
    lathe_part([(0.1035, S_NECK), (0.1145, S_NECK), (R_CB - 0.0002, S_NECK + 0.002), (R_CB - 0.0002, 0.2285), (0.1103, 0.2285),
                (0.1103, 0.2385), (R_CB - 0.0002, 0.2385), (R_CB - 0.0002, S_CB - 0.0015), (0.1150, S_CB), (0.1015, S_CB),
                (0.1015, 0.2395), (0.1072, 0.2395), (0.1072, 0.2365), (0.1065, 0.2365), (0.1065, 0.1985), (0.1015, 0.1985),
                (0.1015, 0.1915), (0.1085, 0.1915), (0.1085, 0.1725), (0.1015, 0.1725), (0.1015, 0.1665), (0.1080, 0.1665),
                (0.1080, 0.1570), (0.1015, 0.1570), (0.1015, 0.1380)], "head", "707-27-21020", F_, STEEL, [Y], n=160)
    ring_part(0.1001, 0.1078, 0.1572, 0.1663, "seal_dust", "581-63-92670", F_, RUBBER, [R])          # 17
    ring_part(0.1001, 0.1083, 0.1727, 0.1913, "packing", "707-51-20730", F_, RUBBER, [R])            # 20
    ring_part(0.1001, 0.1064, 0.1987, 0.2363, "bushing", "707-52-15920", F_, BRONZE, [Bz])           # 19
    ring_part(0.1016, 0.1070, 0.2367, 0.2393, "ring_snap", "707-75-20040", F_, STEEL, [Pn])          # 25
    ring_part(0.1104, R_CB - 0.0003, 0.2287, 0.2302, "ring_backup", "07001-05220", F_, PTFE, [R])    # 22
    torus_part(0.1103 + 0.00285, 0.0028, 0.2340, "oring", "07000-55220", F_)                         # 21
    # 18 плита, 24 шайбы, 23 болты M20×40
    bm = bmesh.new(); _ring(bm, (0, 0, 0), (0, 0, 1), 0.1025, R_COL, 0.124, S_NECK, 160, 0.0015)
    cut = []
    for k in range(8):
        an = 2 * math.pi * (k + 0.5) / 8
        cut.append(_cylbm((0.135 * math.cos(an), 0.135 * math.sin(an), 0), (0, 0, 1), 0.011, 0.12, 0.14, 24))
    _cut(bm, cut)
    put(bm, "plate", "707-88-34620", F_, STEEL, [Y], "толщина 12 мм — ОЦЕНКА (под длину болта 40)")
    for k in range(8):
        an = 2 * math.pi * (k + 0.5) / 8
        c = Vector((0.135 * math.cos(an), 0.135 * math.sin(an), 0))
        bm = bmesh.new(); HFX.washer(bm, c + Vector((0, 0, 0.1195)), Vector((0, 0, 1)), 0.0105, 0.0185, 0.0045)
        put(bm, "washer", "01643-32060", F_, STEEL, [Pn])
        bm = bmesh.new(); HF.bolt(bm, c + Vector((0, 0, 0.1195)), Vector((0, 0, -1)), 0.020, 0.040)
        put(bm, "bolt", "01011-82040", F_, STEEL, [Pn], "M20×40 10.9, 530 ± 78,5 Нм; резьба в поясе 23,5 мм")

    # ===== 2 ступень 2 с грундбуксой и буртом
    lathe_part([(0.0685, S2_0), (0.0665, S2_0 + 0.002), (0.0725, 0.152), (0.0725, 0.155), (0.0750, 0.155), (0.0750, 0.166),
                (0.0665, 0.166), (0.0665, 0.167), (0.0725, 0.167), (0.0725, 0.170), (0.0710, 0.170), (0.0710, 0.212),
                (0.0665, 0.212), (0.0665, 0.216), (0.0755, 0.216), (0.0755, 0.232), (0.0665, 0.232), (0.0665, 0.245),
                (R2_I, 0.265), (R2_I, S2_1 - 0.003), (R2_I + 0.002, S2_1), (R2_O - 0.0012, S2_1), (R2_O, S2_1 - 0.0012),
                (R2_O, 1.3975), (0.0985, 1.3975), (0.0985, 1.3935), (R2_O, 1.3935), (R2_O, 1.3400), (R2_COL, 1.3400),
                (R2_COL, S2_COL + 0.002), (R2_COL - 0.002, S2_COL), (R2_O, S2_COL), (R2_O, S2_0 + 0.002), (R2_O - 0.002, S2_0)],
               "cylinder_no2", "707-18-18031", F_, STEEL, [Ch], n=160)
    ring_part(0.0665, 0.0722, 0.1522, 0.1548, "ring_snap", "07179-13136", F_, STEEL, [Pn])          # 9
    ring_part(0.0651, 0.0748, 0.1552, 0.1658, "seal_dust", "707-56-13740", F_, RUBBER, [R])         # 5
    ring_part(0.0665, 0.0722, 0.1672, 0.1698, "ring_snap", "07179-14146", F_, STEEL, [Pn])          # 8
    ring_part(0.0651, 0.0708, 0.1702, 0.2118, "bushing", "707-52-11321", F_, BRONZE, [Bz])          # 6
    ring_part(0.0651, 0.0753, 0.2162, 0.2318, "packing", "707-51-13730", F_, RUBBER, [R])           # 7
    ring_part(R2_O + 0.0001, 0.1072, 1.3405, 1.3925, "ring_wear", "581-63-22581", F_, PTFE, [R])    # 3
    ring_part(0.0986, 0.1025, 1.3937, 1.3973, "ring_snap", "561-63-22770", F_, STEEL, [Pn])         # 4

    # ===== 27 поршень с кольцами, 31 стопорный винт
    bm = bmesh.new()
    _lathe(bm, [(0.0651, SP0), (R_PIS - 0.002, SP0), (R_PIS, SP0 + 0.002), (R_PIS, 1.312), (0.0845, 1.312), (0.0845, 1.352),
                (R_PIS, 1.352), (R_PIS, 1.360), (0.0835, 1.360), (0.0835, 1.378), (R_PIS, 1.378), (R_PIS, SP1 - 0.002),
                (R_PIS - 0.002, SP1), (R_TAIL + 0.0021, SP1), (R_TAIL + 0.0001, SP1 - 0.002), (R_TAIL + 0.0001, SP_SH),
                (0.0651, SP_SH), (0.0651, 1.319), (0.0706, 1.319), (0.0706, 1.307), (0.0651, 1.307)], 128)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    an = math.radians(45)
    _cut(bm, [_cylbm((R_TAIL * math.cos(an), R_TAIL * math.sin(an), 0), (0, 0, 1), 0.0061, 1.386, SP1 + 0.01, 24)])
    put(bm, "piston", "707-36-18661", F_, STEEL, [Pn], "на резьбе хвостовика M108 (ОЦЕНКА), 294 ± 29,4 Нм")
    ring_part(0.0846, 0.0899, 1.3122, 1.3518, "ring_wear", "07155-01845", F_, PTFE, [R])            # 30
    ring_part(0.0836, 0.0899, 1.3602, 1.3778, "ring_piston", "707-44-18070", F_, PTFE, [R])         # 28
    torus_part(RR_O + 0.0028, 0.0027, 1.3130, "oring", "07000-55130", F_)                            # 29
    for s0 in (1.3072, 1.3173):
        ring_part(RR_O + 0.0001, 0.0705, s0, s0 + 0.0015, "ring_backup", "707-35-31300", F_, PTFE, [R])   # 26 ×2
    bm = bmesh.new(); HFX.stud(bm, Vector((R_TAIL * math.cos(an), R_TAIL * math.sin(an), 1.3865)), Vector((0, 0, 1)), 0.012, 0.016)
    put(bm, "screw", "01310-01216", F_, STEEL, [Pn], "M12×16, 58,9…73,6 Нм; стопорит резьбу поршня (по стыку резьбы)")

    # ===== обвязка: блок 1 спереди на поясе, плита 7 сверху блока, пробка 5 сбоку
    put(_block(fs, uo), "block", "561-61-83510", R_, STEEL, [Pn], "размеры — ОЦЕНКА (рис. 697)")
    torus_part(0.0190, 0.0017, 0.0, "oring", "07000-B3035", R_, base=(0, fs * (0.150 + 0.0018), 0.271), ax=(0, 1, 0))
    for du in (-0.042, 0.042):
        for ds in (-0.014, 0.014):
            c = Vector((du, fs * 0.215, 0.271 + ds)); av = Vector((0, fs, 0))
            bm = bmesh.new(); HFX.washer(bm, c, av, 0.0055, 0.0100, 0.0025); put(bm, "washer", "01643-31032", R_, STEEL, [Pn])
            bm = bmesh.new(); HF.bolt(bm, c + av * 0.0025, av, 0.010, 0.080); put(bm, "bolt", "01010-81080", R_, STEEL, [Pn], "M10×80")
    # пробка 5 + кольцо 6 (наружу по u)
    cp = Vector((uo * 0.055, fs * 0.1825, 0.271)); au = Vector((uo, 0, 0))
    bm = bmesh.new(); HFX.stud(bm, cp - au * 0.012, au, 0.016, 0.012); HF.hex_body(bm, cp + au * 0.0015, au, 0.0147, 0.009)
    _lathe(bm, [(0, 0), (0.010, 0), (0.010, 0.0015), (0, 0.0015)], 48, _ax(cp, au))
    put(bm, "plug", "07040-11007", R_, STEEL, [Pn], "резьба M16 — ОЦЕНКА")
    torus_part(0.0092, 0.0009, 0.0, "oring", "07002-61023", R_, base=cp - au * 0.0011, ax=au)
    # плита 7 (фланец SAE 3/4" код 61: диск Ø38,1) с кольцом 8, разъёмные фланцы 9 ×2, болты 10 ×4 с шайбами 11
    av = Vector((0, fs, 0)); ctop = Vector((0, fs * 0.215, 0.271))
    T7 = _ax(ctop, av, (0, 0, 1))
    bm = _flange_head(0.01905, 0.008, 0.0125, 0.024, 0.0, 0.0142, 0.0035); bm.transform(T7)
    put(bm, "plate", "569-95-91140", R_, STEEL, [Pn], "фланцевая головка SAE 3/4\" — размеры ОЦЕНКА")
    torus_part(0.0142, 0.0017, 0.00175, "oring", "07000-B3038", R_, base=ctop, ax=av)
    for sh in (1, -1):
        hb = _split_half(0.060, 0.0185, 0.022, 0.01905, 0.008, 0.0125, [(-0.0238, 0.0111), (0.0238, 0.0111)], 0.0055)
        if sh < 0:
            for v in hb.verts:
                v.co.y *= -1; v.co.x *= -1
        hb.transform(T7)
        put(hb, "flange_split", "07371-31255", R_, STEEL, [Pn])
    for x in (-0.0238, 0.0238):
        for y in (-0.0111, 0.0111):
            c = T7 @ Vector((x, y, 0.022))
            bm = bmesh.new(); HFX.washer(bm, c, av, 0.0055, 0.0100, 0.0025); put(bm, "washer", "01643-51032", R_, STEEL, [Pn])
            bm = bmesh.new(); HF.bolt(bm, c + av * 0.0025, av, 0.010, 0.050); put(bm, "bolt", "07372-21050", R_, STEEL, [Pn], "M10×50")
    # фланец 12 (SAE 1/2" код 61) с кольцом 13 на грани лапы штока, разъёмные фланцы 14 ×2, болты 15 M8×35 ×4, шайбы 16
    ar = Vector((0, ry, 0)); cr = Vector((0, ry * V_LUG, 0.058))
    T12 = Matrix.Translation(cr) @ _frame(ar, Vector(p))      # длинная ось фланца — вдоль пальца (q)
    bm = _flange_head(0.0151, 0.007, 0.0105, 0.030, 0.0070, 0.0111, 0.0035); bm.transform(T12)
    put(bm, "flange", "21K-62-15313", R_, STEEL, [Pn], "фланцевая головка SAE 1/2\" под трубу (труба — группа трубопроводов, не построена)")
    torus_part(0.0111, 0.0017, 0.00175, "oring", "07000-B3030", R_, base=cr, ax=ar)
    for sh in (1, -1):
        hb = _split_half(0.050, 0.0155, 0.018, 0.0151, 0.007, 0.0105, [(-0.01905, 0.00875), (0.01905, 0.00875)], 0.0045)
        if sh < 0:
            for v in hb.verts:
                v.co.y *= -1; v.co.x *= -1
        hb.transform(T12)
        put(hb, "flange_split", "07371-30638", R_, STEEL, [Pn])
    for x in (-0.01905, 0.01905):
        for y in (-0.00875, 0.00875):
            c = T12 @ Vector((x, y, 0.018))
            bm = bmesh.new(); HFX.washer(bm, c, ar, 0.0045, 0.0085, 0.002); put(bm, "washer", "01643-30823", R_, STEEL, [Pn])
            bm = bmesh.new(); HF.bolt(bm, c + ar * 0.002, ar, 0.008, 0.035); put(bm, "bolt", "01010-80835", R_, STEEL, [Pn], "M8×35")
    m = sum(o["mass"] for o in out)
    if verbose:
        print("ЦИЛИНДР ПОДЪЁМА %s: деталей %d, масса %.0f кг (мануал 340), L0 %.4f м" % ("L.H." if sx > 0 else "R.H.", len(out), m, L))
    return out


def build_hoist(coll, M):
    """Оба цилиндра с обвязкой; возвращает список объектов."""
    objs = []
    for sx in (1, -1):
        objs += build_side(coll, M, sx)
    return objs


def build_frame_bracket(coll, M, hc_frame=BOT):
    """Кронштейн нижней опоры цилиндра подъёма на лонжероне рамы (часть сварной рамы, без номера; форма — ОЦЕНКА).
    16.12.2026: по каталогу рамы J3100-118001, деталь D — опора консольная: одна щека (x 1,065…1,115) с расточкой Ø140 под
    бобышку 561-46-61390; проушина штока сидит на цапфе бобышки Ø81,2, её держит держатель 04080-08018 (hd785_frame.py)."""
    import hd785_frame as HFR
    from mathutils.geometry import convex_hull_2d as _ch2
    for sx in (-1, 1):
        _zp, _yp = hc_frame[2], hc_frame[1]
        _zf0, _zf1 = -0.160, -0.125
        _bm = bmesh.new()
        _x0, _x1 = sorted((sx * (HFR.XO), sx * 1.115))
        HFR._prism_zy(_bm, [(_zf0, _yp - 0.12), (_zf1, _yp - 0.12), (_zf1, HFR.RAIL_BOT(_zf1) + 0.09), (_zf0, HFR.RAIL_BOT(_zf0) + 0.09)], _x0, _x1)
        # верх щеки R 0,092 вокруг пальца (стенка 22 мм вокруг расточки Ø140): над пальцем головки болтов M20 пояса втянутого цилиндра
        # (y +0,098 от оси); было R 0,10 и передний верх +0,10 — болты в щеке 73 мм³
        _pts = [Vector((_zf1 - 0.035, _yp - 0.10)), Vector((_zf1 - 0.035, _yp + 0.075))]
        _pts += [Vector((_zp + (0.10 if k > 16 else 0.092) * math.cos(2 * math.pi * k / 32), _yp + (0.10 if k > 16 else 0.092) * math.sin(2 * math.pi * k / 32))) for k in range(32)]
        _hull = [(_pts[i].x, _pts[i].y) for i in _ch2(_pts)]
        if sum(_hull[i - 1][0] * _hull[i][1] - _hull[i][0] * _hull[i - 1][1] for i in range(len(_hull))) < 0:
            _hull = _hull[::-1]
        _hole = [(_zp + 0.070 * math.cos(-2 * math.pi * k / 40), _yp + 0.070 * math.sin(-2 * math.pi * k / 40)) for k in range(40)]
        _xa, _xb = sorted((sx * 1.065, sx * 1.115))
        HFR._prism_zy(_bm, _hull, _xa, _xb, [_hole])
        _me = bpy.data.meshes.new("frame_hoist_bracket"); _bm.to_mesh(_me); _bm.free()
        _o = bpy.data.objects.new("frame_hoist_bracket", _me); _o.data.materials.append(M['steel']); coll.objects.link(_o)


def length_at(theta_deg, sx=1, piv=(0.0, 2.709, -3.235)):
    """Длина цилиндра между пальцами при подъёме кузова на theta (кузов вращается вокруг оси x через piv)."""
    th = math.radians(theta_deg)
    t = Vector((sx * TOP[0], TOP[1] - piv[1], TOP[2] - piv[2]))
    y = t.y * math.cos(th) + t.z * math.sin(th)       # подъём: передний край кузова вверх (z вперёд, y вверх)
    z = -t.y * math.sin(th) + t.z * math.cos(th)
    tw = Vector((t.x, y + piv[1], z + piv[2]))
    return (tw - Vector((sx * BOT[0], BOT[1], BOT[2]))).length


if __name__ == "__main__":
    from mlib import reset, std_mats, collection, write_parts, export_glb
    OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/hd785_hoist'
    os.makedirs(OUT, exist_ok=True)
    reset(); M = std_mats(); C = collection("hoist")
    objs = build_hoist(C, M)
    write_parts(objs, os.path.join(OUT, "hd785_hoist.glb.parts.json"))
    export_glb(C, os.path.join(OUT, "hd785_hoist.glb"))
    print("EXPORT OK", OUT, len(objs))
