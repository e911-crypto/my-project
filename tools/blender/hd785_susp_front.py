"""Передняя подвеска Komatsu HD785-7 — каталог F4400-029005 … F4400-029023A (узел suspension_front).

Запуск (сборка одна за раз):
  PYTHONPATH=... python3 tools/blender/hd785_susp_front.py -- <папка_вывода>
Выход: suspension_front.glb и suspension_front.glb.parts.json (ведомость для check_node.py).

Состав — по каталогу (сверка tools/hd785_catalog/check_node.py, узел tools/hd785_catalog/nodes/suspension_front.json).
Рисунки: R (правый борт, x < 0) — 029005 цилиндр, 029006 блок клапанов 1/2, 029007 крышка, 029008 датчик,
029009 смазка 1/2, 029010A рычаг; L (левый борт, x > 0) — 029018 … 029023A (те же роли, 2/2).
Стойки (цилиндр, клапан, кожух, датчик, смазка) — hd785_strut.py по разрезу A4H11321 и рис. 325–329, 338–341;
здесь — точки подвески, рычаги кулака и А-рычаги (рис. 330 / 342) и общие функции деталей.
Размеры и расхождения: docs/measure/front_on_frame_v3.md, strut_body_8A110.md, lever_81311.md, arm_81111.md.
"""
import math
import os
import random
import re
import sys

import numpy as np

import bpy  # noqa: F401  (до bmesh: модуль bmesh поставляется с bpy)
import bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
from mlib import _mesh_obj, _finish  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_frame_dims as D  # noqa: E402
import hd785_sdf as SD  # noqa: E402

STEEL, RUBBER = 7850.0, 1150.0
RX, FZ = 1.2, 2.85                       # ось построения стойки (до переноса _strut_tf); z = 2,85 — ось передних колёс
# Схема передней подвески — стойка с А-образным рычагом: Shop Manual стр. 159–161 и каталог F4400-029005 / 029010A / J3630. Замеры и масштабы —
# docs/measure/front_on_frame_v3.md. 22.12.2026: рама v3, точки A, B, C — из hd785_frame_dims; было A (1,42; 2,675; 2,85), B (0,78; 1,00; 2,95),
# C (0,78; 1,00; 3,80), стойка без продольного наклона, рычаг кулака на 0,16 м выше листа.
R_HUB_Y = 1.345                          # высота оси ступицы = центр ступицы (hd785_front_brakes.py, R_HUB)
X_TOP, Y_TOP, Z_TOP = D.SUSP_A           # A: ось верхнего пальца стойки 561-40-81540 (Ø80), проушина штока
X_KP, Y_KP = 1.6555, 0.968               # K: центр сферической втулки шкворня 561-40-61260 (Ø190)
Z_KP = Z_TOP + (FZ - Z_TOP) * (Y_TOP - Y_KP) / (Y_TOP - R_HUB_Y)       # ось стойки в виде сбоку проходит через ось колеса ([159], ±4 мм)
S_KP = math.dist((X_TOP, Y_TOP, Z_TOP), (X_KP, Y_KP, Z_KP))            # A — K вдоль оси
HUB_S = 1.500                            # ось колеса на оси стойки, система стойки (корпус цилиндра в ней неподвижен, шток с пальцем A — ходит)
H_JOINT = 0.2384                         # стык корпуса с плитой рычага над центром втулки K — разрез A-A
YK_S = HUB_S - S_KP * (R_HUB_Y - Y_KP) / (Y_TOP - Y_KP)       # центр втулки K, система стойки (1,121)
YB_S = YK_S + H_JOINT                    # низ корпуса = верх плиты рычага, система стойки
H_PAD_A, TO_PAD_A = 2.09, -0.107         # прилив под пластину 3 трубок тормоза (hd785_front_pipes): высота в системе стойки, смещение от оси
PIV_B, PIV_C = D.LOWER_B, D.LOWER_C      # опоры А-рычага на раме: пальцы 561-40-61560 и 561-40-61550, Ø60
EYE_TIE, EYE_CYL = (0.0, -0.648), (0.0, -0.379)    # проушины рычага кулака (наружу, вперёд) от оси шкворня — разрез A-A: в плоскости шкворня
H_EYE = 0.0855                           # их высота над центром втулки K — разрез A-A
AX_C = math.radians(D.LUG_C_ANG)         # ось пальца C в плане от продольной, 48,2° — линия C-C на [159]; было 45°

SIDE = {
    'R': dict(sx=-1, cyl='F4400-029005', valve='F4400-029006', cover='F4400-029007', sensor='F4400-029008',
              lube='F4400-029009', lever='F4400-029010A', seal='561-50-82380', pack2='561-50-86120',
              arm='561-40-81121', tube1='561-52-82521', tube2='561-52-82541'),
    'L': dict(sx=+1, cyl='F4400-029018', valve='F4400-029019', cover='F4400-029020', sensor='F4400-029021',
              lube='F4400-029022', lever='F4400-029023A', seal='561-50-82381', pack2='561-50-84650',
              arm='561-40-81111', tube1='561-52-82511', tube2='561-52-82531'),
}

# ОЦЕНКА: размеры крепежа по ряду M8…M16 (головка — круг описанный R, высота h; шайба — wo/wi/wt; хвостовик rs, L)
FAST = {
    'M8':  dict(R=0.0075, h=0.0055, rs=0.0040, L=0.020, wo=0.0085, wi=0.0042, wt=0.0016),
    'M10': dict(R=0.0098, h=0.0064, rs=0.0050, L=0.030, wo=0.0105, wi=0.0055, wt=0.0020),
    'M12': dict(R=0.0110, h=0.0075, rs=0.0060, L=0.040, wo=0.0125, wi=0.0065, wt=0.0025),
    'M14': dict(R=0.0127, h=0.0088, rs=0.0070, L=0.050, wo=0.0145, wi=0.0075, wt=0.0030),
    'M16': dict(R=0.0139, h=0.0100, rs=0.0080, L=0.060, wo=0.0165, wi=0.0085, wt=0.0035),
    'M16L': dict(R=0.0139, h=0.0100, rs=0.0080, L=0.150, wo=0.0165, wi=0.0085, wt=0.0035),   # 01010-61650 = M16×150
    'M14W': dict(R=0.0127, h=0.0088, rs=0.0070, L=0.050, wo=0.0203, wi=0.0075, wt=0.0061),   # шайба 569-40-61710 стопорного болта: Ø40,6 × 6,1 — разрез A-A, 11,85 пкс/мм
    'M36': dict(R=0.0318, h=0.0225, rs=0.0180, L=0.120, wo=0.0330, wi=0.0185, wt=0.0060),    # 01011-63620 = M36×120 (S55)
}
BOLT = {'01011-81425': 'M14', '01010-81225': 'M12', '01010-81030': 'M10', '01010-81020': 'M10',
        '01011-61650': 'M16', '07372-21240': 'M12', '01010-81285': 'M12', '01010-61650': 'M16L',
        '01011-63620': 'M36', '01010-81425': 'M14'}
WASH = {'01643-31445': 'M14', '01643-51232': 'M12', '01643-51032': 'M10', '01643-31645': 'M16',
        '01643-31232': 'M12', '01643-31032': 'M10', '569-40-61710': 'M14W', '01643-33690': 'M36'}


def _basis(A):
    ref = Vector((0, 1, 0)) if abs(A.y) < 0.9 else Vector((1, 0, 0))
    U = A.cross(ref).normalized()
    return U, A.cross(U)


def _rev(coll, tag, prof, C, A, mat, seg=32):
    """Тело вращения: prof — замкнутый контур [(радиус r, координата t)], вокруг оси через C вдоль A (Godot).
    seg=6 — шестигранник. Точки на оси (r=0) — одна вершина. Координаты пишутся сразу в Blender (B())."""
    A = Vector(A).normalized(); C = Vector(C)
    U, V = _basis(A)
    bm = bmesh.new(); rings = []
    for r, t in prof:
        base = C + A * t
        if r < 1e-9:
            rings.append([bm.verts.new(B(base.x, base.y, base.z))])
            continue
        vs = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            p = base + (U * math.cos(a) + V * math.sin(a)) * r
            vs.append(bm.verts.new(B(p.x, p.y, p.z)))
        rings.append(vs)
    n = len(prof)
    for i in range(n):
        P, Q = rings[i], rings[(i + 1) % n]
        if len(P) == 1 and len(Q) == 1:
            continue
        if len(P) == 1:
            for j in range(len(Q)):
                bm.faces.new([P[0], Q[j], Q[(j + 1) % len(Q)]])
        elif len(Q) == 1:
            for j in range(len(P)):
                bm.faces.new([P[j], P[(j + 1) % len(P)], Q[0]])
        else:
            for j in range(len(P)):
                bm.faces.new([P[j], P[(j + 1) % len(P)], Q[(j + 1) % len(Q)], Q[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return _finish(_mesh_obj(tag, bm), coll, mat, 0.0, smooth_angle=60.0)


def _vol(o):
    """Объём закрытой сетки (м³) — по граням, локальные координаты (поворот/перенос на объём не влияют)."""
    me = o.data
    V = [v.co for v in me.vertices]
    s = 0.0
    for p in me.polygons:
        idx = p.vertices
        for k in range(1, len(idx) - 1):
            s += V[idx[0]].dot(V[idx[k]].cross(V[idx[k + 1]]))
    return abs(s) / 6.0


def _mk(o, tag, pn, rho=STEEL, extra=0.0):
    """Деталь каталога: имя «метка@номер@рисунок», масса = объём × плотность (+ хвостовик, extra, кг)."""
    return HW._mark(o, tag, pn, _vol(o) * rho + extra)


def _ring(coll, mat, tag, pn, C, A, ro, ri, t0, t1, rho=STEEL, seg=40):
    return _mk(_rev(coll, tag, [(ri, t0), (ro, t0), (ro, t1), (ri, t1)], C, A, mat, seg), tag, pn, rho)


def _torus(coll, mat, tag, pn, C, A, R, r, t0, rho=RUBBER):
    """Кольцо круглого сечения (уплотнение) с осью вдоль A; центр сечения — на расстоянии t0 от C."""
    prof = [(R + r * math.cos(2 * math.pi * k / 12), t0 + r * math.sin(2 * math.pi * k / 12)) for k in range(12)]
    return _mk(_rev(coll, tag, prof, C, A, mat, 24), tag, pn, rho)


def _fasten(coll, M, pn_b, pn_w, base, A, base_t=0.0, shank=None, gap=0.0):
    """Болт с шайбой: шайба на поверхности base (от неё вдоль A), головка над шайбой. shank — длина под головкой, м: строится стержень с резьбой
    (hd785_fastener); без него — только шестигранник, хвостовик учтён в массе."""
    import hd785_fastener as FST
    A = Vector(A).normalized(); base = Vector(base); key = BOLT.get(pn_b, 'M10'); d = int(re.match(r'M(\d+)', key).group(1)) * 1e-3
    sz = FAST[key]; szw = FAST[WASH.get(pn_w, 'M10')]; w = _ring(coll, M['steel'], 'washer', pn_w, base, A, szw['wo'], szw['wi'], 0.0, szw['wt'], seg=40)
    hb = base + A * (szw['wt'] + gap); bm = bmesh.new(); cv = lambda p: B(p[0], p[1], p[2])      # gap — толщина чужой детали между шайбой и головкой
    if shank: FST.bolt(bm, hb, A, d, shank, conv=cv)
    else: FST.hex_body(bm, hb, A, d, 0.7 * d, conv=cv)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); _mk(_finish(_mesh_obj('bolt', bm), coll, M['steel'], 0.0, smooth_angle=40.0), 'bolt', pn_b, extra=0.0 if shank else math.pi * sz['rs'] ** 2 * sz['L'] * STEEL)
    return w


def _polar(cx, cz, rho, deg):
    a = math.radians(deg)
    return (cx + rho * math.cos(a), cz + rho * math.sin(a))


# ---------------------------------------------------------------- соединения пальцев (разрезы A-A … G-G, стр. 160)
def _join(objs):
    """Несколько тел одной детали (обойма и шар втулки) — в одну сетку без булевой операции."""
    bm = bmesh.new()
    for o in objs:
        t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world); me = bpy.data.meshes.new("tmp"); t.to_mesh(me); t.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    base = objs[0]; base.matrix_world = Matrix.Identity(4); bm.to_mesh(base.data); bm.free()
    for o in objs[1:]:
        bpy.data.objects.remove(o, do_unlink=True)
    return base


def sph_bushing(coll, mat, pn, C, Ae, Ap, R, bore, W, Rr, H, tg=None, tag='bushing'):
    """Сферическая втулка: шар Ø2R с отверстием по оси пальца Ap (полуширина W, канавки колец на ±tg) и обойма Ø2Rr × 2H по оси проушины Ae."""
    n = 14; a1 = math.asin(W / R)
    out = [(R * math.cos(-a1 + 2 * a1 * k / n), R * math.sin(-a1 + 2 * a1 * k / n)) for k in range(n + 1)]
    inn = [(bore, W), (bore, -W)] if not tg else [(bore, W), (bore, tg + 0.0024), (bore + 0.0042, tg + 0.0024), (bore + 0.0042, tg - 0.0024), (bore, tg - 0.0024),
                                                  (bore, -tg + 0.0024), (bore + 0.0042, -tg + 0.0024), (bore + 0.0042, -tg - 0.0024), (bore, -tg - 0.0024), (bore, -W)]
    ball = _rev(coll, tag, inn + out, C, Ap, mat, 48); q = R + 0.0003; a2 = math.asin(H / q)
    race = _rev(coll, tag, [(q * math.cos(a2 - 2 * a2 * k / n), q * math.sin(a2 - 2 * a2 * k / n)) for k in range(n + 1)] + [(Rr, -H), (Rr, H)], C, Ae, mat, 48)
    return _mk(_join([ball, race]), tag, pn)


def _cup(coll, M, pn, C, A, sg, prof, rho=RUBBER, Ae=None):
    """Пыльник-чашка: профиль (r, t) по разрезу, сторона sg. Ae — ось проушины, если она наклонена к пальцу A: внутренний край сидит на буртике втулки, наружный — на торце проушины."""
    o = _rev(coll, 'boot', [(r, sg * t) for r, t in prof], C, A, M['rubber'], 40)
    if Ae is not None:
        Cb, a, b = Vector(B(*C)), Vector(B(*A)).normalized(), Vector(B(*Ae)).normalized(); b = b if a.dot(b) > 0 else -b; q = a.rotation_difference(b); r0, r1 = min(r for r, t in prof), max(r for r, t in prof)
        for v in o.data.vertices:
            d = v.co - Cb; r = (d - a * d.dot(a)).length; k = min(1.0, max(0.0, (r - r0) / (0.75 * (r1 - r0)))); v.co = Cb + d.lerp(q @ d, k * k * (3 - 2 * k))
        o.data.update()
    return _mk(o, 'boot', pn, rho)


CUP_50 = [(0.0428, 0.0552), (0.0440, 0.0556), (0.0600, 0.0500), (0.0635, 0.0425), (0.0735, 0.0420), (0.0735, 0.0393), (0.0620, 0.0393), (0.0585, 0.0478), (0.0428, 0.0534)]   # 561-40-61631, A-A / F-F
CUP_60 = [(0.0375, 0.0545), (0.0395, 0.0560), (0.0520, 0.0505), (0.0585, 0.0440), (0.0672, 0.0440), (0.0672, 0.0420), (0.0575, 0.0420), (0.0510, 0.0480), (0.0375, 0.0530)]   # 561-40-61610, B-B


def collar_bush(coll, M, C, A, sg, L=0.0465, t0=0.0560):
    """Втулка 561-40-61330 в щеке вилки: трубка Ø63 / Ø50 и буртик, упирающийся в шар (разрезы E-E, F-F). sg — сторона от середины проушины."""
    t = lambda v: sg * v
    return _mk(_rev(coll, 'bushing', [(0.0251, t(0.0394)), (0.0330, t(0.0394)), (0.0410, t(t0 - 0.0004)), (0.0318, t(t0 - 0.0004)), (0.0318, t(t0 + L)), (0.0251, t(t0 + L))],
                    C, A, M['steel'], 40), 'bushing', '561-40-61330')


def pin_eye(coll, M, C, Ae, Ap, R_eye, snap, lug=None, bore=False):
    """Проушина тяги / цилиндра поворота под палец Ø50: бочка Ø2R_eye × 78 (у торцов R − 3,7 мм) с канавками стопорных колец — возвращается, часть тяги; втулка 07137-05008,
    кольца snap ×2, 07000-53050 ×2. Ae — ось проушины, Ap — ось пальца, lug — направление серповидного упора (рис. 514, A-A, F-F). bore=True — вернуть не кольцо, а резец расточки."""
    ST, RB = M['steel'], M['rubber']; h, g0, g1 = 0.039, 0.0287, 0.0325
    G = [(0.0551, -g1), (0.0578, -g1), (0.0578, -g0), (0.0551, -g0), (0.0551, g0), (0.0578, g0), (0.0578, g1), (0.0551, g1)]
    if bore: eye = _rev(coll, 'eye', [(0, -h - 0.03), (0.0551, -h - 0.03)] + G + [(0.0551, h + 0.03), (0, h + 0.03)], C, Ae, ST, 64)
    else:
        eye = _rev(coll, 'eye', [(0.0551, -h)] + eye_prof(R_eye) + [(0.0551, h)] + G[::-1], C, Ae, ST, 64)
        if lug is not None: eye = _union([eye, eye_stop(coll, ST, C, Ae, lug, R_eye)])
    sph_bushing(coll, ST, '07137-05008', C, Ae, Ap, 0.050, 0.0251, 0.039, 0.055, 0.0284, 0.0325)
    for sg in (1, -1):
        t0, t1 = sorted((sg * 0.0289, sg * 0.0323)); _ring(coll, ST, 'snapring', snap, C, Ae, 0.0575, 0.0485, t0, t1, seg=48)
        _torus(coll, RB, 'oring', '07000-53050', C, Ap, 0.0272, 0.0019, sg * 0.0325)
    return eye


def eye_prof(R):
    """Наружный контур проушины (r, t) снизу вверх: бочка, у торцов R − 3,7 мм, кромки 3 мм (A-A, E-E)."""
    r = lambda t: R - 0.0037 * (t / 0.039) ** 2
    return [(r(0.036) - 0.0025, -0.039), (r(0.036), -0.036)] + [(r(t), t) for t in (-0.024, -0.012, 0.0, 0.012, 0.024)] + [(r(0.036), 0.036), (r(0.036) - 0.0025, 0.039)]


STOP = dict(r=0.1175, half=47.0, prof=((0, -0.00965), (1, -0.00965), (1, 0.00965), (0, 0.0170)))      # серп упора: наружный радиус, половина сектора, сечение (0 — у бочки, 1 — край)


def eye_stop(coll, ST, C, Ae, d, R_eye):
    """Серповидный упор проушины: сектор ≈ 94°, наружный R 117,5 от пальца, плита 19,3 мм, сверху скос к бочке; концы срезаны по радиусу (рис. 514, A-A, F-F)."""
    C, w = Vector(C), Vector(Ae).normalized(); d = Vector(d); d = (d - w * d.dot(w)).normalized(); u = w.cross(d); r0, r1 = R_eye - 0.012, STOP['r']; n = 24; bm = bmesh.new()
    c = 0.0025; P = [(r0, -0.00965), (r1 - c, -0.00965), (r1, -0.00965 + c), (r1, 0.00965 - c), (r1 - c, 0.00965), (r0 + 0.010, 0.0170), (r0, 0.0170)]
    L = [[bm.verts.new(B(*(C + (d * math.cos(q) + u * math.sin(q)) * r + w * t))) for r, t in P] for q in (math.radians(STOP['half'] * (2 * k / n - 1)) for k in range(n + 1))]
    m = len(P); bm.faces.new(L[0]); bm.faces.new(L[-1][::-1])
    for a_, b_ in zip(L, L[1:]):
        for i in range(m): bm.faces.new((a_[i], b_[i], b_[(i + 1) % m], a_[(i + 1) % m]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return _finish(_mesh_obj('tmp', bm), coll, ST, 0.0)


def _hexa(coll, P, mat):
    """Брус по 8 точкам (машинные): низ 0…3, верх 4…7 в одном обходе."""
    bm = bmesh.new(); v = [bm.verts.new(B(*p)) for p in P]
    for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return _finish(_mesh_obj('tmp', bm), coll, mat, 0.0)


PAD_R, FLAG_HOLE = 0.0137, 0.0145        # прилив под стопорный болт проходит сквозь отверстие флажка (разрезы A-A, E-E)


def flag_pin(coll, M, tag, pn, C, A, r, t_head, t_end, d, dist, th=0.0122, w=0.0305, grease=True, lock=True, tip=None, back=0.0298):
    """Палец с приваренным флажком: стержень от t_end до t_head вдоль A (к флажку), флажок — бока параллельны (полуширина w), у пальца скругление R w, за болтом (направление d, вынос dist) торец на back — дуга R 75 с углами; смазочный
    канал с торца; tip — профиль конца пальца от оси, если он не простой. Стопорный болт 01010-81425 с шайбой 569-40-61710 — на приливе хозяина высотой t_head + th + 2 мм. Возврат: точка торца прилива."""
    ST = M['steel']; A = Vector(A).normalized(); C = Vector(C); d = Vector(d).normalized(); v = A.cross(d); c = 0.004
    pin = _rev(coll, tag, (tip or [(0, t_end), (r - c, t_end), (r, t_end + c)]) + [(r, t_head + 0.002), (0, t_head + 0.002)], C, A, ST, 40)
    out = [(w * math.cos(math.radians(a)), w * math.sin(math.radians(a))) for a in range(90, 271, 12)] + [(dist + back - 0.075 + math.sqrt(0.075 ** 2 - y * y), y) for y in np.linspace(-w, w, 13)]
    bm = bmesh.new(); L = [[bm.verts.new(B(*(C + d * a + v * b + A * t))) for a, b in out] for t in (t_head, t_head + th)]; n = len(out)
    bm.faces.new(L[0][::-1]); bm.faces.new(L[1])
    for i in range(n): bm.faces.new((L[0][i], L[0][(i + 1) % n], L[1][(i + 1) % n], L[1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); fl = _finish(_mesh_obj('tmp', bm), coll, ST, 0.0)
    _hole(coll, ST, fl, C + d * dist, A, FLAG_HOLE, t_head - 0.01, t_head + th + 0.01, 24)
    pin = _union([pin, fl])
    if grease:                                                 # канал Ø8 от торца до середины и гнездо ниппеля
        _hole(coll, ST, pin, C, A, 0.004, 0.0, t_head + th + 0.01, 12); _hole(coll, ST, pin, C, A, 0.0063, t_head + th - 0.012, t_head + th + 0.01, 12)
    _mk(pin, tag, pn); P = C + d * dist + A * (t_head + th + 0.002)
    if lock: _fasten(coll, M, '01010-81425', '569-40-61710', P, A, shank=0.0205)
    return P


def flag_pin_50(coll, M, C, A, t_head, d, lift=0.0):
    """Палец 561-40-61531 Ø50 (рычаг кулака и рулевая трапеция): разрез A-A стр. 160 (11,85 пкс/мм) и рис. 329.
    Стержень 224,9 мм, флажок 66 × 119,5 × 11,8 с дуговыми концами, приварен по конусу в отверстии Ø42; в торце М20 под съёмник глубиной 24,6, ниже — R1/8 под удлинённый
    ниппель 562-95-13150, канал Ø9 до середины проушины и поперечное сверление Ø5,4 в сторону болта. C — середина проушины, d — к болту."""
    import hd785_fastener as FST
    ST = M['steel']; A = Vector(A).normalized(); C = Vector(C); d = Vector(d).normalized(); v = A.cross(d); th, r, L = 0.0118, 0.02495, 0.2249; top = t_head + th
    pin = _rev(coll, 'pin', [(0, t_head - L), (r - 0.004, t_head - L), (r, t_head - L + 0.004), (r, t_head + 0.0003), (0.0199, t_head + 0.0003), (0.0199, t_head + 0.0020), (0.0132, top), (0.0116, top), (0.0116, top - 0.0202), (0.0084, top - 0.0202), (0.0084, top - 0.0246),
                             (0.00485, top - 0.0269), (0.00485, top - 0.0360), (0.0045, top - 0.0360), (0.0045, -0.0020), (0, -0.0045)], C, A, ST, 48)
    _hole(coll, ST, pin, C, d, 0.0027, 0.0, 0.03, 12)
    ar = lambda c, R, s: [(c + s * math.sqrt(R * R - y * y), y) for y in np.linspace(-0.033 * s, 0.033 * s, 13)]                                        # торцы флажка: дуги, стрелка 11,5
    e2, e1 = ar(0.0898 - 0.0530, 0.0530, 1), ar(-0.0297 + 0.0530, 0.0530, -1); ring = lambda c, R, n: [(c + R * math.cos(2 * math.pi * k / n), R * math.sin(2 * math.pi * k / n)) for k in range(n)]
    from mathutils.geometry import tessellate_polygon
    G = [e2 + e1, ring(0.0, 0.0209, 48), ring(0.0605, 0.0145, 32)]; bm = bmesh.new(); Q = [[bm.verts.new(B(*(C + d * x + v * y + A * t))) for c in G for x, y in c] for t in (t_head, top)]
    for t in tessellate_polygon([[Vector((x, y, 0)) for x, y in c] for c in G]): bm.faces.new([Q[0][i] for i in t]); bm.faces.new([Q[1][i] for i in t[::-1]])
    k = 0
    for c in G:
        for i in range(len(c)): bm.faces.new((Q[0][k + i], Q[0][k + (i + 1) % len(c)], Q[1][k + (i + 1) % len(c)], Q[1][k + i]))
        k += len(c)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); fl = _finish(_mesh_obj('tmp', bm), coll, ST, 0.0)
    weld = _rev(coll, 'tmp_w', [(0.0197, t_head + 0.0010), (0.0212, t_head + 0.0010), (0.0212, top - 0.0030), (0.0216, top + 0.0002), (0.0205, top + 0.0011), (0.0180, top + 0.0013), (0.0150, top + 0.0009), (0.0134, top - 0.0004), (0.0130, top - 0.0008), (0.0197, t_head + 0.0019)], C, A, ST, 48)
    o = _union([pin, fl, weld]); s = bmesh.new(); s.from_mesh(o.data); FST.threaded_sleeve(s, C + A * (top - 0.0202), A, 0.0196, 0.020, 0.0025, 0.0117, external=False, conv=lambda p: B(p[0], p[1], p[2])); bmesh.ops.recalc_face_normals(s, faces=s.faces[:]); s.to_mesh(o.data); s.free()
    _mk(o, 'pin', '561-40-61531'); _fasten(coll, M, '01010-81425', '569-40-61710', C + d * 0.0605 + A * (t_head + 0.0135), A, shank=0.0205, gap=lift)      # lift — кронштейн 27 трубки сапуна (рис. 324 / 337) между шайбой и головкой


ROD_PN = ('561-50-8A131', '561-50-81410', '561-50-81320', '561-50-62310', '04071-00130', '07000-52080', '(без номера) Valve', '56E-50-28330', '561-50-8A220', '07000-11006', '07000-52020', '561-86-8A740')


# ---------------------------------------------------------------- рисунок 029010A / 029023A — рычаг
def _union(objs):
    """Сплавление касающихся сеток одной детали в одно замкнутое тело (булево объединение, точный решатель)."""
    base = objs[0]
    for o in objs[1:]:
        m = base.modifiers.new("u", 'BOOLEAN'); m.operation = 'UNION'; m.object = o; m.solver = 'EXACT'
        bpy.context.view_layer.objects.active = base; base.select_set(True)
        bpy.ops.object.modifier_apply(modifier=m.name); base.select_set(False)
        bpy.data.objects.remove(o, do_unlink=True)
    bm = bmesh.new(); bm.from_mesh(base.data)          # нормали наружу: после объединения зеркальной стороны они
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])   # выворачивались (ложный объём в проверке пересечений)
    bm.to_mesh(base.data); bm.free()
    return base


def _hole(coll, mat, target, C, A, r, t0, t1, seg=32):
    """Отверстие: вырез телом вращения с той же разбивкой, что у детали в посадке (поверхности совпадают)."""
    cut(target, _rev(coll, 'tmp_cut', [(0, t0), (r, t0), (r, t1), (0, t1)], C, A, mat, seg))


def _plate():
    """План плиты рычага (u, dz), м: рис. 330 / 342, развёрнутые на стык, и [159]: спереди 0,179, бока 0,200; передние углы — дуга R 105, касательная к боку на dz 0,085, с галтелью R 30 к передней кромке."""
    R, r, cu, cz = 0.105, 0.030, 0.095, 0.085; z2 = 0.179 - r; u2 = cu + math.sqrt((R - r) ** 2 - (z2 - cz) ** 2); t = math.atan2(z2 - cz, u2 - cu)          # (u2, z2) — центр галтели
    F_ = [(u2 + r * math.cos(q), z2 + r * math.sin(q)) for q in (math.pi / 2 + (t - math.pi / 2) * k / 5 for k in range(6))] + [(cu + R * math.cos(q), cz + R * math.sin(q)) for q in (t * (1 - k / 12) for k in range(1, 13))]
    return F_ + [(0.200, -0.170), (0.192, -0.179), (-0.192, -0.179), (-0.200, -0.170)] + [(-u, z) for u, z in F_[::-1]]


PLATE = _plate()
LEVER_BOLTS = [(a * p, b * q) for p, q in ((0.1374, 0.1377), (0.1610, 0.0687)) for a in (1, -1) for b in (1, -1)]      # (u, dz): пары у четырёх углов — камеры рис. 330 и 342
H_SEAT = 0.1756                          # низ плиты у болтов — разрез A-A
H_CHEEK, H_BOT = 0.1918, -0.0203         # верх и низ приливов вилки
# --- рычаг 561-40-81311: замеры docs/measure/lever_81311.md (рис. 329, 330, 342 развёрткой на плоскости, разрез A-A стр. 160). Всё в мм: z — вдоль машины от шкворня (− к тяге), h — над центром втулки K
LV_ARCH = [(-72.2, 79.7), (-85.8, 96.6), (-109.4, 113.4), (-134.4, 118.8), (-156.7, 116.8), (-176.9, 106.7), (-193.8, 89.8), (-204.0, 66.2), (-217.4, 32.4), (-237.7, 8.8), (-264.7, -6.8), (-285.0, -9.5)]   # свод над А-рычагом
LV_BOSS = [(71.8, 71.9), (71.8, 77.5), (78.5, 92.7), (84.7, 107.9), (92.6, 128.7), (101.0, 142.2), (107.2, 148.9), (120.2, 160.2), (138.2, 170.3), (155.6, 175.2)]   # бобышка шкворня с галтелью: радиус, h
LV_TOP = [(-179, 226.6), (-207, 217.0), (-248, 207.0), (-319, 192.4), (-345, 187.0), (-379, 183.5), (-420, 182.0), (-720, 182.0)]          # верх верхней щеки
LV_WU = [(-179, 196), (-204, 192), (-229, 183), (-246, 173.5), (-280, 156), (-318, 137.5), (-344, 126), (-369, 115), (-395, 101), (-417, 88.5), (-442, 78.5), (-493, 66.5), (-538, 62.5), (-580, 60.0), (-648, 60.0), (-720, 60.0)]   # её полуширина
LV_HL = [(-179, 187), (-220, 191), (-290, 183), (-340, 176), (-360, 175), (-394, 167), (-424, 162), (-467, 155), (-720, 155)]              # высота нижней кромки её борта
LV_WL = [(-250, 69), (-316, 69), (-330, 72), (-352, 75), (-370, 73), (-401, 67.5), (-446, 64), (-489, 62), (-600, 61), (-648, 60), (-720, 60)]   # полуширина нижней щеки у верхней кромки
LV_WB = [(-240, 30), (-262, 28), (-290, 20), (-311, 15), (-330, 9), (-360, 0), (-720, 0)]                                                                        # её скос книзу у свода
LV_CF = [(-20, 115), (-12, 115), (11, 109), (35, 106), (58, 114), (80, 122), (102, 131), (140, 152), (165, 172), (192, 200), (260, 260)]        # полуширина стойки свода у плиты (z −200)
LV_CR = [(-20, 88), (0, 88), (40, 90), (80, 93), (110, 98), (135, 108), (160, 127), (183, 150), (260, 230)]                                 # и у окна цилиндра (z −290)
LV_CAV = [(-288.0, 55.3), (-289.4, 44.4), (-293.6, 34.3), (-300.3, 25.6), (-309.0, 18.9), (-319.1, 14.7), (-330.0, 13.3), (-520.0, 13.3), (-520.0, 149), (-296, 149)]        # окно цилиндра поворота, насквозь поперёк
LV_ZPAD = (-457, -570)                   # средняя часть нижнего прилива — во всю ширину


def _rmax(a, b, r):
    """Пересечение со скруглением радиуса r (выпуклая кромка)."""
    return np.minimum(np.maximum(a, b), -r) + np.hypot(np.maximum(a + r, 0), np.maximum(b + r, 0))


def _rmin(a, b, r):
    """Объединение с галтелью радиуса r."""
    return -_rmax(-a, -b, r)


def _chaikin(p, n=3):
    """Ломаная, снятая с рисунка точками, — плавной кривой (срезание углов, концы на месте)."""
    for _ in range(n): p = [p[0]] + [q for a, b in zip(p, p[1:]) for q in ((a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25), (a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75))] + [p[-1]]
    return p


def lever_solid(P):
    """Отливка рычага кулака 561-40-81311 без механической обработки, поле в мм: P — (u от оси наружу, h, z)."""
    from scipy.interpolate import PchipInterpolator as PC
    u, h, z = P.T; au = np.abs(u); T = lambda tb, x: PC(*np.array(sorted(tb), float).T)(np.clip(x, min(q[0] for q in tb), max(q[0] for q in tb)))
    dT = lambda tb, x: (T(tb, x + 2) - T(tb, x - 2)) / 4
    ey = np.hypot(u, z + 379); et = np.hypot(u, z + 648); ZH = np.c_[z, h]
    # верхняя щека: борт W(z), у тяги — дуга R 60; борт кончается на высоте hl и уходит внутрь под 45°
    wu = T(LV_WU, z); su = np.where(z < -648, et - 60, (au - wu) / np.sqrt(1 + dT(LV_WU, z) ** 2)); hl = T(LV_HL, z); sub = SD.smax(su, (su + 1.05 * (hl - h)) / 1.45, 9)
    # нижняя щека: у свода борт расширяется книзу
    wl = T(LV_WL, z) + T(LV_WB, z) * np.clip((8 - h) / 20, 0, 1); sl = np.where(z < -648, et - 60, (au - wl) / np.sqrt(1.2)); slb = SD.smax(sl, (sl + 1.05 * (h - 8)) / 1.45, 7)
    # стойка свода: полуширина растёт кверху и к плите
    k = np.clip((z + 290) / 90, 0, 1); k = k * k * (3 - 2 * k); wc = T(LV_CR, h) * (1 - k) + T(LV_CF, h) * k
    m = np.clip((-250 - z) / 38, 0, 1); m = m * m * (3 - 2 * m); t = np.clip((h - 30) / 80, 0, 1); t = t * t * (3 - 2 * t); wt = wl * (1 - t) + np.maximum(wu - 1.05 * np.maximum(hl - h, 0), wl) * t; wc = wc - np.maximum(wc - wt, 0) * m      # к окну цилиндра стойка плавно сходит на щёки
    t = np.clip((-150 - z) / 45, 0, 1); wc = np.minimum(wc, 99 + 110 * t * t * (3 - 2 * t))                  # под плитой у задних болтов свод уже цековок (137 − 37): рис. 342 — от плиты до свода открыто
    t = np.clip((-288 - z) / 57, 0, 1); sc = (au - np.minimum(wc, np.maximum(wu, 95))) / 1.35 + 32 * t * t * (3 - 2 * t) + 0.8 * np.maximum(-345 - z, 0)      # за передней стенкой окна стойка плавно кончается; без последнего члена у |u| < 17 она тянулась до конца проушин язычком 9 мм
    env = np.minimum(np.minimum(sub, slb), sc); env = np.where(z > -345, np.minimum(SD.smin(sub, sc, 10), SD.smin(slb, sc, 14)), env)
    arch = SD.poly2d(ZH, [(-20, 79.7)] + _chaikin(LV_ARCH) + [(-300, -12.1), (-800, -12.1), (-800, 300), (-20, 300)])
    low = np.where(z > -255, arch, np.maximum(arch, -12.1 - h)); r_e = np.interp(z, [-330, -290, -250], [5, 10, 16])
    f = _rmax(env, low, r_e); st = (h - T(LV_TOP, z)) / 1.03; f = _rmax(f, st, 7.0); f = np.maximum(f, z + 100)
    # окна: цилиндра (с горлом к своду) и тяги (открыто наружу)
    cav = _rnd(ZH, LV_CAV, 18)
    cav = SD.smin(cav, _rnd(ZH, [(-254.4, 58.8), (-300, 58.8), (-300, 112.5), (-254.4, 112.5)], 9) - np.clip(0.35 * (au - 55), 0, 12), 16)      # горло к бортам расширяется: шток Ø70 при повороте колеса 27…31° (ОЦЕНКА по ходу)
    tie = _rnd(ZH, [(-474, 10.5), (-900, 10.5), (-900, 158), (-474, 158)], 16); f = _rmax(f, -np.minimum(cav, tie), 4.0)      # сбоку от перемычки окна сообщаются: рис. 342 — грань перемычки u 23 отвесна до полки
    # перемычка между окнами с галтелями и карманом со стороны тяги
    q = np.stack([au - 13, np.abs(z + 514.7) - 31.2], 1); web = np.hypot(*np.maximum(q, 0).T) + np.minimum(q.max(1), 0) - 10; web = np.maximum(web, np.maximum(8.0 - h, h - 161.0))
    f = np.where((h > -8) & (h < 176), _rmin(f, web, 23.0), f); f = _rmax(f, -_rnd(ZH, [(-523.5, 58.5), (-640, 58.5), (-640, 112.5), (-523.5, 112.5)], 10), 3.0)
    # бобышки пальцев: торцы щёк ±57 мм, конус 45° к щеке
    for e in (ey, et):
        f = np.minimum(f, np.maximum(np.maximum((e - 39.5 - (h - 142.9)) / 1.414, 142.9 - h), np.maximum(h - 175, e - 60)))
        f = np.minimum(f, np.maximum(np.maximum((e - 39.5 - (28.4 - h)) / 1.414, h - 28.4), np.maximum(-5 - h, e - 60)))
    # приливы: сверху — «замочная скважина», снизу — такая же и средняя часть во всю ширину
    bar = np.maximum(au - 35, np.abs(z + 513.5) - 134.5); key = _rmin(_rmin(ey - 55, bar, 10), et - 59.5, 10)
    f = SD.smin(f, _rmax(np.maximum(key, su + 0.4), np.maximum(h - H_CHEEK * 1e3, 176 - h), 4.0), 5.0)          # кромка R 4: при 1,5 мм и шаге сетки 3 мм край шёл зубцами
    mid = np.maximum(sl + 0.5, np.abs(z - sum(LV_ZPAD) / 2) - (LV_ZPAD[0] - LV_ZPAD[1]) / 2)
    f = SD.smin(f, _rmax(np.maximum(np.minimum(key, mid), sl + 0.4), np.maximum(H_BOT * 1e3 - h, h + 6), 4.0), 4.0)
    # плита и бобышка шкворня
    pl = _rmax(SD.poly2d(np.c_[u, z], np.array(PLATE) * 1e3), H_SEAT * 1e3 - h, 18.0); pl = np.maximum(pl, h - H_JOINT * 1e3 - 3.0)
    r = np.hypot(u, z); boss = _rmax(SD.poly2d(np.c_[r, h], [(-30, 40), (LV_BOSS[0][0], 40)] + LV_BOSS + [(155.6, 200), (-30, 200)]), LV_BOSS[0][1] - h, 4.0)
    f = SD.smin(SD.smin(pl, boss, 10.0), f, 14.0)
    f = np.where((z < -165) & (z > -312) & (h > 180), np.maximum(f, np.minimum(st, np.where(z > -179.0, h - H_JOINT * 1e3 - 3.0, st))), f)      # над щекой сразу за плитой ничего не нарастает; дальше −312 — верхний прилив
    # карман за плитой: дно h 207, выходит на скат щеки
    kq = np.stack([au - 78, np.abs(z + 214) - 44], 1) + 10; pocket = np.hypot(*np.maximum(kq, 0).T) + np.minimum(kq.max(1), 0) - 10
    return np.maximum(f, -_rmax(np.maximum(pocket, z + 179), 207.0 - h, 4.0))


def _rnd(Q, poly, r):
    """Многоугольник со скруглёнными углами r: поле внутреннего отступа, раздутое обратно."""
    c = np.mean(poly, 0); V = np.array(poly, float); n = len(V); A = 0.5 * np.sum(V[:, 0] * np.roll(V[:, 1], -1) - np.roll(V[:, 0], -1) * V[:, 1]); V = V if A > 0 else V[::-1]
    e = np.roll(V, -1, 0) - V; e /= np.linalg.norm(e, axis=1)[:, None]; N = np.c_[-e[:, 1], e[:, 0]]; I = []          # N — внутрь
    for i in range(n):
        a, b = N[i - 1], N[i]; M_ = np.array([a, b]); I.append(np.linalg.solve(M_, [a @ V[i] + r, b @ V[i] + r]))
    return SD.poly2d(Q, I) - r


def lever_fn(P):
    """Поле отливки рычага в метрах: приливы стопорных болтов и расточки с припуском 2 мм — начисто их режет lever_mesh."""
    Q = P * 1e3; u, h, z = Q.T; f = lever_solid(Q)
    for ez, sg in ((EYE_CYL[1], -1), (EYE_TIE[1], 1)):
        q = np.hypot(u, z - ez * 1e3 - sg * 60); top = (T_FLAG + H_EYE + 0.0115 + 0.002) * 1e3; f = np.minimum(f, np.maximum(q - PAD_R * 1e3, np.maximum(h - top, 176 - h))); f = np.maximum(f, 30.0 - np.hypot(u, z - ez * 1e3))
    return np.maximum(f, 50.5 - np.hypot(u, z)) / 1e3


_LEVER = {}


def lever_mesh(step=0.003, clean=True):
    """Рычаг 561-40-81311 в своих осях (u, h, dz): отливка полем расстояний, посадочные места — резцом. Обе стороны — одна сетка (зеркально)."""
    import hashlib, inspect
    key = hashlib.sha1((''.join(inspect.getsource(q) for q in (lever_solid, lever_fn, lever_mesh, _rnd, _rmax, _rmin)) + repr([v for k, v in sorted(globals().items()) if k[:3] == 'LV_'] + [PLATE, LEVER_BOLTS, H_SEAT, H_CHEEK, H_BOT, H_JOINT, step, clean])).encode()).hexdigest()[:12]
    cf = os.path.join(os.environ['SUSP_CACHE'], f'lever_{key}.npz') if os.environ.get('SUSP_CACHE') else None
    if key not in _LEVER and cf and os.path.exists(cf):
        z = np.load(cf); _LEVER[key] = (z['v'], z['f'].tolist())
    if key not in _LEVER:
        bm = SD.Grid((0, 0, 0), np.eye(3), (-0.2060371, -0.0240371, -0.7120371), (0.206, H_JOINT + 0.006, 0.184), step).mesh_fn(lever_fn)
        done, isl = set(), []
        for q in bm.verts:                                   # крошки сетки — убрать, тело одно
            if q in done: continue
            st, comp = [q], [q]; done.add(q)
            while st:
                for ed in st.pop().link_edges:
                    for y in ed.verts:
                        if y not in done: done.add(y); st.append(y); comp.append(y)
            isl.append(comp)
        isl.sort(key=len); assert all(len(q) < 60 for q in isl[:-1]), [len(q) for q in isl]
        bmesh.ops.delete(bm, geom=[y for q in isl[:-1] for y in q], context='VERTS')
        if clean:                                            # резец: плоскость стыка, паз, расточки, цековки, отверстия — отдельным телом каждый
            def lathe(c, prof, seg):                         # тело вращения вокруг вертикали: профиль (r, h) снизу вверх
                b = bmesh.new(); R_ = [[b.verts.new((c[0] + r * math.cos(2 * math.pi * i / seg), h, c[1] + r * math.sin(2 * math.pi * i / seg))) for i in range(seg)] for r, h in prof]
                for p, q in zip(R_[:-1], R_[1:]):
                    for i in range(seg): b.faces.new((p[i], p[(i + 1) % seg], q[(i + 1) % seg], q[i]))
                b.faces.new(R_[0]); b.faces.new(R_[-1]); return b
            def bx(c, hx):
                b = bmesh.new(); bmesh.ops.create_cube(b, size=2.0)
                for v in b.verts: v.co = Vector((c[0] + v.co.x * hx[0], c[1] + v.co.y * hx[1], c[2] + v.co.z * hx[2]))
                return b
            H = H_JOINT; t_ = [lathe((0, 0), [(0.0528, -0.05), (0.0528, H + 0.02)], 96)]
            for ez, sg in ((EYE_CYL[1], -1), (EYE_TIE[1], 1)): t_ += [lathe((0, ez), [(0.0320, -0.05), (0.0320, 0.22)], 64), lathe((0, ez + sg * 0.060), [(0.0072, T_FLAG + H_EYE - 0.0165), (0.0072, 0.24)], 24)]
            t_ += [lathe(q, [(0.0370, 0.10), (0.0370, H_SEAT), (0.0190, H_SEAT), (0.0190, H + 0.02)], 48) for q in LEVER_BOLTS]
            one = bmesh.new()                                # расточки и отверстия друг друга не касаются — один резец
            for b in t_:
                me = bpy.data.meshes.new('t'); b.to_mesh(me); one.from_mesh(me); b.free(); bpy.data.meshes.remove(me)
            for t in (bx((0, H + 0.02, 0), (0.25, 0.02, 0.25)), one, bx((0, 0.2151 + 0.02, 0), (0.01405, 0.02, 0.2))):
                bmesh.ops.recalc_face_normals(t, faces=t.faces[:]); va = bm.calc_volume(); SD.bool_bm(bm, t); vb = bm.calc_volume(); assert 0.85 * va < vb < va, ('рычаг кулака: объём после резца', va, vb)
            bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:]); bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.verts.index_update(); bm.verts.ensure_lookup_table()
        _LEVER[key] = (np.array([tuple(q.co) for q in bm.verts]), [[q.index for q in g.verts] for g in bm.faces]); bm.free()
        if cf: np.savez_compressed(cf, v=_LEVER[key][0], f=np.array(_LEVER[key][1]))
    return _LEVER[key]


T_FLAG = 0.1164                          # низ флажка над серединой проушины — разрез A-A


def fig_lever(coll, M, side):
    """Рычаг поворотного кулака и А-образный рычаг — рисунок LinkOne F4400-029010A / 029023A, разрез A-A стр. 160 мануала (SRU05910-00).
      • рычаг кулака 561-40-81311 (литьё, поле расстояний): плита 360 × 400 × 63 под корпусом цилиндра, 8 болтов 01011-63620 (М36×120) с шайбами 01643-33690 головками вниз,
        2 шпонки 561-40-81170; бобышка шкворня Ø143 с галтелью; плечо сводом над А-рычагом и вилка с двумя проушинами: гидроцилиндр поворота (ближняя, −379 мм) и поперечная
        тяга (−648 мм); пальцы 561-40-61531 (Ø50) с флажками сверху, втулки 561-40-61330 ×2 и пыльники 561-40-61631 ×2 на палец, стопорный болт 01010-81425 с шайбой 569-40-61710;
      • шкворень 561-40-81510 (Ø105 / Ø95), сферическая втулка 561-40-61260 (шар Ø190), кольца 07000-B2105 ×2, стопорное кольцо 04071-00210, держатель 561-40-81150 на
        3 болтах 01010-61650 (М16×150) с шайбами 01643-31645;
      • А-рычаг 561-40-81121 / 81111: гнездо шкворня R 145, ветви и проушины опор B и C (Ø206 × 92), втулки 07137-06010 (шар Ø120), кольца 07000-B2060 ×2, пыльники 561-40-61610 ×2.
    Размеры — docs/measure/front_on_frame_v3.md. До 22.12.2026 проушины рычага стояли на 0,16 м выше, вилка имела одну щеку. ОЦЕНКА: полуширины плеча ниже плиты, форма кармана за
    плитой, длины и сечение ветвей А-рычага (ветви — литая плита 115 мм)."""
    s = SIDE[side]; sx = s['sx']; HW._fig(s['lever'])
    ST, RB = M['steel'], M['rubber']; cx, cz = sx * RX, FZ
    Y = Vector((0, 1, 0)); Z = Vector((0, 0, 1)); X = Vector((sx, 0, 0)); K0 = Vector((cx, YK_S, cz))
    before = set(coll.objects)
    # --- рычаг: сетка в осях (наружу, вверх, вперёд) → система стойки
    vl, fl_ = lever_mesh(); bm = bmesh.new(); vs = [bm.verts.new(B(cx + sx * q[0], YK_S + q[1], cz + q[2])) for q in vl]
    for g in fl_: bm.faces.new([vs[i] for i in g])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    _mk(_finish(_mesh_obj('lever', bm), coll, ST, 0.0, smooth_angle=50.0), 'lever', '561-40-81311')
    for u, dz in LEVER_BOLTS:
        _fasten(coll, M, '01011-63620', '01643-33690', K0 + X * u + Z * dz + Y * H_SEAT, -Y, shank=0.120)
    for sg in (1, -1):
        _mk(box(coll, 'key', (0.0279, 0.0296, 0.084), (cx, YK_S + 0.2300, cz + sg * 0.0955), ST, bevel=0.0), 'key', '561-40-81170')
    import hd785_steer_front as HST                         # вторые концы тяги и цилиндра: их проушины наклонены к пальцам на 6…7° (шар во втулке)
    J = joints(side); eye_ax = {EYE_CYL: HST.eye_axis(J['CYL'], (sx * HST.CYL_PIN[0], HST.CYL_Y, HST.CYL_PIN[1])), EYE_TIE: HST.eye_axis(J['TIE'], (sx * HST.X_TIE_IN, HST.Y_LINK, HST.Z_TIE_IN))}
    o_, a_, f_ = strut_axes(side); Ri = Matrix((o_ * sx, a_, f_))
    for (eu, ez), sg in ((EYE_CYL, -1), (EYE_TIE, 1)):
        Ce = K0 + X * eu + Y * H_EYE + Z * ez
        flag_pin_50(coll, M, Ce, Y, T_FLAG, Z * sg, 0.0045 if (eu, ez) == EYE_CYL else 0.0)
        ae = Ri @ eye_ax[(eu, ez)]
        for q in (1, -1):
            collar_bush(coll, M, Ce, Y, q); _cup(coll, M, '561-40-61631', Ce, Y, q, CUP_50, Ae=ae)
    # --- шкворень, держатель (ось стойки)
    kp = _rev(coll, 'kingpin', [(0, -0.0690), (0.0500, -0.0690), (0.0525, -0.0665), (0.0525, 0.2145), (0.0475, 0.2145), (0.0475, H_JOINT - 0.0005), (0, H_JOINT - 0.0005)], K0, Y, ST, 48)
    hd = _rev(coll, 'holder', [(0, -0.0900), (0.0550, -0.0900), (0.0550, -0.1030), (0.0700, -0.1030), (0.0700, -0.0850), (0.0640, -0.0718), (0.0490, -0.0718), (0.0490, -0.0692), (0, -0.0692)], K0, Y, ST, 48)
    for k in range(3):
        px, pz = _polar(cx, cz, 0.032, 90.0 + 120.0 * k); Q = Vector((px, YK_S, pz))
        _hole(coll, ST, hd, Q, Y, 0.0085, -0.3, 0.0, 12); _hole(coll, ST, kp, Q, Y, 0.0081, -0.3, 0.062, 12)
        _fasten(coll, M, '01010-61650', '01643-31645', Q - Y * 0.0900, -Y, shank=0.150)
    _mk(kp, 'kingpin', '561-40-81510'); _mk(hd, 'holder', '561-40-81150')
    Mx = _strut_matrix(side, False)
    for o in [o for o in coll.objects if o not in before]:
        o.matrix_world = Mx @ o.matrix_world
    # --- А-рычаг (машинные координаты)
    Kv = Vector(S2W(side, tuple(K0))); aS = strut_axes(side)[1]
    J = joints(side); Bc, Cc = Vector(J['B']), Vector(J['C'])
    nrm = (Bc - Kv).cross(Cc - Kv).normalized(); nrm = nrm if nrm.y > 0 else -nrm                      # ось гнезда шкворня — по нормали плиты рычага
    _torus(coll, RB, 'oring', '07000-B2105', Kv, aS, 0.0549, 0.0020, 0.0620); _torus(coll, RB, 'oring', '07000-B2105', Kv, aS, 0.0549, 0.0020, -0.0620)
    sph_bushing(coll, ST, '561-40-61260', Kv, nrm, aS, 0.095, 0.0526, 0.0716, 0.105, 0.0550, 0.0620)
    _ring(coll, ST, 'snapring', '04071-00210', Kv, nrm, 0.1085, 0.0970, -0.0593, -0.0553, seg=48)
    for Cj, AJ in ((Bc, Z), (Cc, axis_C(side))):
        sph_bushing(coll, ST, '07137-06010', Cj, AJ, AJ, 0.060, 0.0301, 0.0500, 0.0680, 0.0320, 0.0430)
        for sg in (1, -1):
            _torus(coll, RB, 'oring', '07000-B2060', Cj, AJ, 0.0322, 0.0019, sg * 0.0430)
            _cup(coll, M, '561-40-61610', Cj, AJ, sg, CUP_60)
    arm = arm_mesh(coll, ST, side)                          # тело, гнездо, шейки, проушины и приливы — одна отливка
    for Pf, t_, n_, v_ in arm_pads(side):
        for q in (-1, 1): _hole(coll, ST, arm, Pf + t_ * (q * 0.0235), -n_, 0.0051, -0.01, 0.030, 16)
    cut(arm, _rev(coll, 'tmp_cut', [(0.0, -0.2000), (0.1052, -0.2000), (0.1052, 0.0553), (0.0990, 0.0553), (0.0990, 0.0570), (0.1080, 0.0690), (0.1080, 0.1200), (0.0, 0.1200)], Kv, nrm, ST, 96))    # гнездо обоймы начисто
    for Cj, AJ in ((Bc, Z), (Cc, axis_C(side))):              # проушины Ø136,4 с фаской 1,5 — тоже резцом: сетка поля даёт рваную кромку
        cut(arm, _rev(coll, 'tmp_cut', [(0.0, -0.0700), (0.0697, -0.0700), (0.0697, -0.0460), (0.0682, -0.0445), (0.0682, 0.0445), (0.0697, 0.0460), (0.0697, 0.0700), (0.0, 0.0700)], Cj, AJ, ST, 96))
    cut(arm, _rev(coll, 'tmp_cut', [(0.1040, -0.0596), (0.1088, -0.0596), (0.1088, -0.0550), (0.1040, -0.0550)], Kv, nrm, ST, 48))   # канавка кольца 04071-00210
    _mk(arm, 'arm', s['arm'])                              # вершина, ветви и проушины — одна деталь


# Система стойки: ось вертикальна, x = ±RX, центр втулки K на высоте YK_S, проушина штока — на EYE_S; в машину её ставит _strut_matrix.
EYE_S = YK_S + S_KP                          # центр проушины штока в системе стойки (после поворота)


def strut_axes(side):
    """Орты стойки в машинных осях: наружу (в плоскости оси стойки и оси колеса), вверх вдоль оси шкворня (K → A), вперёд. До 22.12.2026 «вперёд» брали в
    продольной плоскости — цапфа расходилась с осью колеса на 0,24°."""
    sx = SIDE[side]['sx']; a = Vector((sx * (X_TOP - X_KP), Y_TOP - Y_KP, Z_TOP - Z_KP)).normalized()
    o = Vector((sx, 0.0, 0.0)); o = (o - a * a.dot(o)).normalized()               # наружу — проекция оси колеса: цапфа с корпусом заодно, колесо строго поперёк машины
    return o, a, (o * sx).cross(a)


def _strut_matrix(side, spin):
    """Система стойки (ось вертикальна, x = ±RX, проушина штока на высоте EYE_S) → машина: поворот осей на strut_axes (поперечный
    и продольный наклон), перенос проушины в A. spin: разворот на 90° вокруг оси стойки (наружная сторона → вперёд: блок клапанов и трубки уходят от шины)."""
    sx = SIDE[side]['sx']; o, a, f = strut_axes(side); ex = o * sx
    eye = Vector((sx * RX, -FZ, EYE_S)); T = Matrix.Translation                                    # Blender (x, −z, y)
    cols = [Vector(B(*ex)), -Vector(B(*f)), Vector(B(*a))]                                         # образы осей Blender X, Y (= −z машины), Z
    R = Matrix(((cols[0].x, cols[1].x, cols[2].x), (cols[0].y, cols[1].y, cols[2].y), (cols[0].z, cols[1].z, cols[2].z))).to_4x4()
    Mx = T(Vector(B(sx * X_TOP, Y_TOP, Z_TOP))) @ R @ T(-eye)
    if spin:
        Mx = Mx @ T(eye) @ Matrix.Rotation(-sx * math.pi / 2, 4, 'Z') @ T(-eye)
    return Mx


def axis_C(side):
    """Ось пальца передней опоры C А-рычага в плане: AX_C от продольной (наружу-вперёд ↔ внутрь-назад), вид сверху [159]."""
    return Vector((SIDE[side]['sx'] * math.sin(AX_C), 0.0, math.cos(AX_C)))


def S2W(side, p, spin=False):
    """Точка системы стойки (x, y, z машины до переноса) → машинные координаты после _strut_matrix."""
    b = _strut_matrix(side, spin) @ Vector(B(*p))
    return (b.x, b.z, -b.y)


def joints(side):
    """Узловые точки подвески одной стороны (машинные координаты) — для рулевой трапеции и опор рамы."""
    sx = SIDE[side]['sx']; cx = sx * RX
    e = lambda E: (cx + sx * E[0], YK_S + H_EYE, FZ + E[1])     # середина вилки
    return dict(A=(sx * X_TOP, Y_TOP, Z_TOP), K=S2W(side, (cx, YK_S, FZ)),
                B=(sx * PIV_B[0], PIV_B[1], PIV_B[2]), C=(sx * PIV_C[0], PIV_C[1], PIV_C[2]),
                TIE=S2W(side, e(EYE_TIE)), CYL=S2W(side, e(EYE_CYL)), TIE_S=e(EYE_TIE), CYL_S=e(EYE_CYL), YB=YB_S)


def arm_axes(side):
    """Оси А-рычага: K и строки (c — к проушине C, w — наружу от ветви C, h — нормаль плиты вверх); точка = K + c·E0 + w·E1 + h·E2."""
    J = joints(side); K, Bc, Cc = Vector(J['K']), Vector(J['B']), Vector(J['C'])
    v = (Bc - K).cross(Cc - K).normalized(); v = v if v.y > 0 else -v; d = (Cc - K).normalized(); n = d.cross(v).normalized()
    return K, d, (n if n.dot(Cc - Bc) > 0 else -n), v


def arm_pads(side):
    """Площадки под кронштейны ступени на наружной грани ветви C: (центр лица, вдоль ветви от K, наружу, вверх) — рис. 342: c 0,859 / 0,555, на 20 мм ниже оси шаров."""
    K, d, n, v = arm_axes(side); q = math.hypot(1.0, ARM_SL); t = (d - n * ARM_SL) / q; m = (n + d * ARM_SL) / q
    return [(K + d * c + n * (ARM_W0 - ARM_SL * c) + v * ARM_PAD_H + m * 0.012, t, m, v) for c in ARM_PAD_C]


# А-рычаг 561-40-81111 / 81121: контур снят с рис. 330 и 342 (зеркальные детали под одной камерой, привязка по расточке и проушинам 0,04…0,24 пкс, масштаб 292 / 310 пкс/м;
# два рисунка сходятся до 5…10 мм), высоты — разрез A-A стр. 160 и рис. 342, проушины — B-B стр. 160. Таблица — docs/measure/arm_81111.md. Местные оси (c, w, h) — arm_axes.
ARM_W0, ARM_SL = 0.1449, 0.0897                  # наружная кромка ветви C: w = ARM_W0 − ARM_SL·c
ARM_HT, ARM_HB, ARM_HP, ARM_HL = 0.036, -0.0725, 0.069, -0.0915     # верх и низ плиты, верх площадки гнезда, низ гнезда
ARM_PAD_C, ARM_PAD_H = (0.859, 0.555), -0.0205
ARM_PADO = [(0.0, 0.0, 0.146), (0.116, 0.088, 0.045), (0.088, -0.137, 0.043)]                                   # площадка гнезда — оболочка трёх кругов
ARM_INNER = [(0.545, -0.560), (0.516, -0.517), (0.484, -0.440), (0.469, -0.349), (0.483, -0.265), (0.520, -0.190), (0.585, -0.123), (0.660, -0.085), (0.730, -0.0680), (0.800, -0.064),
             (0.980, -0.0565), (1.100, -0.050), (1.200, -0.0475)]                                                # внутренняя дуга между ветвями
ARM_INNERB = [(0.545, -0.585), (0.504, -0.531), (0.470, -0.450), (0.455, -0.390), (0.460, -0.312), (0.495, -0.228), (0.562, -0.149), (0.634, -0.102), (0.704, -0.079), (0.800, -0.076),
              (0.980, -0.0700), (1.100, -0.0635), (1.200, -0.0580)]                                               # она же по нижней кромке: стенка литья с уклоном 5…18 мм (рис. 330)
ARM_EYE = [(-0.03, -0.01), (-0.03, 0.0995), (0.0375, 0.0995), (0.0395, 0.0960), (0.0415, 0.0910), (0.0455, 0.0855), (0.0455, -0.01)]    # проушина: (вдоль оси, радиус), B-B
_ARM_CACHE = {}


def _spline(P, m=6):
    P = [np.array(q, float) for q in P]; Q = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; out = []
    for a, b, c, d in zip(Q[:-3], Q[1:-2], Q[2:-1], Q[3:]):
        for t in np.arange(m) / m:
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-1]]


def _neck(s, hp, s0, R=0.0995):
    """Высота от оси шара до поверхности на расстоянии s от центра проушины: круг R → вогнутая дуга → плита hp (с s0)."""
    ro = (s0 * s0 - R * R + hp * hp) / (2 * (R - hp)); st = s0 * R / (R + ro); s = np.clip(s, 0.0, None)
    y = np.where(s <= st, np.sqrt(np.clip(R * R - np.minimum(s, st) ** 2, 0, None)), hp + ro - np.sqrt(np.clip(ro * ro - (s0 - np.clip(s, st, s0)) ** 2, 0, None)))
    return np.where(s >= s0, hp, y)


def arm_fn(P, eB, eC, aB, aC):
    c, w, h = P.T; Q = P[:, :2]; dB = eB / np.linalg.norm(eB); nB = np.array([dB[1], -dB[0]]); nB = nB if nB @ (eC - eB) < 0 else -nB       # nB — назад-внутрь, от ветви C
    uB, uC = np.array([aB[1], -aB[0]]), np.array([aC[1], -aC[0]]); uB = uB if uB @ eB > 0 else -uB; uC = uC if uC @ eC > 0 else -uC              # поперёк осей пальцев
    out = [(eC[0], 0.0395), (1.300, 0.0395), (1.170, 0.0405)] + [(q, ARM_W0 - ARM_SL * q) for q in (1.0, 0.2, 0.13)] + [(0.04, 0.10), (-0.02, 0.0), (0.03, -0.12)]
    out += [tuple(dB * 0.17 + nB * 0.054), tuple(dB * 0.22 + nB * 0.0475), tuple(dB * 0.30 + nB * 0.044), tuple(dB * 0.78 + nB * 0.044), tuple(dB * 0.88 + nB * 0.0395), tuple(eB + nB * 0.0395), tuple(eB - nB * 0.0395), tuple(dB * 0.88 - nB * 0.0395)]   # шейка у проушины — внутри её фаски
    top, low = (SD.poly2d(Q, out + [tuple(q) for q in _spline(L)] + [(1.300, -0.0395), (eC[0], -0.0395)]) for L in (ARM_INNER, ARM_INNERB))
    t = np.clip((h - ARM_HB) / (ARM_HT - ARM_HB), 0.0, 1.0); d2 = top * t + low * (1 - t); dp = SD.poly2d(Q, SD.hull_circles(ARM_PADO, 32))
    # верх и низ плиты: уступ у площадки гнезда по A-A, шейки проушин
    x = np.clip(dp / 0.062, 0.0, 1.0); g = np.interp(x, [0, 0.086, 0.19, 0.34, 0.57, 0.80, 1.0], [1, 0.76, 0.56, 0.36, 0.17, 0.05, 0.0]); g1 = np.interp(x, [0, 0.10, 0.25, 0.5, 1.0], [1.5, 1.3, 0.8, 0.35, 0.05])
    ht = ARM_HT + (ARM_HP - 0.002 - ARM_HT) * g; hb = np.full(len(c), -ARM_HB); sl = np.where(dp > 0, g1, 0.0)
    for E, dE in ((eB, uB), (eC, uC)):
        ss = (E - Q) @ dE; q = np.abs((Q - E) @ np.array([dE[1], -dE[0]])); m = (ss < 0.24) & (q < 0.09)
        ht = np.where(m, np.maximum(ht, _neck(ss, ARM_HT, 0.200)), ht); hb = np.where(m, np.maximum(hb, _neck(ss, -ARM_HB, 0.200)), hb); sl = np.where(m, np.maximum(sl, 0.8), sl)
    nrm = np.sqrt(1 + sl * sl); side = d2 + 0.010 * (ARM_HT - h)                                                  # уклон боковых стенок к низу — A-A
    f = SD.smax(side, SD.smax((h - ht) / nrm, (-hb - h) / nrm, 0.0), 0.011)
    f = SD.smin(f, SD.extrude(dp, h, ARM_HB, ARM_HP, 0.006), 0.012)
    f = SD.smin(f, SD.extrude(np.hypot(c + 0.008, w) - 0.137, h, ARM_HL, 0.0, 0.004), 0.022)                      # нижний пояс гнезда с галтелью R 17
    for E, dE in ((eB, uB), (eC, uC)):
        rel = Q - E; ax = np.abs(rel @ np.array([dE[1], -dE[0]])); al = rel @ dE; f = SD.smin(f, SD.poly2d(np.c_[ax, np.hypot(al, h)], ARM_EYE), 0.003)
        f = np.minimum(f, SD.poly2d(np.c_[np.hypot(al, rel @ np.array([dE[1], -dE[0]])), h], [(-0.03, 0.090), (0.0205, 0.090), (0.0205, 0.0985), (0.0155, 0.1050), (-0.03, 0.1050)]))    # бобышка сверху, B-B
    f = np.minimum(f, SD.poly2d(np.c_[np.hypot(c - 0.195, w + 0.099), h], [(-0.03, 0.02), (0.0205, 0.02), (0.0205, 0.0365), (0.0155, 0.0425), (-0.03, 0.0425)]))                      # такая же на плите
    q = math.hypot(1.0, ARM_SL); z = (w - ARM_W0 + ARM_SL * c) / q
    for cc in ARM_PAD_C:                                                                                          # площадки под кронштейны ступени, фаска 8 мм
        a = np.abs(((c - cc) - ARM_SL * (w - ARM_W0 + ARM_SL * cc)) / q); b = np.abs(h - ARM_PAD_H); k = np.clip(z - 0.004, 0.0, 0.008)
        f = SD.smin(f, np.maximum(np.maximum(a - 0.0550 + k, b - 0.0300 + k) * 0.75, np.maximum(z - 0.012, -0.030 - z)), 0.004)
    # защита порта смазки: полукольцо R 55, лицо на w 0,160, снизу открыто; внутри бобышка порта Ø32
    rg = np.hypot(c - 0.073, h - 0.002); arch = np.where(h > 0.002, rg, np.abs(c - 0.073)) - 0.055
    f = SD.smin(f, SD.smax(np.maximum(arch, -0.032 - h), np.maximum(w - 0.160, 0.100 - w), 0.014), 0.005)
    cav = np.where(h > 0.002, rg, np.abs(c - 0.073)) - 0.033; f = SD.smax(f, -np.maximum(np.maximum(cav, 0.138 - w), -0.030 - h), 0.004)
    f = np.minimum(f, SD.extrude(rg - 0.016, w, 0.120, 0.1500, 0.002)); f = np.maximum(f, -np.maximum(rg - 0.0050, 0.128 - w))
    e = np.array([-0.718, 0.696]); u = Q @ np.array([0.696, 0.718]); f = SD.smin(f, SD.extrude(SD.poly2d(np.c_[u, h + 0.021], SD.hull_circles([(0.0025, 0.0045, 0.0160), (-0.0155, 0.0175, 0.003), (-0.0155, -0.0175, 0.003), (0.0155, -0.0175, 0.003)], 16)), Q @ e, 0.120, 0.154, 0.003), 0.003)                # прилив на наружной стороне гнезда
    # расточки: гнездо Ø210,4 под сферическую втулку снизу до упора h +0,0553, выше — кольцо R 100 с фаской; проушины Ø136,4
    r = np.hypot(c, w); bore = SD.poly2d(np.c_[r, h], [(-0.05, -0.2), (0.1030, -0.2), (0.1030, 0.0530), (0.0970, 0.0530), (0.0970, 0.0565), (0.1055, 0.0690), (0.1055, 0.2), (-0.05, 0.2)]); f = np.maximum(f, -bore)
    for E, dE in ((eB, uB), (eC, uC)):
        al = (Q - E) @ dE; ax = np.abs((Q - E) @ np.array([dE[1], -dE[0]])); f = np.maximum(f, -np.maximum(np.hypot(al, h) - 0.0660, ax - 0.080))    # без предела по длине ось B задевает проушину C
    return f


def arm_mesh(coll, mat, side, step=0.0035):
    K, d, n, v = arm_axes(side); J = joints(side); b = Vector(J['B']) - K; eB = np.array([b.dot(d), b.dot(n)]); eC = np.array([(Vector(J['C']) - K).length, 0.0])
    aB, aC = (np.array([q.dot(d), q.dot(n)]) for q in (Vector((0, 0, 1)), axis_C(side))); aB, aC = aB / np.linalg.norm(aB), aC / np.linalg.norm(aC)
    aB, aC = aB * math.copysign(1, aB[0]), aC * math.copysign(1, aC[1])
    import hashlib, inspect                                  # готовая сетка — из SUSP_CACHE, пока не менялись контур и поле
    key = hashlib.sha1((''.join(inspect.getsource(q) for q in (arm_fn, _neck, _spline)) + repr((eB.round(6).tolist(), eC.round(6).tolist(), aB.round(5).tolist(), aC.round(5).tolist(), step, ARM_W0, ARM_SL, ARM_HT, ARM_HB, ARM_HP, ARM_HL, ARM_PAD_C, ARM_PAD_H, ARM_PADO, ARM_INNER, ARM_INNERB, ARM_EYE))).encode()).hexdigest()[:12]
    cf = os.path.join(os.environ['SUSP_CACHE'], f'arm_{key}.npz') if os.environ.get('SUSP_CACHE') else None
    if 'arm' not in _ARM_CACHE and cf and os.path.exists(cf):
        z = np.load(cf); _ARM_CACHE['arm'] = ([tuple(q) for q in z['v'].tolist()], z['f'].tolist())
    if 'arm' not in _ARM_CACHE:                             # обе стороны — одна сетка, зеркально
        bm = SD.Grid((0, 0, 0), np.eye(3), (-0.160, eB[1] - 0.105, ARM_HL - 0.002), (eC[0] + 0.102, 0.170, 0.108), step).mesh_fn(lambda P: arm_fn(P, eB, eC, aB, aC))
        done, isl = set(), []                                # крошки сетки (доли мм³) — убрать, тело одно
        for q in bm.verts:
            if q in done: continue
            st, comp = [q], [q]; done.add(q)
            while st:
                for ed in st.pop().link_edges:
                    for y in ed.verts:
                        if y not in done: done.add(y); st.append(y); comp.append(y)
            isl.append(comp)
        isl.sort(key=len); assert all(len(q) < 60 for q in isl[:-1]), [len(q) for q in isl]
        bmesh.ops.delete(bm, geom=[y for q in isl[:-1] for y in q], context='VERTS'); bm.verts.index_update()
        bm.verts.ensure_lookup_table(); _ARM_CACHE['arm'] = ([tuple(q.co) for q in bm.verts], [[q.index for q in f.verts] for f in bm.faces]); bm.free()
        if cf: np.savez_compressed(cf, v=np.array(_ARM_CACHE['arm'][0]), f=np.array(_ARM_CACHE['arm'][1]))
    V, Fc = _ARM_CACHE['arm']; bm = bmesh.new(); vs = [bm.verts.new(B(*(K + d * a + n * w + v * h))) for a, w, h in V]
    for f in Fc: bm.faces.new([vs[k] for k in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return _finish(_mesh_obj('arm', bm), coll, mat, 0.0, smooth_angle=40.0)


def build_front(coll, M):
    """Стойки целиком — hd785_strut.fig_strut (рис. 029005…029009 / 029018…029022), рычаги с А-рычагами — здесь."""
    import hd785_strut as ST_
    for side in ('R', 'L'):
        ST_.fig_strut(coll, M, side)
        fig_lever(coll, M, side)
    return coll


# ---------------------------------------------------------------- контроль пересечений (числом)
def _inside(bvh, p, d):
    """Чётность пересечений луча с поверхностью; повтор в той же точке (ребро между двумя гранями) — один раз."""
    n, q, last = 0, p, None
    for _ in range(64):
        loc, _nrm, _idx, _dist = bvh.ray_cast(q, d)
        if loc is None:
            break
        if last is None or (loc - last).length > 1e-6:
            n += 1
            last = loc
        q = loc + d * 1e-5
    return n % 2 == 1


def penetration_report(coll, samples=200, seed=5, min_hits=2):
    """Пары деталей с общим объёмом: случайные точки в пересечении габаритов, проверка «внутри обеих» (лучи).
    Возвращает список (имя_1, имя_2, число_точек, оценка_объёма_м3)."""
    rnd = random.Random(seed)
    d = Vector((0.5773, 0.5774, 0.5772)).normalized()
    items = []
    for o in coll.objects:
        if o.type != 'MESH' or not o.data.vertices:
            continue
        Mw = o.matrix_world
        cs = [Mw @ Vector(c) for c in o.bound_box]
        lo = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
        hi = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
        bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(Mw)
        items.append((o, lo, hi, BVHTree.FromBMesh(bm)))
        bm.free()
    out = []
    for i in range(len(items)):
        oi, loi, hii, bi = items[i]
        for j in range(i + 1, len(items)):
            oj, loj, hij, bj = items[j]
            lo = Vector((max(loi.x, loj.x), max(loi.y, loj.y), max(loi.z, loj.z)))
            hi = Vector((min(hii.x, hij.x), min(hii.y, hij.y), min(hii.z, hij.z)))
            if min(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z) < 1e-4:   # касание граней (допуск 0,1 мм) — не пересечение
                continue
            hits = 0
            for _ in range(samples):
                p = Vector((rnd.uniform(lo.x, hi.x), rnd.uniform(lo.y, hi.y), rnd.uniform(lo.z, hi.z)))
                if _inside(bi, p, d) and _inside(bj, p, d):
                    hits += 1
            if hits >= min_hits:
                vol_box = (hi.x - lo.x) * (hi.y - lo.y) * (hi.z - lo.z)
                out.append((oi.name, oj.name, hits, vol_box * hits / samples))
    return out


if __name__ == '__main__':
    OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/susp_front'
    os.makedirs(OUT, exist_ok=True)
    reset()
    coll = collection('suspension_front')
    M = std_mats()
    build_front(coll, M)
    pen = penetration_report(coll)
    for a, b, n, v in pen:
        print('ПЕРЕСЕЧЕНИЕ', a, b, n, '%.2e м3' % v)
    print('ПЕРЕСЕЧЕНИЙ:', len(pen))
    export_glb(coll, os.path.join(OUT, 'suspension_front.glb'))
