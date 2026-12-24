"""Komatsu HD785-7 — общие детали электрооборудования (22.12.2026): провода и кабели (жила + изоляция), наконечники, колпачки, хомуты 04434,
втулки 08037, разъёмы DT, приварные бобышки и гайки. Используется модулями hd785_el_*.py.

Оси машины: x — влево (+), y — вверх, z — вперёд; перевод в Blender — hd785_frame._bl.
Строение провода: жила (медь, коэффициент заполнения скрутки 0,75) и изоляция с настоящим каналом — разными объектами под одним номером.
Замкнутость: тела вращения закрыты на оси веером (без «иглы» r 0,1 мм, ошибка 21.12.2026 у ступицы).
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_ext_lib as X  # noqa: E402
import hd785_fastener as FST  # noqa: E402
from hd785_frame import _bl  # noqa: E402

V = Vector
EX, EY, EZ = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
COPPER, LEAD, PP, ACID, PVC = 8900.0 * 0.75, 9200.0, 950.0, 1280.0, 1400.0
COL = {  # имя: (цвет линейный, шероховатость, металличность)
    "el_copper": ((0.55, 0.22, 0.09), 0.35, 0.9), "el_tin": ((0.62, 0.62, 0.60), 0.35, 0.85), "el_lead": ((0.22, 0.23, 0.25), 0.55, 0.6),
    "el_plate_pos": ((0.13, 0.055, 0.030), 0.85, 0.0), "el_plate_neg": ((0.27, 0.28, 0.30), 0.75, 0.1), "el_sep": ((0.62, 0.60, 0.52), 0.8, 0.0),
    "el_case": ((0.022, 0.022, 0.024), 0.45, 0.0), "el_lid": ((0.030, 0.030, 0.033), 0.40, 0.0), "el_acid": ((0.40, 0.47, 0.44), 0.05, 0.0),
    "el_red": ((0.50, 0.018, 0.012), 0.55, 0.0), "el_blk": ((0.014, 0.014, 0.015), 0.60, 0.0), "el_grey": ((0.12, 0.125, 0.13), 0.55, 0.0),
    "el_green": ((0.03, 0.42, 0.14), 0.45, 0.0), "el_blue": ((0.15, 0.45, 0.62), 0.45, 0.0), "el_brass": ((0.62, 0.43, 0.13), 0.35, 0.85),
    "el_zincy": ((0.50, 0.47, 0.36), 0.38, 0.75), "el_zincw": ((0.50, 0.53, 0.55), 0.28, 0.85), "el_alu": ((0.50, 0.51, 0.52), 0.42, 0.85),
    "el_lam": ((0.20, 0.20, 0.21), 0.45, 0.8), "el_enamel": ((0.36, 0.11, 0.035), 0.30, 0.5), "el_carbon": ((0.05, 0.05, 0.055), 0.6, 0.2),
    "el_steel": ((0.38, 0.39, 0.40), 0.30, 0.9), "el_foam": ((0.055, 0.055, 0.060), 0.95, 0.0), "el_gunmetal": ((0.055, 0.058, 0.062), 0.45, 0.4),
}


def mats(M):
    X.mats(M)
    for n, (c, r, m) in COL.items():
        if n in M:
            continue
        mt = bpy.data.materials.get(n)
        if mt is None:
            mt = bpy.data.materials.new(n); mt.use_nodes = True; p = mt.node_tree.nodes["Principled BSDF"]
            p.inputs["Base Color"].default_value = (*c, 1.0); p.inputs["Roughness"].default_value = r; p.inputs["Metallic"].default_value = m
        M[n] = mt
    return M


def obj(coll, M, tag, pn, fig, bm, mat, rho=X.STEEL, smooth=32.0):
    """Объект детали: нормали каждой отдельной оболочки — наружу (recalc_face_normals выворачивает часть листов с отверстиями), масса — по сумме оболочек."""
    outward(bm); o = X.obj(coll, M, tag, pn, fig, bm, mat, rho, smooth); b = bmesh.new(); b.from_mesh(o.data)
    if outward(b, False):
        b.to_mesh(o.data)
    o["mass"] = float(b.calc_volume(signed=True) * rho); b.free(); return o


def outward(bm, recalc=True):
    """Развернуть наружу оболочки с отрицательным объёмом; возвращает число развёрнутых."""
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    seen = set(); n = 0; bm.faces.ensure_lookup_table()
    for f0 in bm.faces:
        if f0 in seen:
            continue
        st = [f0]; isl = []; seen.add(f0)
        while st:
            f = st.pop(); isl.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in seen:
                        seen.add(g); st.append(g)
        o = isl[0].verts[0].co; vol = 0.0
        for f in isl:
            v = [q.co - o for q in f.verts]
            for i in range(1, len(v) - 1):
                vol += v[0].dot(v[i].cross(v[i + 1]))
        if vol < 0:
            bmesh.ops.reverse_faces(bm, faces=isl); n += 1
    return n


def new():
    return bmesh.new()


# ------------------------------------------------------------------ тела
def basis(a, ref=None):
    """Два орта, перпендикулярных оси a (правая тройка u, v, a)."""
    a = V(a).normalized()
    if ref is None or abs(V(ref).normalized().dot(a)) > 0.99:
        ref = EY if abs(a.y) < 0.9 else EX
    u = V(ref) - a * V(ref).dot(a); u.normalize(); return u, a.cross(u)


def turn(bm, p, a, prof, seg=32, ref=None, sect=None):
    """Тело вращения: prof [(r, t)] — ломаная от оси к оси (r 0 на концах — веер) или замкнутое кольцо (r > 0 везде). sect(θ) — множитель радиуса."""
    p, a = V(p), V(a).normalized(); u, v = basis(a, ref); th = [2 * math.pi * k / seg for k in range(seg)]; rg = []
    for r, t in prof:
        if r < 1e-7:
            rg.append([bm.verts.new(_bl(p + a * t))])
        else:
            rg.append([bm.verts.new(_bl(p + a * t + (u * math.cos(q) + v * math.sin(q)) * (r * (sect(q) if sect else 1.0)))) for q in th])
    ring = prof[0][0] > 1e-7
    for i in range(len(rg) if ring else len(rg) - 1):
        A, B = rg[i], rg[(i + 1) % len(rg)]
        for k in range(seg):
            l = (k + 1) % seg
            if len(A) == 1 and len(B) == 1:
                continue
            f = (A[0], B[l], B[k]) if len(A) == 1 else (A[k], A[l], B[0]) if len(B) == 1 else (A[k], A[l], B[l], B[k])
            bm.faces.new(f)


def cyl(bm, p, a, r, L, seg=24, c=0.0):
    """Цилиндр с фасками c."""
    turn(bm, p, a, [(0, 0), (r - c, 0)] + ([(r, c), (r, L - c)] if c else []) + [(r - c, L), (0, L)] if c else [(0, 0), (r, 0), (r, L), (0, L)], seg)


def pipe(bm, p, a, ro, ri, L, seg=24, c=0.0):
    """Втулка: наружный и внутренний радиус, длина, фаски c."""
    turn(bm, p, a, [(ri, 0.0), (ro - c, 0.0), (ro, c), (ro, L - c), (ro - c, L), (ri, L)] if c else [(ri, 0.0), (ro, 0.0), (ro, L), (ri, L)], seg)


def box(bm, c, ex, ey, ez, lx, ly, lz, r=0.0, n=3):
    """Брусок с центром c; r — скругление рёбер вдоль ez (контур) и кромок торцов."""
    ex, ey, ez = V(ex), V(ey), V(ez); o = V(c) - ez * (lz / 2)
    if r <= 0:
        X.boxv(bm, V(c) - ex * (lx / 2) - ey * (ly / 2) - ez * (lz / 2), ex, ey, ez, lx, ly, lz); return
    X.plate(bm, o, ex, ey, ez, X.rpoly(X.rect(-lx / 2, -ly / 2, lx / 2, ly / 2), r, n), lz, r=min(r * 0.5, 0.3 * lz))


# ------------------------------------------------------------------ трассы
def fillet(pts, R, n=7):
    """Ломаная с дугами радиуса R (или списком радиусов) в вершинах."""
    P = [V(p) for p in pts]; out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]; r = R[i - 1] if isinstance(R, (list, tuple)) else R
        d1, d2 = (a - b), (c - b); l1, l2 = d1.length, d2.length; d1.normalize(); d2.normalize(); w = d1.angle(d2)
        if abs(math.pi - w) < 1e-3:
            out.append(b); continue
        t = min(r / math.tan(w / 2), 0.49 * l1, 0.49 * l2); r = t * math.tan(w / 2); cc = b + (d1 + d2).normalized() * (r / math.sin(w / 2))
        e1 = (b + d1 * t - cc) / r; e2 = b + d2 * t - cc; e2 = (e2 - e1 * e2.dot(e1)).normalized(); k = max(3, int(math.ceil(n * (math.pi - w) / (math.pi / 2))))
        out += [cc + (e1 * math.cos((math.pi - w) * j / k) + e2 * math.sin((math.pi - w) * j / k)) * r for j in range(k + 1)]
    return thin(out + [P[-1]])


def thin(P, d=1e-5):
    q = [P[0]]
    for p in P[1:]:
        if (p - q[-1]).length > d:
            q.append(p)
    return q


def spline(pts, t0=None, t1=None, n=10, k=0.36):
    """Гладкая кривая через точки (Эрмит, касательные по хордам) — упругий кабель между точками закрепления; t0, t1 — касательные в заделке."""
    P = [V(p) for p in pts]; m = len(P); T = []
    for i in range(m):
        if i == 0:
            d = V(t0).normalized() if t0 is not None else (P[1] - P[0]).normalized()
        elif i == m - 1:
            d = V(t1).normalized() if t1 is not None else (P[-1] - P[-2]).normalized()
        else:
            a, b = P[i] - P[i - 1], P[i + 1] - P[i]; d = (a.normalized() * b.length + b.normalized() * a.length).normalized()
        T.append(d)
    out = [P[0]]
    for i in range(m - 1):
        L = (P[i + 1] - P[i]).length; b0, b1 = P[i] + T[i] * (k * L), P[i + 1] - T[i + 1] * (k * L)
        for j in range(1, n + 1):
            s = j / n; out.append(P[i] * (1 - s) ** 3 + b0 * (3 * s * (1 - s) ** 2) + b1 * (3 * s * s * (1 - s)) + P[i + 1] * s ** 3)
    return thin(out)


def thru(c, t, h=0.018):
    """Прямой участок кабеля в хомуте: две точки по сторонам центра c вдоль t."""
    t = V(t).normalized(); return [V(c) - t * h, V(c) + t * h]


def length(P):
    return sum((b - a).length for a, b in zip(P, P[1:]))


def min_radius(P):
    """Наименьший радиус изгиба ломаной-кривой (по трём соседним точкам)."""
    r = 1e9
    for a, b, c in zip(P, P[1:], P[2:]):
        x, y, z = (b - a).length, (c - b).length, (c - a).length; s = (b - a).cross(c - a).length
        if s > 1e-12:
            r = min(r, x * y * z / (2 * s))
    return r


def sweep(bm, P, ro, ri=0.0, seg=14, prof=None):
    """Труба вдоль кривой P без скручивания; ri > 0 — канал; prof(s) — множитель наружного радиуса по длине (гофра)."""
    P = [V(p) for p in P]; n = len(P); T = [(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized() for i in range(n)]
    u, _ = basis(T[0]); RO, RI = [], []; s = 0.0; th = [2 * math.pi * k / seg for k in range(seg)]
    for i in range(n):
        if i:
            ax = T[i - 1].cross(T[i]); s += (P[i] - P[i - 1]).length
            if ax.length > 1e-9:
                u = Matrix.Rotation(T[i - 1].angle(T[i]), 3, ax.normalized()) @ u
            u = (u - T[i] * u.dot(T[i])).normalized()
        v = T[i].cross(u); k = prof(s) if prof else 1.0
        RO.append([bm.verts.new(_bl(P[i] + (u * math.cos(q) + v * math.sin(q)) * ro * k)) for q in th])
        if ri > 0:
            RI.append([bm.verts.new(_bl(P[i] + (u * math.cos(q) + v * math.sin(q)) * ri)) for q in th])
    for i in range(n - 1):
        for k in range(seg):
            l = (k + 1) % seg; bm.faces.new((RO[i][k], RO[i][l], RO[i + 1][l], RO[i + 1][k]))
            if ri > 0:
                bm.faces.new((RI[i][l], RI[i][k], RI[i + 1][k], RI[i + 1][l]))
    for e, fl in ((0, True), (-1, False)):
        if ri > 0:
            for k in range(seg):
                l = (k + 1) % seg; f = (RO[e][l], RO[e][k], RI[e][k], RI[e][l]); bm.faces.new(f if fl else f[::-1])
        else:
            bm.faces.new(RO[e][::-1] if fl else RO[e])


def resample(P, d):
    """Точки кривой с шагом не больше d."""
    out = [P[0]]
    for a, b in zip(P, P[1:]):
        k = max(1, int(math.ceil((b - a).length / d))); out += [a + (b - a) * (j / k) for j in range(1, k + 1)]
    return out


def cut_ends(P, a, b):
    """Укоротить кривую на a в начале и b в конце."""
    def trim(Q, d):
        Q = list(Q)
        while d > 1e-9 and len(Q) > 2:
            L = (Q[1] - Q[0]).length
            if L > d:
                Q[0] = Q[0] + (Q[1] - Q[0]) * (d / L); break
            d -= L; Q.pop(0)
        return Q
    return trim(trim(P, a)[::-1], b)[::-1]


# ------------------------------------------------------------------ наконечники, кабели
AWG = {100: (0.0150, 0.0205), 60: (0.0115, 0.0165), 30: (0.0082, 0.0118), 20: (0.0066, 0.0098), 15: (0.0057, 0.0088), 5: (0.0032, 0.0052), 2: (0.0021, 0.0034), 1.25: (0.0016, 0.0027)}
# сечение, мм² → (Ø жилы, Ø по изоляции), м — JIS C 3406 (AV): 100 → 14,5…15 / 20,5; 60 → 11,3 / 16,5; 30 → 8,3 / 11,8; 20 → 6,6 / 9,8; 15 → 5,7 / 8,8; 5 → 3,1 / 5,2


def lug(coll, M, fig, pn, p, n, d, hole, sq, t=0.0, tag="cable_lug"):
    """Наконечник кольцевой: p — центр отверстия на опорной плоскости, n — вверх от неё, d — к кабелю. Возвращает (объект, точка входа жилы, касательная)."""
    dc, di = AWG[sq]; n = V(n).normalized(); d = V(d); d = (d - n * d.dot(n)).normalized(); e = n.cross(d); t = t or max(0.0012, 0.16 * dc)
    w = max(hole * 1.05 + 0.006, dc * 1.35); rb = dc / 2 + 0.0002; ro = rb + t * 0.9; Lp = w / 2 + 0.002; Lb = max(0.010, 1.6 * dc); bm = new()
    X.plate(bm, V(p), d, e, n, X.rpoly([(-w / 2, -w / 2), (w * 0.18, -w / 2), (w * 0.50, -0.30 * dc), (Lp + 0.004, -0.30 * dc), (Lp + 0.004, 0.30 * dc), (w * 0.50, 0.30 * dc), (w * 0.18, w / 2), (-w / 2, w / 2)], [w * 0.36, 0.001, 0.001, 0.0005, 0.0005, 0.001, 0.001, w * 0.36], 6), t, [X.circ(0, 0, hole / 2 + 0.0004, 20)], r=0.0004)
    q = V(p) + d * (Lp + 0.0005) + n * ro; turn(bm, q, d, [(0, 0), (ro, 0), (ro, Lb), (rb, Lb), (rb, 0.0035), (0, 0.0035)], 20)
    o = obj(coll, M, tag, pn, fig, bm, "el_tin", 8600.0)
    return o, q + d * 0.004, d, Lb - 0.004


def cable(coll, M, fig, pn, sq, via, a, b, color="el_blk", t0=None, t1=None, k=0.36, tag="cable", n=10):
    """Кабель с двумя наконечниками. a, b = (точка отверстия, нормаль, направление к кабелю, Ø отверстия); via — точки закрепления между ними."""
    out = []; dc, di = AWG[sq]; ends = []
    for q in (a, b):
        o, p, d, L = lug(coll, M, fig, pn, q[0], q[1], q[2], q[3], sq); ends.append((p, d, L)); out.append(o)
    (p0, d0, L0), (p1, d1, L1) = ends; pts = [p0 + d0 * (L0 + 0.004)] + [V(q) for q in via] + [p1 + d1 * (L1 + 0.004)]
    C = spline(pts, d0, -d1, n, k); core = thin([p0] + C + [p1])
    bm = new(); sweep(bm, core, dc / 2, 0.0, 12); out.append(obj(coll, M, tag + "_core", pn, fig, bm, "el_copper", COPPER))
    bm = new(); sweep(bm, C, di / 2, dc / 2 + 0.0002, 14); o = obj(coll, M, tag + "_sheath", pn, fig, bm, color, PVC); o["section_mm2"] = sq; o["len_m"] = round(length(core), 3); o["min_r_m"] = round(min_radius(C), 3); out.append(o)
    return out


def lug_off(sq):
    """Высота оси кабеля над опорной плоскостью наконечника и наружный радиус ствола."""
    dc = AWG[sq][0]; return dc / 2 + 0.0002 + 0.9 * max(0.0012, 0.16 * dc)


def boot(coll, M, fig, pn, p, n, d, r, h, sq, L, color="el_red", tag="terminal_cap", wall=0.0016, z0=0.0002, d2=None, up=0.0):
    """Резиновый колпачок клеммы: стакан r × h над болтом (p — центр наконечника, n — вверх) с окном под ствол наконечника и патрубком по кабелю сечения sq.
    d2 — направление второго кабеля на той же клемме (второе окно), up — подъём верхнего наконечника стопки."""
    p, n, d = V(p), V(n).normalized(), V(d); d = (d - n * d.dot(n)).normalized(); e = n.cross(d); bm = new(); off = lug_off(sq); rt = max(AWG[sq][1] / 2, math.hypot(off, 0.30 * AWG[sq][0])) + 0.0003 + wall; zb = min(off + rt + up, h - 0.45 * r)
    ph = math.asin(min(0.97, rt / r)); N = 26; arcs = [(ph, 2 * math.pi - ph)]
    if d2 is not None:
        q = math.atan2(V(d2).dot(e), V(d2).dot(d)) % (2 * math.pi); arcs = [(ph, q - ph), (q + ph, 2 * math.pi - ph)]
    for t0, t1 in arcs:
        if t1 - t0 < 0.15:
            continue
        an = [t0 + (t1 - t0) * k / N for k in range(N + 1)]; pol = [(r * math.cos(t), r * math.sin(t)) for t in an] + [((r - wall) * math.cos(t), (r - wall) * math.sin(t)) for t in an[::-1]]
        X.plate(bm, p + n * z0, d, e, n, pol, zb - z0 + 0.0002, r=0.0)
    turn(bm, p + n * zb, n, [(r - wall, 0), (r, 0), (r, h - zb - 0.35 * r), (r * 0.82, h - zb - 0.10 * r), (r * 0.45, h - zb), (0, h - zb + 0.0005), (0, h - zb - wall), (r * 0.40, h - zb - wall), (r * 0.72, h - zb - 0.10 * r - wall), (r - wall, h - zb - 0.42 * r)], 26)
    q = p + n * (off + up); x0 = max(r * math.cos(ph) - 0.0006, 0.68 * lug_off(sq) + 0.0058); pipe(bm, q + d * x0, d, rt, rt - wall, r - x0 + L, 22, 0.0004)
    return obj(coll, M, tag, pn, fig, bm, color, 1150.0)


# ------------------------------------------------------------------ хомуты, ленты, втулки
TCL = 0.0012


def clip_c(p, n, t, r, side=1, g=0.0):
    """Центр кабеля в хомуте 04434: p — отверстие лапки на плоскости (нормаль n), t — вдоль кабеля, r — радиус петли, side — сторона петли."""
    n, t = V(n).normalized(), V(t).normalized(); e = n.cross(t).normalized() * side
    return V(p) + e * (r + TCL + 0.0112 + g) + n * (r + TCL)


def clip(coll, M, fig, pn, p, n, t, r, side=1, bolt=("01010-81016", "01643-31032"), d=0.010, L=0.016, w=0.0, mat="ext_zinc", lining=True, g=0.0):
    """Хомут 04434 (лента с резиновой обкладкой) с болтом: лапка на плоскости p, петля вокруг кабеля; возвращает (объекты, центр кабеля)."""
    n, t = V(n).normalized(), V(t).normalized(); e = n.cross(t).normalized() * side; w = w or (0.016 if d > 0.009 else 0.012); c = clip_c(p, n, t, r, side, g); ts = TCL; out = []; bm = new()
    lt = r + ts + 0.0112 + g
    x = math.sqrt(2 * r * ts - ts * ts)                                   # верхний слой лапки кончается у петли
    for z0, l1 in ((0.0, lt), (ts - 0.0001, lt - x - 0.0003)):
        X.plate(bm, V(p) + n * z0, t, -e, n, X.rpoly(X.rect(-w / 2, -l1, w / 2, 0.0095), [0.0004, 0.0004, 0.004, 0.004], 4), ts, [X.circ(0, 0, d / 2 + 0.0005, 16)], r=0.0002)
    N = 28; a0 = -math.pi / 2; pts = []
    for ro, rev in ((r + ts, False), (r, True)):
        L_ = [(ro * math.cos(a0 + 2 * math.pi * k / N), ro * math.sin(a0 + 2 * math.pi * k / N)) for k in range(N)]; pts.append(L_)
    X.plate(bm, c - t * (w / 2), e, n, t, pts[0], w, [pts[1]], r=0.0)
    out.append(obj(coll, M, "clip", pn, fig, bm, mat))
    if bolt:
        out += X.bolt(coll, M, fig, bolt[0], bolt[1], d, L, V(p) + n * (2 * ts), n, 0.0016 if d < 0.009 else 0.002)
    return out, c


def cushion(coll, M, fig, pn, c, t, ro, ri, w=0.018):
    """Изолятор кабеля в хомуте (резиновая втулка с буртиками, 566-06-41290)."""
    bm = new(); t = V(t).normalized(); L = w + 0.008
    turn(bm, V(c) - t * (L / 2), t, [(ri, 0), (ro + 0.003, 0), (ro + 0.003, 0.004), (ro, 0.004), (ro, L - 0.004), (ro + 0.003, L - 0.004), (ro + 0.003, L), (ri, L)], 24)
    return obj(coll, M, "insulator", pn, fig, bm, "ext_rubber", 1150.0)


def band(coll, M, fig, pn, c, t, r, up=EY, tag="band"):
    """Кабельная стяжка 08034 вокруг пучка радиуса r."""
    t = V(t).normalized(); u, v = basis(t, up); w = 0.0048; bm = new(); N = 24
    X.plate(bm, V(c) - t * (w / 2), u, v, t, X.circ(0, 0, r + 0.0012, N), w, [X.circ(0, 0, r, N)], r=0.0003)
    box(bm, V(c) + u * (r + 0.0032), v, t, u, 0.0075, 0.0070, 0.0050, 0.0012); box(bm, V(c) + u * (r + 0.0085), v, t, u, 0.0011, 0.0046, 0.0070)
    return obj(coll, M, tag, pn, fig, bm, "el_blk", 1100.0)


def grommet(coll, M, fig, pn, p, a, rh, t, ri, tag="grommet"):
    """Резиновая втулка 08037 в отверстии листа: rh — радиус отверстия, t — толщина листа, ri — проход."""
    bm = new(); f = 0.0022; ro = rh + 0.005
    turn(bm, V(p), a, [(ri, -f), (ro - 0.0012, -f), (ro, -f + 0.0012), (ro, -0.0001), (rh - 0.0002, -0.0001), (rh - 0.0002, t + 0.0001), (ro, t + 0.0001), (ro, t + f - 0.0012), (ro - 0.0012, t + f), (ri, t + f)], 28)
    return obj(coll, M, tag, pn, fig, bm, "ext_rubber", 1150.0)


def boss(bm, p, a, L, ro, d, seg=20, depth=None):
    """Приварная бобышка: от p вдоль a длиной L, наружный радиус ro, резьбовое отверстие номинала d (по наружному Ø резьбы)."""
    rb = d / 2 + 0.00015
    if depth is None or depth >= L:
        pipe(bm, p, a, ro, rb, L, seg, 0.0006)
    else:
        turn(bm, p, a, [(0, 0), (ro, 0), (ro, L - 0.0006), (ro - 0.0006, L), (rb, L), (rb, L - depth), (0, L - depth)], seg)


# ------------------------------------------------------------------ жгуты, разъёмы
def harness(coll, M, fig, pn, P, r, tag="harness", color="el_blk", pitch=0.0030, wires=None, seg=12):
    """Жгут в гофрированной трубке: гофра (наружный r, впадина r − 0,8 мм, канал) и пучок проводов внутри."""
    P = [V(p) for p in P]; out = []; bm = new(); Q = resample(P, pitch / 2); n = [0]
    m = len(Q); alt = iter(range(10 ** 9))
    def pr(s):
        i = next(alt); return 1.0 if i % 2 else 1.0 - 0.0008 / r
    sweep(bm, Q, r, r - 0.0014, seg, pr); o = obj(coll, M, tag + "_conduit", pn, fig, bm, color, 950.0, 20.0); o["len_m"] = round(length(P), 3); o["min_r_m"] = round(min_radius(P), 3); out.append(o)
    bm = new(); sweep(bm, P, (r - 0.0014) * 0.86, 0.0, 10); out.append(obj(coll, M, tag + "_wires", pn, fig, bm, "el_grey", 3300.0))
    return out


def connector(coll, M, fig, pn, p, a, up, n=2, male=True, color="el_grey", tag="connector"):
    """Разъём Deutsch DT (DT06 — колодка с защёлкой, DT04 — вилка): p — плоскость ввода проводов, a — к ответной части; n — число контактов.
    Размеры — чертежи TE/Deutsch: DT06-2S 17 × 15 × 33 мм, шаг контактов 4,75 мм; остальные — по числу пар (ОЦЕНКА ±2 мм)."""
    a, up = V(a).normalized(), V(up); up = (up - a * up.dot(a)).normalized(); e = up.cross(a); rows = 1 if n == 2 else 2; cols = n if rows == 1 else (n + 1) // 2
    w = 0.0075 + 0.0051 * cols + (0.004 if rows == 1 else 0.0); h = 0.0125 if rows == 1 else 0.0195; bm = new(); p = V(p)
    X.plate(bm, p, e, up, a, X.rpoly(X.rect(-w / 2, -h / 2, w / 2, h / 2), 0.003, 4), 0.021, r=0.0012)
    X.plate(bm, p + a * 0.0208, e, up, a, X.rpoly(X.rect(-w / 2 - 0.0012, -h / 2 - 0.0012, w / 2 + 0.0012, h / 2 + 0.0012), 0.003, 4), 0.0165, r=0.001)
    if male:
        box(bm, p + up * (h / 2 + 0.0022) + a * 0.022, e, up, a, 0.0065, 0.0022, 0.026, 0.0008); box(bm, p + up * (h / 2 + 0.0008) + a * 0.012, e, up, a, 0.0065, 0.0030, 0.005)
    o = obj(coll, M, tag, pn, fig, bm, color, 1250.0); bm = new()
    for i in range(cols):
        for j in range(rows):
            q = p + e * ((i - (cols - 1) / 2) * 0.0051) + up * ((j - (rows - 1) / 2) * 0.0068); turn(bm, q - a * 0.003, a, [(0, 0), (0.0021, 0), (0.0024, 0.0008), (0.0021, 0.0016), (0.0024, 0.0024), (0.0021, 0.0032), (0, 0.0032)], 10)
    s = obj(coll, M, tag + "_seal", pn, fig, bm, "el_red", 1200.0)
    return [o, s], p + a * 0.0375


def dt_clip(coll, M, fig, pn, p, n, t, hole=0.0105, w=0.0130, L=0.036, tag="connector_clip", step=0.0):
    """Пластина-держатель разъёма DT 08193: лапка с отверстием (p — центр, n — от опоры), язык вдоль t заходит в паз корпуса разъёма, на конце — усы."""
    n, t = V(n).normalized(), V(t).normalized(); e = n.cross(t); bm = new(); k = hole / 2 + 0.0055
    if step:                                               # держатель со ступенью: лапка на полке, язык с разъёмом выше головки болта
        h = 0.0015; p = V(p); X.plate(bm, p, t, e, n, X.rpoly([(-k, -k), (k, -k), (k, k), (-k, k)], 0.002, 4), h, [X.circ(0, 0, hole / 2, 24)], r=0.0003); b2 = new()
        X.plate(b2, p + e * (w / 2), t, n, -e, X.rpoly([(k - 0.0020, 0.0001), (k + 0.0012, 0.0001), (k + 0.0072, step), (k + L, step), (k + L, step + h), (k + 0.0064, step + h), (k + 0.0004, h - 0.0001), (k - 0.0020, h - 0.0001)], [0.0001, 0.002, 0.002, 0.0002, 0.0002, 0.003, 0.0012, 0.0001], 4), w, r=0.0)
        X.boolean(bm, b2, 'UNION'); p = p + n * step
    else:
        X.plate(bm, V(p), t, e, n, X.rpoly([(-k, -k), (k, -k), (k + 0.003, -w / 2), (k + L, -w / 2), (k + L, w / 2), (k + 0.003, w / 2), (k, k), (-k, k)], [0.003, 0.002, 0.001, 0.002, 0.002, 0.001, 0.002, 0.003], 4), 0.0010, [X.circ(0, 0, hole / 2 + 0.0003, 24)], r=0.0002)
    for s in (-1, 1):
        X.plate(bm, V(p) + t * (k + L - 0.010) + e * (s * (w / 2 - 0.0009)) + n * 0.0009, t, n, e * s, X.rpoly([(0, 0), (0.0070, 0), (0.0055, 0.0016), (0.0010, 0.0016)], 0.0003, 2), 0.0008, r=0.0)
    return obj(coll, M, tag, pn, fig, bm, "el_zincw")


def ring_term(coll, M, fig, pn, p, n, d, hole, tag="ring_terminal"):
    """Кольцевая клемма тонкого провода (1,25…2 мм²): возвращает объект и точку выхода провода."""
    n = V(n).normalized(); d = V(d); d = (d - n * d.dot(n)).normalized(); e = n.cross(d); w = hole + 0.0045; bm = new()
    X.plate(bm, V(p), d, e, n, X.rpoly([(-w / 2, -w / 2), (w / 2 + 0.003, -w / 2 + 0.0012), (w / 2 + 0.003, w / 2 - 0.0012), (-w / 2, w / 2)], [w * 0.36, 0.0005, 0.0005, w * 0.36], 5), 0.0008, [X.circ(0, 0, hole / 2 + 0.0002, 16)], r=0.0002)
    q = V(p) + d * (w / 2 + 0.0022) + n * 0.0021; pipe(bm, q, d, 0.0021, 0.0012, 0.007, 12); return obj(coll, M, tag, pn, fig, bm, "el_tin", 8600.0), q + d * 0.006, d


def wire(coll, M, fig, pn, P, sq=1.25, color="el_blk", tag="wire"):
    """Одиночный провод: жила и изоляция."""
    dc, di = AWG[sq]; bm = new(); sweep(bm, P, di / 2, dc / 2 + 0.00005, 8); a = obj(coll, M, tag, pn, fig, bm, color, PVC); bm = new(); sweep(bm, P, dc / 2, 0.0, 8)
    a["section_mm2"] = sq; a["len_m"] = round(length([V(p) for p in P]), 3); return [a, obj(coll, M, tag + "_core", pn, fig, bm, "el_copper", COPPER)]


def bolt(coll, M, fig, bpn, wpn, d, L, p, a, wt=None):
    return X.bolt(coll, M, fig, bpn, wpn, d, L, V(p), V(a), wt or (0.0012 if d < 0.007 else 0.0016 if d < 0.009 else 0.002 if d < 0.011 else 0.0025))


def spring(bm, p, a, R, rw, L, turns, n=16, seg=8):
    """Винтовая пружина с поджатыми торцами."""
    a = V(a).normalized(); u, v = basis(a); N = int(turns * n); P = []
    for i in range(N + 1):
        s = i / N; q = 2 * math.pi * turns * s; e = 1.0 / turns; k = 0.0 if s < e else 1.0 if s > 1 - e else (s - e) / (1 - 2 * e)
        P.append(V(p) + a * (rw + (L - 2 * rw) * k + (0.0)) + (u * math.cos(q) + v * math.sin(q)) * R)
    sweep(bm, P, rw, 0.0, seg)


def bearing(coll, M, fig, pn, p, a, bore, od, B, nb=8, tag="bearing", seal=False):
    """Радиальный шарикоподшипник: кольца с дорожками, шарики, сепаратор (и защитные шайбы) — отдельными объектами. p — торец, a — вдоль оси."""
    p, a = V(p), V(a).normalized(); u, v = basis(a); ri, ro = bore / 2, od / 2; rm = (ri + ro) / 2; rb = 0.30 * (ro - ri); g = 0.0001; out = []; sh = 0.42 * rb; seg = 40
    arc = lambda c, s, hw, k=6: [(c + s * math.sqrt(max(0.0, (rb + g) ** 2 - t * t)), B / 2 + t) for t in [hw * (2 * j / k - 1) for j in range(k + 1)]]
    hw = math.sqrt((rb + g) ** 2 - (rb + g - sh) ** 2); r1 = rm - (rb + g) + sh; r2 = rm + (rb + g) - sh; bm = new(); c = 0.0006
    turn(bm, p, a, [(ri, c), (ri + c, 0), (r1, 0)] + arc(rm, -1, hw) + [(r1, B), (ri + c, B), (ri, B - c)], seg); out.append(obj(coll, M, tag + "_inner", pn, fig, bm, "el_steel")); bm = new()
    turn(bm, p, a, [(ro, c), (ro - c, 0), (r2, 0)] + arc(rm, 1, hw) + [(r2, B), (ro - c, B), (ro, B - c)], seg); out.append(obj(coll, M, tag + "_outer", pn, fig, bm, "el_steel")); bm = new()
    for k in range(nb):
        q = 2 * math.pi * k / nb; c0 = p + a * (B / 2) + (u * math.cos(q) + v * math.sin(q)) * rm; turn(bm, c0 - a * rb, a, [(rb * math.sin(math.pi * j / 8), rb * (1 - math.cos(math.pi * j / 8))) for j in range(9)], 14)
    out.append(obj(coll, M, tag + "_balls", pn, fig, bm, "el_steel")); bm = new()
    for s in (0, 1):                                                     # сепаратор: два штампованных кольца у шариков
        turn(bm, p + a * (B / 2 + (rb + 0.0001 if s else -rb - 0.0007)), a, [(rm - 0.28 * rb, 0), (rm + 0.28 * rb, 0), (rm + 0.28 * rb, 0.0006), (rm - 0.28 * rb, 0.0006)], seg)
    if (B / 2) > rb + 0.0008:
        out.append(obj(coll, M, tag + "_cage", pn, fig, bm, "el_brass", 7850.0))
    else:
        bm.free()
    if seal:
        bm = new()
        for s in (0, 1):
            turn(bm, p + a * (B - 0.0012 if s else 0.0004), a, [(r1 + 0.0002, 0), (r2 - 0.0002, 0), (r2 - 0.0002, 0.0008), (r1 + 0.0002, 0.0008)], seg)
        if rb + 0.0008 < B / 2 - 0.0014:
            out.append(obj(coll, M, tag + "_shield", pn, fig, bm, "el_steel"))
        else:
            bm.free()
    return out


def pan(bm, base, a, d, L):
    """Винт с полукруглой головкой и крестовым шлицем (JIS B 1111): base — опорная плоскость головки, a — наружу, стержень L в сторону −a."""
    a = V(a).normalized(); base = V(base); r, k = {0.004: (3.5, 2.6), 0.005: (4.5, 3.3), 0.006: (5.25, 3.9), 0.008: (7.0, 5.2)}.get(d, (d * 875, d * 650)); r, k = r * 0.001, k * 0.001
    h = new(); turn(h, base, a, [(0, 0), (r, 0), (r, k * 0.38), (r * 0.93, k * 0.66), (r * 0.72, k * 0.90), (r * 0.42, k), (0, k)], 28); u, v = basis(a); u, v = u * math.cos(0.11) + v * math.sin(0.11), v * math.cos(0.11) - u * math.sin(0.11); w, c = d * 0.09, d * 0.45
    pl = [(-w, -c), (w, -c), (w, -w), (c, -w), (c, w), (w, w), (w, c), (-w, c), (-w, w), (-c, w), (-c, -w), (-w, -w)]; cu = new(); X.plate(cu, base + a * k * 0.40, u, v, a, pl, k * 0.8, r=0.0); X.boolean(h, cu); join(bm, h)
    FST.stud(bm, base + a * 0.0002, -a, d, L + 0.0002, conv=_bl); return bm


def join(bm, other):
    """Добавить сетку other к bm (отдельные оболочки одной детали) и освободить её."""
    me = bpy.data.meshes.new("_j"); other.to_mesh(me); other.free(); bm.from_mesh(me); bpy.data.meshes.remove(me); return bm


def check(coll, lim=1e-7):
    """Число незамкнутых рёбер по коллекции (самопроверка модуля)."""
    bad = []
    for o in coll.objects:
        b = bmesh.new(); b.from_mesh(o.data); n = sum(not e.is_manifold for e in b.edges); b.free()
        if n:
            bad.append((o.name, n))
    return bad
