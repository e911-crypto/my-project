"""Komatsu HD785-7 — выпуск газа от турбокомпрессоров в кузов (обогрев кузова), вариант без глушителя:
A1650-003001 (рис. 15: патрубки на выходах турбин, кронштейны), J3510-001001B (рис. 497: колена, сильфоны, тройник, V-хомут,
труба 1 с раструбом). Приёмник на кузове T3410-002001 — отдельным этапом (строится с кузовом).
Таблица размеров и источники — docs/measure/exhaust_J3510.md (константы ссылаются на её строки в квадратных скобках).

Трасса (по сумме источников, раздел «Трасса через раму»): патрубки 15 / 20 назад от турбин → колена 17 / 18 вверх-назад-вправо →
сильфоны 19 → ноги тройника 9 входят в верхнюю поперечину рамы снизу у передней стенки → внутри поперечины основная труба вдоль −x
→ V-хомут 3 → труба 1 (со встроенным сильфоном) сквозь правую башню и торец рамы в опору палубы 561-46-81795 → изгиб 45° наружу-вверх
→ плоский короб в прорези опоры → плита на верхней полке опоры (4 болта 5) → раструб; кузов садится на раструб приёмником T3410.
Места, не видимые на источниках, — ОЦЕНКА (окно в поперечине под ноги тройника, кронштейны 2 / 10, длина патрубка 20, сильфонов).

Оси машины: x — влево (+), y — вверх от грунта, z — вперёд; Blender X = x, Y = −z, Z = y (hd785_frame._bl).
Проба отдельно:  PYTHONPATH=<scratchpad>/bpy_site python3 tools/blender/hd785_exhaust_pipe.py -- <папка>
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Matrix
import hd785_frame as F
import hd785_fastener as FST
from hd785_frame import _bl, _circ, _prism_uv
from hd785_front_support import box, rev, bolt_w, hexa
from hd785_frame import _prism_xz, _prism_zy

STEEL, SS = 7850.0, 7930.0
G15, G497 = "A1650-003001", "J3510-001001B"
EX, EY, EZ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

# ---- выходы турбин [«Выход турбины L.H. / R.H.»]: центр фланца, направление −z; фланец 6 отв. на Ø138,3
OUT = {1: Vector((0.161, 2.484, 2.958)), -1: Vector((-0.082, 2.502, 3.1014))}   # R.H.: торец по проверке точками (прокладка входила на 0,5 мм)
CONN = {1: ("6219-11-8670", 0.288, "6212-11-5940", "6215-11-5920", 14, 15, 16, 17, 18),   # [«Патрубки 15 / 20»]
        -1: ("6219-11-8680", 0.432, "6212-11-5940", "6215-11-5920", 19, 20, 21, 22, 23)}   # 20: длина — ОЦЕНКА
R_OF, RBC, T_OF = 0.0815, 0.06915, 0.012       # фланец патрубка Ø163, отверстия на Ø138,3 (как выход турбины), толщина — ОЦЕНКА
R_CO, R_CI = 0.0555, 0.0495                    # труба патрубка Ø111 (фото), стенка 6 — ОЦЕНКА
HOLE_A = [31.1, 91.6, 150.6, 210.7, 270.3, 329.9]   # углы отверстий фланца (hd785_turbo_cast.O_HOLES), от +x к +y
Z_ELB = 2.60                                   # угол колена (пересечение оси патрубка и оси сильфона) — ОЦЕНКА по листу

# ---- поперечина и труба 1 [«Ось горизонтальной части»]
YA, ZA = 2.905, 1.9975                         # ось основной трубы тройника и трубы 1 ([Г0730] ±20 мм); было 2,92 — верх Ø203 на 3,0215 врезался в полку
                                               # опоры 81795 (низ 3,010) на 4,9 мм и в палубу 8A140 (низ 3,020) на 1,2 мм (найдено 22.12.2026)
R1O, R1I = 0.1015, 0.0983                      # Ø203 × 3,2 [«Труба 1, наружный Ø»]; стенка — ОЦЕНКА
R_LEG = 0.076                                  # ноги тройника и сильфоны Ø152 [«Диаметр колен 17/18, сильфонов 19»]
XJ = {1: -0.028, -1: -0.306}                     # ноги тройника на основной трубе (по [Г0730]: над турбинами, x 0 … −0,37)
X_CAP, X_VB = 0.06, -0.60                      # заглушенный торец тройника; стык V-хомута [«V-хомут 3»]
X_BEL0, X_BEL1 = -0.90, -1.12                  # встроенный сильфон трубы 1 — внутри короба-выноса рамы (ОЦЕНКА)
X_C1, R_BEND = -1.62, 0.25                     # изгиб 45° наружу-вверх: начало подъёма x ≈ −1,62 по виду с торца [Г0730]
L_RISE = 0.422                                 # от изгиба до горла раструба по оси 45°: обод x −2,06, y 3,36 ([Г0730] верх −2,04…−2,08 / 3,28…3,38,
                                               # [Ф4] центр раструба y 3,34)
PLATE_BOLTS = [(-2.135, 1.866), (-1.985, 1.866), (-1.795, 1.866), (-1.645, 1.866)]   # (x, z) за коробом подъёма — в резьбу полки опоры
DECK_Z0 = 2.03                                 # задний край палуб 8A140 / 8A151 (hd785_deck.PO / PI)
X_JOG, Z_RISE = -1.25, 1.9545                  # в швеллере опоры ось уходит назад на 0,04: подъём не задевает задний край палубы (z 2,03);
                                               # по фото IMG_1584 / IMG_1619 раструб на z 2,00 (±0,03) — расхождение 0,045 м, решается вместе с палубой
DUCT_W, DUCT_T = 0.36, 0.12                    # плоский короб подъёма [«Подъём трубы 1»]
Y_PLATE = 3.02                                 # верхняя полка опоры 81795 = низ палубы (hd785_deck.RR["y1"])
BELL_RT, BELL_RO, BELL_H = 0.101, 0.205, 0.23  # раструб: горло Ø202 (разрез A-A), обод Ø0,41 [Ф4], высота — ОЦЕНКА


# ---- место двигателя (22.12.2026): патрубки, лапы, колена и их опоры стоят НА двигателе. Их размеры сняты в осях машины при прежнем
# горизонтальном двигателе (ось y 1,70, z 3,11) — строятся в этих «старых» осях и целиком переводятся на новое место матрицей
# hd785_engine_pose (наклон 5,07°, y 1,829, z 3,104). Тройник 9, труба 1 и кронштейны 2 / 10 стоят на раме — в осях машины.
import hd785_engine_pose as EP  # noqa: E402
D4 = EP.matrix() @ EP.old_matrix().inverted(); D4I = D4.inverted()


def _mv(m, p, w=1.0):
    q = m @ _bl(p) if w else (m.to_3x3() @ _bl(p))
    return Vector((q.x, q.z, -q.y))


def new_p(p): return _mv(D4, p)                # точка «старых» осей → машина
def old_p(p): return _mv(D4I, p)               # машина → «старые» оси
def new_v(v): return _mv(D4, v, 0.0)


# ================================================================ геометрия
def _perp(a):
    a = Vector(a).normalized()
    r = EY if abs(a.y) < 0.9 else EX
    u = (r - a * r.dot(a)).normalized()
    return u, a.cross(u)


def fillet(pts, R, nseg=12, step=0.01):
    """Ломаная со скруглением углов радиусом R; прямые участки сгущены до шага step."""
    P = [Vector(p) for p in pts]
    out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]
        d1, d2 = (b - a).normalized(), (c - b).normalized()
        ang = math.acos(max(-1.0, min(1.0, d1.dot(d2))))
        if ang < 1e-4:
            out.append(b); continue
        tl = R * math.tan(ang / 2)
        p1, p2 = b - d1 * tl, b + d2 * tl
        nrm = d1.cross(d2).normalized(); cen = p1 + nrm.cross(d1).normalized() * R
        out.append(p1)
        for k in range(1, nseg):
            out.append(cen + Matrix.Rotation(ang * k / nseg, 3, nrm) @ (p1 - cen))
        out.append(p2)
    out.append(P[-1])
    dense = [out[0]]
    for q in out[1:]:
        L = (q - dense[-1]).length
        n = max(1, int(math.ceil(L / step)))
        base = dense[-1]
        for k in range(1, n + 1):
            dense.append(base.lerp(q, k / n))
    return dense


def _frames(P, up=None):
    T = []
    for i in range(len(P)):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)])
        T.append(t.normalized())
    out = []
    if up is not None:
        for t in T:
            b = (Vector(up) - t * Vector(up).dot(t)).normalized()
            out.append((t, b.cross(t), b))
        return out
    n, _ = _perp(T[0])
    for i, t in enumerate(T):
        if i:
            ax = T[i - 1].cross(t)
            if ax.length > 1e-9:
                n = Matrix.Rotation(math.asin(min(1.0, ax.length)), 3, ax.normalized()) @ n
            n = (n - t * n.dot(t)).normalized()
        out.append((t, n, t.cross(n)))
    return out


def circle(r, N=32):
    return [(r * math.cos(2 * math.pi * k / N), r * math.sin(2 * math.pi * k / N)) for k in range(N)]


def superell(a, b, p, N=48):
    """Суперэллипс |u/a|^p + |v/b|^p = 1: p = 2 — эллипс, p ≈ 8 — прямоугольник со скруглёнными углами."""
    out = []
    for k in range(N):
        t = 2 * math.pi * k / N; c, s = math.cos(t), math.sin(t)
        out.append((a * math.copysign(abs(c) ** (2 / p), c), b * math.copysign(abs(s) ** (2 / p), s)))
    return out


def sweep(bm, P, prof_o, prof_i, up=None):
    """Полое тело вдоль пути P: prof_o(i, s), prof_i(i, s) — контуры (u, v) с одинаковым числом точек; торцы — кольца."""
    Fr = _frames(P, up)
    s, S = 0.0, [0.0]
    for i in range(1, len(P)):
        s += (P[i] - P[i - 1]).length; S.append(s)
    ro, ri = [], []
    for i, (p, (t, n, b)) in enumerate(zip(P, Fr)):
        ro.append([bm.verts.new(_bl(p + n * u + b * v)) for u, v in prof_o(i, S[i])])
        ri.append([bm.verts.new(_bl(p + n * u + b * v)) for u, v in prof_i(i, S[i])])
    N = len(ro[0])
    for i in range(len(P) - 1):
        for k in range(N):
            k2 = (k + 1) % N
            bm.faces.new((ro[i][k], ro[i][k2], ro[i + 1][k2], ro[i + 1][k]))
            bm.faces.new((ri[i][k], ri[i + 1][k], ri[i + 1][k2], ri[i][k2]))
    for i in (0, len(P) - 1):
        for k in range(N):
            k2 = (k + 1) % N
            bm.faces.new((ro[i][k], ri[i][k], ri[i][k2], ro[i][k2]))
    return S[-1]


def sweep_solid(bm, P, prof, up=None):
    """Сплошной профиль prof [(u, v)] вдоль пути P; торцы закрыты."""
    Fr = _frames(P, up)
    R = [[bm.verts.new(_bl(p + n * u + b * v)) for u, v in prof] for p, (t, n, b) in zip(P, Fr)]
    N = len(prof)
    for i in range(len(P) - 1):
        for k in range(N):
            k2 = (k + 1) % N
            bm.faces.new((R[i][k], R[i][k2], R[i + 1][k2], R[i + 1][k]))
    bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])


def tube(bm, P, ro, ri, N=32, up=None):
    return sweep(bm, P, lambda i, s: circle(ro, N), lambda i, s: circle(ri, N), up)


def corrugated(bm, p0, a, L, r_in, depth, pitch, cuff, t=0.0008, N=32):
    """Сильфон: гладкие манжеты cuff по концам, гофры глубиной depth с шагом pitch (стенка t)."""
    a = Vector(a).normalized(); n = max(2, int(L / 0.002))
    P = [Vector(p0) + a * (L * k / n) for k in range(n + 1)]

    def rad(s):
        if s < cuff or s > L - cuff:
            return r_in + t
        return r_in + t + depth * 0.5 * (1 - math.cos(2 * math.pi * (s - cuff) / pitch))
    return sweep(bm, P, lambda i, s: circle(rad(s), N), lambda i, s: circle(rad(s) - t, N))


def rod(bm, p0, p1, r, N=16):
    L = (Vector(p1) - Vector(p0)).length
    rev(bm, Vector(p0), (Vector(p1) - Vector(p0)).normalized(), [(0.0001, 0.0), (r, 0.0), (r, L), (0.0001, L)], N)


def ring(bm, p, a, r0, r1, L, N=48):
    rev(bm, Vector(p), Vector(a), [(r0, 0.0), (r1, 0.0), (r1, L), (r0, L)], N)


_HOLES = {}


def turbine_holes(s):
    """Центры резьбовых отверстий выходного фланца турбины (u, v) = (x, y) от центра фланца — по сетке корпуса турбины в сцене
    (hd785_turbo_cast: углы O_HOLES в осях турбокомпрессора, поворот в машине известен только по сетке). Без сцены — O_HOLES как есть."""
    if s in _HOLES:
        return _HOLES[s]
    import numpy as np
    tag = "A1530-003001" if s == 1 else "A1530-003002"
    ob = next((o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith("turbo_housing_turbine@") and tag in o.name), None)
    base = [(RBC * math.cos(math.radians(q)), RBC * math.sin(math.radians(q))) for q in HOLE_A]
    if ob is None:
        _HOLES[s] = base; return base
    o = OUT[s]
    mw = np.array(ob.matrix_world)
    V = np.array([v.co[:] for v in ob.data.vertices]); W = V @ mw[:3, :3].T + mw[:3, 3]
    di = np.array(D4I); W = W @ di[:3, :3].T + di[:3, 3]                          # машина → «старые» оси, где строится фланец
    m = np.stack([W[:, 0], W[:, 2], -W[:, 1]], 1)
    sel = (m[:, 2] > o.z + 0.0015) & (m[:, 2] < o.z + 0.009)
    P = m[sel][:, :2] - np.array([o.x, o.y])
    P = P[np.abs(np.hypot(P[:, 0], P[:, 1]) - RBC) < 0.006]
    best = (-1, 0.0, 1)
    A = np.radians(HOLE_A)
    for mir in (1, -1):
        for phi in np.radians(np.arange(0.0, 360.0, 0.5)):
            Cc = np.stack([RBC * np.cos(mir * A + phi), RBC * np.sin(mir * A + phi)], 1)
            d = np.min(np.hypot(P[:, None, 0] - Cc[None, :, 0], P[:, None, 1] - Cc[None, :, 1]), 1)
            sc = int(np.sum(np.abs(d - 0.0034) < 0.0006))
            if sc > best[0]:
                best = (sc, phi, mir)
    sc, phi, mir = best
    out = []
    for a in A:
        c = np.array([RBC * math.cos(mir * a + phi), RBC * math.sin(mir * a + phi)])
        for _ in range(3):                                                     # окружность по стенке резьбы (МНК), 3 уточнения
            dd = np.hypot(P[:, 0] - c[0], P[:, 1] - c[1])
            near = P[(dd > 0.0022) & (dd < 0.0048)]
            if len(near) < 8:
                break
            A_ = np.stack([2 * near[:, 0], 2 * near[:, 1], np.ones(len(near))], 1)
            sol = np.linalg.lstsq(A_, (near ** 2).sum(1), rcond=None)[0]
            c = sol[:2]
        out.append((float(c[0]), float(c[1])))
    print("ОТВЕРСТИЯ ТУРБИНЫ %s: поворот %.1f°, зеркало %d, точек %d из %d" % (tag, math.degrees(phi), mir, sc, len(P)))
    _HOLES[s] = out
    return out


# ================================================================ A1650-003001: патрубки на выходах турбин
def connectors(coll, M):
    out = []
    for s in (1, -1):
        pn, L, gpn, ppn, *_ = CONN[s]
        o = OUT[s]; a = -EZ
        # прокладка 6212-11-5940: кольцо Ø163 / Ø119, 6 отверстий
        bm = bmesh.new()
        HO = turbine_holes(s)
        hol = [_circ(u_, v_, 0.0057, 12)[::-1] for u_, v_ in HO]
        _prism_uv(bm, o, EX, EY, a, circle(R_OF - 0.002, 48), 0.0015, [_circ(0, 0, 0.0595, 48)[::-1]] + hol)   # прокладка в контуре фланца
        out.append(F._obj(coll, M, "gasket@%s@%s" % (gpn, G15), bm, "steel", STEEL, True))
        # патрубок: фланец, труба Ø111, хвостовик с буртиком Ø115, прилив пробки сверху, лапа снизу у хвостовика
        bm = bmesh.new()
        f0 = o + a * 0.0015
        _prism_uv(bm, f0, EX, EY, a, circle(R_OF, 48), T_OF, [_circ(0, 0, R_CI, 48)[::-1]] + hol)
        z_end = o.z - L
        P = [Vector((o.x, o.y, f0.z - T_OF + 0.001)), Vector((o.x, o.y, z_end))]
        prof = [(R_CI, 0.0), (R_CO, 0.0), (R_CO, L - T_OF - 0.0015 - 0.026), (0.0575, L - T_OF - 0.0015 - 0.022),
                (0.0575, L - T_OF - 0.0015 - 0.016), (R_CO, L - T_OF - 0.0015 - 0.012), (R_CO, L - T_OF - 0.0015 - 0.001), (R_CI, L - T_OF - 0.0015 - 0.001)]
        rev(bm, P[0], a, prof, 48)
        boss = o + a * 0.045 + EY * (R_CO - 0.004)
        ring(bm, boss, EY, 0.0062, 0.011, 0.014, 20)                          # прилив под пробку (резьба М14 — ОЦЕНКА)
        for q, ea in lug_posts(s):                                             # лапа: две бобышки Ø24 вниз, глухая резьба М10 в торцах (фото 01…10)
            dx = abs(q.x - o.x)
            H = (o.y - math.sqrt(max(R_CI ** 2 - dx ** 2, 0.0)) - 0.001) - q.y       # от торца до внутренней стенки трубы
            rev(bm, q, EY, [(0.0042, 0.0), (POST_R - 0.0015, 0.0), (POST_R, 0.0015), (POST_R, H), (0.0001, H), (0.0001, 0.028),
                            (0.0042, 0.028)], 24)
        (qa, ea), (qb, _) = lug_posts(s)
        en = EY.cross(ea).normalized()                                       # перемычка между бобышками (литьё, t 12), верх — по стенке
        _prism_uv(bm, (qa + qb) * 0.5 - en * 0.006, ea, EY, en,
                  [(-(qb - qa).length / 2, 0.010), ((qb - qa).length / 2, 0.010), ((qb - qa).length / 2, o.y - R_CI - 0.001 - qa.y),
                   (-(qb - qa).length / 2, o.y - R_CI - 0.001 - qa.y)], 0.012)
        ob = F._obj(coll, M, "connector@%s@%s" % (pn, G15), bm, "steel", STEEL, True)
        out.append(ob)
        bm = bmesh.new(); FST.bolt(bm, boss + EY * 0.014, EY, 0.014, 0.009, conv=_bl)
        out.append(F._obj(coll, M, "plug@%s@%s" % (ppn, G15), bm, "zinc", STEEL, True))
        for u_, v_ in HO:                                                      # болты 16 / 21 М10×25 нерж. с шайбами 17 / 22
            p = f0 + a * T_OF + EX * u_ + EY * v_
            out += bolt_w(coll, M, G15, "01020-11025", "01643-31032", 0.010, 0.025, p, a, 0.0023, 0.020)
    return out


# ================================================================ J3510-001001B: колена, сильфоны, тройник, труба 1
# ---- лапа патрубка и опоры A1650-003001 [«Рис. 15 — опоры патрубков», «Опоры: решение 22.12»]
POST_R = 0.012                                 # бобышка лапы Ø24 (фото 6219-11-8670: ≈ 0,2 Ø трубы) — ОЦЕНКА
POST_S = 0.045                                 # бобышки через 90 мм = шаг круглых отверстий кронштейна 5160 (фото 09: 91 мм при Ø11)
LUG = {1: (2.725, EX, 2.389),                  # (z центра лапы, ось шага бобышек, y торцов): левый — поперёк, под кронштейн 4 полкой назад
       -1: (2.800, EZ, 2.395)}                 # правый — вдоль оси, полка кронштейна 1 к оси двигателя (8680: фото нет — ОЦЕНКА)
T_BR = 0.009                                   # толщина гнутых кронштейнов (фото 5140 / 5160: ≈ 0,08 ширины полки) — ОЦЕНКА
Y_PL8, Y_PL11 = 2.316, 2.307                   # низ плит кронштейнов 8 / 11 над коллекторами (головки болтов коллектора — y 2,306)


def lug_posts(s):
    """Центры торцов бобышек лапы патрубка (машинные) и ось их шага."""
    zl, ea, yp = LUG[s]
    c = Vector((OUT[s].x, yp, zl))
    return [(c - ea * POST_S, ea), (c + ea * POST_S, ea)]


def legs(machine=False):
    """Для каждой турбины: (C — угол колена, d — направление на ногу тройника, J — точка ноги на оси основной трубы): в «старых» осях
    двигателя (колена, сильфоны) или в осях машины (тройник, окно поперечины)."""
    res = {}
    for s in (1, -1):
        o = OUT[s]
        C = Vector((o.x, o.y, Z_ELB))
        J = Vector((XJ[s], YA, ZA))
        if machine:
            C = new_p(C)
        else:
            J = old_p(J)
        res[s] = (C, (J - C).normalized(), J)
    return res


def elbows_bellows(coll, M):
    out = []
    for s, (C, d, J) in legs().items():
        pn = "561-02-81112" if s == 1 else "561-02-81122"
        o = OUT[s]; z_end = o.z - CONN[s][1]
        # колено 17 / 18: гильза на хвостовик патрубка (Ø117 / Ø125), изгиб R 0,12, выход Ø152 с буртиком
        Rb = 0.12
        ang = math.acos(max(-1.0, min(1.0, (-EZ).dot(d))))
        tl = Rb * math.tan(ang / 2)
        p0 = Vector((o.x, o.y, z_end + 0.030))
        pe = C + d * (tl + 0.090)                                            # прямой выход 90 мм: лента стяжки 20 и хомут 21
        P = fillet([p0, C, pe], Rb, 16, 0.006)
        Ltot = sum((P[i] - P[i - 1]).length for i in range(1, len(P)))

        def ro(i, s_):
            f = min(1.0, max(0.0, (s_ - 0.03) / (Ltot - 0.06)))
            r = 0.0625 + (R_LEG + 0.003 - 0.0625) * f
            return circle(r + (0.003 if s_ > Ltot - 0.016 and s_ < Ltot - 0.008 else 0.0), 40)

        def ri(i, s_):
            f = min(1.0, max(0.0, (s_ - 0.03) / (Ltot - 0.06)))
            return circle(0.0585 + (R_LEG - 0.0585) * f, 40)
        bm = bmesh.new(); sweep(bm, P, ro, ri)
        q = C + d * tl * 0.2 + EY.cross(d).normalized() * 0.07                # прилив пробки 24 на боку колена
        ring(bm, q - EY.cross(d).normalized() * 0.01, EY.cross(d).normalized(), 0.0042, 0.009, 0.012, 16)   # резьба М10 под пробку 24
        out.append(F._obj(coll, M, "elbow@%s@%s" % (pn, G497), bm, "steel", SS, True))
        bm = bmesh.new(); FST.bolt(bm, q + EY.cross(d).normalized() * 0.002, EY.cross(d).normalized(), 0.010, 0.005, conv=_bl)
        out.append(F._obj(coll, M, "plug@07042-20108@%s" % G497, bm, "zinc", STEEL, True))
        # хомут 16 6151-11-5361 на гильзе колена (лента 22 мм, стяжка болтом)
        out += band_clamp(coll, M, "6151-11-5361", Vector((o.x, o.y, z_end + 0.016)), -EZ, 0.0635, 0.022, EY)
        out += omega_band(coll, M, s)
        # хомут 21 на выходе колена, сильфон 19, хомут 4 на ноге тройника
        b0 = pe + d * 0.005
        out += band_clamp(coll, M, "561-02-61240", pe - d * 0.03, d, R_LEG + 0.003, 0.025, EY, fig=G497)
        bm = bmesh.new(); corrugated(bm, b0, d, 0.40, R_LEG + 0.0035, 0.012, 0.016, 0.045)
        out.append(F._obj(coll, M, "bellows@569-02-88132@%s" % G497, bm, "steel", SS, True))
        out += band_clamp(coll, M, "561-02-61240", b0 + d * (0.40 - 0.03), d, R_LEG + 0.0043, 0.025, EY, fig=G497)
    return out


Z_BAND = 2.648                                 # стяжка 20 на гильзе колена: за хомутом 16 (z 2,664…2,686), до начала гиба (z 2,641)


def band_anchor(s):
    """Резьбовые отверстия под шпильки стяжки 20 (верхняя плоскость кронштейна): левый — 2 резьбы в углу плиты кронштейна 8
    6219-11-5140 (фото 01, 05: два резьбовых отверстия у дальнего угла), правый — язык полки кронштейна 1 6219-11-5130 (фото нет — ОЦЕНКА)."""
    o = OUT[s]
    y = Y_PL8 + T_BR if s == 1 else LUG[-1][2]
    return [Vector((o.x - 0.015, y, Z_BAND)), Vector((o.x + 0.015, y, Z_BAND))]


def omega_band(coll, M, s):
    """Стяжка 20 561-02-81340 (фото komatsu.com, 3 ракурса): лента 30 × 2 мм, на концах приварены шпильки М10 соосно ленте.
    Петля охватывает гильзу колена сверху, концы сходятся под ней, шпильки — в резьбу кронштейна, по гайке 22 сверху (с шайбой 23)
    и снизу (контргайка). Место — ОЦЕНКА [«Стяжки 20: решение 22.12»]."""
    out = []
    o = OUT[s]
    c0 = Vector((o.x, o.y, Z_BAND))
    Rw = 0.0701 + 0.0015                                                       # гильза колена r 64,6 (у начала гиба до 66,4) + лента
    A = band_anchor(s)
    ye = A[0].y + 0.0023 + 0.008 + 0.022                                        # конец ленты: над шайбой и гайкой 22 мм шпильки
    tip = []
    for k, a_ in enumerate(A):
        u, v = a_.x - c0.x, ye - c0.y
        D = math.hypot(u, v); base = math.atan2(v, u); dl = math.acos(Rw / D)
        tip.append(base - dl if k == 0 else base + dl)                          # касание: левой шпильки — слева, правой — справа
    th0, th1 = tip[0], tip[1]
    if th1 > th0:                                                               # обход через верх (по часовой, угол убывает)
        th1 -= 2 * math.pi
    n = 40
    arc = [c0 + (EX * math.cos(th0 + (th1 - th0) * k / n) + EY * math.sin(th0 + (th1 - th0) * k / n)) * Rw for k in range(n + 1)]
    E = [Vector((a_.x, ye, Z_BAND)) for a_ in A]
    path = [E[0]] + arc + [E[1]]
    L = sum((path[i] - path[i - 1]).length for i in range(1, len(path)))
    bm = bmesh.new()
    sweep_solid(bm, path, [(-0.001, -0.015), (0.001, -0.015), (0.001, 0.015), (-0.001, 0.015)], up=EZ)
    for e in E:                                                                 # шпилька М10 с приварной втулкой на конце ленты
        rev(bm, e - EY * 0.004, EY, [(0.0001, 0.0), (0.0075, 0.0), (0.0075, 0.016), (0.0001, 0.016)], 16)
        FST.stud(bm, e - EY * 0.004, -EY, 0.010, (e.y - 0.004) - (A[0].y - T_BR - 0.008 - 0.006), conv=_bl)
    out.append(F._obj(coll, M, "band@561-02-81340@%s" % G497, bm, "steel", STEEL, True))
    for a_ in A:
        bmw = bmesh.new(); FST.ring_washer(bmw, a_, EY, 0.0055, 0.010, 0.0023, conv=_bl)
        out.append(F._obj(coll, M, "washer@01643-31032@%s" % G497, bmw, "zinc", STEEL, True))
        for base, ax in ((a_ + EY * 0.0023, EY), (a_ - EY * T_BR, -EY)):
            bmn = bmesh.new(); FST.nut(bmn, base, ax, 0.010, conv=_bl)
            out.append(F._obj(coll, M, "nut@01580-11008@%s" % G497, bmn, "zinc", STEEL, True))
    print("СТЯЖКА 20 %s: длина ленты по средней линии %.3f м (каталог 0,42 по фото — ОЦЕНКА)" % ("L.H." if s == 1 else "R.H.", L))
    return out


def band_clamp(coll, M, pn, p, a, r, w, up, fig=G497):
    """Ленточный хомут: лента толщиной 2 мм шириной w, сверху стяжка (две лапки и болт)."""
    a = Vector(a).normalized(); u = (Vector(up) - a * Vector(up).dot(a)).normalized(); v = a.cross(u)
    bm = bmesh.new()
    ring(bm, p, a, r, r + 0.002, w, 48)
    for e in (-1, 1):
        q = p + u * (r + 0.001) + v * e * 0.009 + a * (w / 2)
        P8 = []
        for dz in (-w / 2, w / 2):
            for du, dv in ((0, -0.003), (0.022, -0.003), (0.022, 0.003), (0, 0.003)):
                P8.append(q + a * dz + u * du + v * dv)
        hexa(bm, P8)
    FST.bolt(bm, p + u * (r + 0.014) + a * (w / 2) + v * 0.012, v, 0.008, 0.032, conv=_bl)   # стяжной болт — в составе хомута
    return [F._obj(coll, M, "clamp@%s@%s" % (pn, fig), bm, "zinc", STEEL, True)]


def ytube(coll, M):
    """Тройник 9 561-02-81233: основная труба Ø203 вдоль −x внутри поперечины, две ноги Ø152 к сильфонам, фланец V-хомута,
    плита кронштейна 10 на передней стороне основной трубы."""
    out = []
    bm = bmesh.new()
    P = [Vector((X_CAP, YA, ZA)), Vector((X_VB, YA, ZA))]
    tube(bm, P, R1O, R1I, 48)
    rev(bm, Vector((X_CAP, YA, ZA)), EX, [(0.0001, 0.0), (R1O, 0.0), (R1O, 0.004), (0.0001, 0.004)], 48)     # заглушенный торец
    rev(bm, Vector((X_VB + 0.012, YA, ZA)), -EX, [(R1I, 0.0), (R1O, 0.0), (0.1175, 0.008), (0.1175, 0.012), (R1I, 0.012)], 48)  # фланец V-хомута
    for s, (C, d, J) in legs(True).items():
        legend = (C + d * (math.tan(math.acos(max(-1.0, min(1.0, new_v(-EZ).dot(d)))) / 2) * 0.12 + 0.090 + 0.005 + 0.40))
        tube(bm, [legend, J - d * 0.08], R_LEG + 0.0003, R_LEG - 0.0027, 40)
    _prism_xz(bm, [(B10[0], 2.086), (B10[1], 2.086), (B10[1], 2.175), (B10[0], 2.175)], 2.884, 2.893,
              [_circ(a_, b_, 0.0051, 12)[::-1] for a_, b_ in B11])           # прилив под кронштейн 10 (резьба М12 ×3) — между ногами
    out.append(F._obj(coll, M, "tube@561-02-81233@%s" % G497, bm, "steel", SS, True))
    return out


def tube1(coll, M):
    """Труба 1 561-02-8A332: фланец V-хомута, Ø203 со встроенным сильфоном, изгиб 45° наружу-вверх с переходом в плоский короб
    0,36 × 0,12 (прорезь верхней полки опоры 81795), плита на полке опоры (4 болта 5), над плитой — переход в горло Ø202 и раструб
    по той же оси 45° (GEN00119 процесс 0730: вид с торца — подъём 45° до привалочной поверхности «Mating surface of the frame»,
    приёмник кузова садится на неё по оси 45°; фото [Ф4] — раструб на заднем крае палубы раскрыт наружу-вверх)."""
    out = []
    d45 = Vector((-1.0, 1.0, 0.0)).normalized()
    B1 = Vector((X_C1, YA, Z_RISE)); T = B1 + d45 * L_RISE
    P = fillet([Vector((X_VB, YA, ZA)), Vector((X_JOG, YA, ZA)), B1, T], R_BEND, 20, 0.008)
    S = [0.0]
    for i in range(1, len(P)):
        S.append(S[-1] + (P[i] - P[i - 1]).length)
    tl1 = R_BEND * math.tan(math.pi / 8)
    s1a = abs(X_VB - X_JOG) + math.hypot(X_JOG - X_C1, ZA - Z_RISE) - tl1; s1b = s1a + R_BEND * math.pi / 4
    s_b0, s_b1 = abs(X_VB - X_BEL0), abs(X_VB - X_BEL1)
    Y_G0, Y_G1 = Y_PLATE + 0.040, T.y - 0.015                                # над плитой: короб → горло Ø202

    def prof(i, off):
        s_, y_ = S[i], P[i].y
        fb = min(1.0, max(0.0, (s_ - (s1a - 0.52)) / 0.40))                       # толщина 0,203 → 0,12 — до изгиба (в швеллере)
        fa = min(1.0, max(0.0, (s_ - (s1a - 0.02)) / (s1b - s1a + 0.02)))          # ширина 0,203 → 0,36 — на изгибе
        g = min(1.0, max(0.0, (y_ - Y_G0) / (Y_G1 - Y_G0))) if s_ > s1b else 0.0
        g = g * g * (3 - 2 * g)
        r = (R1O if g == 0 else R1O + (BELL_RT - R1O) * g) - off
        if s_b0 < s_ < s_b1:
            r += 0.012 * 0.5 * (1 - math.cos(2 * math.pi * (s_ - s_b0) / 0.022))
        ha, hb = fa * (1 - g), fb * (1 - g)
        a = r + (DUCT_W / 2 - off - r) * ha; b = r + (DUCT_T / 2 - off - r) * hb
        return superell(a, b, 2 + 6 * max(ha, hb), 48)
    bm = bmesh.new()
    sweep(bm, P, lambda i, s_: prof(i, 0.0), lambda i, s_: prof(i, 0.0032), up=EZ)
    rev(bm, Vector((X_VB - 0.012, YA, ZA)), EX, [(R1I, 0.0), (R1O, 0.0), (0.1175, 0.008), (0.1175, 0.012), (R1I, 0.012)], 48)  # фланец V
    # след трубы в плоскости плиты (y 3,02…3,032): проём плиты
    sec = [(v.co.x, -v.co.y) for v in bm.verts if Y_PLATE - 0.004 <= v.co.z <= Y_PLATE + 0.016 and v.co.x < X_C1 + 0.12]
    wx0, wx1 = min(p[0] for p in sec) - 0.004, max(p[0] for p in sec) + 0.004
    wz0, wz1 = min(p[1] for p in sec) - 0.004, max(p[1] for p in sec) + 0.004
    pz1 = min(wz1 + 0.05, DECK_Z0 - 0.005)                                  # плита не заходит под палубу (задний край z 2,03)
    px1 = max(-1.615, wx1 + 0.05)
    pl = [(-2.165, 1.846), (px1, 1.846), (px1, pz1), (wx1, pz1), (wx1, wz0), (wx0, wz0), (wx0, pz1), (-2.165, pz1)]   # «П» вокруг короба
    hole_b = PLATE_BOLTS
    _prism_xz(bm, pl, Y_PLATE, Y_PLATE + 0.012, [_circ(a_, b_, 0.0068, 12)[::-1] for a_, b_ in hole_b])
    yk = Y_PLATE + 0.012
    xk = lambda y_, side: B1.x - (y_ - B1.y) + side * (DUCT_W / 2) * math.sqrt(2.0)   # грани короба на высоте y (подъём 45°)
    for e in (-1, 1):                                                          # косынки плиты по бокам короба (рис. 497) — по наружной грани
        z0 = Z_RISE + (DUCT_T / 2 if e > 0 else -DUCT_T / 2 - 0.008)
        _prism_uv(bm, Vector((0.0, 0.0, z0)), EX, EY, EZ, [(xk(yk, -1) - 0.10, yk), (xk(yk, 1) - 0.02, yk), (xk(yk + 0.11, -1) + 0.01, yk + 0.11)], 0.008)
    # раструб (часть трубы 1, форма — ОЦЕНКА по [Ф4]): воронка от горла Ø202 до обода Ø0,41 по оси 45°, завальцованная кромка
    rev(bm, T - d45 * 0.03, d45, [(BELL_RT - 0.0032, 0.0), (BELL_RT + 0.0005, 0.0), (BELL_RT + 0.0005, 0.05), (BELL_RO - 0.05, BELL_H - 0.05),
                                  (BELL_RO, BELL_H - 0.012), (BELL_RO + 0.004, BELL_H), (BELL_RO - 0.006, BELL_H), (BELL_RO - 0.054, BELL_H - 0.054),
                                  (BELL_RT - 0.0032, 0.05)], 64)
    out.append(F._obj(coll, M, "tube@561-02-8A332@%s" % G497, bm, "black", SS, True))
    for a_, b_ in hole_b:                                                   # болты 5 М12×30, шайбы 6 — в резьбу полки опоры
        out += bolt_w(coll, M, G497, "01010-61230", "01643-01232", 0.012, 0.030, Vector((a_, Y_PLATE + 0.012, b_)), EY, 0.0032, 0.026)
    rim = T + d45 * (BELL_H - 0.03)
    print("ТРУБА 1: проём плиты x %.3f…%.3f z %.3f…%.3f; горло x %.3f y %.3f; обод раструба x %.3f y %.3f" % (wx0, wx1, wz0, wz1, T.x, T.y, rim.x, rim.y))
    return out


def vband(coll, M):
    """V-хомут 3 6502-12-1722: кольцо V-профиля на двух фланцах, стяжка Т-болтом с гайкой (фото komatsu.com)."""
    bm = bmesh.new()
    c = Vector((X_VB, YA, ZA))
    rev(bm, c - EX * 0.014, EX, [(0.1170, 0.0), (0.1230, 0.0), (0.1275, 0.006), (0.1275, 0.022), (0.1230, 0.028), (0.1170, 0.028),
                                 (0.1210, 0.022), (0.1210, 0.006)], 64)
    q = c + EY * 0.0 + EZ * 0.135
    box(bm, q.x - 0.012, q.x + 0.012, q.y - 0.010, q.y + 0.010, q.z - 0.012, q.z + 0.006)
    FST.bolt(bm, q + EY * 0.016, -EY, 0.008, 0.040, conv=_bl)               # Т-болт — в составе хомута
    return [F._obj(coll, M, "vband@6502-12-1722@%s" % G497, bm, "steel", SS, True)]


BEAM = (1.765, 2.23, 2.767, 3.207)             # верхняя поперечина рамы: z0, z1, y0, y1 (hd785_frame.TOP_CROSS)


def beam_window():
    """Окно в нижней полке и передней стенке поперечины под ноги тройника (ОЦЕНКА: на источниках не видно) — по осям ног с хомутами:
    (x0, x1, y_top на передней стенке, z_min на нижней полке)."""
    xs, ys, zs = [], [], []
    rr = R_LEG + 0.015
    for s, (C, d, J) in legs(True).items():
        tb = (BEAM[2] - C.y) / d.y; pb = C + d * tb                          # ось ноги на нижней грани поперечины
        tf = (BEAM[1] - C.z) / d.z; pf = C + d * tf                          # на передней грани
        for q in (pb, pf):
            xs += [q.x - rr / max(0.3, abs(d.y)), q.x + rr / max(0.3, abs(d.y))]
        ys.append(pf.y + rr / max(0.3, abs(d.z)))
        zs.append(pb.z - rr / max(0.3, abs(d.y)))
    # окно уже прорезано в раме (hd785_frame.EXH_WIN); после переноса двигателя 22.12.2026 ноги сместились на ≤ 19 мм — запас до кромок ≥ 14 мм
    import hd785_frame as HF
    w = HF.EXH_WIN; g = (min(xs) - w[0], w[1] - max(xs), w[2] - max(ys), min(zs) - w[3])
    assert min(g) > -0.002, ("ноги тройника не проходят в окно поперечины", g)
    return w


B10 = (-0.155, -0.065)                          # кронштейн 10 и прилив тройника по x — в просвете между ногами (на z 2,15 ноги на x 0,026 и −0,245)
B11 = [(-0.125, 2.12), (-0.095, 2.12), (-0.11, 2.16)]   # болты 11 (x, z) — снизу в прилив тройника
B14 = [(-0.13, 2.93), (-0.09, 2.93)]           # болты 14 кронштейна 10 (x, y) — сквозь рамку 2 в резьбу передней стенки


def bracket2_bolts():
    x0, x1, yt, zb = beam_window()
    r3 = lambda a_, b_: (round(a_, 3), round(b_, 3))                          # = hd785_frame.EXH_WALL_HOLES (резьба в стенке рамы)
    return [(r3(x0 - 0.03, yt + 0.03), "01010-61240"), (r3(x1 + 0.03, yt + 0.03), "01010-61240"),
            (r3(x0 - 0.03, BEAM[2] + 0.04), "01010-61235"), (r3(x1 + 0.03, BEAM[2] + 0.04), "01010-61235")]


def wall_holes():
    """Резьбовые отверстия М12 в передней стенке поперечины: (x, y) — 4 болта рамки 2 и 2 болта кронштейна 10."""
    return [p for p, _ in bracket2_bolts()] + list(B14)


def brackets(coll, M):
    """Кронштейн 2 561-02-81223 — рамка с окном на передней стенке поперечины вокруг окна ног (болты 7 ×2, 14 ×2 в резьбу стенки);
    кронштейн 10 561-02-81243 — уголок: стойка на рамке 2 (болты 14 ×2 сквозь рамку в стенку), полка через окно под прилив тройника
    (болты 11 ×3 снизу с шайбами 13 и 12). Место — ОЦЕНКА."""
    out = []
    x0, x1, yt, zb = beam_window()
    z1 = BEAM[1]
    bm = bmesh.new()
    outer = [(x0 - 0.06, BEAM[2]), (x1 + 0.06, BEAM[2]), (x1 + 0.06, yt + 0.06), (x0 - 0.06, yt + 0.06)]
    inner = [(x0, BEAM[2]), (x1, BEAM[2]), (x1, yt), (x0, yt)]
    _prism_uv(bm, Vector((0.0, 0.0, z1)), EX, EY, EZ, [outer[0], inner[0], inner[3], inner[2], inner[1], outer[1], outer[2], outer[3]], 0.009,
              [_circ(a_, b_, 0.0068, 12)[::-1] for a_, b_ in wall_holes()])
    out.append(F._obj(coll, M, "bracket@561-02-81223@%s" % G497, bm, "black", STEEL, True))
    for (x_, y_), pn in bracket2_bolts():
        out += bolt_w(coll, M, G497, pn, "01643-01232", 0.012, 0.040 if pn.endswith("40") else 0.035, Vector((x_, y_, z1 + 0.009)), EZ, 0.0032, 0.026)
    bm = bmesh.new()
    zf = z1 + 0.009                                                            # наружная грань рамки 2
    _prism_uv(bm, Vector((0.0, 0.0, zf)), EX, EY, EZ, [(B10[0], 2.875), (B10[1], 2.875), (B10[1], 2.95), (B10[0], 2.95)], 0.009,
              [_circ(a_, b_, 0.0068, 12)[::-1] for a_, b_ in B14])
    _prism_xz(bm, [(B10[0], 2.10), (B10[1], 2.10), (B10[1], zf + 0.009), (B10[0], zf + 0.009)], 2.866, 2.875,
              [_circ(a_, b_, 0.0068, 12)[::-1] for a_, b_ in B11])
    out.append(F._obj(coll, M, "bracket@561-02-81243@%s" % G497, bm, "black", STEEL, True))
    for x_, z_ in B11:
        bmw = bmesh.new(); FST.ring_washer(bmw, Vector((x_, 2.866, z_)), -EY, 0.0065, 0.013, 0.004, conv=_bl)
        out.append(F._obj(coll, M, "washer@561-02-8A270@%s" % G497, bmw, "zinc", STEEL, True))
        out += bolt_w(coll, M, G497, "01010-81235", "175-54-34170", 0.012, 0.035, Vector((x_, 2.862, z_)), -EY, 0.003, 0.024)
    for x_, y_ in B14:
        out += bolt_w(coll, M, G497, "01010-61235", "01643-01232", 0.012, 0.035, Vector((x_, y_, zf + 0.009)), EZ, 0.0032, 0.026)
    return out


G704 = "T3410-002001"
# отверстие Ø220 короба входа выхлопа на передней стенке кузова (hd785_body_build: cyl «ex_cutter» r 0,11 по нормали стенки через
# Wf(3,62, FW_OUT − 0,004); стенка FRONT_BOT (1,00; 2,60) → FRONT_RIM (1,94; 4,295), нормаль (z 0,8745, y −0,4850) вперёд-вниз)
# 22.12.2026 (вторая сверка, IMG_2652): размеры — триангуляция IMG_1584 × IMG_1619 (камеры c84 / c19, невязка 5…14 мм)
FWN = Vector((0.0, -0.4850, 0.8745))           # нормаль передней стенки кузова (вперёд-вниз), уклон стенки 0,5546
FWT = Vector((0.0, 0.8745, 0.4850))            # вдоль стенки вверх
U_ELB = 0.317                                  # угол колена от низа фланца по оси 45°: точка (−2,273; 3,573; z)
BOX_F = 0.190                                  # передняя грань короба — в 0,19 м перед линией лиц балок, параллельно стенке
BOX_Y = (3.453, 3.786)                         # низ и верх передней грани короба (высота по грани 0,38)
BOX_XI = -2.115                                # внутренняя грань короба (измерено −2,15; труба Ø244,5 на оси x −2,273 — ОЦЕНКА запаса)
X_SIDE = -2.575                                # внутренняя грань правого борта кузова у передней стенки (короб примыкает к борту — IMG_2640)
B_SPR = 0.188                                  # расстояние фланец — воротник трубы (разрез A-A, размер B 188)
SLEEVE_H = 0.118                               # высота стакана фланца 1 (рис. 704: ≈ 0,6 длины шпильки) — ОЦЕНКА


def _surface_above(x, z, y0, default):
    """y низа детали над точкой (x, y0, z) — лучом вверх по сцене (кузов), детали выпуска пропускаются; без сцены — default."""
    try:
        dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
        skip = set()
        for cn in ("exhaust", "body_exhaust"):
            c_ = bpy.data.collections.get(cn)
            if c_:
                skip |= {o.name for o in c_.all_objects if o is not None}
        p = _bl(Vector((x, y0, z)))
        for _ in range(20):
            r = sc.ray_cast(dg, p, Vector((0.0, 0.0, 1.0)))
            if not r[0]:
                break
            if r[4].name in skip:
                p = r[1] + Vector((0.0, 0.0, 0.0005)); continue
            return r[1].z, r[4].name
    except Exception:
        pass
    return default, ""


def _body_hit(p, d, default):
    """Расстояние от точки p (оси машины) вдоль d до поверхности кузова (детали body_…). Без сцены — default."""
    try:
        dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
        q, e = _bl(Vector(p)), _bl(Vector(d)); q0 = q.copy()
        for _ in range(20):
            r = sc.ray_cast(dg, q, e)
            if not r[0]:
                break
            if not r[4].name.startswith("body_"):
                q = r[1] + e * 0.0005; continue
            return (r[1] - q0).length
    except Exception:
        pass
    return default


def _mitre(bm, S, K, E, ro, ri, seg=64):
    """Сварное колено из двух прямых труб: S → K → E, стык по биссекторной плоскости; одно замкнутое тело (наружная и внутренняя поверхности)."""
    e1, e2 = (K - S).normalized(), (E - K).normalized(); m = (e1 + e2).normalized(); a = e1.cross(e2).normalized(); b = e1.cross(a)
    def rings(r):
        R = [[], [], []]
        for k in range(seg):
            t = 2 * math.pi * k / seg; p = S + (a * math.cos(t) + b * math.sin(t)) * r
            q = p + e1 * ((K - p).dot(m) / e1.dot(m)); R[0].append(bm.verts.new(_bl(p))); R[1].append(bm.verts.new(_bl(q))); R[2].append(bm.verts.new(_bl(q + e2 * ((E - q).dot(e2)))))
        return R
    O, I = rings(ro), rings(ri)
    for k in range(seg):
        j = (k + 1) % seg
        for A, B in ((O[0], O[1]), (O[1], O[2])):
            bm.faces.new((A[k], A[j], B[j], B[k]))
        for A, B in ((I[0], I[1]), (I[1], I[2])):
            bm.faces.new((A[j], A[k], B[k], B[j]))
        bm.faces.new((O[0][j], O[0][k], I[0][k], I[0][j])); bm.faces.new((O[2][k], O[2][j], I[2][j], I[2][k]))
    return [v.co.copy() for v in O[1]]


def receiver(coll, M):
    """Приёмник на кузове T3410-002001 (рис. 704, IMG_1584, GEN00119 процесс 0730): фланец 1 561-02-61150 Ø370 со стаканом и 4 шпильками М14 садится
    в раструб трубы 1 по оси 45°; кольцо 2 582-02-11210 в стакане; труба 3 561-02-81170 — сварное колено Ø244,5 из двух отрезков (к коробу — по
    нормали передней стенки, к фланцу — по оси 45°) с воротником на B 188 и хвостовиком Ø221 в стакане; пружины 4 581-02-31360 на шпильках;
    гайки 5. Короб 561-74-80100 на передней стенке кузова стоит наклонно, вдоль стенки: передняя грань параллельна стенке, верх и низ — по нормали.
    Было (22.12, утро): короб с вертикальным торцом и горизонтальным низом, колено — круглый гиб 90°, z 1,9545."""
    out = []
    d45 = Vector((-1.0, 1.0, 0.0)).normalized()
    T = Vector((X_C1, YA, Z_RISE)) + d45 * L_RISE
    Q0 = T + d45 * 0.1843                                                      # низ фланца: касание воронки раструба на r 0,185
    u = EZ; v = d45.cross(u).normalized()                                     # оси плоскости фланца
    hs = [Q0 + (u * math.cos(math.radians(45 + 90 * k)) + v * math.sin(math.radians(45 + 90 * k))) * 0.155 for k in range(4)]
    bm = bmesh.new()
    hol = lambda r_: [_circ((h - Q0).dot(u), (h - Q0).dot(v), r_, 16)[::-1] for h in hs]
    _prism_uv(bm, Q0, u, v, d45, circle(0.185, 64), 0.016, [circle(0.1151, 64)[::-1]] + hol(0.0059))   # резьба М14 под шпильки
    rev(bm, Q0 + d45 * 0.0156, d45, [(0.1151, 0.0), (0.1262, 0.0), (0.1262, SLEEVE_H - 0.022), (0.1215, SLEEVE_H - 0.022), (0.1215, SLEEVE_H), (0.1190, SLEEVE_H), (0.1190, SLEEVE_H - 0.016),
                                     (0.1151, SLEEVE_H - 0.016)], 64)          # стакан с заплечиком под кольцо 2
    for h in hs:
        FST.stud(bm, h + d45 * 0.004, d45, 0.014, 0.016 + B_SPR + 0.012 + 0.030 - 0.004, conv=_bl)   # шпильки М14
    out.append(F._obj(coll, M, "flange@561-02-61150@%s" % G704, bm, "steel", STEEL, True))
    bm = bmesh.new(); rev(bm, Q0 + d45 * (0.0156 + SLEEVE_H - 0.0155), d45, [(0.1107, 0.0), (0.1188, 0.0), (0.1188, 0.014), (0.1107, 0.014)], 64)
    out.append(F._obj(coll, M, "ring@582-02-11210@%s" % G704, bm, "black", 2000.0, True))
    # колено: от передней грани короба по нормали стенки до K, дальше по оси 45° до воротника
    K = Q0 + d45 * U_ELB
    line = lambda y: 1.00 + 0.94 * (y - 2.60) / 1.695                           # линия лиц балок передней стенки (hd785_body_build)
    S = K - FWN * ((K.z - line(K.y)) * FWN.z - BOX_F)                            # выход из передней грани короба
    collar = Q0 + d45 * (0.016 + B_SPR); bm = bmesh.new()
    miter = _mitre(bm, S - FWN * 0.012, K, collar + d45 * 0.010, 0.12225, 0.1172, 72)
    rev(bm, Q0 + d45 * 0.030, d45, [(0.1060, 0.0), (0.1105, 0.0), (0.1105, B_SPR - 0.0138), (0.1060, B_SPR - 0.0138)], 64)      # хвостовик Ø221 в стакане
    _prism_uv(bm, collar, u, v, d45, circle(0.185, 64), 0.012, [circle(0.1062, 64)[::-1]] + hol(0.0085))   # воротник, отв. под шпильки
    out.append(F._obj(coll, M, "tube@561-02-81170@%s" % G704, bm, "steel", STEEL, True))
    for h in hs:
        bm = bmesh.new()
        n = 9; e1 = (h - Q0).normalized(); e2 = d45.cross(e1)
        P = [h + d45 * (0.019 + (B_SPR - 0.006) * t / (24 * n)) + (e1 * math.cos(2 * math.pi * t / 24) + e2 * math.sin(2 * math.pi * t / 24)) * 0.0135
             for t in range(24 * n + 1)]
        sweep_solid(bm, P, circle(0.003, 10))
        out.append(F._obj(coll, M, "spring@581-02-31360@%s" % G704, bm, "steel", STEEL, True))
        for k in range(2):
            bmn = bmesh.new(); FST.nut(bmn, h + d45 * (0.016 + B_SPR + 0.012 + 0.0005 + 0.0115 * k), d45, 0.014, 0.011, conv=_bl)
            out.append(F._obj(coll, M, "nut@01580-11411@%s" % G704, bmn, "zinc", STEEL, True))
    # короб 561-74-80100: гнутая коробка со скруглёнными рёбрами, контур (x, вдоль стенки) вытянут по нормали стенки до поверхности кузова
    yS = S.y; w0, w1 = (BOX_Y[0] - yS) / FWT.y, (BOX_Y[1] - yS) / FWT.y; bx0, bx1, tw = X_SIDE + 0.001, BOX_XI, 0.008
    po = _rr(bx0, bx1, w0, w1, 0.022, 7); pi_ = _rr(bx0 + tw, bx1 - tw, w0 + tw, w1 - tw, 0.014, 7)
    fp = lambda q: Vector((q[0], S.y, S.z)) + FWT * q[1]
    dist = lambda q: _body_hit(fp(q), -FWN, BOX_F) + 0.0015
    bm = bmesh.new(); D_o, D_i = [dist(q) for q in po], [dist(q) for q in pi_]
    ro_b = [bm.verts.new(_bl(fp(q) - FWN * d_)) for q, d_ in zip(po, D_o)]; ri_b = [bm.verts.new(_bl(fp(q) - FWN * d_)) for q, d_ in zip(pi_, D_i)]
    ro_f = [bm.verts.new(_bl(fp(q))) for q in po]; ri_f = [bm.verts.new(_bl(fp(q))) for q in pi_]
    N = len(po)
    for k in range(N):
        k2 = (k + 1) % N
        bm.faces.new((ro_b[k], ro_b[k2], ro_f[k2], ro_f[k])); bm.faces.new((ri_b[k], ri_f[k], ri_f[k2], ri_b[k2]))
        bm.faces.new((ro_b[k], ri_b[k], ri_b[k2], ro_b[k2])); bm.faces.new((ro_f[k], ro_f[k2], ri_f[k2], ri_f[k]))
    _prism_uv(bm, Vector((0.0, S.y, S.z)), EX, FWT, -FWN, pi_, 0.008, [_circ(S.x, 0.0, 0.1225, 64)[::-1]])   # передняя грань с отверстием под трубу
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); out.append(F._obj(coll, M, "box@561-74-80100@%s" % G704, bm, "steel", STEEL, True))
    # сварные швы: короб к кузову по периметру, труба к передней грани короба, стык колена (заказчик 22.12, IMG_2640)
    from hd785_sdf import bead
    bm = bmesh.new(); rim = [_bl(fp(q) - FWN * (d_ - 0.0045)) for q, d_ in zip(po, D_o)]; bead(bm, rim + [rim[0]], 0.006)
    ring_ = [_bl(S + FWN * 0.003 + (EX * math.cos(2 * math.pi * k / 72) + FWT * math.sin(2 * math.pi * k / 72)) * 0.1235) for k in range(73)]; bead(bm, ring_, 0.005)
    bead(bm, miter + [miter[0]], 0.003)
    out.append(F._obj(coll, M, "weld@561-74-80100@%s" % G704, bm, "steel", STEEL, True))
    print("ПРИЁМНИК: фланец x %.3f y %.3f z %.3f; колено x %.3f y %.3f; выход из короба y %.3f z %.3f; короб x %.3f…%.3f; глубина до кузова %.3f…%.3f" % (
        Q0.x, Q0.y, Q0.z, K.x, K.y, S.y, S.z, bx0, bx1, min(D_o), max(D_o)))
    return out


def _surface_below(x, z, y0, default):
    """y поверхности под точкой (x, y0, z) — лучом вниз по сцене (коллектор); без сцены или мимо — default. Всё в «старых» осях двигателя:
    луч переводится в сцену матрицей D4, найденная точка — обратно."""
    try:
        dg = bpy.context.evaluated_depsgraph_get()
        r = bpy.context.scene.ray_cast(dg, D4 @ _bl(Vector((x, y0, z))), D4.to_3x3() @ Vector((0.0, 0.0, -1.0)))
        if r[0]:
            h = (D4I @ r[1]).z
            if default - 0.06 < h < y0:
                return h
    except Exception:
        pass
    return default


def _slot(cu, cv, r, hl, n=8):
    """Паз вдоль v: полуокружности r на концах, полудлина прямой части hl (контур против часовой)."""
    out = [(cu + r * math.cos(math.pi * k / n), cv + hl + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
    return out + [(cu - r * math.cos(math.pi * k / n), cv - hl - r * math.sin(math.pi * k / n)) for k in range(n + 1)]


def _rr(u0, u1, v0, v1, r=0.005, n=4):
    """Прямоугольник со скруглёнными углами (против часовой)."""
    out = []
    for cu, cv, a0 in ((u1 - r, v0 + r, -90), (u1 - r, v1 - r, 0), (u0 + r, v1 - r, 90), (u0 + r, v0 + r, 180)):
        out += [(cu + r * math.cos(math.radians(a0 + 90.0 * k / n)), cv + r * math.sin(math.radians(a0 + 90.0 * k / n))) for k in range(n + 1)]
    return out


def bent_L(bm, c, eb, ea, eq, w, la, lq, t, R, holes_a=(), holes_q=(), poly_q=None, poly_a=None):
    """Гнутый уголок (лист t, внутренний радиус гиба R). c — наружный угол на середине линии гиба eb (длина w); полка A — от угла
    вдоль ea на la (толщина в сторону eq), полка Q — вдоль eq на lq (толщина в сторону ea). Отверстия: [(точка, 'c', r) | (точка, 's', (r, hl))],
    точка — в мировых (машинных) координатах на плоскости полки; паз — вдоль длины полки. poly_* — контур полки (u вдоль eb, v от угла)."""
    c, eb, ea, eq = Vector(c), Vector(eb), Vector(ea), Vector(eq)
    Ro = R + t

    def rings(holes, e2):
        out = []
        for P, kind, sz in holes:
            u, v = (P - c).dot(eb), (P - c).dot(e2) - Ro
            out.append(_circ(u, v, sz, 16)[::-1] if kind == 'c' else _slot(u, v, sz[0], sz[1])[::-1])
        return out
    pa = [(u, v - Ro) for u, v in poly_a] if poly_a else _rr(-w / 2, w / 2, -0.0005, la - Ro)
    pq = [(u, v - Ro) for u, v in poly_q] if poly_q else _rr(-w / 2, w / 2, -0.0005, lq - Ro)
    _prism_uv(bm, c + ea * Ro, eb, ea, eq, pa, t, rings(holes_a, ea))
    _prism_uv(bm, c + eq * Ro, eb, eq, ea, pq, t, rings(holes_q, eq))
    Cb = c + ea * Ro + eq * Ro; N = 8
    V = [[[bm.verts.new(_bl(Cb + (-eq * math.cos(math.pi / 2 * k / N) - ea * math.sin(math.pi / 2 * k / N)) * r + eb * e * w / 2))
           for e in (-1, 1)] for r in (R, Ro)] for k in range(N + 1)]
    for k in range(N):
        a0, a1 = V[k], V[k + 1]
        bm.faces.new((a0[1][0], a1[1][0], a1[1][1], a0[1][1]))                 # наружная
        bm.faces.new((a0[0][1], a1[0][1], a1[0][0], a0[0][0]))                 # внутренняя
        bm.faces.new((a0[0][0], a1[0][0], a1[1][0], a0[1][0]))                 # торцы
        bm.faces.new((a0[1][1], a1[1][1], a1[0][1], a0[0][1]))
    for k in (0, N):
        q = V[k]
        bm.faces.new((q[0][0], q[1][0], q[1][1], q[0][1]) if k == 0 else (q[0][1], q[1][1], q[1][0], q[0][0]))


def _spacer_bolt(coll, M, pn_sp, pn_b, L, x_, z_, y_bot, y_top, rep):
    """Проставка 6631-11-5630 (фото: Ø21 / Ø11, торцы с фаской) от поверхности под ней до низа плиты и болт сквозь плиту."""
    ys = _surface_below(x_, z_, y_bot - 0.001, 2.282)                      # торец Ø21 плоский, гребень коллектора скруглён: касание по самой высокой точке под
    ys = max([ys] + [_surface_below(x_ + r_ * math.cos(k_ * math.pi / 8), z_ + r_ * math.sin(k_ * math.pi / 8), y_bot - 0.001, ys) for r_ in (0.006, 0.0105) for k_ in range(16)])   # торцом (22.12: по центру — врезался на 1,7…3,9 мм); приливы отливки — НЕТ ДАННЫХ
    bm = bmesh.new()
    rev(bm, Vector((x_, ys, z_)), EY, [(0.0055, 0.0), (0.0095, 0.0), (0.0105, 0.001), (0.0105, y_bot - ys - 0.001), (0.0095, y_bot - ys),
                                       (0.0055, y_bot - ys)], 24)
    out = [F._obj(coll, M, "spacer@%s@%s" % (pn_sp, G15), bm, "steel", STEEL, True)]
    out += bolt_w(coll, M, G15, pn_b, "", 0.010, L, Vector((x_, y_top, z_)), EY)
    rep.append("%s x %.3f z %.3f: проставка %.1f мм, резьба в металле %.1f мм" % (pn_b, x_, z_, (y_bot - ys) * 1000,
                                                                                  (L - (y_top - ys)) * 1000))
    return out


def supports(coll, M):
    """Опоры патрубков A1650-003001 (рис. 15; фото komatsu.com 6219-11-5140, 5150, 5160; 5130 — фото нет).
    Левый: бобышки лапы 6219-11-8670 → болты 5 снизу → полка кронштейна 4 (уголок 5160) → пазы стенки 4 → болты 6 → приварные гайки
    стенки кронштейна 8 (5140) → плита 8 на проставках 10 болтами 9 к коллектору; у дальнего угла плиты 8 — 2 резьбы под шпильки стяжки 20.
    Правый: бобышки лапы 6219-11-8680 → болты 2 снизу → полка кронштейна 1 → стенка 1 (4 отв.) → болты 2 → резьба пятиугольной стенки
    кронштейна 11 (5150) → основание 11 на проставках 13 болтами 12 к коллектору; язык полки 1 — под шпильки стяжки 20.
    Места и длины — ОЦЕНКА [«Опоры: решение 22.12»]; приливы коллекторов под болты 9 / 12 в модели двигателя не построены."""
    out, rep = [], []
    W = "01643-31032"
    # ---- левый: кронштейн 4 6219-11-5160 и 8 6219-11-5140
    o = OUT[1]; zl, _, yp = LUG[1]; (qa, _), (qb, _) = lug_posts(1)
    zq = zl + 0.025; xs = [o.x - 0.030, o.x + 0.030]; ysl = 2.352
    bm = bmesh.new()
    bent_L(bm, Vector((o.x, yp, zq)), EX, -EZ, -EY, 0.115, 0.050, yp - 2.334, T_BR, 0.009,
           holes_a=[(qa, 'c', 0.0055), (qb, 'c', 0.0055)], holes_q=[(Vector((x_, ysl, zq)), 's', (0.0055, 0.006)) for x_ in xs])
    out.append(F._obj(coll, M, "bracket@6219-11-5160@%s" % G15, bm, "black", STEEL, True))
    for q in (qa, qb):                                                         # болты 5 М10×25 снизу в бобышки
        out += bolt_w(coll, M, G15, "01010-E1025", W, 0.010, 0.025, q - EY * T_BR, -EY, 0.0023, 0.020)
    for x_ in xs:                                                              # болты 6 М10×35 сквозь пазы в гайки кронштейна 8
        out += bolt_w(coll, M, G15, "01010-E1035", W, 0.010, 0.035, Vector((x_, ysl, zq - T_BR)), -EZ, 0.0023, 0.020)
    sp8 = [(x_, z_) for x_ in (0.090, 0.113) for z_ in (2.62, 2.70)]          # на гребне коллектора x 0,09…0,11 (лучи: y 2,278…2,287)
    bm = bmesh.new()
    zf = zq + T_BR
    bent_L(bm, Vector((0.139, Y_PL8, zf)), EX, -EZ, EY, 0.122, zf - 2.58, 2.375 - Y_PL8, T_BR, 0.009,
           holes_a=[(Vector((x_, Y_PL8, z_)), 'c', 0.0055) for x_, z_ in sp8] + [(a_, 'c', 0.0042) for a_ in band_anchor(1)],
           holes_q=[(Vector((x_, ysl, zf)), 'c', 0.0055) for x_ in xs])
    for x_ in xs:                                                              # приварные гайки на стенке (фото 01, 02)
        FST.nut(bm, Vector((x_, ysl, zf)), EZ, 0.010, conv=_bl)
    out.append(F._obj(coll, M, "bracket@6219-11-5140@%s" % G15, bm, "black", STEEL, True))
    for x_, z_ in sp8:
        out += _spacer_bolt(coll, M, "6631-11-5630", "01010-E1045", 0.045, x_, z_, Y_PL8, Y_PL8 + T_BR, rep)
    # ---- правый: кронштейн 1 6219-11-5130 и 11 6219-11-5150
    o = OUT[-1]; zl, _, yp = LUG[-1]; (qa, _), (qb, _) = lug_posts(-1)
    xq = -0.048; T11 = 0.012
    hq = [(Vector((xq, y_, z_)), 'c', 0.0055) for y_ in (2.334, 2.360) for z_ in (zl - 0.035, zl + 0.035)]
    bm = bmesh.new()
    bent_L(bm, Vector((xq, yp, zl)), EZ, -EX, -EY, 0.115, xq - (o.x - 0.025), yp - 2.320, T_BR, 0.009,
           holes_a=[(qa, 'c', 0.0055), (qb, 'c', 0.0055)], holes_q=hq)
    A = band_anchor(-1)                                                        # язык полки назад под гильзу колена 17
    _prism_xz(bm, _rr(o.x - 0.025, xq - 0.004, Z_BAND - 0.018, zl - 0.0575 + 0.002), yp - T_BR, yp,
              [_circ(a_.x, a_.z, 0.0042, 16)[::-1] for a_ in A])
    out.append(F._obj(coll, M, "bracket@6219-11-5130@%s" % G15, bm, "black", STEEL, True))
    for q in (qa, qb):                                                         # болты 2 снизу в бобышки
        out += bolt_w(coll, M, G15, "01010-E1035", W, 0.010, 0.035, q - EY * T_BR, -EY, 0.0023, 0.020)
    for P_, _, _ in hq:                                                        # болты 2 сквозь стенку 1 в резьбу стенки 11
        out += bolt_w(coll, M, G15, "01010-E1035", W, 0.010, 0.035, P_ - EX * T_BR, -EX, 0.0023, 0.020)
    x11 = xq + T11; sp11 = [(x_, z_) for x_ in (-0.075, -0.115) for z_ in (zl - 0.041, zl + 0.041)]
    pent = [(-0.05, 0.0), (0.05, 0.0), (0.05, 0.055), (0.03, 2.381 - Y_PL11), (-0.03, 2.381 - Y_PL11), (-0.05, 0.055)]
    bm = bmesh.new()
    bent_L(bm, Vector((x11, Y_PL11, zl)), EZ, -EX, EY, 0.100, 0.110, 2.381 - Y_PL11, T11, 0.010,
           holes_a=[(Vector((x_, Y_PL11, z_)), 'c', 0.0055) for x_, z_ in sp11],
           holes_q=[(Vector((x11, P_.y, P_.z)), 'c', 0.0042) for P_, _, _ in hq], poly_q=pent)
    out.append(F._obj(coll, M, "bracket@6219-11-5150@%s" % G15, bm, "black", STEEL, True))
    for x_, z_ in sp11:
        out += _spacer_bolt(coll, M, "6631-11-5630", "01010-E1050", 0.050, x_, z_, Y_PL11, Y_PL11 + T11, rep)
    for r_ in rep:
        print("ОПОРЫ:", r_)
    return out


def build_exhaust(coll, M):
    out = []
    out += connectors(coll, M)
    out += supports(coll, M)
    out += elbows_bellows(coll, M)
    for o in out:                                                              # всё, что стоит на двигателе, — на его место
        o.data.transform(D4)
    out += ytube(coll, M)
    out += vband(coll, M)
    out += tube1(coll, M)
    out += brackets(coll, M)
    return out


if __name__ == "__main__":
    from mlib import std_mats
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    C = bpy.data.collections.new("exhaust"); bpy.context.scene.collection.children.link(C)
    objs = build_exhaust(C, std_mats())
    lo = [min(min((o.matrix_world @ v.co)[i] for v in o.data.vertices) for o in objs) for i in range(3)]
    hi = [max(max((o.matrix_world @ v.co)[i] for v in o.data.vertices) for o in objs) for i in range(3)]
    print("EXHAUST деталей %d; рамка Blender %s … %s" % (len(objs), [round(v, 3) for v in lo], [round(v, 3) for v in hi]))
    for o in objs:
        bm = bmesh.new(); bm.from_mesh(o.data)
        nb = sum(1 for e in bm.edges if not e.is_manifold); bm.free()
        if nb:
            print("  незамкнуто", o.name, nb)
    out = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else None
    if out:
        os.makedirs(out, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "exhaust_probe.blend"))
