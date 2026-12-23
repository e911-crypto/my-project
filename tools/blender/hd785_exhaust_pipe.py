"""Komatsu HD785-7 — выпуск газа от турбокомпрессоров в кузов (обогрев кузова), вариант без глушителя:
A1650-003001 (рис. 15: патрубки на выходах турбин, кронштейны), J3510-001001B (рис. 497: колена, сильфоны, тройник, V-хомут,
труба 1 с привалочным диском) и приёмник на кузове T3410-002001 (receiver, строится с кузовом).
Таблица размеров и источники — docs/measure/exhaust_J3510.md (константы ссылаются на её строки в квадратных скобках).

Трасса (рис. 497, GEN00119 стр. 133, таблица — «Перечёт рис. 497» и «Рама v3»): патрубки 15 / 20 назад от турбин → сварные колена 17 / 18
вверх-назад-вправо → сильфоны 19 → ноги тройника 9 под поперечиной рамы → основная труба Ø216,3 вдоль −x → V-хомут 3 → труба 1 (со
встроенным сильфоном) сквозь правую боковую коробку рамы и опору палубы 561-46-81795 → три косых сварных стыка вверх сквозь прорезь опоры →
горизонтальный участок, срезанный под 45° плоским диском Ø400 (привалочная поверхность); на диск садится приёмник T3410. Тройник держат
кронштейн 10 (на стойке поперечины) и кронштейн 2 (на стенке коробки). Размеры рамы — hd785_frame_dims (EXH_AXIS, EXH_BR2, EXH_BR10).

Оси машины: x — влево (+), y — вверх от грунта, z — вперёд; Blender X = x, Y = −z, Z = y (hd785_frame._bl).
Проба отдельно:  PYTHONPATH=<scratchpad>/bpy_site python3 tools/blender/hd785_exhaust_pipe.py -- <папка>
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Matrix
import hd785_frame as F
import hd785_fastener as FST
import hd785_frame_dims as FD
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
Z_ELB = {1: 2.440, -1: 2.594}                  # z угла колена 17 / 18 («старые» оси). Рис. 497: от входа до угла 0,26 / 0,09 м (±0,02), от угла до выхода 0,14 / 0,19;
                                               # с L.H. 2,440 линия угол — нога тройника (0,578; −0,597; 0,556) совпала с измеренным направлением ноги (0,58; −0,56; 0,58). Было 2,60 у обоих

# ---- тройник 9 и труба 1 [«Рама v3 — выпуск»]; рис. 497: 285,3 пкс/м вдоль осей, 349,3 по большой оси эллипсов
YA, ZA = FD.EXH_AXIS                           # ось горизонтальной части (2,940; 1,9975); было y 2,905 — труба входила в раму на 7,7 мм
R1O, R1I = 0.10815, 0.1010                     # Ø216,3 (JIS 200A: стр. 133 — 95 пкс = 216,6), в свету Ø202 (разрез A-A); было Ø203 × 3,2
R_LEG, T_LEG = 0.0826, 0.003                   # ноги тройника, выходы колен, сильфоны — Ø165,2 (JIS 150A; рис. 497: 173 ± 4); было 152; стенка — ОЦЕНКА
R_VF = 0.1180                                  # фланец V-хомута (рис. 497: 0,116…0,1185); проходит в отверстие стенки рамы FD.EXH_HOLE_R 0,124
X_VB = -0.581                                  # стык V-хомута 3 (рис. 497 и стр. 133)
X_PL, T_BRK = -0.324, 0.009                    # лицо пластины тройника; толщина листов пластины, кронштейнов 2 / 10 — ОЦЕНКА
D_PL = 0.098                                   # отверстия пластины ±0,098 по y и z; нижнего переднего нет — там проходит нога R.H.
LEG = {1: (-0.221, Vector((0.58, -0.56, 0.58)).normalized(), 0.13),      # нога: x начала на оси трубы, направление, длина (рис. 497)
       -1: (-0.382, Vector((0.35, -0.49, 0.80)).normalized(), 0.21)}
B_ELB = 0.165                                  # от угла колена до выхода (рис. 497: 0,14 / 0,19)
CUFF = 0.030                                   # манжета сильфона заходит на выход колена и на ногу (под хомуты 4 / 21) — ОЦЕНКА
X_BEL0, X_BEL1 = -0.748, -1.200                # встроенный сильфон трубы 1 (рис. 497: −0,748…−1,205; на стр. 133 не показан); берёт на себя сдвиг z 1,9975 → 2,020; было −0,90…−1,12
Z_RISE = 2.020                                 # подъём — по середине прорези опоры 81795 (z 1,9025…2,1375, рис. 444); фото 2,00 ± 0,03
M1, M2, M3 = Vector((-1.567, YA, Z_RISE)), Vector((-1.715, 3.017, Z_RISE)), Vector((-1.895, 3.273, Z_RISE))   # косые стыки трубы 1 (рис. 497 / стр. 133:
                                               # −1,567 / −1,546; −1,720; 3,014 / −1,701; 3,024; −1,92; 3,272 / −1,868; 3,274). Было: гиб R 0,25 и короб 0,12 × 0,22
DISC = Vector((-2.205, 3.273, Z_RISE))         # центр наружного лица диска (рис. 497 −2,204…−2,216; 3,275; стр. 133 −2,200; 3,273; фото IMG_1619 — 1 пкс)
R_DISC, T_DISC = 0.200, 0.012                  # диск Ø400 (рис. 497: 0,399; фото 0,39…0,41); было — воронка-раструб Ø0,41 высотой 0,23
STUB = (-2.160, 3.110, 0.0525)                 # заглушенный патрубок снизу горизонтального участка: x, y низа, r (рис. 497; стр. 133: x −1,98) — назначение НЕТ ДАННЫХ
PLATE_BOLTS = [(-2.110, 2.160), (-2.110, 1.882), (-1.830, 2.160), (-1.830, 1.882)]   # (x, z) = hd785_deck.EXH_PLATE_BOLTS (резьба в опоре); рис. 497: x −2,17 / −1,85 ± 0,03 —
                                               # расхождение записано в таблице
Y_PLATE = 3.100                                # верх швеллера опоры 81795 (hd785_deck.RR["y1"])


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


def pipe(bm, nodes, seg=64, n_end=None, solid=False):
    """Труба по узлам [(точка, r наружный, r внутренний)]: в каждом узле кольцо лежит в биссекторной плоскости (косой сварной стык), между узлами —
    прямые образующие. n_end — нормаль косого среза последнего торца. solid — сплошное тело по наружному радиусу."""
    P = [Vector(q[0]) for q in nodes]; n = len(P)
    E = [(P[i + 1] - P[i]).normalized() for i in range(n - 1)]
    a = E[0].cross(EY if abs(E[0].y) < 0.9 else EX).normalized(); b = E[0].cross(a)
    out = [[], []]
    for i in range(n):
        e1 = E[i - 1] if i else E[0]; e2 = E[i] if i < n - 1 else E[-1]
        m = (e1 + e2).normalized() if (i < n - 1 or n_end is None) else Vector(n_end).normalized()
        for j in range(1 if solid else 2):
            rg = []
            for k in range(seg):
                t = 2 * math.pi * k / seg; w = (a * math.cos(t) + b * math.sin(t)) * nodes[i][1 + j]
                rg.append(bm.verts.new(_bl(P[i] + w - e1 * (w.dot(m) / e1.dot(m)))))
            out[j].append(rg)
        if i < n - 1 and e1.dot(e2) < 1 - 1e-12:                              # перенос репера через стык без закрутки
            q = e1.rotation_difference(e2); a = q @ a; b = q @ b
    for j, R in enumerate(out):
        for A, B in zip(R[:-1], R[1:]):
            for k in range(seg):
                k2 = (k + 1) % seg
                bm.faces.new((A[k], A[k2], B[k2], B[k]) if j == 0 else (A[k], B[k], B[k2], A[k2]))
    if solid:
        bm.faces.new(out[0][0][::-1]); bm.faces.new(out[0][-1])
    else:
        for i in (0, -1):
            for k in range(seg):
                k2 = (k + 1) % seg
                bm.faces.new((out[0][i][k], out[1][i][k], out[1][i][k2], out[0][i][k2]))
    return out[0]


def cuff_nodes(E, d, r, t):
    """Конец трубы r с буртиком под манжету сильфона: узлы от E − 18 мм до E вдоль d."""
    return [(E - d * q, r + h, r - t) for q, h in ((0.018, 0.0), (0.014, 0.003), (0.010, 0.003), (0.006, 0.0), (0.0, 0.0))]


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
Y_PL8, Y_PL11 = 2.316, 2.3082                   # низ плит кронштейнов 8 / 11 над коллекторами (головки болтов коллектора — y 2,306)


def lug_posts(s):
    """Центры торцов бобышек лапы патрубка (машинные) и ось их шага."""
    zl, ea, yp = LUG[s]
    c = Vector((OUT[s].x, yp, zl))
    return [(c - ea * POST_S, ea), (c + ea * POST_S, ea)]


def _eng(p, w=1.0):
    """Точка (w = 1, мм → м) или направление (w = 0) из осей двигателя (x назад, y вверх, z влево) в оси машины."""
    q = Vector((p[0], -p[2], p[1])) * (0.001 if w else 1.0); b = EP.matrix() @ q if w else EP.matrix().to_3x3() @ q
    return Vector((b.x, b.z, -b.y))


def geom_m():
    """Колена 17 / 18 и стяжки 20 в осях машины; источник размеров — hd785_exh_bracket.geom (рис. 176 + 497, 23.12.2026)."""
    import hd785_exh_bracket as XB
    return {q: {k: (tuple(_eng(h) for h in v) if k == "h" else _eng(v, 0.0 if k in "asdt" else 1.0)) for k, v in g.items()} for q, g in XB.geom().items()}


def legs():
    """Для каждой турбины в осях машины: C — угол колена, d — направление выхода, E — выход, Pe — торец ноги тройника, tau — внутрь ноги.
    Было (до 23.12.2026): угол колена по старым выходам турбин, стяжки — к кронштейнам патрубков 5140 / 5150 (рис. 497 прочитан неверно)."""
    res = {}
    for s, g in geom_m().items():
        x0, t, L = LEG[s]; res[s] = (g["C"], g["d"], g["E"], Vector((x0, YA, ZA)) + t * L, -t)
    return res


def bellows_path(E, d, Pe, tau, step=0.002):
    """Ось сильфона: манжета на колене, дуга E → Pe (касательные d и tau), манжета на ноге."""
    ch = (Pe - E).length; h = ch / 3.0; n = int(ch / step)                    # кубика Безье — на углах до 10° неотличима от дуги (< 0,1 мм)
    B = [E, E + d * h, Pe - tau * h, Pe]
    arc = [B[0] * (1 - q) ** 3 + B[1] * (3 * q * (1 - q) ** 2) + B[2] * (3 * q * q * (1 - q)) + B[3] * q ** 3 for q in (k / n for k in range(n + 1))]
    m = int(CUFF / step)
    return [E - d * (CUFF * (1 - k / m)) for k in range(m)] + arc + [Pe + tau * (CUFF * (k + 1) / m) for k in range(m)]


def elbows_bellows(coll, M):
    out = []; G = geom_m()
    for s, (C, d, E, Pe, tau) in legs().items():
        pn = "561-02-81112" if s == 1 else "561-02-81122"; g = G[s]; e, a = g["e"], g["a"]
        # колено 17 / 18 — сварное (рис. 497): гильза на хвостовик патрубка Ø125 / Ø117, конус, тело Ø165,2 с одним косым стыком, выход с буртиком.
        # 17: конус на входе, затем прямое тело и угол; 18: угол сразу за гильзой, конус уже вдоль выхода
        nd = [(e - a * 0.030, 0.0625, 0.0585), (e + a * 0.036, 0.0625, 0.0585)]
        if s == 1:
            nd += [(e + a * 0.076, R_LEG, R_LEG - T_LEG), (C, R_LEG, R_LEG - T_LEG)]
        else:
            nd += [(C, 0.0650, 0.0610), (C + d * 0.030, 0.0650, 0.0610), (C + d * 0.096, R_LEG, R_LEG - T_LEG)]
        bm = bmesh.new(); pipe(bm, nd + cuff_nodes(E, d, R_LEG, T_LEG), 48)
        ax, p0 = (a, e + a * 0.098) if s == 1 else (d, C + d * 0.080)            # прилив пробки 24 — со стороны «вперёд-вверх-влево» (рис. 497)
        w = Vector((0.5, 0.75, 0.45)); w = (w - ax * w.dot(ax)).normalized(); r0 = R_LEG if s == 1 else 0.0650 + (R_LEG - 0.0650) * 50.0 / 66.0
        q = p0 + w * r0; ring(bm, q - w * 0.004, w, 0.0042, 0.009, 0.012, 16)    # резьба М10 под пробку 24
        out.append(F._obj(coll, M, "elbow@%s@%s" % (pn, G497), bm, "steel", SS, True))
        bm = bmesh.new(); FST.bolt(bm, q + w * 0.008, w, 0.010, 0.0075, conv=_bl)
        out.append(F._obj(coll, M, "plug@07042-20108@%s" % G497, bm, "zinc", STEEL, True))
        # хомут 16 6151-11-5361 на гильзе колена (лента 22 мм, стяжка болтом)
        out += band_clamp(coll, M, "6151-11-5361", e - a * 0.016, a, 0.0635, 0.022, EY)
        out += omega_band(coll, M, s, g)
        # сильфон 19: манжеты поверх выхода колена и ноги, на манжетах хомуты 21 и 4
        P = bellows_path(E, d, Pe, tau); S = [0.0]
        for i in range(1, len(P)):
            S.append(S[-1] + (P[i] - P[i - 1]).length)
        Lb = S[-1]; r_in, t_, c0, rb = R_LEG + 0.0033, 0.0008, CUFF + 0.008, 0.0820; nw = round((Lb - 2 * c0) / 0.0113); pt = (Lb - 2 * c0) / nw

        def rad(s_):                                                           # рис. 497: манжеты Ø0,18, гофрированная часть Ø0,174 (уже манжет), шаг ≈ 11 мм; было Ø0,19
            q = min(s_, Lb - s_)
            if q <= CUFF + 0.002:
                return r_in
            return r_in + (rb - r_in) * (q - CUFF - 0.002) / (c0 - CUFF - 0.002) if q < c0 else rb + 0.0045 * 0.5 * (1 - math.cos(2 * math.pi * (s_ - c0) / pt))
        bm = bmesh.new(); sweep(bm, P, lambda i, s_: circle(rad(s_) + t_, 48), lambda i, s_: circle(rad(s_), 48))
        out.append(F._obj(coll, M, "bellows@569-02-88132@%s" % G497, bm, "steel", SS, True))
        out += band_clamp(coll, M, "561-02-61240", E - d * 0.0275, d, r_in + t_ + 0.0002, 0.025, EY, fig=G497)
        out += band_clamp(coll, M, "561-02-61240", Pe + tau * 0.0025, tau, r_in + t_ + 0.0002, 0.025, EY, fig=G497)
        ch = (Pe - E).normalized()
        print("КОЛЕНО %s: угол %.1f°, от угла до выхода %.3f; СИЛЬФОН 19: длина %.3f, гиб %.1f°, гофров %d" % (
            pn, math.degrees(math.acos(max(-1.0, min(1.0, g["a"].dot(d))))), B_ELB, Lb, 2 * math.degrees(math.acos(max(-1.0, min(1.0, ch.dot(d))))), nw))
    return out


def omega_band(coll, M, s, g):
    """Стяжка 20 561-02-81340 (фото komatsu.com, 3 ракурса): лента 30 × 2 мм, на концах приварены шпильки М10 соосно ленте. Охватывает колено со
    стороны, противоположной опоре 561-02-81141; шпильки — в отверстия её ушек, под ушком шайба 23 и две гайки 22 (рис. 497: 23, 22, 22 на
    одной линии). Лента лежит на трубе по её поверхности (у колена 17 труба наклонена к плоскости ленты)."""
    out = []; c, s_, t = g["c"], g["s"], g["t"]; b = s_.cross(t).normalized(); ax = g["a"] if s == 1 else g["d"]; b = b if b.dot(ax) > 0 else -b
    half, h = (g["h"][1] - g["h"][0]).length / 2, (g["m"] - c).length; tb = 0.0020; ye = h - 0.012; rings = []      # ye — конец ленты у ушка
    n = 48; th = math.asin(min(1.0, (R_LEG + tb) / half)) if half > R_LEG + tb else math.pi / 2

    def surf(ph, w, r):                                                        # точка на поверхности радиуса r вокруг оси трубы в сечении, сдвинутом на w вдоль b
        o = c + ax * (w / ax.dot(b)); e_ = s_ * math.cos(ph) - t * math.sin(ph); return o + e_ * (r / math.sqrt(max(1e-9, 1.0 - e_.dot(ax) ** 2)))
    path = [("leg", -1, ye), ("leg", -1, ye * 0.5)] + [("arc", math.pi - math.pi * k / n, 0) for k in range(n + 1)] + [("leg", 1, ye * 0.5), ("leg", 1, ye)]
    r0 = R_LEG + 0.0003
    for kind, u, v in path:
        rg = []
        for w, r in ((-0.015, r0), (0.015, r0), (0.015, r0 + tb), (-0.015, r0 + tb)):
            if kind == "arc":
                rg.append(surf(u, w, r))
            else:                                                              # ветвь: от касания с трубой к оси шпильки
                f = v / ye; p0 = surf(math.pi if u < 0 else 0.0, w, r); p1 = c + s_ * u * (half + (r - r0 - tb / 2)) + b * w + t * ye; rg.append(p0.lerp(p1, f))
        rings.append(rg)
    bm = bmesh.new(); VR = [[bm.verts.new(_bl(p)) for p in rg] for rg in rings]
    for A, B in zip(VR[:-1], VR[1:]):
        for i in range(4):
            bm.faces.new((A[i], A[(i + 1) % 4], B[(i + 1) % 4], B[i]))
    bm.faces.new(VR[0][::-1]); bm.faces.new(VR[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    L = 2 * (0.012 + 0.008 + 0.0025 + 2 * 0.0084 + 0.005) + sum((sum((q for q in B), Vector()) / 4 - sum((q for q in A), Vector()) / 4).length for A, B in zip(rings[:-1], rings[1:]))
    for u in (-1, 1):                                                          # шпилька М10 с приварной втулкой на конце ленты
        p = c + s_ * u * half + t * (ye - 0.009); rev(bm, p, t, [(0.0001, 0.0), (0.0065, 0.0), (0.0065, 0.013), (0.0001, 0.013)], 16)
        FST.stud(bm, p + t * 0.004, t, 0.010, 0.009 + 0.008 + 0.008 + 0.0025 + 2 * 0.0084 + 0.005, conv=_bl)
    out.append(F._obj(coll, M, "band@561-02-81340@%s" % G497, bm, "steel", STEEL, True))
    for u in (-1, 1):
        p = c + s_ * u * half + t * (h + 0.0081)                                # нижнее лицо ушка (толщина 8)
        bmw = bmesh.new(); FST.ring_washer(bmw, p, t, 0.0055, 0.010, 0.0025, conv=_bl); out.append(F._obj(coll, M, "washer@01643-31032@%s" % G497, bmw, "zinc", STEEL, True))
        for k in range(2):
            bmn = bmesh.new(); FST.nut(bmn, p + t * (0.0026 + 0.0085 * k), t, 0.010, conv=_bl); out.append(F._obj(coll, M, "nut@01580-11008@%s" % G497, bmn, "zinc", STEEL, True))
    print("СТЯЖКА 20 %s: длина по средней линии со шпильками %.3f м (по фото 0,42)" % ("L.H." if s == 1 else "R.H.", L))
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


def _vflange(bm, x, ax):
    """Фланец под V-хомут: торец на x, тело уходит вдоль −ax."""
    rev(bm, Vector((x, YA, ZA)) - ax * 0.012, ax, [(R1I, 0.0), (R1O, 0.0), (R_VF, 0.008), (R_VF, 0.012), (R1I, 0.012)], 64)


def ytube(coll, M):
    """Тройник 9 561-02-81233 (рис. 497): основная труба Ø216,3 вдоль +x от V-хомута; нога R.H. Ø165,2 врезана снизу-спереди; за пластиной труба
    косым стыком переходит в ногу L.H.; пластина ⟂ x с тремя приварными гайками М12 под болты 11."""
    from hd785_sdf import bool_bm
    jl, tl, Ll = LEG[1]; jr, tr, Lr = LEG[-1]
    JL, JR = Vector((jl, YA, ZA)), Vector((jr, YA, ZA)); EL, ER = JL + tl * Ll, JR + tr * Lr
    main = [(Vector((X_VB, YA, ZA)), R1O, R1I), (Vector((X_PL + 0.030, YA, ZA)), R1O, R1I), (JL, 0.094, 0.090), (JL + tl * 0.060, R_LEG, R_LEG - T_LEG)] + cuff_nodes(EL, tl, R_LEG, T_LEG)
    rleg = [(JR, R_LEG, R_LEG - T_LEG)] + cuff_nodes(ER, tr, R_LEG, T_LEG)

    def body(nd, inner):
        q = bmesh.new()
        if inner:
            nd = [(p, ri, 0) for p, ro, ri in nd]
            p0, p1 = nd[0], nd[-1]; e0 = (nd[1][0] - p0[0]).normalized(); e1 = (p1[0] - nd[-2][0]).normalized()
            nd = ([(p0[0] - e0 * 0.004, p0[1], 0)] if nd[0][0].x == X_VB or abs(nd[0][0].x - X_VB) < 1e-6 else [p0]) + nd[1:-1] + [(p1[0] + e1 * 0.004, p1[1], 0)]
        pipe(q, nd, 64, solid=True)
        return tri(q)

    def tri(q):                                                               # треугольники до булевых операций: на четырёхугольниках EXACT оставлял щели
        bmesh.ops.recalc_face_normals(q, faces=q.faces[:]); bmesh.ops.triangulate(q, faces=q.faces[:])
        return q
    bm = body(main, False)
    q = body(rleg, False); bool_bm(bm, q, 'UNION', False); q.free()
    q = bmesh.new()                                                            # пластина: z ±0,118, y ±0,110 от оси трубы, лицо x −0,324
    _prism_uv(q, Vector((X_PL - T_BRK, YA, ZA)), EZ, EY, EX, _rr(-0.118, 0.118, -0.110, 0.110, 0.012), T_BRK,
              [_circ(a_ - ZA, b_ - YA, 0.0068, 20)[::-1] for a_, b_ in PL11])
    tri(bm); bool_bm(bm, tri(q), 'UNION', False); q.free()
    for nd in (main, rleg):
        q = body(nd, True); tri(bm); bool_bm(bm, q, 'DIFFERENCE', False); q.free()
    _vflange(bm, X_VB, -EX)
    for z_, y_ in PL11:                                                        # приварные гайки М12 на обратной стороне пластины — ОЦЕНКА (болт 35 мм длиннее листов)
        FST.nut(bm, Vector((X_PL - T_BRK, y_, z_)), -EX, 0.012, conv=_bl)
    return [F._obj(coll, M, "tube@561-02-81233@%s" % G497, bm, "steel", SS, True)]


PL11 = [(ZA + D_PL, YA + D_PL), (ZA - D_PL, YA + D_PL), (ZA - D_PL, YA - D_PL)]   # болты 11 (z, y): нижнего переднего нет (рис. 497)


def tube1(coll, M):
    """Труба 1 561-02-8A332 (рис. 497, стр. 133, IMG_1619 / 1584): Ø216,3 постоянного сечения со встроенным сильфоном, косые стыки M1 (28°), M2 (27°),
    M3 (55°), горизонтальный участок срезан под 45° плоским диском Ø400 с отверстием Ø202 — «Mating surface of the frame». Седло: лист в плоскости
    стыка M3 на двух лапах вдоль x с косынками, лапы — на верхней полке опоры 81795 (болты 5). Было: гиб, плоский короб и воронка-раструб."""
    out = []
    d45 = Vector((-1.0, 1.0, 0.0)).normalized()
    A0, B0, B1 = Vector((X_VB, YA, ZA)), Vector((X_BEL0, YA, ZA)), Vector((X_BEL1, YA, Z_RISE))
    nw, k8 = 40, 6                                                            # гофры: шаг 11,3 мм, выступ 5 мм (рис. 497: ≈ 39 линий, выступ за контур трубы 4,7 ± 1,3 мм); было 12 мм
    nd = [(A0, R1O, R1I)]
    for k in range(nw * k8 + 1):
        h = 0.005 * 0.5 * (1 - math.cos(2 * math.pi * k / k8)); t_ = 0.0 if h < 1e-9 else 0.0055
        nd.append((B0.lerp(B1, k / (nw * k8)), R1O + h, R1I + h + t_))          # стенка в гофрах тонкая
    nd += [(M1, R1O, R1I), (M2, R1O, R1I), (M3, R1O, R1I), (DISC - EX * (-T_DISC / 2 * math.sqrt(2.0)), R1O, R1I)]
    bm = bmesh.new(); pipe(bm, nd, 64, n_end=d45)
    _vflange(bm, X_VB, EX)
    rev(bm, DISC - d45 * T_DISC, d45, [(R1I, 0.0), (R_DISC - 0.001, 0.0), (R_DISC, 0.001), (R_DISC, T_DISC - 0.001), (R_DISC - 0.001, T_DISC), (R1I, T_DISC)], 72)
    # седло: лист t 8 в биссекторной плоскости M3; w — вдоль плоскости вверх от верха лап
    e1, e2 = (M3 - M2).normalized(), (DISC - M3).normalized(); m = (e1 + e2).normalized(); w_ = Vector((m.y, -m.x, 0.0)).normalized()
    yf = Y_PLATE + 0.012; wc = (M3.y - yf) / w_.y; O = M3 - w_ * wc
    ew = R1O / abs(e2.dot(m)); half = 0.110
    outer = [(-0.160, -0.001), (-0.142, 0.156)] + [(-0.142 * math.cos(math.pi * k / 24), 0.156 + 0.185 * math.sin(math.pi * k / 24)) for k in range(1, 24)] + [(0.142, 0.156), (0.160, -0.001)]
    inner = [(half, -0.001), (half, wc - 0.02)] + [((R1O - 0.001) * math.cos(math.pi * k / 24), wc + (ew - 0.001) * math.sin(math.pi * k / 24)) for k in range(0, 25)] + [(-half, wc - 0.02), (-half, -0.001)]
    _prism_uv(bm, O - m * 0.004, EZ, w_, m, outer + inner, 0.008)
    x0, x1 = -2.174, -1.803                                                   # рис. 497: лапы на 0,05 м ближе к правому борту (22.12.2026, было −2,124 / −1,753)
    for e in (-1, 1):                                                          # лапы (рис. 497: длина 0,37 вдоль x) и косынки с вогнутой кромкой по бокам трубы
        ze = {1: 2.180, -1: 1.863}[e]; zi = Z_RISE + e * 0.109
        _prism_xz(bm, _rr(x0, x1, min(ze, zi), max(ze, zi), 0.008), Y_PLATE, yf, [_circ(a_, b_, 0.0068, 16)[::-1] for a_, b_ in PLATE_BOLTS if (b_ > Z_RISE) == (e > 0)])
        zg = Z_RISE + (0.1085 if e > 0 else -0.1165)
        for xe, top in ((x0 + 0.010, 0.139), (x1 - 0.010, 0.139)):
            wt = top / w_.y; pt = O + w_ * wt; pb = O                            # вдоль листа седла, дальше вогнутая дуга к концу лапы
            arc = []
            for k in range(13):
                t = k / 12.0; c_ = Vector((pb.x + (pt.x - pb.x) * 0.15 + (0.045 if xe > pb.x else -0.045), yf + 0.022))      # точка притяжения дуги
                arc.append(((1 - t) ** 2 * pt.x + 2 * t * (1 - t) * c_[0] + t * t * xe, (1 - t) ** 2 * pt.y + 2 * t * (1 - t) * c_[1] + t * t * (yf + 0.008)))
            poly = [(pb.x, yf - 0.001)] + arc + [(xe, yf - 0.001)]
            _prism_uv(bm, Vector((0.0, 0.0, zg)), EX, EY, EZ, poly, 0.008)
    # заглушенный патрубок снизу горизонтального участка: стенка и дно 4 мм, верх — по середине стенки трубы
    xs, ys, rs = STUB; N = 32; Rm = (R1O + R1I) / 2
    rg = []
    for r_, y_ in ((rs, ys), (rs, None), (rs - 0.004, None), (rs - 0.004, ys + 0.004)):
        q = []
        for k in range(N):
            c_, s_ = r_ * math.cos(2 * math.pi * k / N), r_ * math.sin(2 * math.pi * k / N)
            q.append(bm.verts.new(_bl(Vector((xs + c_, (M3.y - math.sqrt(Rm ** 2 - s_ ** 2)) if y_ is None else y_, Z_RISE + s_)))))
        rg.append(q)
    for A, B in zip(rg[:-1], rg[1:]):
        for k in range(N):
            bm.faces.new((A[k], A[(k + 1) % N], B[(k + 1) % N], B[k]))
    bm.faces.new(rg[0][::-1]); bm.faces.new(rg[-1])
    out.append(F._obj(coll, M, "tube@561-02-8A332@%s" % G497, bm, "black", SS, True))
    for a_, b_ in PLATE_BOLTS:                                                 # болты 5 М12×30, шайбы 6 — в резьбу полки опоры
        out += bolt_w(coll, M, G497, "01010-61230", "01643-01232", 0.012, 0.030, Vector((a_, yf, b_)), EY, 0.0032, 0.026)
    ang = [math.degrees(math.acos(p.dot(q))) for p, q in ((Vector((-1, 0, 0)), (M2 - M1).normalized()), ((M2 - M1).normalized(), e1), (e1, e2))]
    print("ТРУБА 1: стыки %.1f° / %.1f° / %.1f°; верх трубы на краю прорези 81795 (x −1,592) y %.4f" % (
        ang[0], ang[1], ang[2], M1.y + (M1.x + 1.592) * (M2.y - M1.y) / (M1.x - M2.x) + R1O / (M2 - M1).normalized().dot(-EX)))
    return out


def vband(coll, M):
    """V-хомут 3 6502-12-1722: кольцо V-профиля на двух фланцах, стяжка Т-болтом с гайкой (фото komatsu.com)."""
    bm = bmesh.new()
    c = Vector((X_VB, YA, ZA))
    rev(bm, c - EX * 0.014, EX, [(R_VF - 0.0005, 0.0), (R_VF + 0.0055, 0.0), (R_VF + 0.010, 0.006), (R_VF + 0.010, 0.022), (R_VF + 0.0055, 0.028), (R_VF - 0.0005, 0.028),
                                 (R_VF + 0.0035, 0.022), (R_VF + 0.0035, 0.006)], 64)
    q = c + EZ * (R_VF + 0.0175)
    box(bm, q.x - 0.012, q.x + 0.012, q.y - 0.010, q.y + 0.010, q.z - 0.012, q.z + 0.006)
    FST.bolt(bm, q + EY * 0.016, -EY, 0.008, 0.040, conv=_bl)               # Т-болт — в составе хомута
    return [F._obj(coll, M, "vband@6502-12-1722@%s" % G497, bm, "steel", SS, True)]


def brackets(coll, M):
    """Кронштейн 10 561-02-81243 — плита ⟂ x с дугой под трубу на пластине тройника (болты 11, шайбы 12 / 13), передняя полка — к стойке поперечины рамы
    (FD.EXH_BR10, болты 14), задняя — на лист кронштейна 2 (болты 14 сзади). Кронштейн 2 561-02-81223 — лист ⟂ z с окном, правая отбортовка
    и полка на стенке правой боковой коробки (FD.EXH_BR2, болты 7), за коробкой два ушка (назначение НЕТ ДАННЫХ). Рис. 497."""
    out = []; T = T_BRK
    # ---- кронштейн 10
    xf, zf10, y10 = FD.EXH_BR10; xw, z7, y7 = FD.EXH_BR2
    z0, z1, yb, yt = 1.863, zf10, 2.786, 3.1235; ra = R1O + 0.008
    a0 = math.asin((3.010 - YA) / ra); a1 = math.pi + math.acos((ZA - 1.920) / ra)            # дуга: от передней стойки через верх к задней стойке
    arc = [(ZA + ra * math.cos(a0 + (a1 - a0) * k / 40), YA + ra * math.sin(a0 + (a1 - a0) * k / 40)) for k in range(41)]
    poly = [(z1, 3.010), (z1, yt - 0.012), (z1 - 0.012, yt), (z0, yt), (z0, yb), (1.920, yb)] + arc[::-1]
    bm = bmesh.new()
    _prism_uv(bm, Vector((X_PL, 0.0, 0.0)), EZ, EY, EX, poly, T, [_circ(a_, b_, 0.0068, 20)[::-1] for a_, b_ in PL11])
    _prism_uv(bm, Vector((0.0, 0.0, z1 - T)), EX, EY, EZ, _rr(X_PL + 0.001, X_PL + 0.060, 3.010, 3.110, 0.008), T, [_circ(xf, y_, 0.0068, 20)[::-1] for y_ in y10])
    x14, y14 = -0.380, (3.065, 2.831)                                          # болты 14 задней полки (рис. 497: x −0,376, y 3,068 / 2,835)
    _prism_uv(bm, Vector((0.0, 0.0, z0)), EX, EY, EZ, _rr(X_PL - 0.075, X_PL + 0.001, yb, yt, 0.008), T, [_circ(x14, y_, 0.0068, 20)[::-1] for y_ in y14])
    for y_ in y14:                                                             # приварные гайки М12 — ОЦЕНКА (болт 35 мм длиннее двух листов)
        FST.nut(bm, Vector((x14, y_, z0 + T)), EZ, 0.012, conv=_bl)
    out.append(F._obj(coll, M, "bracket@561-02-81243@%s" % G497, bm, "black", STEEL, True))
    for z_, y_ in PL11:                                                        # болты 11 М12×35 головками к левому борту: шайба 13 (Ø40), шайба 12, головка
        bmw = bmesh.new(); FST.ring_washer(bmw, Vector((X_PL + T, y_, z_)), EX, 0.0065, 0.020, 0.004, conv=_bl)
        out.append(F._obj(coll, M, "washer@561-02-8A270@%s" % G497, bmw, "zinc", STEEL, True))
        out += bolt_w(coll, M, G497, "01010-81235", "175-54-34170", 0.012, 0.035, Vector((X_PL + T + 0.004, y_, z_)), EX, 0.003, 0.026)
    for y_ in y10:                                                             # болты 14 сзади вперёд в резьбу стойки рамы
        out += bolt_w(coll, M, G497, "01010-61235", "01643-01232", 0.012, 0.035, Vector((xf, y_, z1 - T)), -EZ, 0.0032, 0.026)
    # ---- кронштейн 2
    bm = bmesh.new(); x1, y0, y1 = -0.331, 2.792, 3.103; zb = z0 - 0.066
    _prism_uv(bm, Vector((0.0, 0.0, z0 - T)), EX, EY, EZ, [(xw, y0), (x1, y0), (x1, y1), (xw, y1)], T,
              [_rr(-0.623, -0.394, 2.850, 3.050, 0.015)[::-1]] + [_circ(x14, y_, 0.0068, 20)[::-1] for y_ in y14])
    _prism_uv(bm, Vector((x1 - T, 0.0, 0.0)), EZ, EY, EX, [(z0 - 0.060, y0), (z0 - T + 0.0005, y0), (z0 - T + 0.0005, y1), (z0 - 0.060, y1)], T)
    _prism_uv(bm, Vector((xw, 0.0, 0.0)), EZ, EY, EX, [(zb, y0), (z0 - T + 0.0005, y0), (z0 - T + 0.0005, y1), (zb, y1)], T, [_circ(z7, y_, 0.0068, 20)[::-1] for y_ in y7])
    for ya_, yb_ in ((3.072, 3.122), (2.845, 2.897)):                          # ушки за задним краем коробки, к правому борту 0,085
        _prism_uv(bm, Vector((0.0, 0.0, zb)), EX, EY, EZ, _rr(xw - 0.085, xw + 0.001, ya_, yb_, 0.010), T, [_circ(xw - 0.070, (ya_ + yb_) / 2, 0.0068, 20)[::-1]])
    out.append(F._obj(coll, M, "bracket@561-02-81223@%s" % G497, bm, "black", STEEL, True))
    for y_ in y7:                                                              # болты 7 М12×40 изнутри машины в резьбу стенки коробки
        out += bolt_w(coll, M, G497, "01010-61240", "01643-01232", 0.012, 0.040, Vector((xw + T, y_, z7)), EX, 0.0032, 0.026)
    for y_ in y14:                                                             # болты 14 сквозь лист 2 в гайки задней полки 10
        out += bolt_w(coll, M, G497, "01010-61235", "01643-01232", 0.012, 0.035, Vector((x14, y_, z0 - T)), -EZ, 0.0032, 0.026)
    return out


G704 = "T3410-002001"
# отверстие Ø220 короба входа выхлопа на передней стенке кузова (hd785_body_build: cyl «ex_cutter» r 0,11 по нормали стенки через
# Wf(3,62, FW_OUT − 0,004); стенка FRONT_BOT (1,00; 2,60) → FRONT_RIM (1,94; 4,295), нормаль (z 0,8745, y −0,4850) вперёд-вниз)
# 22.12.2026 (вторая сверка, IMG_2652): размеры — триангуляция IMG_1584 × IMG_1619 (камеры c84 / c19, невязка 5…14 мм)
FWN = Vector((0.0, -0.4850, 0.8745))           # нормаль передней стенки кузова (вперёд-вниз), уклон стенки 0,5546
FWT = Vector((0.0, 0.8745, 0.4850))            # вдоль стенки вверх
U_ELB = 0.317                                  # угол колена от низа фланца по оси 45° (стр. 133: 0,314): точка (−2,429; 3,497; 2,020)
BOX_F = 0.190                                  # передняя грань короба — в 0,19 м перед линией лиц балок, параллельно стенке
BOX_Y = (3.453, 3.786)                         # низ и верх передней грани короба (высота по грани 0,38)
BOX_XI = -2.223                                # внутренняя грань короба: вид спереди стр. 133 — короб x −2,587…−2,223, ось трубы −2,40 (размер 345 от борта −2,747);
                                               # было −2,115 (труба стояла на x −2,273)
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
    на диск трубы 1 по оси 45°; кольцо 2 582-02-11210 в стакане; труба 3 561-02-81170 — сварное колено Ø244,5 из двух отрезков (к коробу — по
    нормали передней стенки, к фланцу — по оси 45°) с воротником на B 188 и хвостовиком Ø221 в стакане; пружины 4 581-02-31360 на шпильках;
    гайки 5. Короб 561-74-80100 на передней стенке кузова стоит наклонно, вдоль стенки: передняя грань параллельна стенке, верх и низ — по нормали.
    Было (22.12, утро): короб с вертикальным торцом и горизонтальным низом, колено — круглый гиб 90°, z 1,9545."""
    out = []
    d45 = Vector((-1.0, 1.0, 0.0)).normalized()
    Q0 = DISC.copy()                                                           # низ фланца 1 лежит на плоском диске трубы 1 (было: в воронке раструба, на 0,137 м дальше по оси 45°)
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
    n_ = [max(1, int(math.dist(po[k], po[(k + 1) % len(po)]) / 0.012)) for k in range(len(po))]     # прямые стороны — через 12 мм: край ложится по балкам кузова
    dens = lambda c: [(c[k][0] + (c[(k + 1) % len(c)][0] - c[k][0]) * j / n_[k], c[k][1] + (c[(k + 1) % len(c)][1] - c[k][1]) * j / n_[k]) for k in range(len(c)) for j in range(n_[k])]
    po, pi_ = dens(po), dens(pi_)
    dist = lambda q: _body_hit(fp(q), -FWN, BOX_F)
    d0 = [min(dist(a_), dist(b_)) for a_, b_ in zip(po, pi_)]                   # на уступах балок — по ближней поверхности (зазор закрывает шов)
    bm = bmesh.new(); D_o = [min(d0[k - 1], d0[k], d0[(k + 1) % len(d0)]) for k in range(len(d0))]; D_i = D_o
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
    lq = yp - 2.334                                                           # нижние углы стенки срезаны 10 × 20: иначе угол входит в крышку головки 8110 на 7 мм (ОЦЕНКА)
    pq_ = [(-0.0575, 0.0175), (0.0575, 0.0175), (0.0575, lq - 0.020), (0.0475, lq), (-0.0475, lq), (-0.0575, lq - 0.020)]
    bent_L(bm, Vector((o.x, yp, zq)), EX, -EZ, -EY, 0.115, 0.050, lq, T_BR, 0.009, poly_q=pq_,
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
    hq = [(Vector((xq, y_, z_)), 'c', 0.0055) for y_ in (2.340, 2.366) for z_ in (zl - 0.035, zl + 0.035)]
    bm = bmesh.new()
    bent_L(bm, Vector((xq, yp, zl)), EZ, -EX, -EY, 0.115, xq - (o.x - 0.025), yp - 2.3305, T_BR, 0.009,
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
    """Группа J3510-001001B. Патрубки турбин и их опоры (A1650-003001) стоят в двигателе — hd785_eng_outlets; connectors() и supports()
    этого модуля — прежние версии, не вызываются (23.12.2026)."""
    out = elbows_bellows(coll, M)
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
