# -*- coding: utf-8 -*-
"""Бортовой редуктор (конечная передача) заднего моста HD785-7 — СБОРКА по разрезу мануала и рисункам каталога.

Каталог [К]: F3500-011004 / 011005 (левый борт), F3500-011010 / 011011 (правый борт; состав и номера те же).
Мануал [М]: SRU05909-00, стр. 153 PDF «Конечная передача», разрез 9JY03187 в масштабе (400 dpi: 1124 пикс./м; привязка по
оси — ось вала, по x — привалочные плоскости ободьев из hd785_wheel.py: внутренний обод 1,366, наружный 2,102 м).
  1 солнечная 18 з., 2 сателлит 37 з., 3 палец сателлита, 4 коронная 96 з., 5 внутренняя ступица, 6 ступица колеса,
  7 ведущий вал; отношение 6,333 = 1 + 96/18 (коронная неподвижна, водило вращается со ступицей колеса);
  моменты: болты водила М24 824–1030 Нм, болты держателя подшипника М20 490–608 Нм; распорная втулка 51 ± 0,1 мм
  (ремонтный предел 49); боковой зазор сателлит–солнечная 0,21–0,73 (предел 0,8), сателлит–коронная 0,25–0,83 (предел 1,0).

КИНЕМАТИКА И СИЛОВОЙ ПОТОК
  вал 561-22-72410 (шлицы) → солнечная 561-22-72420 → три сателлита 561-22-72531 на пальцах 561-22-72511 (подшипники
  561-22-72520) → обкатываются по неподвижной коронной 561-22-72542 → водило 561-22-72613 → 39 болтов М24 → ступица колеса
  561-22-72715 → шпильки → ободья. Реактивный момент коронной: зубчатый венец внутренней ступицы 561-22-72314 → шлицы
  цапфы 561-22-73212 → картер моста. Ступица колеса вращается на двух конических подшипниках (561-22-62990 внутренний,
  561-22-72961 наружный), натяг — пакетом прокладок 561-22-72200 под держателем 561-22-72210 (16 болтов М20).

ЗУБЬЯ: 18 + 2·37 = 92 ≠ 96 — передача со смещением профиля (межосевое больше стандартного). По разрезу: межосевое
  0,2066 м (центр пальца), вершины сателлита r 0,1446, впадины коронной r 0,353 → модуль m = 7,25 мм (а = 28,5 m).
  Профиль зуба — упрощённый (трапеция с выпуклыми боками, 8 точек на зуб), боковой зазор модели 2–5 мм (больше паспортного);
  фазы подобраны так, что зубья входят во впадины (проверка булевым пересечением в tools/…/photo_fd.py).

Координаты — как у hd785_rear_axle.py: начало — центр оси моста; x — поперёк (левый борт +), y — вверх, z — вперёд.
Все размеры — замер по разрезу (± 10 мм по радиусу, ± 30 мм вдоль оси), кроме указанных в мануале; ОЦЕНКА помечена.
МАСШТАБ (найдено 21.12.2026, docs/measure/rear_hub_561-22-72715.md): разрез читался при 843 пкс/м (300 dpi), верно — 785 пкс/м
  (закраина обода Ø1448, плоскости ободьев 1,366 / 2,102, вид сверху моста 9JY03185 по колее). Наружный контур ступицы, приливы,
  барабан у водила и окружность болтов водила переведены в 785 пкс/м; внутреннее устройство пока в 843 пкс/м (на ≈ 7 % меньше) —
  долг ремонтного прохода.
ТОРМОЗ (F3500-011006…009) — hd785_rear_brake.py; ступица колеса охватывает наружный барабан тормоза колоколом (x 1,326…1,566).
"""
import os
import math
import bmesh
import bpy
from mathutils import Vector

import hd785_frame as HF
from hd785_frame import _rev, _tube, _cyl, _bolt, _washer, _prism_zy, _circ, _obj, _volume_of

STEEL, RUBBER = 7850.0, 1150.0
TINY = HF.TINY
FIGS = {1: ("F3500-011004", "F3500-011005"), -1: ("F3500-011010", "F3500-011011")}

# ---- зацепление (см. заголовок) ----
N_SUN, N_PL, N_RING = 18, 37, 96
MOD = 0.00725
A_C = 28.5 * MOD                      # межосевое 0,2066
RA_P, RF_P = 0.1446, 0.1446 - 2.25 * MOD          # сателлит: вершины / впадины
CLR = 0.25 * MOD
RA_S, RF_S = A_C - RF_P - CLR, A_C - RA_P - CLR   # солнечная
RF_R, RA_R = A_C + RA_P + CLR, A_C + RF_P + CLR   # коронная: впадины (больший r) / вершины
P_LIN = 0.0220                        # шаг по дуге на начальной окружности пары сателлит–коронная, м
RATIO = 1.0 + N_RING / N_SUN

# ---- осевые станции (x, м) ----
X_SPF0, X_SPF1 = 1.038, 1.088         # фланец цапфы у картера (торец трубы картера x 1,038)
X_IF0, X_IF1 = 1.326, 1.366           # фланец ступицы под внутренний обод (привалочная плоскость 1,366); X_IF0 — прежний, не используется
X_IB0, X_IB1 = 1.528, 1.621           # внутренний подшипник 561-22-62990
X_OB0, X_OB1 = 1.924, 2.009           # наружный подшипник 561-22-72961
X_SP_END = 2.0575                     # торец цапфы
X_OF0, X_OF1 = 2.062, 2.102           # наружная грань приливов = привалочная плоскость наружного обода 2,102; X_OF0 — прежний, не используется
X_RG0, X_RG1 = 2.094, 2.273           # коронная
X_HT1 = 2.128                         # конец зубчатого венца внутренней ступицы
X_CI0, X_CI1 = 2.098, 2.127           # внутренняя щека водила
X_PL0, X_PL1 = 2.135, 2.269           # сателлит (ширина 0,134)
X_CD0, X_CD1 = 2.277, 2.317           # диск водила = торец ступицы колеса
X_CV1 = 2.329                         # крышка 561-22-72622 (12 мм)
R_SHAFT = 0.0436                      # вал Ø87
R_PINP = 0.050                        # палец сателлита Ø100
R_PLB = 0.090                         # расточка сателлита Ø180 (стопорное кольцо 04071-00180 — для отверстия Ø180)
R_STUD, D_PAIR, NPAIR = 0.505, 0.07, 10   # шпильки ободьев — как в hd785_wheel.py
R_CB = 0.440                          # окружность 39 болтов водила [С15] (было 0,415 — масштаб 843 пкс/м)
# ---- наружный контур ступицы 561-22-72715 (21.12.2026): разрез 9JY03187 при 785 пкс/м и вид сверху моста 9JY03185,
# docs/measure/rear_hub_561-22-72715.md С1…С19. Внутреннее устройство пока в прежнем масштабе 843 пкс/м (долг ремонтного прохода)
X_IFS, X_IFT = 1.3112, 1.3316          # внутренний фланец: торец ступени / торец тонкой части [С3]
R_IF, R_IFS = 0.539, 0.481             # верх внутреннего фланца [С1] / верх ступени [С4 ОЦЕНКА]
R_IDN, X_IDN = 0.468, 1.452            # барабан у фланца под лепестком обода, шайбами и гайками внутреннего колеса [С5 ОЦЕНКА]
R_ID = 0.474                           # внутренний барабан [С6]
R_NECK = 0.3096                        # шейка [С8]
R_DRUM = 0.467                         # барабан у водила [С14]
R_BELL = 0.412                         # расточка «колокола» над тормозом (прежняя; по разрезу при 785 пкс/м — 0,443)
X_LUG0, R_LUG, W_LUG = 2.0127, 0.536, 0.140   # приливы: внутренняя грань, верх, ширина [С10…С12]
X_PK_HB = 1.598                        # карман под головки 36 болтов М20 держателя тормоза: x 1,566…1,598, r 0,330…0,402
WIN_IF = (0.515, 0.050, 0.0175)        # 2 окна внутреннего фланца: R, полудлина, полуширина [С16 ОЦЕНКА]
X_C23, A_C23 = 1.505, math.pi / 2      # крышка 23 на внутреннем барабане: середина по x, угол (до поворота узла) [С17, С18]
TH_ASM = math.radians(252.0)          # поворот узла вокруг оси: кронштейн вентиля (строится на угле 0) → просвет ободьев, где идёт удлинитель
PL_ANG = tuple(math.radians(q) for q in (198.0, 318.0, 78.0))   # углы сателлитов до поворота; после него первый — вверху (разрез 9JY03187)


def _tooth_half(depth_frac):
    """Полутолщина зуба по дуге (м): depth_frac 0 — вершина, 1 — впадина."""
    return P_LIN * (0.13 + 0.18 * depth_frac ** 0.8)


def gear_outline(N, r_tip, r_root, phase, internal=False):
    """Контур зубчатого венца [(z, y)], против часовой стрелки. phase — угол центра одного из зубьев (от +z к +y).
    internal: зуб направлен к оси (r_tip < r_root)."""
    pts = []
    pitch = 2 * math.pi / N
    for k in range(N):
        c = phase + k * pitch
        prof = []
        for f in (1.0, 0.55, 0.2, 0.0):                       # от впадины к вершине (левая сторона зуба)
            r = r_tip + (r_root - r_tip) * f
            prof.append((r, _tooth_half(f) / r))
        left = [(r, c - h) for r, h in prof]
        right = [(r, c + h) for r, h in prof[::-1]]
        for r, a in left + right:
            pts.append((r * math.cos(a), r * math.sin(a)))
    return pts


def _poly_ccw(p):
    s = sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))
    return p if s > 0 else p[::-1]


def _shift(p, cz, cy):
    return [(z + cz, y + cy) for z, y in p]


def _rv(bm, sx, prof, seg=72):
    """Тело вращения вокруг оси моста: prof — замкнутый контур [(x, r)] при sx = +1."""
    _rev(bm, (0.0, 0.0, 0.0), (float(sx), 0.0, 0.0), [(max(r, TINY), x) for x, r in prof], seg)


def _drop_slivers(o, vmin=1e-8):
    """Удаляет из сетки отдельные оболочки нулевого объёма (< vmin м³) — остатки булева вычитания по осям отверстий."""
    b_ = bmesh.new(); b_.from_mesh(o.data); b_.verts.ensure_lookup_table()
    seen, kill = set(), []
    for v in b_.verts:
        if v.index in seen:
            continue
        st, vs = [v], []
        seen.add(v.index)
        while st:
            q = st.pop(); vs.append(q)
            for e in q.link_edges:
                w = e.other_vert(q)
                if w.index not in seen:
                    seen.add(w.index); st.append(w)
        fs = {f for q in vs for f in q.link_faces}
        vol = sum(f.verts[0].co.dot(f.verts[i].co.cross(f.verts[i + 1].co)) for f in fs for i in range(1, len(f.verts) - 1)) / 6.0
        ext = sorted(max(q.co[i] for q in vs) - min(q.co[i] for q in vs) for i in range(3))
        if len(vs) < 5000 and (abs(vol) < vmin or ext[1] < 5e-4):       # нулевой объём или «игла» вдоль оси отверстия
            kill += vs
    if kill:
        bmesh.ops.delete(b_, geom=kill, context="VERTS"); b_.to_mesh(o.data)
    b_.free()
    return len(kill)


def _cyl_closed(bm, base, a, r, L, seg=16):
    """Сплошной цилиндр-резец с плоскими торцами. 21.12.2026: резцом был HF._cyl — тело вращения с осевым каналом r 0,1 мм (TINY),
    после вычитания в каждом отверстии оставалась «игла» по оси (род ступицы 84 вместо 80, ложные пересечения с болтами)."""
    a = Vector(a).normalized(); base = Vector(base)
    u = a.orthogonal().normalized(); w = a.cross(u)
    r0, r1 = [], []
    for k in range(seg):
        t = 2 * math.pi * k / seg
        d = u * (r * math.cos(t)) + w * (r * math.sin(t))
        r0.append(bm.verts.new(HF._bl(base + d))); r1.append(bm.verts.new(HF._bl(base + a * L + d)))
    bm.faces.new(r0[::-1]); bm.faces.new(r1)
    for k in range(seg):
        j = (k + 1) % seg
        bm.faces.new((r0[k], r0[j], r1[j], r1[k]))


def _cut(o, cutters, rho=STEEL):
    """Булево вычитание (EXACT): cutters — [(точка, ось, r, длина, сегментов)] — цилиндры от точки вдоль оси."""
    bm = bmesh.new()
    for base, a, r, L, seg in cutters:
        _cyl_closed(bm, Vector(base), Vector(a).normalized(), r, L, seg)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new("cut"); bm.to_mesh(me); bm.free()
    t = bpy.data.objects.new("cut", me); bpy.context.scene.collection.objects.link(t)
    m = o.modifiers.new("cut", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = t
    new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.remove(m); old = o.data; o.data = new; bpy.data.meshes.remove(old)
    b_ = bmesh.new(); b_.from_mesh(o.data); bmesh.ops.remove_doubles(b_, verts=list(b_.verts), dist=2e-6)
    bmesh.ops.dissolve_degenerate(b_, edges=list(b_.edges), dist=1e-6); b_.to_mesh(o.data); b_.free()
    bpy.data.objects.remove(t, do_unlink=True); bpy.data.meshes.remove(me)
    _drop_slivers(o)
    for p in o.data.polygons:
        p.use_smooth = False
    o["mass"] = float(_volume_of(o) * rho)
    if os.environ.get("FDDBG"):
        b_ = bmesh.new(); b_.from_mesh(o.data); print("DBG", o.name[:30], "nm", sum(1 for e in b_.edges if not e.is_manifold), "v", len(b_.verts)); b_.free()
    return o


def _union(o, bm2, rho=STEEL):
    """Булево объединение (EXACT) готовой детали с телом bm2 — одно замкнутое тело вместо набора пересекающихся."""
    bmesh.ops.recalc_face_normals(bm2, faces=list(bm2.faces))
    me = bpy.data.meshes.new("uni"); bm2.to_mesh(me); bm2.free()
    t = bpy.data.objects.new("uni", me); bpy.context.scene.collection.objects.link(t)
    m = o.modifiers.new("uni", "BOOLEAN"); m.operation = "UNION"; m.solver = "EXACT"; m.object = t
    new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.remove(m); old = o.data; o.data = new; bpy.data.meshes.remove(old)
    b_ = bmesh.new(); b_.from_mesh(o.data); bmesh.ops.remove_doubles(b_, verts=list(b_.verts), dist=2e-6)
    bmesh.ops.dissolve_degenerate(b_, edges=list(b_.edges), dist=1e-6); b_.to_mesh(o.data); b_.free()
    bpy.data.objects.remove(t, do_unlink=True); bpy.data.meshes.remove(me)
    for p in o.data.polygons:
        p.use_smooth = False
    o["mass"] = float(_volume_of(o) * rho)
    if os.environ.get("FDDBG"):
        b_ = bmesh.new(); b_.from_mesh(o.data); print("DBG", o.name[:30], "nm", sum(1 for e in b_.edges if not e.is_manifold), "v", len(b_.verts)); b_.free()
    return o


def _oring(bm, base, a, ID, cs=0.0035, seg=96):
    """O-ring: тор с внутр. Ø ID и радиусом сечения cs; 96 сегментов — чтобы многоугольник не врезался в шейку."""
    Rc = ID / 2 + cs
    _rev(bm, base, a, [(Rc + cs * math.cos(2 * math.pi * i / 16), cs * math.sin(2 * math.pi * i / 16)) for i in range(16)], seg)


def _ring_pts(n, r, a0=0.0):
    """n точек по окружности r: [(угол, y, z)] — y = r·sin, z = r·cos (угол от +z к +y)."""
    return [(a0 + 2 * math.pi * k / n, r * math.sin(a0 + 2 * math.pi * k / n), r * math.cos(a0 + 2 * math.pi * k / n)) for k in range(n)]


def _taper_bearing(bm, sx, x0, x1, r_in, r_out, n, big_end_out):
    """Конический роликоподшипник одним объектом: наружное кольцо, внутреннее кольцо с бортами, n роликов.
    big_end_out — большой торец роликов обращён наружу (+x при sx = 1)."""
    w = x1 - x0
    t = (r_out - r_in)
    ra, rb = r_in + 0.30 * t, r_in + 0.52 * t                 # дорожка внутреннего кольца: малый / большой конец
    ca, cb = r_in + 0.58 * t, r_in + 0.80 * t                 # дорожка наружного кольца
    xa, xb = (x0, x1) if big_end_out else (x1, x0)            # xa — сторона малого конца
    d = 1 if xb > xa else -1
    cup = [(xa, ca), (xb, cb), (xb, r_out), (xa, r_out)]
    cone = [(xa, r_in), (xa, ra + 0.004), (xa + d * 0.10 * w, ra + 0.004), (xa + d * 0.10 * w, ra), (xb - d * 0.16 * w, rb),
            (xb - d * 0.16 * w, rb + 0.008), (xb, rb + 0.008), (xb, r_in)]
    _rv(bm, sx, cup, 120); _rv(bm, sx, cone, 96)
    rr_a, rr_b = (ca - ra) / 2 - 0.0004, (cb - rb) / 2 - 0.0004
    ma, mb = (ca + ra) / 2, (cb + rb) / 2
    xs, xe = xa + d * 0.13 * w, xb - d * 0.19 * w
    for k in range(n):
        th = 2 * math.pi * k / n
        e = Vector((0.0, math.sin(th), math.cos(th)))
        p0 = Vector((sx * xs, 0, 0)) + e * ma
        p1 = Vector((sx * xe, 0, 0)) + e * mb
        ax = (p1 - p0); L = ax.length
        _rev(bm, p0, ax, [(TINY, 0), (rr_a, 0), (rr_b, L), (TINY, L)], 14)


def build_side(coll, M, sx):
    """Один борт: sx = +1 левый (F3500-011004/005), −1 правый (011010/011). Возвращает список объектов."""
    F4, F5 = FIGS[sx]
    side, sx = sx, 1                     # геометрия одна: правый борт — тот же узел (те же номера), развёрнутый на 180° вокруг вертикали
    out = []
    X = Vector((float(sx), 0.0, 0.0))

    def P(x, y=0.0, z=0.0):
        return Vector((sx * x, y, z))

    def emit(fig, label, num, bm, mat="steel", rho=STEEL, smooth=True):
        o = _obj(coll, M, "%s@%s@%s" % (label, num, fig), bm, mat, rho, smooth)
        out.append(o)
        return o

    def xr(x0, x1):
        return sorted((sx * x0, sx * x1))

    def stud_pts():
        pts = []
        for a, y, z in _ring_pts(NPAIR, R_STUD, math.pi / NPAIR):
            for dt in (-D_PAIR / 2, D_PAIR / 2):
                pts.append((y + math.cos(a) * dt, z - math.sin(a) * dt))
        return pts

    # ================= F3500-011005: цапфа, вал, держатели, солнечная =================
    # 17 цапфа (Tube 561-22-73212): фланец к картеру, конус, шейки подшипников, шлицевой конец, 16 резьб М20 в торце
    bm = bmesh.new()
    _rv(bm, sx, [(X_SPF0 + 0.0118, 0.200), (X_SPF0, 0.2118), (X_SPF0, 0.335), (X_SPF1, 0.335), (X_SPF1, 0.262), (1.140, 0.262), (1.170, 0.240),
                 (1.250, 0.198), (1.280, 0.170), (1.400, 0.160),
                 (X_IB0, 0.160), (X_IB0, 0.150), (X_IB1 + 0.012, 0.150), (X_IB1 + 0.012, 0.143), (2.000, 0.143), (2.000, 0.141),
                 (X_SP_END, 0.141), (X_SP_END, 0.088), (1.300, 0.088), (1.150, 0.200)], 96)
    o = emit(F5, "tube", "561-22-73212", bm)
    _cut(o, [(P(X_SP_END + 0.002, y, z), -X, 0.0101, 0.062, 48) for a, y, z in _ring_pts(16, 0.1145)])
    # фланец цапфы: 32 отверстия под шпильки тормоза М27 и 4 — под болты М12 с внутренним шестигранником (головки утоплены);
    # углы — из hd785_rear_brake.py (машинные) минус поворот узла TH_ASM
    import hd785_rear_brake as HRB
    _cut(o, [(P(X_SPF0 - 0.002) + HRB.E(a - TH_ASM) * HRB.R_ST, X, 0.0145, X_SPF1 - X_SPF0 + 0.004, 16) for a in HRB.stud_angles()])
    _cut(o, [(P(X_SPF0 - 0.002) + HRB.E(a - TH_ASM) * HRB.R_ST, X, 0.0068, X_SPF1 - X_SPF0 + 0.004, 16) for a in HRB.SBOLT_A])
    _cut(o, [(P(X_SPF1 + 0.002) + HRB.E(a - TH_ASM) * HRB.R_ST, -X, 0.0095, 0.0155, 24) for a in HRB.SBOLT_A])
    # гнёзда под головки двух болтов М12 диска маслоотражательной трубы 561-22-73320 (hd785_axle_small.py; ОЦЕНКА)
    _cut(o, [(P(X_SPF0 - 0.002) + HRB.E(a - TH_ASM) * 0.235, X, 0.0135, 0.0145, 24) for a in (0.0, math.pi)])
    # 16 ведущий вал Ø87: от дифференциала (x 0,10 — ОЦЕНКА, полуосевая шестерня не в этих рисунках) до солнечной; упорный бурт
    bm = bmesh.new()
    _rv(bm, sx, [(0.10, 0.0), (0.10, R_SHAFT), (2.062, R_SHAFT), (2.062, R_SHAFT + 0.006), (2.082, R_SHAFT + 0.006), (2.082, R_SHAFT),
                 (2.2725, R_SHAFT), (2.2725, R_SHAFT - 0.004), (2.2765, R_SHAFT - 0.004), (2.2765, R_SHAFT), (2.287, R_SHAFT), (2.287, 0.0)], 48)
    emit(F5, "shaft", "561-22-72410", bm, "steel_light")
    # 18 O-ring 07000-55405 (Ø405) — стык фланца цапфы с картером
    bm = bmesh.new(); _oring(bm, P(X_SPF0 + 0.0028), X, 0.4044, 0.0028); emit(F5, "o-ring", "07000-55405", bm, "rubber", RUBBER)
    # 3 прокладки (9 шт., пакет 4,45 мм) и 4 держатель 561-22-72210 на торце цапфы; 5 болты М20×90 ×16 (490–608 Нм)
    x = X_SP_END
    for thk, nm, cnt in ((1.0, "1.0", 3), (0.3, "0.3", 3), (0.2, "0.2", 2), (0.05, "0.05", 1)):
        for _ in range(cnt):
            bm = bmesh.new(); _tube(bm, P(x), X, 0.066, 0.139, thk / 1000.0, 64)
            o = emit(F5, "shim", "(без номера) Shim,T=%smm" % nm, bm)
            _cut(o, [(P(x - 0.001, y, z), X, 0.011, thk / 1000.0 + 0.002, 16) for a, y, z in _ring_pts(16, 0.1145)])
            x += thk / 1000.0
    x_ret0, x_ret1 = x, x + 0.028
    bm = bmesh.new(); _tube(bm, P(x_ret0), X, 0.066, 0.186, 0.028, 72)
    o = emit(F5, "retainer", "561-22-72210", bm)
    _cut(o, [(P(x_ret0 - 0.001, y, z), X, 0.011, 0.030, 16) for a, y, z in _ring_pts(16, 0.1145)])
    for a, y, z in _ring_pts(16, 0.1145):
        bm = bmesh.new(); _bolt(bm, P(x_ret1, y, z), X, 0.020, 0.090); emit(F5, "bolt", "01010-62090", bm)
    # 6 распорная втулка 51 мм: между буртом вала и солнечной
    bm = bmesh.new(); _tube(bm, P(2.082), X, R_SHAFT, 0.061, 0.051, 48); emit(F5, "spacer", "568-22-12442", bm)
    # 7 солнечная шестерня 18 з. (x 2,133…2,2725): зуб — в сторону каждого сателлита
    bm = bmesh.new()
    xa, xb = xr(2.133, 2.2725)
    _prism_zy(bm, _poly_ccw(gear_outline(N_SUN, RA_S, RF_S, PL_ANG[0])), xa, xb, [_circ(0, 0, R_SHAFT, 48)[::-1]])
    emit(F5, "gear", "561-22-72420", bm, smooth=False)
    # 8 стопорное кольцо солнечной в канавке вала
    bm = bmesh.new(); _tube(bm, P(2.2727), X, R_SHAFT - 0.004, R_SHAFT + 0.007, 0.0036, 48); emit(F5, "ring", "561-22-62810", bm)
    # 1 держатель уплотнения 561-22-72143 в расточке ступицы у внутреннего подшипника; 2 O-ring Ø320 на цапфе; 19 O-ring по наружной
    bm = bmesh.new()
    _rv(bm, sx, [(X_IB0, 0.1672), (1.514, 0.1672), (1.514, 0.196), (1.5045, 0.196), (1.5045, 0.2085), (X_IB0, 0.2085)], 96)
    emit(F5, "retainer", "561-22-72143", bm)
    bm = bmesh.new(); _oring(bm, P(1.521), X, 0.3204, 0.0034); emit(F5, "o-ring", "07000-55320", bm, "rubber", RUBBER)
    bm = bmesh.new(); _oring(bm, P(1.522), X, 0.472, 0.0020); emit(F5, "o-ring", "561-22-78290", bm, "rubber", RUBBER)

    # ================= F3500-011004: ступица колеса, подшипники, коронная, внутренняя ступица, водило =================
    # 1 ступица колеса 561-22-72715 (21.12.2026, IMG_2531, рис. 301 / 302, разрез 9JY03187 при 785 пкс/м, вид сверху 9JY03185):
    # сплошной внутренний фланец с двумя окнами; внутренний барабан с окном под крышку 23; шейка; раструб; 10 литых приливов с парами
    # шпилек наружного обода (было: второй сплошной фланец r 0,575); барабан над коронной; 39 резьб М24 в торце.
    # Наружный контур [С1…С14]; внутренний (гнёзда подшипников, перегородка, посадка коронной) — прежний.
    # Переход барабана к шейке сдвинут наружу на 31 мм против разреза (ОЦЕНКА): перегородка и тормоз стоят по прежнему масштабу.
    ext = [(X_IFS, R_BELL), (X_IFS, R_IFS), (X_IFT, R_IFS), (X_IFT, R_IF - 0.005), (X_IFT + 0.005, R_IF), (X_IF1 - 0.005, R_IF), (X_IF1, R_IF - 0.005),
           (X_IF1, R_IDN + 0.005), (X_IF1 + 0.005, R_IDN), (X_IDN, R_IDN), (X_IDN + 0.006, R_ID - 0.003), (X_IDN + 0.012, R_ID),
           (1.551, R_ID), (1.566, 0.470), (1.579, 0.462), (1.592, 0.450), (1.599, 0.435), (1.605, 0.414), (1.611, 0.396), (1.621, 0.367),
           (1.636, 0.340), (1.656, 0.320), (1.675, R_NECK), (1.835, R_NECK), (1.899, 0.316), (1.937, 0.330), (1.975, 0.355), (2.000, 0.382),
           (2.020, 0.410), (2.040, 0.436), (2.060, 0.454), (2.080, 0.463), (2.100, R_DRUM), (X_CD0, R_DRUM)]
    intr = [(X_CD0, 0.395), (2.085, 0.395), (2.060, 0.360), (2.025, 0.290), (X_OB1, 0.235), (X_OB0, 0.235), (X_OB0, 0.215), (1.900, 0.215), (1.870, 0.257),
            (1.680, 0.257), (1.650, 0.215), (X_IB1, 0.215), (X_IB1, 0.240), (1.519, 0.240), (1.519, R_BELL)]
    bm = bmesh.new()
    _rv(bm, sx, ext + intr, 120)
    hub = emit(F4, "hub", "561-22-72715", bm, "yellow")
    # 10 приливов: по окружности 0,140 (вверху 0,124), фаски 12 мм; низ r 0,398 — в раструбе и над посадкой коронной (r 0,395)
    bm = bmesh.new()
    for a, y, z in _ring_pts(NPAIR, R_STUD, math.pi / NPAIR):
        e = (math.cos(a), math.sin(a)); t = (-math.sin(a), math.cos(a))
        prof = [(R_LUG - 0.012, -W_LUG / 2 + 0.008), (R_LUG, -W_LUG / 2 + 0.020), (R_LUG, W_LUG / 2 - 0.020), (R_LUG - 0.012, W_LUG / 2 - 0.008)]
        top = [(r * e[0] + v * t[0], r * e[1] + v * t[1]) for r, v in prof]
        bot = [(0.398 * math.cos(a + v / 0.398), 0.398 * math.sin(a + v / 0.398)) for v in [W_LUG / 2 - W_LUG * k / 8 for k in range(9)]]
        _prism_zy(bm, _poly_ccw(top + bot), *xr(X_LUG0, X_OF1))
    _union(hub, bm)
    cuts = [(P(X_CD0 + 0.002, y, z), -X, 0.0121, 0.050, 48) for a, y, z in _ring_pts(40, R_CB)][1:]
    for y, z in stud_pts():
        cuts.append((P(X_IFT - 0.002, y, z), X, 0.0142, X_IF1 - X_IFT + 0.004, 16))
        cuts.append((P(X_LUG0 - 0.002, y, z), X, 0.0142, X_OF1 - X_LUG0 + 0.004, 16))
    _cut(hub, cuts)
    # 2 окна внутреннего фланца между парами (0° и 180°): продолговатые, вдоль окружности [С16]
    bm = bmesh.new()
    rw, hw, ww = WIN_IF
    for a0 in (0.0, math.pi):
        pts = []
        for k in range(13):
            q = math.pi / 2 - math.pi * k / 12
            pts.append((hw - ww + ww * math.cos(q), ww * math.sin(q)))
        for k in range(13):
            q = -math.pi / 2 - math.pi * k / 12
            pts.append((-(hw - ww) + ww * math.cos(q), ww * math.sin(q)))
        poly = [((rw + rr) * math.cos(a0 + tt / rw), (rw + rr) * math.sin(a0 + tt / rw)) for tt, rr in pts]
        _prism_zy(bm, _poly_ccw(poly), *xr(X_IFT - 0.004, X_IF1 + 0.004))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new("win"); bm.to_mesh(me); bm.free()
    tw = bpy.data.objects.new("win", me); bpy.context.scene.collection.objects.link(tw)
    m_ = hub.modifiers.new("win", "BOOLEAN"); m_.operation = "DIFFERENCE"; m_.solver = "EXACT"; m_.object = tw
    new = bpy.data.meshes.new_from_object(hub.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    hub.modifiers.remove(m_); old = hub.data; hub.data = new; bpy.data.meshes.remove(old)
    bpy.data.objects.remove(tw, do_unlink=True); bpy.data.meshes.remove(me)
    # карман под головки 36 болтов М20×90 держателя тормоза (наружная грань перегородки x 1,566 — прежняя) и окно под крышку 23
    bm = bmesh.new()
    _rv(bm, sx, [(1.566, 0.330), (1.566, 0.402), (X_PK_HB, 0.402), (X_PK_HB, 0.330)], 120)
    ca, sa = math.cos(A_C23), math.sin(A_C23)
    wpoly = [((r * ca - v * sa), (r * sa + v * ca)) for r, v in ((0.410, -0.045), (0.49, -0.045), (0.49, 0.045), (0.410, 0.045))]
    _prism_zy(bm, _poly_ccw(wpoly), *xr(X_C23 - 0.0225, X_C23 + 0.0225))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new("pk"); bm.to_mesh(me); bm.free()
    tw = bpy.data.objects.new("pk", me); bpy.context.scene.collection.objects.link(tw)
    m_ = hub.modifiers.new("pk", "BOOLEAN"); m_.operation = "DIFFERENCE"; m_.solver = "EXACT"; m_.object = tw
    new = bpy.data.meshes.new_from_object(hub.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    hub.modifiers.remove(m_); old = hub.data; hub.data = new; bpy.data.meshes.remove(old)
    bpy.data.objects.remove(tw, do_unlink=True); bpy.data.meshes.remove(me)
    hub["mass"] = float(_volume_of(hub) * STEEL)
    # перегородка ступицы: 36 отверстий под болты М20×90 держателя внутреннего барабана тормоза
    _cut(hub, [(P(1.517) + HRB.E(a - TH_ASM) * HRB.R_HB, X, 0.011, 0.051, 16) for a, y, z in _ring_pts(HRB.N_HB, HRB.R_HB)])
    # 2, 3 шпильки ободьев: 569-22-72860 — внутренний обод (головка у торца тонкой части фланца), 569-22-72850 — наружный
    # (головка у внутренней грани прилива; длиннее на толщину прилива — ОЦЕНКА [С19]); выступ за привалочную плоскость — 0,100, как было
    for num, xf, L in (("569-22-72860", X_IFT, X_IF1 + 0.100 - X_IFT), ("569-22-72850", X_LUG0, X_OF1 + 0.100 - X_LUG0)):
        for y, z in stud_pts():
            bm = bmesh.new()
            _rev(bm, P(xf - 0.010, y, z), X, [(TINY, 0), (0.021, 0), (0.021, 0.010), (0.014, 0.010), (0.014, 0.010 + L), (TINY, 0.010 + L)], 20)
            emit(F4, "bolt", num, bm, "steel_light")
    # 5 внутренний и 4 наружный конические подшипники (установка «О»: большие торцы роликов — навстречу друг другу наружу)
    bm = bmesh.new(); _taper_bearing(bm, sx, X_IB0, X_IB1, 0.150, 0.240, 26, False); emit(F4, "bearing", "561-22-62990", bm, "steel_light")
    bm = bmesh.new(); _taper_bearing(bm, sx, X_OB0, X_OB1, 0.143, 0.235, 26, True); emit(F4, "bearing", "561-22-72961", bm, "steel_light")
    # 6 коронная шестерня 96 з. (неподвижна): впадина — напротив каждого сателлита
    bm = bmesh.new()
    xa, xb = xr(X_RG0, X_RG1)
    _prism_zy(bm, _circ(0, 0, 0.389, 192), xa, xb, [_poly_ccw(gear_outline(N_RING, RA_R, RF_R, math.pi / N_RING + PL_ANG[0] - math.pi / 2, True))[::-1]])
    emit(F4, "gear", "561-22-72542", bm, smooth=False)
    # 7 внутренняя ступица 561-22-72314: шлицевая втулка на конце цапфы (зажата держателем), диск, зубчатый венец 96 з. в коронной
    bm = bmesh.new()
    xe = X_SP_END + 0.00445                      # торец втулки выступает за торец цапфы на пакет прокладок: держатель жмёт на втулку
    _rv(bm, sx, [(X_OB1, 0.141), (X_OB1, 0.190), (2.062, 0.190), (2.062, 0.280), (2.094, 0.302), (2.094, RA_R - 0.004), (X_HT1, RA_R - 0.004),
                 (X_HT1, 0.272), (2.096, 0.266), (2.084, 0.196), (xe, 0.196), (xe, 0.141)], 96)
    xa, xb = xr(2.094, X_HT1)
    _prism_zy(bm, _poly_ccw(gear_outline(N_RING, RF_R - 0.0015, RA_R - 0.002, PL_ANG[0] - math.pi / 2)), xa, xb, [_circ(0, 0, RA_R - 0.0045, 192)[::-1]])
    ih = emit(F4, "hub", "561-22-72314", bm)
    # 8 держатели коронной (8 шт.) на внутреннем торце венца ступицы, 9 болты М12×25 ×16, 10 шайбы
    cuts = []
    for a, y, z in _ring_pts(8, 0.322, math.pi / 8):
        e = Vector((0.0, math.sin(a), math.cos(a))); t = Vector((0.0, math.cos(a), -math.sin(a)))
        bm = bmesh.new()
        ring = [P(2.086) + e * (0.322 + u) + t * v for u, v in ((-0.016, -0.040), (0.062, -0.040), (0.062, 0.040), (-0.016, 0.040))]
        va = [bm.verts.new(HF._bl(q)) for q in ring]; vb = [bm.verts.new(HF._bl(q + X * 0.008)) for q in ring]
        bm.faces.new(va[::-1]); bm.faces.new(vb)
        for i in range(4):
            bm.faces.new((va[i], va[(i + 1) % 4], vb[(i + 1) % 4], vb[i]))
        ho = emit(F4, "holder", "285-22-12341", bm, smooth=False)
        hc = []
        for dv in (-0.024, 0.024):
            q = P(2.086) + e * 0.322 + t * dv
            hc.append((q - X * 0.001, X, 0.007, 0.010, 16))
            cuts.append((q + X * 0.007, X, 0.0061, 0.020, 48))
            bm = bmesh.new(); _washer(bm, q - X * 0.0025, X, 0.012, 0.0025); emit(F4, "washer", "01643-31232", bm)
            bm = bmesh.new(); _bolt(bm, q - X * 0.0025, -X, 0.012, 0.025); emit(F4, "bolt", "01010-61225", bm)
        _cut(ho, hc)
    _cut(ih, cuts)
    # 13 водило 561-22-72613: наружный диск (фланец на 39 болтах), три перемычки между сателлитами, внутренняя щека
    bm = bmesh.new()
    _rv(bm, sx, [(X_CD0, 0.075), (X_CD0, R_DRUM), (X_CD1, R_DRUM), (X_CD1, 0.075)], 120)      # наружный край — по барабану [С14]
    car = emit(F4, "carrier", "561-22-72613", bm, "yellow", smooth=False)
    bm = bmesh.new()
    _rv(bm, sx, [(X_CI0, 0.132), (X_CI0, 0.262), (X_CI1, 0.262), (X_CI1, 0.132)], 96)
    _union(car, bm)
    for a0 in PL_ANG:
        bm = bmesh.new()
        ac = a0 + math.pi / 3
        poly = [(r * math.cos(ac + da), r * math.sin(ac + da)) for r, das in ((0.238, (-0.20, -0.07, 0.07, 0.20)), (0.326, (0.15, 0.05, -0.05, -0.15)))
                for da in das]
        xa, xb = xr(2.131, X_CD0 + 0.002)
        _prism_zy(bm, _poly_ccw(poly), xa, xb)
        _union(car, bm)
        bm = bmesh.new()
        foot = [(r * math.cos(ac + da), r * math.sin(ac + da)) for r, das in ((0.2345, (-0.212, -0.075, 0.075, 0.212)), (0.2605, (0.197, 0.064, -0.064, -0.197)))
                for da in das]
        xa, xb = xr(X_CI1 - 0.002, 2.133)
        _prism_zy(bm, _poly_ccw(foot), xa, xb)
        _union(car, bm)
    cuts = [(P(X_CD0 - 0.002, y, z), X, 0.0130, 0.044, 16) for a, y, z in _ring_pts(40, R_CB)][1:]       # 39 отверстий Ø26
    cuts += [(P(X_CD1 + 0.002, y, z), -X, 0.0061, 0.026, 48) for a, y, z in _ring_pts(14, 0.285, math.pi / 14)]   # 14 резьб М12
    a_pl, y_pl, z_pl = None, None, None
    cuts2, cuts3 = [], []
    for a0 in PL_ANG:
        cy, cz = A_C * math.sin(a0), A_C * math.cos(a0)
        cuts2.append((P(X_CI0 - 0.002, cy, cz), X, R_PINP, X_CD1 - X_CI0 + 0.004, 40))                            # отверстия пальцев
        cuts3.append((P(X_CD1 - 0.020, cy * (1 + R_PINP / A_C), cz * (1 + R_PINP / A_C)), X, 0.0096, 0.022, 16))  # гнездо шарика
    ap = PL_ANG[0] + math.pi / 3                                                                                      # пробка — на перемычке
    cuts.append((P(X_CD1 + 0.002, 0.34 * math.sin(ap), 0.34 * math.cos(ap)), -X, 0.0105, 0.030, 6))
    _cut(car, cuts); _cut(car, cuts2); _cut(car, cuts3)
    # 18 болты М24×65 ×39 (824–1030 Нм) и 19 шайбы — окрашены вместе со ступицей (фото IMG_2239: головки жёлтые); на 40-м месте (угол 0) — болта нет (кронштейн вентиля рядом)
    for a, y, z in _ring_pts(40, R_CB)[1:]:
        bm = bmesh.new(); _washer(bm, P(X_CD1, y, z), X, 0.024, 0.004); emit(F4, "washer", "581-22-14680", bm, "yellow")
        bm = bmesh.new(); _bolt(bm, P(X_CD1 + 0.004, y, z), X, 0.024, 0.069); emit(F4, "bolt", "01010-62465", bm, "yellow")
    # 21 O-ring стыка водило–ступица (в канавке торца — канавка не моделируется, кольцо в зазоре фаски)
    bm = bmesh.new(); _oring(bm, P(X_CD0 - 0.0021), X, 0.7816, 0.0021); emit(F4, "o-ring", "562-22-19920", bm, "rubber", RUBBER)
    # 16 пробка М24 и 17 O-ring на торце водила
    q = P(X_CD1, 0.34 * math.sin(ap), 0.34 * math.cos(ap))
    bm = bmesh.new(); _rev(bm, q - X * 0.016, X, [(TINY, 0), (0.0105, 0), (0.0105, 0.018), (0.019, 0.018), (0.019, 0.030), (TINY, 0.030)], 6)
    emit(F4, "plug", "07044-12412", bm, "steel_light")
    bm = bmesh.new(); _rev(bm, q, X, [(0.0120, 0.0), (0.0155, 0.0), (0.0155, 0.002), (0.0120, 0.002)], 24); emit(F4, "o-ring", "07002-52434", bm, "rubber", RUBBER)
    # 11 сателлиты 37 з., 12 подшипники, 14 пальцы, 15 шарики, 22 стопорные кольца, 20 O-ring
    for i, a0 in enumerate(PL_ANG):
        cy, cz = A_C * math.sin(a0), A_C * math.cos(a0)
        C = lambda x: P(x, cy, cz)
        bm = bmesh.new()
        ph = a0 + math.pi + math.pi / N_PL                 # впадина — к солнечной, зуб — к коронной
        outl = _shift(_poly_ccw(gear_outline(N_PL, RA_P, RF_P, ph)), cz, cy)
        xa, xb = xr(X_PL0, X_PL1)
        _prism_zy(bm, outl, xa, xb, [_circ(cz, cy, R_PLB, 64)[::-1]])
        pg = emit(F4, "gear", "561-22-72531", bm, smooth=False)
        bm = bmesh.new(); _tube(bm, C(X_PL0), X, 0.074, R_PLB + 0.002, 0.008, 64)      # упорный бурт подшипника
        _union(pg, bm)
        # подшипник: двухрядный конический, одним объектом — наружное кольцо в расточке, два внутренних на пальце, ролики
        bm = bmesh.new()
        xb0, xb1 = X_PL0 + 0.008, X_PL1 - 0.0045
        w = xb1 - xb0
        _rev(bm, C(xb0), X, [(0.080, 0), (R_PLB, 0), (R_PLB, w), (0.080, w), (0.074, w / 2)], 64)
        for s0, s1 in ((xb0, xb0 + w / 2 - 0.001), (xb1, xb1 - w / 2 + 0.001)):
            L = abs(s1 - s0); d = 1 if s1 > s0 else -1
            _rev(bm, C(s0), X * d, [(R_PINP, 0), (0.070, 0), (0.070, 0.006), (0.064, 0.006), (0.058, L), (R_PINP, L)], 64)
            for k in range(18):
                th = 2 * math.pi * k / 18
                e = Vector((0.0, math.sin(th), math.cos(th)))
                p0 = C(s0 + d * 0.008) + e * 0.0715; p1 = C(s1 - d * 0.003) + e * 0.0663
                ax = p1 - p0
                _rev(bm, p0, ax, [(TINY, 0), (0.0076, 0), (0.0079, ax.length), (TINY, ax.length)], 12)
        emit(F4, "bearing", "561-22-72520", bm, "steel_light")
        bm = bmesh.new(); _tube(bm, C(X_PL1 - 0.0045), X, 0.079, R_PLB, 0.004, 48); emit(F4, "ring, snap", "04071-00180", bm)
        # палец Ø100: от внутренней щеки до наружной грани диска водила; лунка под шарик у наружного торца
        bm = bmesh.new(); _cyl(bm, C(X_CI0), X, R_PINP, X_CD1 - X_CI0, 40)
        pin = emit(F4, "shaft", "561-22-72511", bm, "steel_light")
        er = Vector((0.0, cy / A_C, cz / A_C))
        qb = C(X_CD1 - 0.020) + er * R_PINP
        _cut(pin, [(qb, X, 0.0096, 0.022, 16)])
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.009525)
        bmesh.ops.translate(bm, verts=bm.verts, vec=HF._bl(qb + X * 0.0100))
        emit(F4, "ball", "04260-01905", bm, "steel_light")
    # 20 O-ring 07000-52025 — под пробкой-кнопкой? НЕТ ДАННЫХ: на рис. 011004 выноска у водила; принят на шейке кнопки 562-22-12630
    # ================= F3500-011005 (наружная часть): крышка, кнопка, пробка, кронштейн вентиля =================
    # 9 крышка 561-22-72622: диск Ø600 на 14 болтах М12×35, центральная бобышка под упорную кнопку
    bm = bmesh.new()
    _rv(bm, sx, [(X_CD1, 0.022), (X_CD1, 0.2650), (X_CD1 + 0.003, 0.2650), (X_CD1 + 0.003, 0.2712), (X_CD1, 0.2712), (X_CD1, 0.300), (X_CV1, 0.300), (X_CV1, 0.060), (X_CV1 + 0.010, 0.050), (X_CV1 + 0.010, 0.022)], 96)
    cov = emit(F5, "cover", "561-22-72622", bm, "yellow")
    aq = PL_ANG[0] + 4 * math.pi / 3
    cc = [(P(X_CD1 - 0.002, y, z), X, 0.0068, 0.016, 12) for a, y, z in _ring_pts(14, 0.285, math.pi / 14)]
    cc.append((P(X_CD1 - 0.002, 0.16 * math.sin(aq), 0.16 * math.cos(aq)), X, 0.0165, 0.016, 20))
    _cut(cov, cc)
    for a, y, z in _ring_pts(14, 0.285, math.pi / 14):
        bm = bmesh.new(); _washer(bm, P(X_CV1, y, z), X, 0.012, 0.0025); emit(F5, "washer", "01643-31232", bm, "yellow")
        bm = bmesh.new(); _bolt(bm, P(X_CV1 + 0.0025, y, z), X, 0.012, 0.035); emit(F5, "bolt", "01010-61235", bm, "yellow")
    bm = bmesh.new(); _oring(bm, P(X_CD1 + 0.0015), X, 0.5332, 0.00148); emit(F5, "o-ring", "41E-14-11110", bm, "rubber", RUBBER)
    # 10 упорная кнопка против торца вала (зазор 3 мм), хвостовик в отверстии крышки; O-ring 20 (рис. 011004) на хвостовике — ОЦЕНКА
    bm = bmesh.new()
    _rv(bm, sx, [(2.290, 0.0), (2.290, 0.040), (X_CD1, 0.040), (X_CD1, 0.022), (X_CV1 + 0.010, 0.022), (X_CV1 + 0.010, 0.0)], 40)
    emit(F5, "button", "562-22-12630", bm, "steel_light")
    bm = bmesh.new(); _oring(bm, P(X_CD1 - 0.0018), X, 0.080, 0.0018); emit(F4, "o-ring", "07000-52025", bm, "rubber", RUBBER)
    # 14 пробка М36 и 15 O-ring на крышке
    q = P(X_CV1, 0.16 * math.sin(aq), 0.16 * math.cos(aq))
    bm = bmesh.new(); _rev(bm, q - X * 0.012, X, [(TINY, 0), (0.0165, 0), (0.0165, 0.014), (0.027, 0.014), (0.027, 0.028), (TINY, 0.028)], 6)
    emit(F5, "plug", "07044-13620", bm, "steel_light")
    bm = bmesh.new(); _rev(bm, q, X, [(0.0180, 0.0), (0.0230, 0.0), (0.0230, 0.002), (0.0180, 0.002)], 24); emit(F5, "o-ring", "07002-53634", bm, "rubber", RUBBER)
    # 20 кронштейн удлинителя вентиля 561-30-71621 на торце водила (место 40-го болта, угол 0), 21 болты М12×45 ×2, 22 шайбы
    bm = bmesh.new()
    xa, xb = xr(X_CD1, X_CD1 + 0.010)
    _prism_zy(bm, [(0.308, -0.035), (0.530, -0.035), (0.530, 0.035), (0.308, 0.035)], xa, xb,
              [_circ(zq, 0.0, 0.0068, 12)[::-1] for zq in (0.330, 0.365)] + [_circ(0.500, 0.0, 0.0092, 32)[::-1]])      # отверстие Ø19 под конец удлинителя вентиля внутреннего колеса
    emit(F5, "bracket", "561-30-71621", bm, "yellow", smooth=False)
    _cut(car, [(P(X_CD1 + 0.002, 0.0, zq), -X, 0.0061, 0.038, 48) for zq in (0.330, 0.365)])
    for zq in (0.330, 0.365):
        bm = bmesh.new(); _washer(bm, P(X_CD1 + 0.010, 0.0, zq), X, 0.012, 0.0025); emit(F5, "washer", "01643-31232", bm)
        bm = bmesh.new(); _bolt(bm, P(X_CD1 + 0.0125, 0.0, zq), X, 0.012, 0.045); emit(F5, "bolt", "01010-81245", bm)
    # 23 крышка 561-22-72891 окна внутреннего барабана (21.12.2026: была на шейке x 1,70…1,80 — место ОЦЕНКА; по фото IMG_2531 и
    # рис. 302 окно — на внутреннем барабане у фланца): гнутая по барабану r 0,474, 0,085 × 0,15 × 0,012 (ОЦЕНКА), 4 болта М16×50 (24)
    # с шайбами (25) радиально в стенку [С17, С18]
    r0, r1, hx, ht = R_ID, R_ID + 0.012, 0.0425, 0.075
    ang = ht / r0
    nq = 16
    arc_o = [(r1 * math.cos(A_C23 - ang + 2 * ang * k / nq), r1 * math.sin(A_C23 - ang + 2 * ang * k / nq)) for k in range(nq + 1)]
    arc_i = [(r0 * math.cos(A_C23 + ang - 2 * ang * k / nq), r0 * math.sin(A_C23 + ang - 2 * ang * k / nq)) for k in range(nq + 1)]
    bm = bmesh.new()
    _prism_zy(bm, _poly_ccw(arc_o + arc_i), *xr(X_C23 - hx, X_C23 + hx))
    c23 = emit(F5, "cover", "561-22-72891", bm, "yellow", smooth=False)
    c23c, hubc = [], []
    for xq in (X_C23 - 0.026, X_C23 + 0.026):
        for v in (-0.058, 0.058):
            ab = A_C23 + v / r0
            eb = Vector((0.0, math.sin(ab), math.cos(ab)))
            c23c.append((P(xq) + eb * (r1 + 0.001), -eb, 0.0088, 0.014, 12))
            hubc.append((P(xq) + eb * (r0 + 0.001), -eb, 0.008, 0.050, 12))
            bm = bmesh.new(); _washer(bm, P(xq) + eb * r1, eb, 0.016, 0.003); emit(F5, "washer", "01643-31645", bm)
            bm = bmesh.new(); _bolt(bm, P(xq) + eb * (r1 + 0.003), eb, 0.016, 0.050); emit(F5, "bolt", "01010-61650", bm)
    _cut(c23, c23c); _cut(hub, hubc)
    ct, st = math.cos(TH_ASM), math.sin(TH_ASM)
    for o in out:
        for v in o.data.vertices:
            x, y, z = v.co.x, v.co.z, -v.co.y                      # машинные оси: y вверх, z вперёд
            y, z = y * ct + z * st, z * ct - y * st
            if side < 0:
                x, z = -x, -z
            v.co = (x, -z, y)
        o.data.update()
    return out


def build_final_drives(coll, M):
    """Оба борта. Проверяет количество по таблице hd785_rear_axle.ROWS (каталог)."""
    import hd785_rear_axle as HRA
    objs = []
    for sx in (1, -1):
        side = build_side(coll, M, sx)
        got = {}
        for o in side:
            lab, num, fig = o.name.split("@")[:3]
            fig = fig.split(".")[0]
            got[(fig, num)] = got.get((fig, num), 0) + 1
        need = {}
        for fig, key, nm, q in HRA.ROWS:
            if fig in FIGS[sx]:
                need[(fig, key)] = need.get((fig, key), 0) + q
        bad = [(k, need.get(k, 0), got.get(k, 0)) for k in set(need) | set(got) if need.get(k, 0) != got.get(k, 0)]
        if bad:
            raise AssertionError("бортовой редуктор: количество не совпадает с каталогом: %s" % sorted(bad))
        m = sum(o["mass"] for o in side)
        print("БОРТОВОЙ РЕДУКТОР %s: позиций %d, деталей %d, масса по объёму %.0f кг (мануал: конечная передача с одной стороны 2870 кг)"
              % ("L.H." if sx > 0 else "R.H.", len(need), len(side), m))
        objs += side
    print("ЗАЦЕПЛЕНИЕ: m %.2f мм, межосевое %.1f мм, отношение %.3f; солнечная r %.1f/%.1f, сателлит %.1f/%.1f, коронная %.1f/%.1f мм"
          % (MOD * 1e3, A_C * 1e3, RATIO, RF_S * 1e3, RA_S * 1e3, RF_P * 1e3, RA_P * 1e3, RA_R * 1e3, RF_R * 1e3))
    return objs
