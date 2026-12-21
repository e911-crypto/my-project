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
from hd785_frame import _prism_xz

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
YA, ZA = 2.92, 1.9975                          # ось основной трубы тройника и трубы 1
R1O, R1I = 0.1015, 0.0983                      # Ø203 × 3,2 [«Труба 1, наружный Ø»]; стенка — ОЦЕНКА
R_LEG = 0.076                                  # ноги тройника и сильфоны Ø152 [«Диаметр колен 17/18, сильфонов 19»]
XJ = {1: -0.02, -1: -0.30}                     # ноги тройника на основной трубе (по [Г0730]: над турбинами, x 0 … −0,37)
X_CAP, X_VB = 0.06, -0.60                      # заглушенный торец тройника; стык V-хомута [«V-хомут 3»]
X_BEL0, X_BEL1 = -0.90, -1.12                  # встроенный сильфон трубы 1 — внутри короба-выноса рамы (ОЦЕНКА)
X_C1, R_BEND, L45 = -1.80, 0.25, 0.25          # первый изгиб 45° наружу-вверх (ось на подъёме — через прорезь опоры), прямой участок 45°
Y_THROAT = 3.20                                # верх вертикального горла под раструбом — ОЦЕНКА по [Ф4] (обод ≈ 3,40)
PLATE_BOLTS = [(-2.135, 1.866), (-1.985, 1.866), (-1.795, 1.866), (-1.645, 1.866)]   # (x, z) за коробом подъёма — в резьбу полки опоры
DECK_Z0 = 2.03                                 # задний край палуб 8A140 / 8A151 (hd785_deck.PO / PI)
X_JOG, Z_RISE = -1.25, 1.9575                  # в швеллере опоры ось уходит назад на 0,04: подъём не задевает задний край палубы (z 2,03)
DUCT_W, DUCT_T = 0.36, 0.12                    # плоский короб подъёма [«Подъём трубы 1»]
Y_PLATE = 3.02                                 # верхняя полка опоры 81795 = низ палубы (hd785_deck.RR["y1"])
BELL_RT, BELL_RO, BELL_H = 0.101, 0.205, 0.23  # раструб: горло Ø202 (разрез A-A), обод Ø0,41 [Ф4], высота — ОЦЕНКА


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
        q, n_, ends, *_ = lug_frame(s)                                        # лапа 64 мм (фото), в ней 2 отв. под шпильки стяжки
        ld, ep = lug_dirs(s)
        _prism_uv(bm, Vector((o.x, o.y, q.z)) + ld * (R_CO - 0.006), ep, EZ, ld, [(-0.008, -0.016), (0.008, -0.016), (0.008, 0.016), (-0.008, 0.016)],
                  0.051)
        epn = (ep - n_ * ep.dot(n_)).normalized(); v_ = n_.cross(epn).normalized()
        _prism_uv(bm, q - n_ * 0.005, epn, v_, n_, [(-0.088, -0.018), (0.088, -0.018), (0.088, 0.018), (-0.088, 0.018)], 0.010,
                  [_circ(sx * 0.070, 0.0, 0.0058, 12)[::-1] for sx in (1, -1)])
        ob = F._obj(coll, M, "connector@%s@%s" % (pn, G15), bm, "steel", STEEL, True)
        out.append(ob)
        bm = bmesh.new(); FST.bolt(bm, boss + EY * 0.014, EY, 0.014, 0.009, conv=_bl)
        out.append(F._obj(coll, M, "plug@%s@%s" % (ppn, G15), bm, "zinc", STEEL, True))
        for u_, v_ in HO:                                                      # болты 16 / 21 М10×25 нерж. с шайбами 17 / 22
            p = f0 + a * T_OF + EX * u_ + EY * v_
            out += bolt_w(coll, M, G15, "01020-11025", "01643-31032", 0.010, 0.025, p, a, 0.0023, 0.020)
    return out


# ================================================================ J3510-001001B: колена, сильфоны, тройник, труба 1
LUG_PHI = math.radians(90.0)                    # лапа патрубка — горизонтально к оси двигателя (ОЦЕНКА: угол лапы относительно отверстий
                                               # фланца по фото не снят). Под патрубками в 0,10 м — крышки головок 6217-11-8110 (верх y 2,382,
                                               # |x| ≥ 0,157): лапа «вниз» входила в крышку, повёрнутые на 30° лапы задевали друг друга
LUG_DZ = {1: 0.075, -1: 0.219}                 # лапа от торца хвостовика: у правого патрубка (длиннее на 144 мм) — дальше вперёд


def lug_dirs(s):
    phi = -s * LUG_PHI
    ld = Vector((math.sin(phi), -math.cos(phi), 0.0))                         # от оси патрубка к лапе
    ep = Vector((math.cos(phi), math.sin(phi), 0.0))                          # вдоль лапы (между шпильками)
    return ld, ep


def lug_frame(s):
    """Лапа патрубка под шпильки стяжки 20: центр, нормаль (средняя ось шпилек), точки шпилек на лапе и на ленте."""
    o = OUT[s]; z_end = o.z - CONN[s][1]
    C, d, J = legs()[s]
    tl = 0.12 * math.tan(math.acos(max(-1.0, min(1.0, (-EZ).dot(d)))) / 2)
    c0 = C + d * (tl + 0.0225)                                                 # лента стяжки — на прямом выходе колена, до хомута 21
    ld, ep = lug_dirs(s)
    q = Vector((o.x, o.y, z_end + LUG_DZ[s])) + ld * (R_CO + 0.050)
    ends = [(q + ep * sx * 0.070, c0 + ep * sx * (R_LEG + 0.008) + d * 0.0125) for sx in (1, -1)]
    n = sum(((b - a).normalized() for a, b in ends), Vector()).normalized()
    epn = (ep - n * ep.dot(n)).normalized()                                   # ось лапы ⊥ оси шпилек: плита без перекоса
    ends = [(q + epn * sx * 0.070, b) for sx, (a, b) in zip((1, -1), ends)]
    return q, n, ends, c0, d


def legs():
    """Для каждой турбины: (C — угол колена, d — направление на ногу тройника, J — точка ноги на оси основной трубы)."""
    res = {}
    for s in (1, -1):
        o = OUT[s]
        C = Vector((o.x, o.y, Z_ELB))
        J = Vector((XJ[s], YA, ZA))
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
        # стяжка 20 561-02-81340 (одна на колено): полухомут на колене и две шпильки к лапе патрубка; гайки 22 по обе стороны лапы,
        # шайба 23 под верхней гайкой
        q, n_, ends, c0, _ = lug_frame(s)
        bm = bmesh.new()
        ld_, ep_ = lug_dirs(s)
        e1 = (ep_ - d * ep_.dot(d)).normalized(); e2 = d.cross(e1)
        vq = q - c0; vq -= d * vq.dot(d); fq = math.atan2(vq.dot(e2), vq.dot(e1))   # направление на лапу в плоскости ленты
        Rw = R_LEG + 0.0045 + 0.003                                           # лента с зазором 3 мм к колену
        tops = [a_ + n_ * (b_ - a_).dot(n_) for a_, b_ in ends]                 # верх шпилек
        far = fq + math.pi                                                      # лента обходит колено с дальней от лапы стороны
        dist = lambda a1, a2: abs((a1 - a2 + math.pi) % (2 * math.pi) - math.pi)
        th = []
        for T in tops:                                                          # касательные от верха шпилек к окружности ленты
            p2 = T - c0; u2, v2 = p2.dot(e1), p2.dot(e2); D = math.hypot(u2, v2)
            base, dl = math.atan2(v2, u2), math.acos(min(1.0, Rw / D))
            th.append(min((base + dl, base - dl), key=lambda a1: dist(a1, far)))
        sw = (th[1] - th[0]) % (2 * math.pi)
        if not ((far - th[0]) % (2 * math.pi)) < sw:
            sw -= 2 * math.pi
        wrap = [c0 + (e1 * math.cos(th[0] + sw * k / 24) + e2 * math.sin(th[0] + sw * k / 24)) * Rw for k in range(25)]
        path = [tops[0]] + wrap + [tops[1]]
        sweep_solid(bm, path, [(-0.001, -0.015), (0.001, -0.015), (0.001, 0.015), (-0.001, 0.015)], up=d)
        for a_, top in zip((e[0] for e in ends), tops):
            rod(bm, a_ - n_ * 0.022, top + n_ * 0.004, 0.005)                    # шпилька М10 приварена к концу ленты
        out.append(F._obj(coll, M, "band@561-02-81340@%s" % G497, bm, "steel", STEEL, True))
        for a_, b_ in ends:
            sd = n_
            for e, off in ((1, 0.005 + 0.0023 + 0.0015), (-1, -0.005)):
                bmn = bmesh.new(); FST.nut(bmn, a_ + sd * off, sd * e, 0.010, conv=_bl)
                out.append(F._obj(coll, M, "nut@01580-11008@%s" % G497, bmn, "zinc", STEEL, True))
            bmw = bmesh.new(); FST.ring_washer(bmw, a_ + sd * 0.005, sd, 0.0055, 0.010, 0.0023, conv=_bl)
            out.append(F._obj(coll, M, "washer@01643-31032@%s" % G497, bmw, "zinc", STEEL, True))
        # хомут 21 на выходе колена, сильфон 19, хомут 4 на ноге тройника
        b0 = pe + d * 0.005
        out += band_clamp(coll, M, "561-02-61240", pe - d * 0.03, d, R_LEG + 0.003, 0.025, EY, fig=G497)
        bm = bmesh.new(); corrugated(bm, b0, d, 0.40, R_LEG + 0.0035, 0.012, 0.016, 0.045)
        out.append(F._obj(coll, M, "bellows@569-02-88132@%s" % G497, bm, "steel", SS, True))
        out += band_clamp(coll, M, "561-02-61240", b0 + d * (0.40 - 0.03), d, R_LEG + 0.0043, 0.025, EY, fig=G497)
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
    for s, (C, d, J) in legs().items():
        legend = (C + d * (math.tan(math.acos(max(-1.0, min(1.0, (-EZ).dot(d)))) / 2) * 0.12 + 0.090 + 0.005 + 0.40))
        tube(bm, [legend, J - d * 0.08], R_LEG + 0.0003, R_LEG - 0.0027, 40)
    _prism_xz(bm, [(B10[0], 2.086), (B10[1], 2.086), (B10[1], 2.175), (B10[0], 2.175)], 2.884, 2.893,
              [_circ(a_, b_, 0.0051, 12)[::-1] for a_, b_ in B11])           # прилив под кронштейн 10 (резьба М12 ×3) — между ногами
    out.append(F._obj(coll, M, "tube@561-02-81233@%s" % G497, bm, "steel", SS, True))
    return out


def tube1(coll, M):
    """Труба 1 561-02-8A332: фланец V-хомута, Ø203 со встроенным сильфоном, изгиб 45° наружу-вверх с переходом в плоский короб
    0,36 × 0,12 (проходит прорезь верхней полки опоры 81795), изгиб в вертикаль с переходом в горло Ø202, плита на полке опоры
    (4 болта 5), раструб."""
    out = []
    d45 = Vector((-1.0, 1.0, 0.0)).normalized()
    B1 = Vector((X_C1, YA, Z_RISE)); B2 = B1 + d45 * L45; T = Vector((B2.x, Y_THROAT, Z_RISE))
    P = fillet([Vector((X_VB, YA, ZA)), Vector((X_JOG, YA, ZA)), B1, B2, T], R_BEND, 20, 0.008)
    S = [0.0]
    for i in range(1, len(P)):
        S.append(S[-1] + (P[i] - P[i - 1]).length)
    # длины по пути: начало / конец первого и второго изгибов
    tl1, tl2 = R_BEND * math.tan(math.pi / 8), R_BEND * math.tan(math.pi / 8)
    s1a = abs(X_VB - X_JOG) + math.hypot(X_JOG - X_C1, ZA - Z_RISE) - tl1; s1b = s1a + R_BEND * math.pi / 4
    s2a = s1b + L45 - tl1 - tl2; s2b = s2a + R_BEND * math.pi / 4
    s_b0, s_b1 = abs(X_VB - X_BEL0), abs(X_VB - X_BEL1)

    def prof(s_, off):
        fb = min(1.0, max(0.0, (s_ - (s1a - 0.35)) / 0.33))                       # толщина 0,203 → 0,12 — до изгиба (в швеллере)
        fa = min(1.0, max(0.0, (s_ - (s1a - 0.02)) / (s1b - s1a + 0.02)))          # ширина 0,203 → 0,36 — на первом изгибе
        g = min(1.0, max(0.0, (s_ - s2a) / (s2b - s2a + 0.04)))                     # короб → горло Ø202 на втором изгибе
        r = (R1O if g == 0 else R1O + (BELL_RT - R1O) * g) - off
        if s_b0 < s_ < s_b1:
            r += 0.012 * 0.5 * (1 - math.cos(2 * math.pi * (s_ - s_b0) / 0.022))
        ha, hb = fa * (1 - g), fb * (1 - g)
        a = r + (DUCT_W / 2 - off - r) * ha; b = r + (DUCT_T / 2 - off - r) * hb
        return superell(a, b, 2 + 6 * max(ha, hb), 48)
    bm = bmesh.new()
    sweep(bm, P, lambda i, s_: prof(s_, 0.0), lambda i, s_: prof(s_, 0.0032), up=EZ)
    rev(bm, Vector((X_VB - 0.012, YA, ZA)), EX, [(R1I, 0.0), (R1O, 0.0), (0.1175, 0.008), (0.1175, 0.012), (R1I, 0.012)], 48)  # фланец V
    # след трубы в плоскости плиты (y 3,02…3,032): прямоугольник по вершинам — проём плиты
    sec = [(v.co.x, -v.co.y) for v in bm.verts if Y_PLATE - 0.004 <= v.co.z <= Y_PLATE + 0.016 and v.co.x < X_C1 + 0.12]
    wx0, wx1 = min(p[0] for p in sec) - 0.004, max(p[0] for p in sec) + 0.004
    wz0, wz1 = min(p[1] for p in sec) - 0.004, max(p[1] for p in sec) + 0.004
    pz1 = min(wz1 + 0.05, DECK_Z0 - 0.005)                                  # плита не заходит под палубу (задний край z 2,03)
    pl = [(-2.165, 1.846), (-1.615, 1.846), (-1.615, pz1), (wx1, pz1), (wx1, wz0), (wx0, wz0), (wx0, pz1), (-2.165, pz1)]   # «П» вокруг короба
    hole_b = PLATE_BOLTS
    _prism_xz(bm, pl, Y_PLATE, Y_PLATE + 0.012, [_circ(a_, b_, 0.0068, 12)[::-1] for a_, b_ in hole_b])
    for e in (-1, 1):                                                          # косынки плиты по бокам короба (рис. 497)
        _prism_uv(bm, Vector((0.0, 0.0, Z_RISE + (DUCT_T / 2 if e > 0 else -DUCT_T / 2 - 0.008))), EX, EY, EZ,
                  [(wx1 + 0.06, Y_PLATE + 0.012), (wx0 + 0.02, Y_PLATE + 0.012), (B2.x + 0.02, Y_THROAT - 0.04)], 0.008)
    # раструб (часть трубы 1, форма — ОЦЕНКА по [Ф4]): воронка от горла Ø202 до обода Ø0,41, завальцованная кромка
    rev(bm, T - EY * 0.03, EY, [(BELL_RT - 0.0032, 0.0), (BELL_RT + 0.0005, 0.0), (BELL_RT + 0.0005, 0.05), (BELL_RO - 0.05, BELL_H - 0.05),
                               (BELL_RO, BELL_H - 0.012), (BELL_RO + 0.004, BELL_H), (BELL_RO - 0.006, BELL_H), (BELL_RO - 0.054, BELL_H - 0.054),
                               (BELL_RT - 0.0032, 0.05)], 64)
    out.append(F._obj(coll, M, "tube@561-02-8A332@%s" % G497, bm, "black", SS, True))
    for a_, b_ in hole_b:                                                   # болты 5 М12×30, шайбы 6 — в приварные гайки полки опоры
        out += bolt_w(coll, M, G497, "01010-61230", "01643-01232", 0.012, 0.030, Vector((a_, Y_PLATE + 0.012, b_)), EY, 0.0032, 0.026)
    print("ТРУБА 1: проём плиты x %.3f…%.3f z %.3f…%.3f; горло x %.3f y %.3f" % (wx0, wx1, wz0, wz1, T.x, T.y))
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
    for s, (C, d, J) in legs().items():
        tb = (BEAM[2] - C.y) / d.y; pb = C + d * tb                          # ось ноги на нижней грани поперечины
        tf = (BEAM[1] - C.z) / d.z; pf = C + d * tf                          # на передней грани
        for q in (pb, pf):
            xs += [q.x - rr / max(0.3, abs(d.y)), q.x + rr / max(0.3, abs(d.y))]
        ys.append(pf.y + rr / max(0.3, abs(d.z)))
        zs.append(pb.z - rr / max(0.3, abs(d.y)))
    return (min(xs) - 0.02, max(xs) + 0.02, max(ys) + 0.02, min(zs) - 0.02)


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
Y_FL = 3.386                                   # низ фланца приёмника: касание воронки раструба на r 0,185 (профиль раструба)
B_SPR = 0.188                                  # расстояние фланец — воротник трубы (разрез A-A, размер B 188)
Y_BOX = 4.38                                   # низ короба под козырьком кузова (низ козырька над раструбом y 4,63…4,67 — луч по сцене)


def receiver(coll, M):
    """Приёмник на кузове T3410-002001 (вариант без глушителя): фланец 561-02-61150 с 4 шпильками ложится в воронку раструба,
    уплотнение 582-02-11210 в расточке фланца, труба 561-02-81170 Ø221 с воротником, пружины 581-02-31360 ×4 между фланцем и
    воротником (B 188), гайки 01580-11411 ×8; сверху — короб 561-74-80100 под козырьком кузова (форма и длина короба — ОЦЕНКА:
    на [Г0730] короб идёт вдоль передней стенки ≈ 1,84 м, на [Ф1584] — прямоугольный короб и колено вниз)."""
    out = []
    xb = X_C1 - L45 / math.sqrt(2.0); c = Vector((xb, Y_FL, Z_RISE))
    hs = [Vector((xb + 0.155 * math.cos(math.radians(45 + 90 * k)), 0.0, Z_RISE + 0.155 * math.sin(math.radians(45 + 90 * k)))) for k in range(4)]
    bm = bmesh.new()
    _prism_xz(bm, [(xb + 0.185 * math.cos(2 * math.pi * k / 48), Z_RISE + 0.185 * math.sin(2 * math.pi * k / 48)) for k in range(48)],
              Y_FL, Y_FL + 0.016, [_circ(xb, Z_RISE, 0.1151, 48)[::-1]])
    for h in hs:
        rod(bm, Vector((h.x, Y_FL + 0.008, h.z)), Vector((h.x, Y_FL + B_SPR + 0.052, h.z)), 0.007)     # шпильки М14
    out.append(F._obj(coll, M, "flange@561-02-61150@%s" % G704, bm, "steel", STEEL, True))
    bm = bmesh.new(); ring(bm, c + EY * 0.001, EY, 0.1108, 0.1149, 0.014, 48)
    out.append(F._obj(coll, M, "ring@582-02-11210@%s" % G704, bm, "black", 2000.0, True))
    bm = bmesh.new()
    tube(bm, [Vector((xb, 3.30, Z_RISE)), Vector((xb, Y_BOX + 0.01, Z_RISE))], 0.1105, 0.106, 48)
    _prism_xz(bm, [(xb + 0.185 * math.cos(2 * math.pi * k / 48), Z_RISE + 0.185 * math.sin(2 * math.pi * k / 48)) for k in range(48)],
              Y_FL + 0.016 + B_SPR, Y_FL + 0.028 + B_SPR, [_circ(xb, Z_RISE, 0.1106, 48)[::-1]] + [_circ(h.x, h.z, 0.0085, 12)[::-1] for h in hs])
    out.append(F._obj(coll, M, "tube@561-02-81170@%s" % G704, bm, "steel", STEEL, True))
    for h in hs:
        bm = bmesh.new()
        n = 9; P = [Vector((h.x + 0.017 * math.cos(2 * math.pi * t / 24), Y_FL + 0.019 + (B_SPR - 0.006) * t / (24 * n),
                            h.z + 0.017 * math.sin(2 * math.pi * t / 24))) for t in range(24 * n + 1)]
        sweep_solid(bm, P, circle(0.003, 10))
        out.append(F._obj(coll, M, "spring@581-02-31360@%s" % G704, bm, "steel", STEEL, True))
        for k in range(2):
            bmn = bmesh.new(); FST.nut(bmn, Vector((h.x, Y_FL + 0.028 + B_SPR + 0.0005 + 0.0115 * k, h.z)), EY, 0.014, 0.011, conv=_bl)
            out.append(F._obj(coll, M, "nut@01580-11411@%s" % G704, bmn, "zinc", STEEL, True))
    bm = bmesh.new()                                                            # короб под козырьком (ОЦЕНКА), отверстие под трубу
    _prism_xz(bm, [(xb - 0.20, Z_RISE - 0.095), (xb + 0.20, Z_RISE - 0.095), (xb + 0.20, Z_RISE + 0.10), (xb - 0.20, Z_RISE + 0.10)],
              Y_BOX, Y_BOX + 0.009, [_circ(xb, Z_RISE, 0.1125, 48)[::-1]])
    for e in (-1, 1):
        box(bm, xb + e * 0.20 - (0.009 if e > 0 else 0.0), xb + e * 0.20 + (0.0 if e > 0 else 0.009), Y_BOX + 0.009, Y_BOX + 0.24, Z_RISE - 0.095, Z_RISE + 0.10)
    box(bm, xb - 0.191, xb + 0.191, Y_BOX + 0.009, Y_BOX + 0.24, Z_RISE - 0.095, Z_RISE - 0.086)
    box(bm, xb - 0.191, xb + 0.191, Y_BOX + 0.009, Y_BOX + 0.24, Z_RISE + 0.091, Z_RISE + 0.10)
    out.append(F._obj(coll, M, "box@561-74-80100@%s" % G704, bm, "steel", STEEL, True))
    return out


def build_exhaust(coll, M):
    out = []
    out += connectors(coll, M)
    out += elbows_bellows(coll, M)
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
