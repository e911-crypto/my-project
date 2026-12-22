"""Карданные валы HD785-7: передний F3210-001001 (рис. 248) и задний F3240-001001 (рис. 249).
Размеры — docs/measure/drive_shafts.md (чертежи мануала 9JY04416 / 9JY04417, схема 9JY03181, моменты затяжки).

Шарниры — «крыльчатого» типа (wing bearing): чашка игольчатого подшипника заодно с крылом на два болта, крыло прижато к торцу
вилки, болты параллельны оси вала; на торце вилки — полукруглое гнездо под чашку. Пара чашек каждой крестовины крепится к валу
(внутренние, ось — поперёк машины), другая пара — к муфте соседнего узла (наружные: фланец демпфера, муфта ГТР, фланец КПП, муфта моста).

Состав (номера — каталог):
  F3210: вилка 561-20-71200 (поковка: две вилки и труба с перегородкой, окна облегчения); крестовина в сборе 561-20-71100 ×2
         (крестовина, 4 чашки с крыльями, 4 комплекта игл по 32, 4 упорные шайбы, 4 уплотнения); ниппели 426-20-14540 ×4;
         болты внутренних крышек 562-20-31801 ×8 (A 376–446 Нм); болты наружных 01010-62085 М20×85 ×8 (B 490–608 Нм).
  F3240: крестовина в сборе 42C-20-12621 ×2 (то же, иглы 34); ниппели 56B-20-15940 ×4; узел вилок (без номера): скользящая вилка со
         шлицевым стаканом (30 внутренних шлицев) и сварной вал — шлицевой хвостовик, раструб, труба Ø 225, вилка у моста, кольцевые
         швы; клапан 42C-20-12680 в донышке вилки; ниппели стакана 426-20-21540 ×2; уплотнение 42C-20-12670; винты 42C-20-12690 ×8
         (C 337–400 Нм); болты 01050-61895 М18×95 (D 343–427 Нм).

Места: передний вал — от торца выходного фланца демпфера (hd785_output_damper.X_OUT → z 1,988) до торца муфты ГТР 561-13-79862
(hd785_transmission.unit_point(U_IN)); задний — от фланца выхода КПП (unit_point(U_OUT)) до муфты моста 561-22-71231 (z −1,255).
Расхождение длин с чертежами (передний +0,217 м, задний ≈ +0,12 м) — в таблице размеров; удлиняется труба, не детали шарниров.

Кинематика: в каждом шарнире крестовина и наружные чашки ориентированы по оси муфты, внутренние чашки и вилки — по оси вала
(излом — поворот вокруг поперечной оси внутренних цапф). Обе вилки вала в одной плоскости (равные углы — равномерное вращение).
Отдельный запуск: python tools/blender/hd785_shafts.py -- <папка_вывода>.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector, Matrix  # noqa: E402
from mlib import *  # noqa: F401,F403,E402
import mlib as ML  # noqa: E402
import hd785_sdf as SD  # noqa: E402
import hd785_fastener as HF  # noqa: E402

FIG_F, FIG_R = "F3210-001001", "F3240-001001"
RHO_ST, RHO_RB = 7850.0, 1150.0
MASS_F, MASS_R = 45.0, 220.0           # кг в сборе: SRU05950-00 стр. 1702 / 1700 (сверка, не подгонка)

import hd785_output_damper as _HDM  # noqa: E402
import hd785_transmission as _HT  # noqa: E402
import hd785_engine_pose as _EP  # noqa: E402
# 22.12.2026: двигатель наклонён на 5,07° параллельно ГТР + КПП (docs/measure/engine_pose.md). Торец фланца демпфера — точка двигателя
# (X_OUT; 0), ось муфты — вдоль коленвала; муфта ГТР — вдоль оси узла. Было: обе муфты горизонтально на y 1,70.
P_DMP = _EP.pt(_HDM.X_OUT, 0.0)              # торец выходного фланца демпфера: (0; 1,730; 1,986)
F_DMP = _EP.vec(-1.0, 0.0)                   # ось муфты демпфера вперёд
Y_KI, Z_KI = _HT.unit_point(_HT.U_IN)        # торец муфты ГТР
F_TC = (0.0, math.sin(_HT.TILT), math.cos(_HT.TILT))   # ось узла вперёд
Z_KO = _HT.unit_point(_HT.U_OUT)[1]          # торец фланца выхода КПП
Y_KO = _HT.unit_point(_HT.U_OUT)[0]
TILT = _HT.TILT                              # наклон узла ГТР+КПП (ось КПП назад-вниз)
Z_PIN, Y_PIN = -1.255, 1.345                 # торец муфты моста 561-22-71231 (hd785_differential: z 0,845 от оси моста z −2,10)

# ---- шарниры: таблица размеров, разделы «Передний вал» и «Задний вал» ----
J_F = dict(name="F", r_end=0.116, r_in=0.0714, rc=0.041, bore=0.035, tr=0.029, cup_bot=0.006, nd=0.006, nn=32,
           ww=0.051, wr=0.094, rr=0.0185, out_s=(-0.023, 0.022), in_s=(-0.017, 0.035), face_c=-0.023, face_y=0.035,
           body=(0.034, 0.034, 0.030, 0.010), sh_r=0.034, d_out=0.020, L_out=0.085, d_in=0.020, L_in=0.080,
           pn_sp="561-20-71100", pn_nip="426-20-14540", pn_bo="01010-62085", pn_bi="562-20-31801", fig=FIG_F)
J_R = dict(name="R", r_end=0.178, r_in=0.115, rc=0.057, bore=0.048, tr=0.040, cup_bot=0.009, nd=0.008, nn=34,
           ww=0.071, wr=0.139, rr=0.026, out_s=(-0.030, 0.035), in_s=(-0.008, 0.0575), face_c=-0.030, face_y=0.0575,
           body=(0.050, 0.050, 0.044, 0.014), sh_r=0.048, d_out=0.018, L_out=0.095, d_in=0.018, L_in=0.095,
           pn_sp="42C-20-12621", pn_nip="56B-20-15940", pn_bo="01050-61895", pn_bi="42C-20-12690", fig=FIG_R)


def G(x, y, z):
    """Точка/вектор Godot → Blender."""
    return Vector((x, -z, y))


def _frame(a, u=Vector((1, 0, 0))):
    """Матрица 4×4 со столбцами (u, v, a): локальные (x — поперёк, y — «вверх», s — по оси)."""
    a = Vector(a).normalized()
    u = (u - a * u.dot(a)).normalized()
    v = u.cross(a)
    M = Matrix.Identity(4)
    for i in range(3):
        M[i][0], M[i][1], M[i][2] = u[i], v[i], a[i]
    return M


def _place(M, O):
    T = M.copy()
    T[0][3], T[1][3], T[2][3] = O
    return T


def _vol_bm(bm):
    return abs(bm.calc_volume(signed=False))


def _obj(coll, name, bm, mat, smooth=40.0):
    o = ML._mesh_obj(name, bm)
    return ML._finish(o, coll, mat, 0.0, smooth_angle=smooth)


def _mark(o, tag, pn, fig, rho, note=None):
    o.name = "%s@%s@%s" % (tag, pn, fig)
    bm = bmesh.new(); bm.from_mesh(o.data)
    o["mass"] = float(_vol_bm(bm) * rho)
    bm.free()
    o["pn"] = pn
    if note:
        o["note"] = note
    return o


# ------------------------------ примитивы-сетки ------------------------------
def _lathe(bm, prof, n=64, T=None):
    """Тело вращения вокруг локальной оси s: prof = [(r, s)…] замкнутый контур (r ≥ 0)."""
    rings = []
    for r, s in prof:
        if r < 1e-9:
            rings.append([bm.verts.new((0.0, 0.0, s))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), s)) for i in range(n)])
    m = len(rings)
    for k in range(m):
        A, B_ = rings[k], rings[(k + 1) % m]
        if len(A) == 1 and len(B_) == 1:
            continue
        for i in range(n):
            j = (i + 1) % n
            if len(A) == 1:
                bm.faces.new((A[0], B_[j], B_[i]))
            elif len(B_) == 1:
                bm.faces.new((A[i], A[j], B_[0]))
            else:
                bm.faces.new((A[i], A[j], B_[j], B_[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if T is not None:
        bm.transform(T)
    return bm


def _cyl(bm, c, a, r, s0, s1, n=24):
    """Цилиндр вдоль a (единичный) от c + a·s0 до c + a·s1."""
    a = Vector(a).normalized()
    ref = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
    e1 = a.cross(ref).normalized(); e2 = a.cross(e1)
    R = []
    for s in (s0, s1):
        R.append([bm.verts.new(Vector(c) + a * s + (e1 * math.cos(2 * math.pi * i / n) + e2 * math.sin(2 * math.pi * i / n)) * r)
                  for i in range(n)])
    for i in range(n):
        bm.faces.new((R[0][i], R[0][(i + 1) % n], R[1][(i + 1) % n], R[1][i]))
    bm.faces.new(R[0][::-1]); bm.faces.new(R[1])
    return bm


def _toothed(N, r_root, r_tip, frac_tip):
    """Контур шлицевого профиля: N зубьев с центром вершины на углах 2πk/N; вершина — доля frac_tip шага, боковые грани прямые
    (проекция 0,12 шага; эвольвента ≈, ОЦЕНКА). Вал и вырез стакана строятся в одной фазе — зубья вала в впадинах стакана."""
    pts = []
    p = 2 * math.pi / N
    ft, fl = frac_tip * p, 0.12 * p
    for k in range(N):
        a0 = k * p
        for a, r in ((a0 - ft / 2 - fl, r_root), (a0 - ft / 2, r_tip), (a0 + ft / 2, r_tip), (a0 + ft / 2 + fl, r_root)):
            pts.append((r * math.cos(a), r * math.sin(a)))
    return pts


def _merge(dst, src):
    """Добавить сетку src в dst (src освобождается)."""
    me = bpy.data.meshes.new("tmp_merge")
    src.to_mesh(me); dst.from_mesh(me)
    bpy.data.meshes.remove(me); src.free()
    return dst


def _prism(bm, pts, s0, s1, T=None):
    """Призма с плоским контуром pts (против часовой) от s0 до s1 вдоль локальной s."""
    A = [bm.verts.new((x, y, s0)) for x, y in pts]
    Bv = [bm.verts.new((x, y, s1)) for x, y in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((A[i], A[j], Bv[j], Bv[i]))
    bm.faces.new(A[::-1]); bm.faces.new(Bv)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if T is not None:
        bm.transform(T)
    return bm


def _sdf_mesh(F, g):
    bm = g.mesh(F)
    return bm


def _bool(bm, cutter_bm, op='DIFFERENCE'):
    SD.bool_bm(bm, cutter_bm, op)
    cutter_bm.free()
    return bm


# ------------------------------ детали шарнира (локальные: x — ось цапфы (радиально), y — крыло, s — ось вала) ------------------------------
def _cap_bm(J, s_rng):
    """Чашка подшипника заодно с крылом на два болта. Локально: ось чашки — +x (наружу), крыло — вдоль y, ось вала — s (z)."""
    step = 0.0013 if J["name"] == "F" else 0.0018
    rc, r0, r1, ww, wr, rr = J["rc"], J["r_in"], J["r_end"], J["ww"], J["wr"], J["rr"]
    s0, s1 = s_rng
    lo = (r0 - 0.004, -(ww + rr + 0.004), min(-rc, s0) - 0.004)
    hi = (r1 + 0.004, ww + rr + 0.004, max(rc, s1) + 0.004)
    g = SD.Grid((0, 0, 0), np.eye(3), lo, hi, step)
    P = g.P
    cup = SD.cyl(P, (0, 0, 0), 0, rc, r0, r1, r=0.0035)
    poly = SD.hull_circles([(wr, ww, rr), (wr, -ww, rr), (wr, 0.0, rr + 0.004)], n=32)   # (x, y) крыла
    wing = SD.extrude(SD.poly2d(P[:, [0, 1]], poly), P[:, 2], s0, s1, r=0.003)
    wing = np.maximum(wing, (r0 + 0.0005) - P[:, 0])         # крыло не ниже начала чашки (не заходит на заплечик цапфы)
    F = SD.smin(cup, wing, 0.007)
    # галтель чашки с крылом — только между плоскостями крыла: за плоскостями (торец вилки / муфты) — только сама чашка
    F = np.maximum(F, np.minimum(P[:, 2] - s1, cup))
    F = np.maximum(F, np.minimum(s0 - P[:, 2], cup))
    bm = g.mesh(F)
    cut = bmesh.new()
    _cyl(cut, (r0 - 0.01, 0, 0), (1, 0, 0), J["bore"], 0.0, (r1 - J["cup_bot"]) - (r0 - 0.01), n=48)    # расточка под иглы
    for y in (ww, -ww):
        _cyl(cut, (wr, y, s0 - 0.01), (0, 0, 1), J["d_out"] / 2 + 0.001, 0.0, (s1 - s0) + 0.02, n=24)     # отверстия под болты
    return _bool(bm, cut)


def _cross_bm(J):
    """Крестовина: тело-куб с галтелями, 4 цапфы с заплечиками, каналы смазки, прилив ниппеля по диагонали."""
    bx, by, bs, br = J["body"]
    tr, sh = J["tr"], J["sh_r"]
    t_end = J["r_end"] - J["cup_bot"] - 0.002
    step = 0.0012 if J["name"] == "F" else 0.0016
    E = t_end + 0.004
    g = SD.Grid((0, 0, 0), np.eye(3), (-E, -E, -bs - 0.004), (E, E, bs + 0.004), step)
    P = g.P
    F = SD.box(P, (0, 0, 0), (bx, by, bs), r=br)
    for ax in (0, 1):
        F = SD.smin(F, SD.cyl(P, (0, 0, 0), ax, tr, -t_end, t_end, r=0.0015), 0.004)
        F = SD.smin(F, SD.cyl(P, (0, 0, 0), ax, sh, -(J["r_in"] - 0.002), J["r_in"] - 0.002, r=0.002), 0.006)
    # приливы ниппелей по диагонали (+x+y и −x−y)
    dg = np.array([1.0, 1.0, 0.0]) / math.sqrt(2)
    rb = 0.009 if J["name"] == "F" else 0.012
    Rb = ((bx - br) * math.sqrt(2) + br) + 0.016 - rb                     # торец прилива — на 16 мм дальше угла тела
    for sg in (1, -1):
        q = P @ dg * sg                                                     # координата вдоль диагонали
        rad = np.linalg.norm(P - np.outer(P @ dg, dg), axis=1)
        boss = SD.extrude(rad - rb, q, 0.0, Rb + rb, r=0.0015)              # цилиндрический прилив с плоским торцом
        F = SD.smin(F, boss, 0.006)
    # каналы смазки вычитаются в SDF (сходятся в центре — точное булево по 3 цилиндрам давало незамкнутые рёбра)
    rch = 0.0035 if J["name"] == "F" else 0.0045
    for ax in (0, 1):
        F = np.maximum(F, -SD.cyl(P, (0, 0, 0), ax, rch, -(t_end - 0.004), t_end - 0.004))     # осевые каналы цапф (до торца — закрыты)
    for sg in (1, -1):
        F = np.maximum(F, -SD.capsule(P, (0, 0, 0), dg * sg * (Rb + rb + 0.004), 0.0039))       # подвод от ниппеля (М8)
    bm = g.mesh(F)
    # выход каналов в торцы цапф (смазка игл): сверление Ø 4 на 4 мм от торца
    cut = bmesh.new()
    for ax in ((1, 0, 0), (0, 1, 0)):
        for sg in (1, -1):
            _cyl(cut, (0, 0, 0), Vector(ax) * sg, 0.002, t_end - 0.006, t_end + 0.002, n=12)
    return _bool(bm, cut), Rb + rb


def _needles_bm(J):
    """Комплект игл одной чашки (локально, ось чашки +x)."""
    bm = bmesh.new()
    rp = J["tr"] + J["nd"] / 2
    x0 = J["r_in"] + 0.008
    x1 = J["r_end"] - J["cup_bot"] - 0.003
    for k in range(J["nn"]):
        a = 2 * math.pi * k / J["nn"]
        c = Vector((0, rp * math.cos(a), rp * math.sin(a)))
        _cyl(bm, c + Vector((x0, 0, 0)), (1, 0, 0), J["nd"] / 2 * 0.97, 0.0, x1 - x0, n=10)
    return bm


def _washer_bm(J):
    bm = bmesh.new()
    x = J["r_end"] - J["cup_bot"]
    return _lathe(bm, [(0, x - 0.002), (J["bore"] - 0.0005, x - 0.002), (J["bore"] - 0.0005, x - 0.0001), (0, x - 0.0001)],
                  n=48, T=Matrix.Rotation(math.pi / 2, 4, 'Y'))


def _seal_bm(J):
    """Уплотнение чашки: кольцо с губкой между цапфой и расточкой у устья чашки."""
    bm = bmesh.new()
    x0 = J["r_in"] + 0.0005
    tr, bo = J["tr"], J["bore"]
    prof = [(tr + 0.0002, x0 + 0.0015), (bo - 0.0002, x0), (bo - 0.0002, x0 + 0.0065), (tr + 0.0025, x0 + 0.0075), (tr + 0.0002, x0 + 0.005)]
    # лежит вдоль локальной s → повернуть так, чтобы ось была +x
    return _lathe(bm, prof, n=48, T=Matrix.Rotation(math.pi / 2, 4, 'Y'))


def _nipple_bm():
    """Пресс-маслёнка: шестигранник 11, шейка, шаровая головка Ø 6,5; ось +s от торца прилива, хвостовик М8 — в отверстии."""
    bm = bmesh.new()
    HF.hex_body(bm, Vector((0, 0, 0)), Vector((0, 0, 1)), 0.0073, 0.0065)
    _lathe(bm, [(0, -0.007), (0.0038, -0.007), (0.0038, 0.0001), (0.0, 0.0001)], n=20)              # хвостовик М8 (в прилив)
    _lathe(bm, [(0, 0.0064), (0.0030, 0.0064), (0.0026, 0.0105), (0.0030, 0.0118), (0.00325, 0.0135), (0.0030, 0.0152),
                (0.0020, 0.0163), (0, 0.0165)], n=24)
    return bm


def _xform(bm, T):
    bm.transform(T)
    return bm


# ------------------------------ шарнир в сборе ------------------------------
def _joint(coll, M, J, C, a_c, a_s, sgn, objs):
    """Шарнир с центром C (Blender), осью муфты a_c (наружу от вала → к муфте), осью вала a_s (от шарнира к середине вала).
    sgn = +1: локальная s крестовины направлена к середине вала. Возвращает матрицы (крестовина/наружные, вал/внутренние)."""
    J_ = J
    # рамка муфты: s — от муфты к валу (−a_c); рамка вала: s — a_s; поперечная ось u — общая (ось внутренних цапф)
    Tc = _place(_frame(-a_c), C)
    Ts = _place(_frame(a_s), C)
    fig = J["fig"]
    # крестовина
    bm, Rn = _cross_bm(J)
    _xform(bm, Tc)
    objs.append(_mark(_obj(coll, "spider", bm, M["steel"], 50), "spider_cross", J["pn_sp"], fig, RHO_ST))
    # ниппели крестовины по диагонали
    for sg in (1, -1):
        d = Vector((sg, sg, 0)).normalized()
        R = Matrix.Identity(4)
        z = d; x = Vector((0, 0, 1)).cross(z).normalized(); y = z.cross(x)
        for i in range(3):
            R[i][0], R[i][1], R[i][2] = x[i], y[i], z[i]
        R[0][3], R[1][3], R[2][3] = d * Rn
        bmn = _nipple_bm(); _xform(bmn, Tc @ R)
        objs.append(_mark(_obj(coll, "nipple", bmn, M["steel"], 30), "nipple", J["pn_nip"], fig, RHO_ST))
    # чашки: наружные — ось ±y рамки муфты (крыло вдоль x), внутренние — ось ±x рамки вала (крыло вдоль y)
    cap_o, cap_i = _cap_bm(J, J["out_s"]), _cap_bm(J, J["in_s"])
    ndl, wsh, sel = _needles_bm(J), _washer_bm(J), _seal_bm(J)
    Rz = lambda ang: Matrix.Rotation(ang, 4, 'Z')
    sets = [("outer", Tc, Rz(math.pi / 2), cap_o), ("outer", Tc, Rz(-math.pi / 2), cap_o),
            ("inner", Ts, Rz(0.0), cap_i), ("inner", Ts, Rz(math.pi), cap_i)]
    for kind, T0, Rk, cap in sets:
        T = T0 @ Rk
        b = cap.copy(); _xform(b, T)
        objs.append(_mark(_obj(coll, "cap", b, M["steel"], 45), "bearing_cap_%s" % kind, J["pn_sp"], fig, RHO_ST))
        b = ndl.copy(); _xform(b, T)
        objs.append(_mark(_obj(coll, "needles", b, M["steel"], 60), "needle_set", J["pn_sp"], fig, RHO_ST))
        b = wsh.copy(); _xform(b, T)
        objs.append(_mark(_obj(coll, "washer", b, M["steel"], 30), "thrust_washer", J["pn_sp"], fig, RHO_ST))
        b = sel.copy(); _xform(b, T)
        objs.append(_mark(_obj(coll, "seal", b, M["rubber"], 30), "cup_seal", J["pn_sp"], fig, RHO_RB))
        # болты крыла: наружные — головки со стороны вала (s1), стержень в муфту; внутренние — головки к муфте (s0), стержень в вилку
        for y in (J["ww"], -J["ww"]):
            bb = bmesh.new()
            if kind == "outer":
                HF.bolt(bb, Vector((J["wr"], y, J["out_s"][1])), Vector((0, 0, 1)), J["d_out"], J["L_out"])
                pn = J["pn_bo"]
            else:
                HF.bolt(bb, Vector((J["wr"], y, J["in_s"][0])), Vector((0, 0, -1)), J["d_in"], J["L_in"])
                pn = J["pn_bi"]
            _xform(bb, T)
            note = None
            if J["name"] == "R" and kind == "outer" and sgn < 0:
                note = "каталог F3240 поз. 8 — 01050-61895 ×4; болты второго конца — номер НЕТ ДАННЫХ"
            objs.append(_mark(_obj(coll, "bolt", bb, M["steel"], 30), "bolt_%s" % kind, pn, fig, RHO_ST, note))
    for b in (cap_o, cap_i, ndl, wsh, sel):
        b.free()
    return Tc, Ts


# ------------------------------ вилка: проушины под внутренние чашки (общая часть поля) ------------------------------
def _lug_field(P, J, s_face, sdir, depth, hub_R):
    """Проушины вилки у торца s_face (тело уходит в сторону sdir = ±1): два прилива под крылья внутренних чашек (±x) и ступица."""
    wr, ww, rr = J["wr"], J["ww"], J["rr"]
    s0, s1 = sorted((s_face + sdir * 0.0004, s_face + sdir * depth))     # торец проушины — плоскость прилегания крыла
    F = None
    for sx in (1, -1):
        poly = SD.hull_circles([(sx * wr, ww, rr + 0.003), (sx * wr, -ww, rr + 0.003), (sx * (J["r_in"] - 0.004), 0.0, ww * 0.95)], n=32)
        f = SD.extrude(SD.poly2d(P[:, [0, 1]], poly), P[:, 2], s0, s1, r=0.005)
        # поковка: тыльные кромки проушины сняты уклоном 45° (снаружи по x и по концам крыла по y), скруглены
        back = sdir * (P[:, 2] - s_face) - depth
        f = SD.smax(f, back + (sx * P[:, 0] - (wr + 0.004)), 0.006)
        f = SD.smax(f, back + (np.abs(P[:, 1]) - (ww + 0.004)), 0.006)
        F = f if F is None else np.minimum(F, f)
    if hub_R is None:
        return F
    hub = SD.cyl(P, (0, 0, 0), 2, hub_R, s0, s1, r=0.004)
    return SD.smin(F, hub, 0.012)


def _yoke_cuts(J, s_face, sdir, Lc=0.2):
    """Гнёзда чашек (полукруглые, ось x) и резьбовые отверстия под болты внутренних чашек у торца s_face."""
    cut = bmesh.new()
    _cyl(cut, (-0.3, 0, s_face - sdir * J["face_y"]), (1, 0, 0), J["rc"] + (0.0005 if J["name"] == "F" else 0.003), 0.0, 0.6, n=64)
    r_min = J["d_in"] / 2 - 0.6134 * HF.pitch(J["d_in"])
    for sx in (1, -1):
        for y in (J["ww"], -J["ww"]):
            _cyl(cut, (sx * J["wr"], y, s_face - sdir * 0.002), (0, 0, sdir), r_min, 0.0, J["L_in"] - (J["in_s"][1] - J["in_s"][0]) + 0.006, n=20)
    return cut


def _front_yoke(L):
    """Вилка 561-20-71200 в рамке вала (s = 0 — центр крестовины у демпфера, s = L — у ГТР). Поковка: проушины, шейки R 0,071,
    труба R 0,079 с внутренними полостями R 0,0625 и перегородкой 19 мм посередине, окна облегчения."""
    J = J_F
    fy = J["face_y"]
    st = 0.0026
    g = SD.Grid((0, 0, 0), np.eye(3), (-0.125, -0.095, fy - 0.004), (0.125, 0.095, L - fy + 0.004), st)
    P = g.P
    F = None
    for s_face, sd in ((fy, 1), (L - fy, -1)):
        f = _lug_field(P, J, s_face, sd, 0.045, 0.068)
        F = f if F is None else np.minimum(F, f)
    body = SD.cyl(P, (0, 0, 0), 2, 0.071, fy + 0.02, L - fy - 0.02, r=0.004)
    body = SD.smin(body, SD.cyl(P, (0, 0, 0), 2, 0.079, fy + 0.075, L - fy - 0.075, r=0.004), 0.03)
    F = SD.smin(F, body, 0.018)
    # полости от торцов до перегородки (Ø 125), устья — под тело крестовины
    for s0, s1 in ((fy - 0.01, L / 2 - 0.0095), (L / 2 + 0.0095, L - fy + 0.01)):
        F = SD.smax(F, -SD.cyl(P, (0, 0, 0), 2, 0.0625, s0, s1, r=0.006), 0.004)
    bm = g.mesh(F)
    cut = _yoke_cuts(J, fy, 1)
    _merge(cut, _yoke_cuts(J, L - fy, -1))
    # окна облегчения 31 × 19 мм (продолговатые): по 2 у каждого конца, под −40° и 140°
    stad = [(0.006 + 0.0095 * math.cos(t), 0.0095 * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 9)] + \
           [(-0.006 + 0.0095 * math.cos(t), 0.0095 * math.sin(t)) for t in np.linspace(math.pi / 2, 3 * math.pi / 2, 9)]
    for sc in (0.0825, L - 0.0825):
        for ang in (math.radians(-40), math.radians(140)):
            d = Vector((math.cos(ang), math.sin(ang), 0))
            u = d.cross(Vector((0, 0, 1)))           # правая тройка (s, u, d): иначе призма вывернута и булево её игнорирует
            bx = bmesh.new()
            _prism(bx, stad, 0.05, 0.10)              # локальные: x → s, y → u, z → d
            R = Matrix.Identity(4)
            for i in range(3):
                R[i][0], R[i][1], R[i][2] = (0, 0, 1)[i], u[i], d[i]
            R[2][3] = sc
            bx.transform(R)
            _merge(cut, bx)
    return _bool(bm, cut)


def _rear_slip_yoke():
    """Скользящая вилка заднего вала (рамка вала, s = 0 — центр крестовины у КПП): проушины, ступица R 0,114, донышко с клапаном,
    шлицевой стакан R 0,0975 до s 0,405 с 30 внутренними шлицами."""
    J = J_R
    fy = J["face_y"]
    st = 0.003
    g = SD.Grid((0, 0, 0), np.eye(3), (-0.175, -0.13, fy - 0.004), (0.175, 0.13, 0.41), st)
    P = g.P
    F = _lug_field(P, J, fy, 1, 0.060, None)       # у торца — только проушины: зазор качания наружных чашек (излом до 12°)
    hub = SD.cyl(P, (0, 0, 0), 2, 0.114, 0.097, 0.17, r=0.006)
    plug = SD.cyl(P, (0, 0, 0), 2, 0.072, 0.085, 0.12, r=0.004)          # донышко с клапаном
    sleeve = SD.cyl(P, (0, 0, 0), 2, 0.0975, 0.15, 0.405, r=0.004)
    F = SD.smin(F, SD.smin(SD.smin(hub, plug, 0.008), sleeve, 0.04), 0.015)
    # приливы ниппелей стакана (±x, s 0,30)
    for sx in (1, -1):
        x0, x1 = sorted((sx * 0.085, sx * 0.114))
        F = SD.smin(F, SD.cyl(P, (0, 0, 0.30), 0, 0.010, x0, x1, r=0.0015), 0.005)
    bm = g.mesh(F)
    cut = _yoke_cuts(J, fy, 1)
    # внутренние шлицы: зубья стакана там, где у вала впадины; вырез — «вал» с зазором 2 мм по радиусу
    sp = bmesh.new()
    _prism(sp, _toothed(30, 0.0735, 0.0795, 0.40), 0.105, 0.42)
    _merge(cut, sp)
    # отверстие клапана в донышке (М16) и каналы ниппелей (Ø 6 в шлицевую полость)
    _cyl(cut, (0, 0, 0.080), (0, 0, 1), 0.0068, 0.0, 0.03, n=20)
    for sx in (1, -1):
        _cyl(cut, (sx * 0.06, 0, 0.30), (sx, 0, 0), 0.0039, 0.0, 0.056, n=16)
    return _bool(bm, cut)


def _rear_stub(L):
    """Шлицевой хвостовик (30 зубьев) с шейкой и раструбом к трубе — одна деталь сварного вала (рамка вала)."""
    # шлицевая часть s 0,15…0,40 с осевым каналом смазки Ø 8 глубиной 40 мм от торца — сетка строится напрямую
    # (точное булево по торцу из 120-угольника давало рёбра с 4 гранями)
    bm = bmesh.new()
    pts = _toothed(30, 0.0715, 0.0775, 0.30)
    n = len(pts)
    s0, s1, rc, sc = 0.15, 0.40, 0.004, 0.19
    A = [bm.verts.new((x, y, s0)) for x, y in pts]
    B_ = [bm.verts.new((x, y, s1)) for x, y in pts]
    ang = [math.atan2(y, x) for x, y in pts]
    C0 = [bm.verts.new((rc * math.cos(a), rc * math.sin(a), s0)) for a in ang]
    C1 = [bm.verts.new((rc * math.cos(a), rc * math.sin(a), sc)) for a in ang]
    ctop = bm.verts.new((0, 0, s1)); cbot = bm.verts.new((0, 0, sc))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((A[i], A[j], B_[j], B_[i]))          # боковина шлицев
        bm.faces.new((B_[i], B_[j], ctop))                # торец к шейке (веер — контур звёздный от оси)
        bm.faces.new((A[j], A[i], C0[i], C0[j]))          # нижний торец — кольцо вокруг канала
        bm.faces.new((C0[j], C0[i], C1[i], C1[j]))        # стенка канала
        bm.faces.new((C1[j], C1[i], cbot))                # дно канала
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    # шейка и раструб — отдельная замкнутая оболочка тела вращения от торца шлицев (s 0,40): общий торец, без булева объединения
    sh = bmesh.new()
    _lathe(sh, [(0, 0.40), (0.0705, 0.40), (0.0705, 0.43), (0.090, 0.445), (0.1095, 0.462), (0.1125, 0.47),
                (0.0985, 0.47), (0.0880, 0.458), (0.0, 0.452)], n=96)
    return _merge(bm, sh)


def _rear_tube(L):
    """Труба Ø 225 × 12 между раструбом хвостовика (s 0,47) и вилкой у моста (L − 0,185)."""
    s0, s1 = 0.47, L - 0.185
    bm = bmesh.new()
    return _lathe(bm, [(0.1005, s0), (0.1125, s0), (0.1125, s1), (0.1005, s1)], n=128)


def _rear_end_yoke(L):
    """Вилка у моста: от трубы (L − 0,185) конусом к ступице R 0,114 и проушинам у торца L − 0,0575."""
    J = J_R
    fy = J["face_y"]
    sf = L - fy
    st = 0.003
    g = SD.Grid((0, 0, 0), np.eye(3), (-0.175, -0.13, L - 0.19), (0.175, 0.13, sf + 0.004), st)
    P = g.P
    F = _lug_field(P, J, sf, -1, 0.060, None)
    hub = SD.cyl(P, (0, 0, 0), 2, 0.114, L - 0.15, L - 0.097, r=0.006)
    cone = SD.cyl(P, (0, 0, 0), 2, 0.1125, L - 0.185, L - 0.12, r=0.002)
    F = SD.smin(F, SD.smin(hub, cone, 0.03), 0.015)
    F = SD.smax(F, -SD.cyl(P, (0, 0, 0), 2, 0.0985, L - 0.20, L - 0.13, r=0.004), 0.004)     # полость, продолжение трубы
    F = np.maximum(F, (L - 0.185) - P[:, 2])                                                   # ровный торец под шов
    bm = g.mesh(F)
    return _bool(bm, _yoke_cuts(J, sf, -1))


def _ring_bead(bm, R, s, leg, T):
    n = max(48, int(2 * math.pi * R / 0.004))
    pts = [T @ Vector((R * math.cos(2 * math.pi * k / n), R * math.sin(2 * math.pi * k / n), s)) for k in range(n + 1)]
    return SD.bead(bm, pts, leg)


def _relief_valve_bm():
    """Клапан сброса смазки 42C-20-12680: шестигранник 22, корпус с колпачком, резьба М16 в донышке (ось −s, к крестовине)."""
    bm = bmesh.new()
    HF.hex_body(bm, Vector((0, 0, 0)), Vector((0, 0, -1)), 0.0147, 0.009)
    _lathe(bm, [(0, -0.0089), (0.0085, -0.0089), (0.0085, -0.0135), (0.006, -0.016), (0, -0.016)], n=24)
    _lathe(bm, [(0, 0.0001), (0.0068, 0.0001), (0.0068, 0.020), (0, 0.020)], n=24)
    return bm


def _front(coll, M, objs):
    J = J_F
    A = G(*P_DMP) - G(*F_DMP) * 0.023          # центр крестовины у демпфера: торец муфты на −0,023 (к муфте)
    Bc = G(0, Y_KI, Z_KI) + G(*F_TC) * 0.023
    a_s = (Bc - A).normalized()
    L = (Bc - A).length
    a_c0 = G(*F_DMP).normalized()              # ось муфты демпфера: из вала к муфте (вперёд)
    a_c1 = -G(*F_TC).normalized()
    _joint(coll, M, J, A, a_c0, a_s, +1, objs)
    _joint(coll, M, J, Bc, a_c1, -a_s, -1, objs)
    T = _place(_frame(a_s), A)
    bm = _front_yoke(L); bm.transform(T)
    objs.append(_mark(_obj(coll, "yoke", bm, M["steel"], 40), "Yoke", "561-20-71200", FIG_F, RHO_ST,
                      "длина трубы +0,217 м к чертежу 9JY04416 — место ГТР/двигателя, см. drive_shafts.md"))
    return L


def _rear(coll, M, objs):
    J = J_R
    d_tx = G(0, -math.sin(TILT), -math.cos(TILT)).normalized()    # ось КПП назад (к валу)
    P0 = G(0, Y_KO, Z_KO)
    A = P0 + d_tx * 0.030                       # торец муфты — на −0,030 от центра крестовины
    P1 = G(0, Y_PIN, Z_PIN)
    d_ax = G(0, 0, 1)                            # ось шестерни моста — вперёд (к валу)
    Bc = P1 + d_ax * 0.030
    a_s = (Bc - A).normalized()
    L = (Bc - A).length
    _joint(coll, M, J, A, -d_tx, a_s, +1, objs)
    _joint(coll, M, J, Bc, -d_ax, -a_s, -1, objs)
    T = _place(_frame(a_s), A)
    fig = FIG_R
    note_y = "(без номера) Yoke Assembly"
    bm = _rear_slip_yoke(); bm.transform(T)
    objs.append(_mark(_obj(coll, "slip_yoke", bm, M["steel"], 40), "slip_yoke", note_y, fig, RHO_ST))
    bm = _rear_stub(L); bm.transform(T)
    objs.append(_mark(_obj(coll, "stub", bm, M["steel"], 40), "spline_stub", note_y, fig, RHO_ST))
    bm = _rear_tube(L); bm.transform(T)
    objs.append(_mark(_obj(coll, "tube", bm, M["steel"], 40), "shaft_tube", note_y, fig, RHO_ST,
                      "труба длиннее чертежа 9JY04417 на %.3f м — место КПП/моста" % (L - 0.932)))
    bm = _rear_end_yoke(L); bm.transform(T)
    objs.append(_mark(_obj(coll, "end_yoke", bm, M["steel"], 40), "end_yoke", note_y, fig, RHO_ST))
    # кольцевые сварные швы: раструб–труба (s 0,47) и труба–вилка (L − 0,185), катет 8 мм
    for s in (0.47, L - 0.185):
        bw = bmesh.new(); _ring_bead(bw, 0.1125, s, 0.008, T)
        objs.append(_mark(_obj(coll, "weld", bw, M["steel"], 60), "weld", note_y, fig, RHO_ST))
    # уплотнение 42C-20-12670 на торце стакана: обойма + губка по шейке хвостовика
    bm = bmesh.new()
    _lathe(bm, [(0.0707, 0.4055), (0.0985, 0.4055), (0.0985, 0.4195), (0.0790, 0.4195), (0.0707, 0.4135)], n=96, T=T)
    objs.append(_mark(_obj(coll, "seal", bm, M["rubber"], 40), "seal", "42C-20-12670", fig, RHO_RB))
    # клапан 42C-20-12680 в донышке (головка к крестовине)
    bm = _relief_valve_bm(); bm.transform(T @ Matrix.Translation((0, 0, 0.085)))
    objs.append(_mark(_obj(coll, "valve", bm, M["steel"], 30), "relief_valve", "42C-20-12680", fig, RHO_ST))
    # ниппели стакана 426-20-21540 ×2 (±x, s 0,30)
    for sx in (1, -1):
        d = Vector((sx, 0, 0))
        R = Matrix.Identity(4)
        z = d; x = Vector((0, 0, 1)); y = z.cross(x)
        for i in range(3):
            R[i][0], R[i][1], R[i][2] = x[i], y[i], z[i]
        R[0][3], R[2][3] = sx * 0.114, 0.30
        bm = _nipple_bm(); bm.transform(T @ R)
        objs.append(_mark(_obj(coll, "nipple", bm, M["steel"], 30), "nipple_sleeve", "426-20-21540", fig, RHO_ST))
    return L


def coupling_cutters():
    """Вырезы в муфтах соседних узлов (полукруглые гнёзда наружных чашек и резьбовые отверстия болтов), Blender, по концам:
    'damper' — фланец вала 12 демпфера; 'tc_in' — муфта ГТР 561-13-79862; 'tx_out' — фланец КПП; 'axle' — муфта 561-22-71231."""
    out = {}
    ends = [("damper", J_F, G(*P_DMP) - G(*F_DMP) * 0.023, G(*F_DMP)), ("tc_in", J_F, G(0, Y_KI, Z_KI) + G(*F_TC) * 0.023, -G(*F_TC))]
    d_tx = G(0, -math.sin(TILT), -math.cos(TILT)).normalized()
    ends += [("tx_out", J_R, G(0, Y_KO, Z_KO) + d_tx * 0.030, -d_tx), ("axle", J_R, G(0, Y_PIN, Z_PIN) + G(0, 0, 1) * 0.030, G(0, 0, -1))]
    for key, J, C, a_c in ends:
        T = _place(_frame(-a_c), C)          # s — от муфты к валу
        cut = bmesh.new()
        _cyl(cut, (0, -0.3, 0), (0, 1, 0), J["rc"] + 0.0005, 0.0, 0.6, n=64)          # гнёзда наружных чашек (ось y)
        r_min = J["d_out"] / 2 - 0.6134 * HF.pitch(J["d_out"])
        for sy in (1, -1):
            for x in (J["ww"], -J["ww"]):
                _cyl(cut, (x, sy * J["wr"], J["out_s"][0] + 0.002), (0, 0, -1), r_min, 0.0,
                     J["L_out"] - (J["out_s"][1] - J["out_s"][0]) + 0.006, n=20)
        cut.transform(T)
        out[key] = cut
    return out


def _clear(coll):
    for o in list(coll.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def build_shafts(coll, M, verbose=False):
    """Оба вала в коллекции coll. Возвращает {'front', 'rear', 'mass_front', 'mass_rear', 'L_front', 'L_rear'}."""
    _clear(coll)
    fo, ro = [], []
    Lf = _front(coll, M, fo)
    Lr = _rear(coll, M, ro)
    mf = sum(o["mass"] for o in fo)
    mr = sum(o["mass"] for o in ro)
    if verbose:
        print("F3210: %d деталей, %.1f кг (мануал %.0f), между крестовинами %.3f м" % (len(fo), mf, MASS_F, Lf))
        print("F3240: %d деталей, %.1f кг (мануал %.0f), между крестовинами %.3f м" % (len(ro), mr, MASS_R, Lr))
    return {"front": fo, "rear": ro, "mass_front": mf, "mass_rear": mr, "L_front": Lf, "L_rear": Lr}


if __name__ == "__main__":
    OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/hd785_shafts'
    os.makedirs(OUT, exist_ok=True)
    reset()
    M = std_mats()
    C = collection("shafts")
    res = build_shafts(C, M, verbose=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "shafts.blend"))
    print("SHAFTS OK", OUT)
