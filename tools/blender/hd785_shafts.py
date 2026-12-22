"""Карданные валы HD785-7: передний F3210-001001 (рис. 248) и задний F3240-001001 (рис. 249).
Размеры — docs/measure/drive_shafts.md (чертежи мануала 9JY04416 / 9JY04417, схема 9JY03181, моменты затяжки).

Шарниры — «крыльчатого» типа (wing bearing; передний — серия 11C, задний — 14C): чашка игольчатого подшипника — блок с плоской
привалочной гранью и шпонкой, лежит на площадке проушины, наружным пояском — в буртике проушины, крепится двумя болтами вдоль оси вала.
Пара чашек каждой крестовины крепится к валу (внутренние, ось — поперёк машины), другая пара — к муфте соседнего узла (наружные: вал
демпфера 561-01-71140, муфта ГТР 561-13-79862, выходной вал КПП, муфта моста 561-22-71231). Муфты и проушины вилок — hd785_couplings.

Состав (номера — каталог):
  F3210: вилка 561-20-71200 (поковка: две вилки и труба с перегородкой, окна облегчения); крестовина в сборе 561-20-71100 ×2
         (крестовина, 4 чашки с крыльями, 4 комплекта игл по 32, 4 упорные шайбы, 4 уплотнения); ниппели 426-20-14540 ×4;
         болты внутренних крышек 562-20-31801 ×8 (A 376–446 Нм); болты наружных 01010-62085 М20×85 ×8 (B 490–608 Нм).
  F3240: крестовина в сборе 42C-20-12621 ×2 (то же, иглы 34); ниппели 56B-20-15940 ×4; узел вилок (без номера): скользящая вилка со
         шлицевым стаканом (30 внутренних шлицев) и сварной вал — шлицевой хвостовик, раструб, труба Ø 225, вилка у моста, кольцевые
         швы; клапан 42C-20-12680 в донышке вилки; ниппели стакана 426-20-21540 ×2; уплотнение 42C-20-12670; винты 42C-20-12690 ×8
         (C 337–400 Нм); болты 01050-61895 М18×95 (D 343–427 Нм).

Места: от площадок фланца демпфера (hd785_output_damper.X_PAD) до площадок муфты ГТР (hd785_transmission.U_PAD_IN); задний — от площадок
выходного вала КПП (U_PAD_OUT) до муфты моста (z −1,255). Центр крестовины — 34,4 / 49,5 мм от площадок. Расхождение длин с чертежами
(передний +0,257 м, задний +0,064 м) — в таблице размеров; удлиняется труба, не детали шарниров.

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
# Привалочные плоскости площадок (к ним прижаты чашки) — «Муфты» таблицы; до 22.12.2026 за них принимались крайние торцы деталей.
P_DMP = _EP.pt(_HDM.X_PAD, 0.0)              # площадки фланца вала 561-01-71140 (на 10,1 мм дальше прежней плоскости U_OUT)
F_DMP = _EP.vec(-1.0, 0.0)                   # ось муфты демпфера вперёд
Y_KI, Z_KI = _HT.unit_point(_HT.U_PAD_IN)    # площадки муфты ГТР 561-13-79862
F_TC = (0.0, math.sin(_HT.TILT), math.cos(_HT.TILT))   # ось узла вперёд
Y_KO, Z_KO = _HT.unit_point(_HT.U_PAD_OUT)   # площадки фланца выходного вала КПП
TILT = _HT.TILT                              # наклон узла ГТР+КПП (ось КПП назад-вниз)
Z_PIN, Y_PIN = -1.255, 1.345                 # площадки муфты моста 561-22-71231 (hd785_differential.Z_PAD = 0,845 от оси моста z −2,10)

# ---- шарниры: таблица размеров, «Шарниры» (версия 2, 22.12.2026) — в hd785_couplings, общие с муфтами
from hd785_couplings import J_F, J_R  # noqa: E402
import hd785_couplings as K  # noqa: E402


def G(x, y, z):
    """Точка/вектор Godot → Blender."""
    return Vector((x, -z, y))


def _frame(a, u=Vector((1, 0, 0))):
    """Матрица 4×4 со столбцами (u, v, a): локальные (x — поперёк, y, s — по оси), правая тройка. Было v = u × a — зеркальная матрица:
    нормали внутрь и левая резьба у всех деталей валов (исправлено 22.12.2026)."""
    a = Vector(a).normalized()
    u = (u - a * u.dot(a)).normalized()
    v = a.cross(u)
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


# ------------------------------ детали шарнира (оси чашки: x — вдоль цапфы наружу, y — вдоль крыла, s — к середине вала; привалочная грань s = −face) ------------------------------
def _cap_bm(J):
    """Чашка подшипника с крылом (фото 561-20-71100, 42C-20-12621; 9JY04416 / 04417): блок с плоской привалочной гранью и шпонкой поперёк неё,
    поясок под буртик проушины, цилиндрический прилив над цапфой, полки со снятием под головки болтов, два сквозных отверстия."""
    f, hw, rf = J["face"], J["hw"], J["r_for"]; step = 0.0013 if J["name"] == "F" else 0.0018

    def fn(P):
        x, ay, s_ = P[:, 0], np.abs(P[:, 1]), P[:, 2]; rad = np.hypot(x, P[:, 1])
        d2 = np.maximum(K.corner(ay - hw, J["r_in"] - x, J["corner"]) if J["corner"] else np.maximum(np.maximum(ay - hw, J["r_in"] - x), (ay - hw + J["r_in"] + J["cham"] - x) / math.sqrt(2)), -x)
        top = rad - (rf - 0.22 * np.maximum(s_ - 0.6 * J["dome"], 0.0))                              # наружная поверхность: к тылу — на конус
        wing = SD.smax(SD.extrude(d2, s_, -f, J["shelf"], r=0.0012), top, 0.0025)
        dome = SD.cyl(P, (0, 0, 0), 0, J["dome"], J["r_in"], rf + 0.02, r=0.0020); dome = SD.smax(np.maximum(dome, -f - s_), top, 0.0040)
        return np.maximum(SD.smin(wing, dome, 0.008), np.maximum(top, J["r_in"] - x))                   # галтель не выходит за наружную поверхность и торец чашки
    E = (J["r_in"] - 0.003, -hw - 0.003, -f - 0.003), (rf + 0.003, hw + 0.003, J["dome"] + 0.003)
    bm = K.lighten(K.grid_mesh(fn, *E, step)); b = rf + 0.01
    K.cut(bm, K.box(0.0, b, -b, b, -f - 0.02, -f))                                                       # привалочная грань
    K.cut(bm, K.trim([(J["r_pil"], -f - 0.02), (J["r_pil"], -f + J["l_pil"]), (J["r_pil"] + 0.0006, -f + J["l_pil"] + 0.0006)], b))    # поясок в буртике проушины
    kh, kw, rl = J["key_h"], J["key_hw"], J["rel_hw"]
    for sg in (1, -1):                                                                                   # поднутрения по бокам шпонки (фото: полоса шире шпонки) — глубина 0,6 мм ОЦЕНКА
        y0, y1 = sorted((sg * (kw - 0.0005), sg * rl)); K.cut(bm, K.box(0.0, b, y0, y1, -f - 0.01, -f + 0.0006))
    c = 0.0019; T = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))                    # (y, s) → призма вдоль x
    key = K.prism([(-kw, -f + 0.004), (-kw, -f - kh + c), (-kw + c, -f - kh), (kw - c, -f - kh), (kw, -f - kh + c), (kw, -f + 0.004)][::-1], J["r_in"], J["r_pil"] - 0.0020, T=T)
    K.cut(bm, key, 'UNION')
    for sg in (1, -1):
        spot = K.lathe([(0, J["shelf"] - 0.0001), (J["spot"] - 0.002, J["shelf"] - 0.0001), (J["spot"], J["shelf"] + 0.0019), (J["spot"], 0.2), (0, 0.2)], 64, a0=0.03)
        hole = K.lathe([(0, -0.2), (J["d_out"] / 2 + 0.00025, -0.2), (J["d_out"] / 2 + 0.00025, J["shelf"] - 0.0015), (J["d_out"] / 2 + 0.0015, J["shelf"] + 0.0005), (0, J["shelf"] + 0.0005)], 40, a0=0.05)
        for q in (spot, hole):
            q.transform(Matrix.Translation((J["wr"], sg * J["ww"], 0))); K.cut(bm, q)
    X = Matrix.Rotation(math.pi / 2, 4, 'Y')                                                             # (r, вдоль x)
    e = J["r_pil"] - J["cup_bot"]
    K.cut(bm, _turned(K.lathe([(0, J["r_in"] - 0.01), (J["bore"] + 0.0010, J["r_in"] - 0.01), (J["bore"] + 0.0010, J["r_in"] + 0.0002), (J["bore"], J["r_in"] + 0.0012), (J["bore"], e), (0, e)], 96, a0=0.017), X))   # расточка под иглы
    return bm


def _turned(bm, T):
    bm.transform(T)
    return bm


def _cross_bm(J):
    """Крестовина (9JY04416 / 04417, фото): диск с выемками с обеих сторон, приливы цапф, цапфы с каналами смазки, гнёзда ниппелей.
    Возвращает сетку и посадки ниппелей [(точка, направление)] в осях крестовины."""
    F_ = J["name"] == "F"; R, h, sh, (rr, rd) = J["body_r"], J["body_h"], J["seal"][0], J["rec"]
    t_end = J["r_pil"] - J["cup_bot"] - 0.0021; tr = J["tr"]; r_sh = J["seal"][1]; step = 0.0014 if F_ else 0.0019; q45 = 1 / math.sqrt(2)
    if F_:                                                                                              # ниппели — на ободе диска по диагонали (вид с торца)
        nip = [(Vector((sg * q45, sg * q45, 0)) * (R + 0.0015), Vector((sg * q45, sg * q45, 0))) for sg in (1, -1)]
    else:                                                                                               # в выемке со стороны вала, наклонены наружу (вид с торца, фото)
        nip = [(Vector((sg * q45 * 0.014, sg * q45 * 0.014, h - rd + 0.003)), Vector((sg * q45, sg * q45, 1.0)).normalized()) for sg in (1, -1)]

    def fn(P):
        ax, ay, s_ = np.abs(P[:, 0]), np.abs(P[:, 1]), P[:, 2]; rad = np.hypot(P[:, 0], P[:, 1])
        disc = SD.extrude(rad - R, s_, -h, h, r=0.0025 if F_ else 0.0045)
        if J["sq"]:                                                                                     # срез диска у пыльников
            disc = SD.smax(disc, np.maximum(ax, ay) - J["sq"], 0.004)
        Fz = disc
        for i in (0, 1):
            c = SD.cyl(np.abs(P), (0, 0, 0), i, sh, r_sh - (0.0195 if F_ else 0.030), r_sh - 0.0003, r=0.0012)
            ball = np.linalg.norm(np.abs(P) - np.eye(3)[i] * (r_sh - (0.0195 if F_ else 0.030)), axis=1) - sh * 0.97       # прилив цапфы скруглён к середине
            Fz = SD.smin(Fz, np.minimum(c, np.maximum(ball, rad - r_sh)), 0.004)
        cup = SD.smax(rad - rr + (h - np.abs(s_)) * 0.9, h - rd - np.abs(s_), 0.005)                    # выемка-конус глубиной rd
        return np.maximum(SD.smax(Fz, -cup, 0.003), np.maximum(ax, ay) - (r_sh - 0.0003))               # торцы приливов под пыльник — плоские
    e = max(R, r_sh) + 0.003; hh = max(h, sh) + 0.003
    bm = K.lighten(K.grid_mesh(fn, (-e, -e, -hh), (e, e, hh), step))
    lub = 0.0035 if F_ else 0.0045
    for i in range(2):                                                                                   # две цапфы-оси насквозь; канал смазки — сквозной, с выходом в торцы
        T = Matrix.Rotation(math.pi / 2, 4, 'Y') if i == 0 else Matrix.Rotation(-math.pi / 2, 4, 'X')
        K.cut(bm, _turned(K.lathe([(0, -t_end), (tr - 0.0012, -t_end), (tr, -t_end + 0.0012), (tr, -r_sh + 0.0015), (tr + 0.0015, -r_sh + 0.0002), (tr + 0.0015, r_sh - 0.0002), (tr, r_sh - 0.0015), (tr, t_end - 0.0012), (tr - 0.0012, t_end), (0, t_end)], 96, a0=0.013), T), 'UNION')
    for i in range(2):
        T = Matrix.Rotation(math.pi / 2, 4, 'Y') if i == 0 else Matrix.Rotation(-math.pi / 2, 4, 'X')
        K.cut(bm, _turned(K.lathe([(0, -t_end - 0.01), (lub, -t_end - 0.01), (lub, t_end + 0.01), (0, t_end + 0.01)], 24, a0=0.07 + 0.09 * i), T))
    for p, d in nip:                                                                                     # гнездо ниппеля: цековка под шестигранник и канал к середине
        z = Vector(d); T = _place(_frame(z, Vector((0, 0, 1)) if abs(z.z) < 0.9 else Vector((1, 0, 0))), p)
        deep = p.length + 0.001 if F_ else 0.030
        K.cut(bm, _turned(K.lathe([(0, -deep), (0.0020, -deep), (0.0020, -0.0100), (0.00385, -0.0080), (0.00385, -0.0014), (0.0082, -0.0014), (0.0082, 0.03), (0, 0.03)], 32, a0=0.041), T))
    return bm, [(p - Vector(d) * 0.0014, d) for p, d in nip]


def _needles_bm(J):
    """Комплект игл одной чашки (ось чашки +x): от уплотнения до упорной шайбы."""
    bm = bmesh.new(); rp = J["tr"] + J["nd"] / 2; x0 = J["r_in"] + 0.0085; x1 = J["r_pil"] - J["cup_bot"] - 0.0030
    for k in range(J["nn"]):
        a = 2 * math.pi * k / J["nn"]
        _cyl(bm, Vector((x0, rp * math.cos(a), rp * math.sin(a))), (1, 0, 0), J["nd"] / 2 * 0.985, 0.0, x1 - x0, n=12)
    return bm


def _washer_bm(J):
    bm = bmesh.new(); x = J["r_pil"] - J["cup_bot"]
    return _lathe(bm, [(0, x - 0.0020), (J["bore"] - 0.0004, x - 0.0020), (J["bore"] - 0.0004, x - 0.0001), (0, x - 0.0001)], n=48, T=Matrix.Rotation(math.pi / 2, 4, 'Y'))


def _seal_bm(J):
    """Пыльник чашки (светлое кольцо на фото): наружный Ø — по чертежу, между приливом крестовины и торцом чашки; губка внутри расточки по цапфе."""
    R, r0, r1 = J["seal"]; tr, bo = J["tr"], J["bore"]; ri = J["r_in"]
    prof = [(tr + 0.0018, r0), (R - 0.0010, r0), (R, r0 + 0.0010), (R, r1 - 0.0004), (R - 0.0010, r1), (bo - 0.0002, r1), (bo - 0.0002, ri + 0.0070), (tr + 0.0024, ri + 0.0070), (tr + 0.0002, ri + 0.0045), (tr + 0.0018, ri + 0.0025)]
    return _lathe(bmesh.new(), prof, n=72, T=Matrix.Rotation(math.pi / 2, 4, 'Y'))


def _nipple_bm():
    """Пресс-маслёнка: шестигранник 11, шейка, шаровая головка Ø 6,5; ось +s от торца прилива, хвостовик М8 — в отверстии."""
    bm = bmesh.new()
    HF.hex_body(bm, Vector((0, 0, 0)), Vector((0, 0, 1)), 0.0073, 0.0065)
    _lathe(bm, [(0, -0.006), (0.0038, -0.006), (0.0038, 0.0001), (0.0, 0.0001)], n=20)              # хвостовик М8 (в прилив)
    _lathe(bm, [(0, 0.0064), (0.0030, 0.0064), (0.0026, 0.0105), (0.0030, 0.0118), (0.00325, 0.0135), (0.0030, 0.0152),
                (0.0020, 0.0163), (0, 0.0165)], n=24)
    return bm


def _xform(bm, T):
    bm.transform(T)
    return bm


# ------------------------------ шарнир в сборе ------------------------------
_CACHE = {}


def _parts(J):
    """Сетки деталей шарнира (строятся один раз на тип): чашка, крестовина с посадками ниппелей, иглы, шайба, пыльник, болты."""
    if J["name"] not in _CACHE:
        cap = _cap_bm(J); K.info("чашка " + J["pn_sp"], cap); cr, nip = _cross_bm(J); K.info("крестовина " + J["pn_sp"], cr)
        bo, bi = [], []
        for y in (J["ww"], -J["ww"]):
            for L, out, d, n in ((bo, "out", J["d_out"], J["L_out"]), (bi, "in", J["d_in"], J["L_in"])):
                b = bmesh.new(); HF.bolt(b, Vector((J["wr"], y, J["shelf"])), Vector((0, 0, 1)), d, n); L.append(b)      # головка на полке, стержень к привалочной грани
        _CACHE[J["name"]] = (cap, cr, nip, _needles_bm(J), _washer_bm(J), _seal_bm(J), bo, bi)
    return _CACHE[J["name"]]


def _joint(coll, M, J, C, a_c, a_s, sgn, objs):
    """Шарнир с центром C (Blender), осью муфты a_c (наружу от вала → к муфте), осью вала a_s (от шарнира к середине вала).
    Возвращает матрицы (крестовина / наружные чашки, вал / внутренние чашки)."""
    # рамка муфты: s — от муфты к валу (−a_c); рамка вала: s — a_s; поперечная ось u — общая (ось внутренних цапф)
    Tc = _place(_frame(-a_c), C)
    Ts = _place(_frame(a_s), C)
    fig = J["fig"]; cap, cr, nip, ndl, wsh, sel, bo, bi = _parts(J)

    def put(tag, bm, T, mat, pn, rho=RHO_ST, smooth=35, note=None):
        b = bm.copy(); b.transform(T)
        objs.append(_mark(_obj(coll, tag, b, mat, smooth), tag, pn, fig, rho, note))
    put("spider_cross", cr, Tc, M["steel"], J["pn_sp"])
    for p, d in nip:
        n = _nipple_bm(); z = Vector(d).normalized(); T = _place(_frame(z, Vector((0, 0, 1)) if abs(z.z) < 0.9 else Vector((1, 0, 0))), p)
        put("nipple", n, Tc @ T, M["steel"], J["pn_nip"], smooth=30); n.free()
    for kind, T0, bolts, pn in (("outer", Tc, bo, J["pn_bo"]), ("inner", Ts, bi, J["pn_bi"])):
        for Rk in K.pair(kind == "inner"):
            T = T0 @ Rk
            put("bearing_cap_%s" % kind, cap, T, M["steel"], J["pn_sp"])
            put("needle_set", ndl, T, M["steel"], J["pn_sp"], smooth=60)
            put("thrust_washer", wsh, T, M["steel"], J["pn_sp"], smooth=30)
            put("cup_seal", sel, T, M["rubber"], J["pn_sp"], RHO_RB, 30)
            for b in bolts:
                note = "каталог F3240 поз. 8 — 01050-61895 ×4; болты второго конца — номер НЕТ ДАННЫХ" if J["name"] == "R" and kind == "outer" and sgn < 0 else None
                put("bolt_%s" % kind, b, T, M["steel"], pn, smooth=30, note=note)
    return Tc, Ts


# ------------------------------ вилки ------------------------------
def _head_T(s_face, sdir):
    """Оси головки вилки (hd785_couplings: проушины ±y, s = 0 — площадки, s > 0 — к крестовине) → рамка вала: площадки на s_face, тело — в сторону sdir."""
    T = K.HEAD.copy() if sdir > 0 else Matrix.Rotation(math.pi, 4, 'X') @ K.HEAD
    T[2][3] = s_face
    return T


def _front_yoke(L):
    """Вилка 561-20-71200 в рамке вала (s = 0 — центр крестовины у демпфера, s = L — у ГТР): две кованые половины с проушинами и чашей
    (стенка 16 мм у дна, 13 мм у хвостовика) сварены трубой Ø142 × 7 на хвостовиках R 64; окна 28 × 18 мм в шейках (9JY04416)."""
    f = J_F["face"]; half = K.yoke_front_half(); K.info("половина вилки 71200", half); bm = bmesh.new()
    for sf, sd in ((f, 1), (L - f, -1)):
        h = half.copy(); h.transform(_head_T(sf, sd)); K.merge(bm, h)
    half.free(); s0, s1 = f + 0.0868, L - f - 0.0868
    K.cut(bm, K.lathe([(0.0639, s0), (0.0711, s0), (0.0711, s1), (0.0639, s1)], 128, a0=0.009), 'UNION')
    for s in (s0 - 0.0010, s1 + 0.0010):                                                                # стыковые швы: валик R 71,5 (на чертеже — V-разделка с усилением)
        w = K.lathe([(0.0669 + 0.0058 * math.cos(t), s + 0.0075 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 20, endpoint=False)], 128, a0=0.031); K.cut(bm, w, 'UNION')
    stad = [(0.0052 + 0.0090 * math.cos(t), 0.0090 * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 9)] + [(-0.0052 + 0.0090 * math.cos(t), 0.0090 * math.sin(t)) for t in np.linspace(math.pi / 2, 3 * math.pi / 2, 9)]
    for sc in (f + 0.0376, L - f - 0.0376):
        for ang in (math.radians(-52), math.radians(128)):                                              # y ±44 мм при R 72 — под углом 52° от оси проушин (x)
            d = Vector((math.cos(ang), math.sin(ang), 0)); u = d.cross(Vector((0, 0, 1))); Q = Matrix.Identity(4)
            for i in range(3):
                Q[i][0], Q[i][1], Q[i][2] = (0, 0, 1)[i], u[i], d[i]
            Q[2][3] = sc; K.cut(bm, K.prism(stad, 0.040, 0.10, T=Q))
    return bm


def _rear_slip_yoke():
    """Скользящая вилка заднего вала (рамка вала, s = 0 — центр крестовины у КПП): проушины, ступица R 115,6, донышко с клапаном,
    шлицевой стакан R 97,5 до s 0,405 с 30 внутренними шлицами, приливы ниппелей ±x на s 0,30."""
    f = J_R["face"]; bm = K.yoke_rear_head("slip"); bm.transform(_head_T(f, 1))
    X = Matrix.Rotation(math.pi / 2, 4, 'Y')
    for sx in (1, -1):
        b = K.lathe([(0, 0.0850), (0.0100, 0.0850), (0.0100, 0.1125), (0.0085, 0.1140), (0, 0.1140)], 32, a0=0.02); b.transform(Matrix.Translation((0, 0, 0.30)) @ (X if sx > 0 else Matrix.Rotation(-math.pi / 2, 4, 'Y'))); K.cut(bm, b, 'UNION')
    # внутренние шлицы: зубья стакана там, где у вала впадины; вырез — «вал» с зазором 2 мм по радиусу; за донышком — от s 0,115
    K.cut(bm, K.prism(_toothed(30, 0.0735, 0.0795, 0.40), 0.115, 0.42))
    K.cut(bm, K.lathe([(0, 0.080), (0.0068, 0.080), (0.0068, 0.13), (0, 0.13)], 20, a0=0.04))            # клапан 42C-20-12680 (М16) в донышке
    for sx in (1, -1):
        c = K.lathe([(0, 0.0600), (0.0039, 0.0600), (0.0039, 0.12), (0, 0.12)], 16, a0=0.05); c.transform(Matrix.Translation((0, 0, 0.30)) @ (X if sx > 0 else Matrix.Rotation(-math.pi / 2, 4, 'Y'))); K.cut(bm, c)
    return bm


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
    """Вилка у моста: от трубы (торец под шов L − 0,185) конусом к ступице R 115,6 и проушинам у торца L − 0,0495."""
    bm = K.yoke_rear_head("end"); bm.transform(_head_T(L - J_R["face"], -1))
    return bm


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
    A = G(*P_DMP) - G(*F_DMP) * J["face"]      # центр крестовины у демпфера: 34,4 мм от плоскости площадок к валу
    Bc = G(0, Y_KI, Z_KI) + G(*F_TC) * J["face"]
    a_s = (Bc - A).normalized()
    L = (Bc - A).length
    a_c0 = G(*F_DMP).normalized()              # ось муфты демпфера: из вала к муфте (вперёд)
    a_c1 = -G(*F_TC).normalized()
    _joint(coll, M, J, A, a_c0, a_s, +1, objs)
    _joint(coll, M, J, Bc, a_c1, -a_s, -1, objs)
    T = _place(_frame(a_s), A)
    bm = _front_yoke(L); bm.transform(T)
    objs.append(_mark(_obj(coll, "yoke", bm, M["steel"], 40), "Yoke", "561-20-71200", FIG_F, RHO_ST,
                      "труба длиннее чертежа 9JY04416 на %.3f м — место ГТР / двигателя, см. drive_shafts.md" % (L - 0.3012)))
    return L


def _rear(coll, M, objs):
    J = J_R
    d_tx = G(0, -math.sin(TILT), -math.cos(TILT)).normalized()    # ось КПП назад (к валу)
    P0 = G(0, Y_KO, Z_KO)
    A = P0 + d_tx * J["face"]                   # центр крестовины — 49,5 мм от плоскости площадок вала КПП
    P1 = G(0, Y_PIN, Z_PIN)
    d_ax = G(0, 0, 1)                            # ось шестерни моста — вперёд (к валу)
    Bc = P1 + d_ax * J["face"]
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
                      "труба длиннее чертежа 9JY04417 на %.3f м — место КПП/моста" % (L - 0.898)))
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
    bm = _relief_valve_bm(); bm.transform(T @ Matrix.Translation((0, 0, 0.0891)))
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
