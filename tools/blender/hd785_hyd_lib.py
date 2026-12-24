"""Komatsu HD785-7 — общая библиотека арматуры гидросистем: рукава с муфтами, соединения с торцевым уплотнением, фланцы SAE,
трубки, хомуты, скобы (22.12.2026). Оси машины: x — влево (+), y — вверх, z — вперёд; метры.

Источники размеров (таблица — docs/measure/hyd_fittings.md):
  - рукава: длина в сборе, внутренний Ø и углы концов — страницы деталей komatsu.com по номеру (`data/hd785_hoses.json`);
  - наружный Ø рукава — по втулкам хомутов каталога 07095-1xxDD (DD — Ø рукава: 03 → 18, 04 → 21, 05 → 24, 06 → 28, 10 → 34 мм);
  - торцевое уплотнение: резьба и канавка — SAE J1453 (кольца 02896-61008/09/12/15/18 — Ø 7,65/9,25/12,42/15,6/18,77 × 1,78);
  - резьба ввёртного конца — по кольцу 07002-6DDss (DD — резьба M10/14/18/20/24/33, шаг 1…2);
  - фланцы 07371-3xxyy — SAE J518 код 61 (½ пары), головка и шаг болтов — по стандарту, резьба болтов — по номерам каталога;
  - скобы 07283-3DDPP: DD — Ø трубы, PP — вылет концов от оси трубы (≈ D/2 + 25 у М10), мм; шаг концов ≈ D + d + 2.
Высоты и вылеты колен рукавов, длины ниппелей, толщины стенок трубок — ОЦЕНКА.

Объекты: имя «тег@номер@рисунок». Рукав в сборе — один объект (наружный слой, муфты, фитинги, накидные гайки); внутренний слой и
армирование — отдельные объекты того же номера с пометкой sub = 1 (видны при разборке и в разрезе).
"""
import hashlib
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hd785_ext_lib as X  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_frame as F  # noqa: E402
import hd785_hose as HS  # noqa: E402
from hd785_frame import _bl  # noqa: E402

V = Vector
STEEL, RUBBER = 7850.0, 1250.0
STATE = os.path.join(HERE, "data", "hyd_hoses.json")

# торцевое уплотнение SAE J1453: (резьба Ø, шаг, ключ гайки, проход, вн. Ø кольца, длина резьбы), мм — ключ: код Komatsu 02…10
ORFS = {2: (14.29, 1.411, 17.0, 5.0, 7.65, 10.0), 3: (17.46, 1.588, 22.0, 7.5, 9.25, 11.5), 4: (20.64, 1.588, 24.0, 10.0, 12.42, 13.0),
        5: (25.40, 1.814, 30.0, 12.5, 15.60, 15.5), 6: (30.16, 2.117, 36.0, 15.5, 18.77, 17.0), 10: (36.51, 2.117, 41.0, 21.0, 23.52, 17.5)}
RING = {2: "02896-61008", 3: "02896-61009", 4: "02896-61012", 5: "02896-61015", 6: "02896-61018", 10: "207-62-64740"}
# рукав: код → (вн. Ø — komatsu.com, наруж. Ø — по втулке хомута, мин. радиус изгиба SAE 100R1/R2 того же Ø), мм
HOSE = {2: (6.3, 13.5, 100), 3: (9.5, 18.0, 127), 4: (12.7, 21.0, 178), 5: (15.9, 24.0, 200), 6: (19.1, 28.0, 240), 10: (25.4, 34.0, 300),
        12: (31.8, 45.0, 420), 14: (38.1, 49.0, 500)}
# ввёртной конец по кольцу 07002-6xxxx: (резьба, шаг, длина резьбы, Ø сечения кольца), мм
BOSS = {"07002-61023": (10, 1.0, 9.0, 2.3), "07002-61423": (14, 1.5, 11.0, 2.3), "07002-61823": (18, 1.5, 12.5, 2.3), "07002-62034": (20, 1.5, 14.0, 3.0),
        "07002-62434": (24, 1.5, 15.0, 3.0), "07002-63334": (33, 2.0, 18.0, 3.0), "07002-52434": (24, 1.5, 15.0, 3.0)}
# фланцы SAE J518 код 61: (головка Ø, толщина головки, шаг длинный, шаг короткий, болт, длина и ширина пары, толщина полуфланца, проход)
SAE61 = {"07371-30638": (38.10, 6.8, 47.6, 22.2, 8, 65.0, 52.0, 18.0, 27.5), "07371-30640": (38.10, 6.8, 47.6, 22.2, 10, 68.0, 54.0, 18.0, 27.5),
         "07371-31049": (44.45, 8.0, 52.4, 26.2, 10, 70.0, 59.0, 18.0, 33.5), "07371-31255": (50.80, 8.0, 58.7, 30.2, 10, 79.0, 73.0, 21.0, 38.5),
         "07371-31465": (60.33, 8.0, 69.9, 35.7, 12, 94.0, 83.0, 25.0, 45.5)}


# ---------------------------------------------------------------- тела
def perp(a):
    a = V(a).normalized(); r = V((0, 1, 0)) if abs(a.y) < 0.9 else V((1, 0, 0))
    u = a.cross(r).normalized(); return u, a.cross(u).normalized()


def lathe(bm, p, a, prof, seg=36, closed=None):
    """Тело вращения: профиль [(r, t)], м; r = 0 — точка на оси (сплошное тело без осевой «иглы»). closed — замкнуть профиль кольцом."""
    a = V(a).normalized(); p = V(p); u, v = perp(a); rg = []; q0 = 0.013 + (abs(p.x + 1.7 * p.y + 2.3 * p.z) * 97.31 % 1.0) * 2 * math.pi / seg   # фаза огранки — своя у каждого тела
    if closed is None:
        closed = min(r for r, _ in prof) > 1e-7
    for r, t in prof:
        c = p + a * t
        rg.append([bm.verts.new(_bl(c))] if r < 1e-7 else [bm.verts.new(_bl(c + (u * math.cos(q0 + 2 * math.pi * j / seg) + v * math.sin(q0 + 2 * math.pi * j / seg)) * r)) for j in range(seg)])
    n = len(rg)
    for k in range(n if closed else n - 1):
        A, B = rg[k], rg[(k + 1) % n]
        for j in range(seg):
            i = (j + 1) % seg
            if len(A) == 1 and len(B) == 1:
                break
            bm.faces.new((A[0], B[i], B[j]) if len(A) == 1 else ((A[j], A[i], B[0]) if len(B) == 1 else (A[j], A[i], B[i], B[j])))
    return bm


def ring(r, t0, t1, ri, c=0.0):
    """Замкнутый профиль втулки r × ri, t0…t1, фаска c."""
    return [(ri, t0), (r - c, t0), (r, t0 + c), (r, t1 - c), (r - c, t1), (ri, t1)] if c else [(ri, t0), (r, t0), (r, t1), (ri, t1)]


def torus(bm, p, a, R, w, seg=48, m=12):
    return lathe(bm, p, a, [(R + w * math.cos(2 * math.pi * k / m), w * math.sin(2 * math.pi * k / m)) for k in range(m)], seg, True)


def hexa(bm, p, a, S, h, bore=None):
    """Шестигранник «под ключ» S высотой h с фасками; bore — радиус отверстия."""
    FST.hex_body(bm, V(p), V(a), S / 1.5, h, bore=bore, conv=_bl)


def thread(bm, p, a, L, d, P, r_in, external=True, ph=0.0, n=40):
    FST.threaded_sleeve(bm, V(p), V(a), L, d, P, r_in, external=external, ph=ph, n=n, conv=_bl)


def polyline(pts, R, n=8):
    """Ломаная с дугами радиуса R (число или список по вершинам) → точки (машинные оси)."""
    P = [V(p) for p in pts]; out = [P[0]]
    for i in range(1, len(P) - 1):
        r = R[i - 1] if isinstance(R, (list, tuple)) else R
        d1, d2 = (P[i] - P[i - 1]), (P[i + 1] - P[i]); l1, l2 = d1.length, d2.length; d1.normalize(); d2.normalize(); w = d1.angle(d2)
        if w < 1e-3:
            out.append(P[i]); continue
        t = r * math.tan(w / 2)
        if t > 0.5001 * l1 and i > 1 or t > l1 or t > l2:
            raise ValueError("гиб R %.0f мм не помещается у вершины %d" % (r * 1000, i))
        c = P[i] + (d2 - d1).normalized() * (r / math.cos(w / 2)); k = max(3, int(math.ceil(n * w / (math.pi / 2))))
        a0 = P[i] - d1 * t - c; e2 = d1
        for j in range(k + 1):
            q = w * j / k; out.append(c + a0 * math.cos(q) + e2 * (r * math.sin(q)))
    out.append(P[-1]); q = [out[0]]
    for p in out[1:]:
        if (p - q[-1]).length > 1e-5:
            q.append(p)
    return q


def pipe(bm, pts, ro, ri, seg=28):
    """Труба ro × ri по точкам (машинные оси)."""
    HS.tube_layer(bm, np.array([_bl(p)[:] for p in pts]), ri, ro, seg)


def solid(bm, pts, r, seg=20):
    """Пруток по точкам (сплошное сечение)."""
    T, N = HS.frames(np.array([_bl(p)[:] for p in pts])); B = np.cross(T, N); th = np.arange(seg) * 2 * math.pi / seg; P = [_bl(p) for p in pts]
    rg = [[bm.verts.new(P[i] + V(tuple(r * (math.cos(t) * N[i] + math.sin(t) * B[i])))) for t in th] for i in range(len(P))]
    for i in range(len(rg) - 1):
        for k in range(seg):
            l = (k + 1) % seg; bm.faces.new((rg[i][k], rg[i][l], rg[i + 1][l], rg[i + 1][k]))
    bm.faces.new(rg[0][::-1]); bm.faces.new(rg[-1])


def cyl(p, a, r, L, seg=32):
    """Сплошной цилиндр от p вдоль a (резец)."""
    return lathe(bmesh.new(), p, a, [(0, 0), (r, 0), (r, L), (0, L)], seg, False)


def cut(bm, cutters):
    """Вычесть сплошные тела по одному, с проверкой объёма."""
    for c in cutters:
        X.boolean(bm, c); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-7); bmesh.ops.dissolve_degenerate(bm, dist=2e-7, edges=bm.edges[:])
    if any(e.is_boundary for e in bm.edges):
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return bm


# ---------------------------------------------------------------- объект из частей разных материалов
class Part:
    """Одна позиция каталога из частей с разными материалами: add(материал, плотность) → bmesh; done() → объект с массой."""

    def __init__(self, coll, M, tag, pn, fig):
        self.a = (coll, M, tag, pn, fig); self.p = []

    def add(self, mat="hyd_zinc", rho=STEEL):
        bm = bmesh.new(); self.p.append((bm, mat, rho)); return bm

    def done(self, sub=False, smooth=32.0):
        coll, M, tag, pn, fig = self.a; out = bmesh.new(); ml = []; mass = 0.0
        for bm, mat, rho in self.p:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); vol = F._volume(bm); mass += abs(vol) * rho
            if bm.calc_volume(signed=True) < 0:                                                                     # у отливки с каналами пересчёт выбирает «наружу» по случайной грани
                bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
            if mat not in ml:
                ml.append(mat)
            for f in bm.faces:
                f.material_index = ml.index(mat)
            me = bpy.data.meshes.new("t"); bm.to_mesh(me); n = len(out.faces); out.from_mesh(me); out.faces.ensure_lookup_table()
            bpy.data.meshes.remove(me); bm.free()
        lim = math.radians(smooth)
        for f in out.faces:
            f.smooth = True
        for e in out.edges:
            e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0.0) < lim
        n = "%s@%s@%s" % (tag, pn, fig); me = bpy.data.meshes.new(n); out.to_mesh(me); out.free()
        for m in ml:
            me.materials.append(M[m])
        o = bpy.data.objects.new(n, me); o["mass"] = float(mass); o["own_paint"] = 1
        if sub:
            o["sub"] = 1
        coll.objects.link(o); X.weighted_normals(o)
        return o


COL = {"hyd_hose": ((0.014, 0.014, 0.015), 0.62, 0.0), "hyd_tube": ((0.017, 0.017, 0.018), 0.40, 0.0), "hyd_zinc": ((0.50, 0.49, 0.44), 0.40, 0.7),
       "hyd_steel": ((0.40, 0.41, 0.42), 0.32, 0.85), "hyd_cast": ((0.020, 0.020, 0.021), 0.48, 0.0), "hyd_rubber": ((0.012, 0.012, 0.012), 0.8, 0.0),
       "hyd_plastic": ((0.62, 0.62, 0.60), 0.5, 0.0), "hyd_wire": ((0.30, 0.31, 0.31), 0.45, 0.7), "hyd_label": ((0.80, 0.80, 0.77), 0.5, 0.0),
       "hyd_red": ((0.55, 0.02, 0.015), 0.4, 0.0), "hyd_blue": ((0.02, 0.05, 0.38), 0.4, 0.0), "hyd_yellow": ((0.62, 0.325, 0.010), 0.42, 0.0),
       "hyd_rexroth": ((0.012, 0.085, 0.250), 0.42, 0.0), "hyd_orange": ((0.78, 0.13, 0.010), 0.45, 0.0)}


def mats(M):
    X.mats(M)
    for n, (c, r, m) in COL.items():
        if n not in M:
            mt = bpy.data.materials.get(n) or bpy.data.materials.new(n); mt.use_nodes = True; p = mt.node_tree.nodes["Principled BSDF"]
            p.inputs["Base Color"].default_value = (*c, 1.0); p.inputs["Roughness"].default_value = r; p.inputs["Metallic"].default_value = m; M[n] = mt
    return M


def oring(coll, M, fig, pn, p, a, R, w, tag="oring", mat="hyd_rubber", rho=RUBBER):
    q = Part(coll, M, tag, pn, fig); torus(q.add(mat, rho), p, a, R, w); return q.done()


def bolt(coll, M, fig, bpn, wpn, d, L, p, a, wt=None):
    """Болт с шайбой: p — опорная плоскость, a — наружу."""
    o = X.bolt(coll, M, fig, bpn, wpn, d, L, V(p), V(a), wt or {0.008: 0.0016, 0.010: 0.0023, 0.012: 0.0032}.get(d, 0.003))
    return o


def nut(coll, M, fig, npn, wpn, d, p, a, wt=0.0023, t=None):
    return X.nut_w(coll, M, fig, npn, wpn, d, V(p), V(a), t=t, wt=wt)


# ---------------------------------------------------------------- торцевое уплотнение (ORFS) и ввёртные концы
def orfs_face(bm, P, a, code, tail):
    """Наружный конец с торцевым уплотнением: торец в P, ось a — от фитинга к рукаву; tail — длина тела за резьбой (м)."""
    d, pt, S, bore, od, Lt = ORFS[code]; k = 1e-3; r = d / 2 - 0.62 * pt; gi, go = od / 2 - 0.1, od / 2 + 2.45
    lathe(bm, P, a, [(bore / 2 * k, -1.6 * k), (r * k, -1.6 * k), (r * k, 0), (go * k, 0), (go * k, -1.35 * k), (gi * k, -1.35 * k), (gi * k, 0), (bore / 2 * k, 0)])
    thread(bm, V(P) - V(a) * Lt * k, a, (Lt - 1.6) * k, d * k, pt * k, bore / 2 * k)
    if tail > 0:
        lathe(bm, V(P) - V(a) * Lt * k, a, ring((d / 2 - 0.4) * k, -tail, 0.0, bore / 2 * k))


def orfs_ring(coll, M, fig, pn, P, a, code):
    od = ORFS[code][4]
    return oring(coll, M, fig, pn, V(P) - V(a).normalized() * 0.00062, a, (od / 2 + 0.95) * 1e-3, 0.00086)


def swivel(bm, P, a, code):
    """Накидная гайка рукава или трубки на торце P (ось a — к рукаву), с внутренней резьбой в фазе наружной; возвращает её дальний торец (м от P)."""
    d, pt, S, bore, od, Lt = ORFS[code]; k = 1e-3; h = Lt + 3.5; s0 = -(Lt - 2.2)
    p0 = V(P) + V(a) * s0 * k; rt = d / 2 + 1.0
    hexa(bm, p0, a, S * k, (h + 1.0) * k, bore=rt * k)
    L = -s0 - 0.3; ph = ((-Lt + pt / 2 - s0) % pt) * k
    thread(bm, p0 + V(a) * 0.05 * k, a, L * k, d * k, pt * k, (rt - 0.01) * k, external=False, ph=ph)
    lathe(bm, V(P), a, ring((rt - 0.02) * k, 3.2 * k, (h + 1.0 + s0) * k, (d / 2 - 3.0) * k))
    return (h + 1.0 + s0) * k


def boss(bm, P, a, pn7, S, bore, jam=True):
    """Ввёртной конец: P — плоскость привалки, a — наружу от детали; резьба внутрь детали; jam — контргайка с шайбой (поворотный угольник).
    Возвращает высоту шестигранника над плоскостью (м)."""
    d, pt, Lt, w = BOSS[pn7]; k = 1e-3; P, a = V(P), V(a).normalized()
    thread(bm, P - a * Lt * k, a, (Lt - 2.6) * k, d * k, pt * k, bore / 2 * k)
    if jam:
        lathe(bm, P, a, ring((d / 2 - 1.1) * k, -2.6 * k, 0.4 * k, bore / 2 * k)); lathe(bm, P, a, ring((d / 2 + 4.2) * k, 0.0, 1.6 * k, (d / 2 + 0.2) * k, 0.3 * k))
        lathe(bm, P, a, ring((d / 2 - 0.9) * k, 0.4 * k, 9.0 * k, bore / 2 * k)); hexa(bm, P + a * 1.6 * k, a, S * k, 7.0 * k, bore=(d / 2 - 0.8) * k)
        return 9.0 * k
    lathe(bm, P, a, ring((d / 2 - 1.1) * k, -2.6 * k, 0.0, bore / 2 * k)); hexa(bm, P, a, S * k, 0.42 * S * k, bore=bore / 2 * k)
    return 0.42 * S * k


def boss_ring(coll, M, fig, pn7, P, a):
    """Кольцо ввёртного конца — в фаске гнезда под торцом контргайки."""
    d, pt, Lt, w = BOSS[pn7]
    return oring(coll, M, fig, pn7, V(P) - V(a).normalized() * 0.0011, a, (d / 2 - 1.1 + 0.42 * w) * 1e-3, 0.42 * w * 1e-3)


def port_cut(P, a, pn7, depth):
    """Резец гнезда под ввёртной конец: резьбовое отверстие (по впадинам наружной) с фаской под кольцо."""
    d, pt, Lt, w = BOSS[pn7]; k = 1e-3; r = d / 2 - 0.55 * pt * 0.62
    return lathe(bmesh.new(), P, -V(a), [(0, -1e-3), ((d / 2 + 1.75) * k, -1e-3), ((d / 2 + 1.75) * k, 0), ((d / 2 + 0.2) * k, 2.4 * k), (r * k, 2.6 * k), (r * k, depth), (0, depth)], 40, False)


HEXB = {10: 17.0, 14: 19.0, 18: 24.0, 20: 27.0, 24: 32.0, 33: 41.0}


def elbow(coll, M, fig, pn, P, a, d, code, pn7, w=90.0, H=None, L=None, tag="elbow"):
    """Угольник 02782 (90°) / 02783 (45°): ввёртной поворотный конец в P (ось a — наружу), выход d — торцевое уплотнение кода code.
    H — высота оси выхода над плоскостью, L — вылет торца (м). Возвращает (объект, торец выхода, ось выхода)."""
    a = V(a).normalized(); d = V(d); d = (d - a * d.dot(a)).normalized(); od, pt, S, bore, oo, Lt = ORFS[code]; k = 1e-3; b7 = BOSS[pn7][0]
    out = (a * math.cos(math.radians(w)) + d * math.sin(math.radians(w))).normalized(); rb = (od / 2 + 1.2) * k
    H = H or (9.0 + od / 2 + 3.0) * k; L = L or (od / 2 + Lt + 5.0) * k
    q = Part(coll, M, tag, pn, fig); bm = q.add(); boss(bm, P, a, pn7, HEXB[b7], min(bore, b7 - 5.0))
    c = V(P) + a * H; pb = polyline([V(P) + a * 8.9 * k, c, c + out * (L - Lt * k + 0.05 * k)], min(0.9 * rb, 0.40 * H), 6); pipe(q.add(), pb, rb, bore / 2 * k)
    P2 = c + out * L; orfs_face(q.add(), P2, out, code, 0.0)
    return q.done(), P2, out


def union(coll, M, fig, pn, P, a, code, pn7, L=None, tag="union"):
    """Прямой штуцер 02781: ввёртной конец в P и торец ORFS на высоте L."""
    a = V(a).normalized(); od, pt, S, bore, oo, Lt = ORFS[code]; k = 1e-3; b7 = BOSS[pn7][0]; q = Part(coll, M, tag, pn, fig)
    Sx = max(HEXB[b7], S - 3.0); h = boss(q.add(), P, a, pn7, Sx, min(bore, b7 - 5.0), jam=False); L = L or h + (Lt + 1.0) * k
    orfs_face(q.add(), V(P) + a * L, a, code, L - Lt * k - h)
    return q.done(), V(P) + a * L, a


def plug_hex(coll, M, fig, pn, P, a, pn7, S=None, tag="plug"):
    """Пробка 07040 с наружным шестигранником и буртиком."""
    d, pt, Lt, w = BOSS[pn7]; k = 1e-3; q = Part(coll, M, tag, pn, fig); bm = q.add(); a = V(a).normalized()
    FST.stud(bm, V(P) - a * Lt * k, a, d * k, (Lt - 2.6) * k, conv=_bl)
    lathe(bm, P, a, [(0, -2.6 * k), ((d / 2 - 1.1) * k, -2.6 * k), ((d / 2 - 1.1) * k, 0), ((d / 2 + 4.0) * k, 0), ((d / 2 + 4.0) * k, 2.5 * k), (0, 2.5 * k)])
    hexa(bm, V(P) + a * 2.5 * k, a, (S or HEXB[d] - 5.0) * k, 7.0 * k)
    return q.done()


# ---------------------------------------------------------------- фланцы SAE
def split_flange(coll, M, fig, pn, P, n, l):
    """Пара полуфланцев на порту P (нормаль n, длинная ось шага l): 2 объекта; возвращает места болтов и высоту опоры (м)."""
    hd, ht, S2, S1, db, Lf, Wf, T, nb = SAE61[pn]; k = 1e-3; n, l = V(n).normalized(), V(l).normalized(); s = n.cross(l).normalized(); g = 0.8
    out = []
    for h in (1, -1):
        pts = [(-Lf / 2, 0.6), (-nb / 2, 0.6)] + [(-nb / 2 * math.cos(math.pi * i / 16), 0.6 + nb / 2 * math.sin(math.pi * i / 16)) for i in range(1, 16)] + [(nb / 2, 0.6), (Lf / 2, 0.6)]
        r = Lf / 2 - S2 / 2; c = [(Lf / 2, S1 / 2)] + [(S2 / 2 + r * math.cos(math.radians(q)), S1 / 2 + r * math.sin(math.radians(q))) for q in range(15, 76, 15)] + [(S2 / 2 * 0.72, Wf / 2), (-S2 / 2 * 0.72, Wf / 2)]
        c += [(-S2 / 2 - r * math.cos(math.radians(q)), S1 / 2 + r * math.sin(math.radians(q))) for q in range(75, 14, -15)] + [(-Lf / 2, S1 / 2)]
        poly = [(x * k, y * k) for x, y in pts + c]; bm = bmesh.new()
        X.plate(bm, V(P) + n * g * k, l, s * h, n, poly, (T - g) * k, [X.circ(e * S2 / 2 * k, S1 / 2 * k, (db / 2 + 0.6) * k, 20) for e in (-1, 1)], r=0.0012)
        cut(bm, [cyl(V(P) - n * 0.002, n, (hd / 2 + 0.35) * k, (ht + 0.3) * k + 0.002, 64)])
        out.append(X.obj(coll, M, "flange", pn, fig, bm, "hyd_zinc"))
    holes = [V(P) + n * T * k + l * (e * S2 / 2 * k) + s * (f * S1 / 2 * k) for e in (-1, 1) for f in (-1, 1)]
    return out, holes


def flange_head(bm, P, n, pn, rb):
    """Головка рукава/трубки под полуфланцы с канавкой кольца (торец в P, n — от порта); кольцо 07000-A30xx / A32xx."""
    hd, ht, S2, S1, db, Lf, Wf, T, nb = SAE61[pn]; k = 1e-3; rg = hd / 2 - 6.2
    lathe(bm, P, n, [(rb, 0), ((rg - 0.2) * k, 0), ((rg - 0.2) * k, 2.4 * k), ((rg + 3.5) * k, 2.4 * k), ((rg + 3.5) * k, 0), ((hd / 2 - 0.6) * k, 0), (hd / 2 * k, 0.6 * k),
                     (hd / 2 * k, (ht - 0.6) * k), ((hd / 2 - 0.6) * k, ht * k), (rb + 0.0035, ht * k), (rb + 0.0035, ht * k + 0.004), (rb, ht * k + 0.004)], 64, True)


def flange_ring(coll, M, fig, pn, P, n, pnf, w=0.0014):
    return oring(coll, M, fig, pn, V(P) + V(n).normalized() * 0.0012, n, (SAE61[pnf][0] / 2 - 6.2 + 1.65) * 1e-3, w)


# ---------------------------------------------------------------- рукав в сборе
def hose_tab():
    return json.load(open(os.path.join(HERE, "..", "..", "data", "hd785_hoses.json"), encoding="utf-8"))["hoses"]


# вылеты концов (м): прямой — от торца до начала гибкой части; 90° / 45° — высота оси над торцом H и вылет стебля от оси порта L.
# 03 и 05 — замер на виде P стр. 165 (500 dpi, 1,150 пкс/мм), ±5 мм: прежние 45 / 60 и 60 / 75 мм давали 40…60 мм лишнего рукава в петле. 02 и 04 — ОЦЕНКА по ним; 06…14 — ОЦЕНКА, не сверены
END = {2: (0.052, 0.030, 0.086), 3: (0.061, 0.034, 0.096), 4: (0.070, 0.040, 0.101), 5: (0.080, 0.046, 0.105), 6: (0.068, 0.045, 0.088), 10: (0.078, 0.052, 0.100),
       12: (0.090, 0.060, 0.115), 14: (0.095, 0.068, 0.125)}
FER = {2: 0.030, 3: 0.035, 4: 0.042, 5: 0.050, 6: 0.038, 10: 0.044, 12: 0.052, 14: 0.056}


class End:
    """Конец рукава: P — точка торца уплотнения, a — ось от порта, ang — 0 / 45 / 90, d — куда смотрит стебель (для 45 / 90), flange — номер полуфланца."""

    def __init__(self, P, a, ang=0, d=None, flange=None, L0=None):
        self.P, self.a, self.ang, self.flange, self.L0 = V(P), V(a).normalized(), ang, flange, L0      # L0 — вылет прямого конца по замеру (иначе END)
        self.d = self.a.copy() if not ang else (lambda t: (self.a * math.cos(math.radians(ang)) + (t - self.a * t.dot(self.a)).normalized() * math.sin(math.radians(ang))).normalized())(V(d))

    def start(self, code):
        L0, H, L = END[code]; L0 = self.L0 or L0
        return (self.P + self.a * L0, self.d) if not self.ang else (self.P + self.a * H + self.d * L, self.d)

    def len(self, code):
        """Длина от точки отсчёта каталожной длины (торец прямого конца, ось порта у колена) до гибкой части."""
        L0, H, L = END[code]; L0 = self.L0 or L0
        return L0 if not self.ang else L


def solve_hose(key, A, dA, B, dB, L, code, clamps=(), n_ds=None, via=None, phi=None, clear=0.005, phi_key="", taut=False):
    """Форма рукава (упругий стержень, hd785_hose) с хомутами; результат хранится в data/hyd_hoses.json по ключу и хэшу условий."""
    ID, OD, mbr = HOSE[code]; n_ds = n_ds or max(0.012, 0.7e-3 * OD); sp = HS.Spec("R2", {2: 4, 3: 6, 4: 8, 5: 10, 6: 12, 10: 16, 12: 20, 14: 24}[code])
    sp.ID, sp.OD, sp.mbr = ID / 1e3, OD / 1e3, mbr / 1e3
    b = lambda q: np.array(_bl(q)[:])
    cond = json.dumps([[round(float(c), 5) for c in q] for q in (A, dA, B, dB)] + [round(L, 5), code] + [[round(s, 4)] + [round(float(c), 5) for c in p] + ([round(float(c), 4) for c in d] if d is not None else []) for s, p, d in clamps] + [[round(float(c), 4) for c in q] for q in (via or [])] + ([phi_key, clear] if phi else []))
    h = hashlib.md5(cond.encode()).hexdigest(); S = json.load(open(STATE)) if os.path.exists(STATE) else {}
    if S.get(key, {}).get("h") == h:
        return np.array(S[key]["pts"]), S[key]["rep"], sp
    if taut and len(clamps) > 1:                                 # хомут встаёт на узел сетки рукава: шаг подбирается так, чтобы между хомутами не было лишней длины
        n0 = max(12, int(math.ceil(L / n_ds))); D = [(V(q[1]) - V(p[1])).length for p, q in zip(clamps[:-1], clamps[1:])]
        def lay(n):
            m = [int(math.ceil(x * n / L - 1e-3)) for x in D]; return sum(j * L / n - x for j, x in zip(m, D)), m
        n = min(range(n0, 2 * n0), key=lambda j: lay(j)[0] + 2e-6 * (j - n0)); m = lay(n)[1]; i0 = int(round(clamps[0][0] * n)); idx = [i0 + sum(m[:j]) for j in range(len(clamps))]
        clamps = [(i / n, p, d) for i, (_, p, d) in zip(idx, clamps)]; n_ds = L / n * (1 + 1e-9)
    cl = [(s, b(p), b(d) if d is not None else None) for s, p, d in clamps]
    X0 = None
    if via:                                                      # начальная форма — плавная линия через заданные точки (хомуты, низ петли)
        from scipy.interpolate import PchipInterpolator
        st = 1.5 * sp.OD; Q = np.array([b(A), b(A) + b(dA) * st] + [b(p) for p in via] + [b(B) + b(dB) * st, b(B)]); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
        X0 = PchipInterpolator(t, Q, axis=0)(np.linspace(0, t[-1], max(12, int(math.ceil(L / n_ds))) + 1))
    Xp, rep = HS.solve(b(A), b(dA), b(B), b(dB), L, sp, clamps=cl, ds=n_ds, iters=5000, straight=1.5 * sp.OD, X_init=X0, sdf=(lambda Q: phi(np.stack([Q[:, 0], Q[:, 2], -Q[:, 1]], 1))) if phi else None, clear=clear)
    e = np.diff(Xp, axis=0); ln = np.linalg.norm(e, axis=1); t = e / ln[:, None]; an = np.arccos(np.clip(np.sum(t[:-1] * t[1:], 1), -1, 1)); an3 = (an[:-2] + an[1:-1] + an[2:]) / 3   # радиус — по трём узлам
    rep = {"R_min_mm": round(1000 * float(np.mean(ln)) / max(float(an3.max()), 1e-9), 1), "MBR_SAE_mm": mbr, "len_mm": round(1000 * float(ln.sum()), 1), "need_mm": round(1000 * L, 1)}
    S[key] = {"h": h, "rep": rep, "pts": [[round(float(c), 6) for c in p] for p in Xp]}; json.dump(S, open(STATE, "w"), ensure_ascii=False)
    print("РУКАВ %s: %s" % (key, rep), flush=True)
    return Xp, rep, sp


def hose(coll, M, fig, pn, key, A, B, code, Ltot, clamps=(), ringpn=None, via=None, phi=None, phi_key="", taut=False):
    """Рукав в сборе между концами A и B (End). taut — между хомутами рукав натянут прямо. Ltot — длина по каталогу (м). Возвращает (объекты, точки оси в машинных осях, отчёт)."""
    pa, da = A.start(code); pb, db = B.start(code); L = Ltot - A.len(code) - B.len(code)
    Xb, rep, sp = solve_hose(key, pa, da, pb, db, L, code, clamps, via=via, phi=phi, phi_key=phi_key, taut=taut); k = 1e-3; ID, OD, mbr = HOSE[code]
    from scipy.interpolate import CubicSpline
    sc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Xb, axis=0), axis=1))]; cs = CubicSpline(sc, Xb, axis=0); Xs = cs(np.linspace(0, sc[-1], max(8, int(sc[-1] / 0.010))))
    b = lambda q: np.array(_bl(q)[:]); lf = FER[code]
    Xs = np.vstack([Xs[0] - b(da) * 0.75 * lf, Xs, Xs[-1] - b(db) * 0.75 * lf]); q = Part(coll, M, "hose", pn, fig); lay = HS.hose_layers(Xs, sp, nseg=28)
    cov = q.add("hyd_hose", 1300.0); me = bpy.data.meshes.new("t"); lay[2][1].to_mesh(me); lay[2][1].free(); cov.from_mesh(me); bpy.data.meshes.remove(me)
    out = []
    for (nm, bm, mat, rho), m2 in zip(lay[:2], ("hyd_rubber", "hyd_wire")):
        r = Part(coll, M, "hose_" + nm, pn, fig); c = r.add(m2, rho); me = bpy.data.meshes.new("t"); bm.to_mesh(me); bm.free(); c.from_mesh(me); bpy.data.meshes.remove(me); out.append(r.done(sub=True))
    for E, P0, d in ((A, pa, da), (B, pb, db)):
        fb, _ = HS.ferrule(bmesh.new(), b(P0) - b(d) * lf, b(d), sp, L=lf + 0.004, nseg=40); me = bpy.data.meshes.new("t"); fb.to_mesh(me); fb.free(); c = q.add(); c.from_mesh(me); bpy.data.meshes.remove(me)
        ri = 0.40 * ID * k; ro = max(0.5 * ID * k + 0.0012, ri + 0.002); L0, H, LL = END[code]; back = P0 - d * lf
        bm = q.add(); lathe(bm, back, d, ring(OD / 2 * k + 0.0005, -0.004, -0.0001, ri)); pipe(bm, [back, back + d * (0.7 * lf)], ID / 2 * k - 0.0001, ri)     # буртик и ниппель в рукаве
        if E.flange:
            flange_head(q.add(), E.P, E.a, E.flange, ri); t0 = SAE61[E.flange][1] * k + 0.004
        else:
            t0 = swivel(q.add(), E.P, E.a, code); dd = ORFS[code]
            lathe(q.add(), E.P, E.a, [(ri, 0.0), (dd[0] / 2 * k - 0.0011, 0.0), (dd[0] / 2 * k - 0.0011, 0.003), (ro, 0.0036), (ro, t0), (ri, t0)])
        if E.ang:
            R = min(0.040, 0.98 * (H - t0) / math.tan(math.radians(E.ang) / 2), 0.9 * (LL - lf) / math.tan(math.radians(E.ang) / 2)); pipe(q.add(), polyline([E.P + E.a * (t0 - 0.0001), E.P + E.a * H, back - d * 0.0039], R, 10), ro, ri)
        else:
            pipe(q.add(), [E.P + E.a * (t0 - 0.0001), back - d * 0.0039], ro, ri)
            if not E.flange:
                hexa(q.add(), back - d * (0.0041 + 0.007), d, (OD + 2.0) * k, 0.007, bore=ro - 0.0002)
    o = q.done(); o["hose"] = json.dumps({**rep, "ID_mm": ID, "OD_mm": OD, "L_cat_mm": round(Ltot * 1000)}); out.insert(0, o)
    if ringpn:
        out += [orfs_ring(coll, M, fig, ringpn, E.P, E.a, code) for E in (A, B)]
    return out, [V((p[0], p[2], -p[1])) for p in Xs[1:-1]], rep


# ---------------------------------------------------------------- хомуты, скобы
def cushion(coll, M, fig, pn, c, t, od, w, wall=0.0042):
    """Втулка хомута 07095: резина, внутр. Ø od, реборды по краям; c — центр, t — ось рукава, w — ширина хомута."""
    r0, r1 = od / 2, od / 2 + wall; h = w / 2 + 0.0004; q = Part(coll, M, "cushion", pn, fig)
    lathe(q.add("hyd_rubber", RUBBER), c, t, [(r0, -h - 0.003), (r1 + 0.0018, -h - 0.003), (r1 + 0.0018, -h), (r1, -h), (r1, h), (r1 + 0.0018, h), (r1 + 0.0018, h + 0.003), (r0, h + 0.003)], 40, True)
    return q.done()


def clamp_half(coll, M, fig, pn, cs, t, n, e, r, w, th, bolts, dh, end=0.009, gap=0.0005, tag="clamp", mat="hyd_zinc"):
    """Половина хомута 07094 / 22P-62: штампованная полоса w × th с полуцилиндрами R r вокруг центров cs (список сдвигов вдоль e), отверстия под болты bolts.
    c0 = cs[0]; n — сторона, куда выпукла половина."""
    c0, off = cs; t, n, e = V(t).normalized(), V(n).normalized(), V(e).normalized(); K = [(off[0] - r - end if bolts[0] > off[0] else bolts[0] - 0.012, gap)]; rad = []
    for o in off:
        K += [(o - r, gap), (o - r, r), (o + r, r), (o + r, gap)]; rad += [0.003, r - gap - 1e-5, r - gap - 1e-5, 0.003]
    K.append((max(off[-1] + r + end, bolts[-1] + 0.012) if bolts[-1] > off[-1] else off[-1] + r + end, gap))
    P = X.path2(K, rad, 8); S = P[-1][0]; hs = []
    for b in bolts:
        s = next(p[0] + (b - p[1]) for i, p in enumerate(P[:-1]) if p[1] - 1e-6 <= b <= P[i + 1][1] + 1e-6 and abs(p[2] - gap) < 1e-6 and abs(P[i + 1][2] - gap) < 1e-6); hs.append(X.circ(s, 0.0, dh, 20))
    bm = bmesh.new(); X.bent(bm, X.rpoly([(0, -w / 2), (S, -w / 2), (S, w / 2), (0, w / 2)], 0.004, 3), hs, th, P, lambda a, b, v: V(c0) + e * a + n * b + t * v, r=0.0006)
    return X.obj(coll, M, tag, pn, fig, bm, mat)


def pclip(coll, M, fig, pn, c, t, foot, r, w=0.018, th=0.0025, Lf=0.030, dh=0.0065, tag="clip", side=0):
    """Клипса 04434 (P-образная): петля R r вокруг оси t в точке c, две лапки вдоль foot сложены вместе, отверстие под болт на Lf от оси.
    side = ±1 — по фото Komatsu 04434-51708 (docs/measure/clip_04434.md): ровная лапка — касательная к петле, вторая отогнута на неё; +1 — петля
    со стороны головки болта (n), −1 — со стороны опоры. Место оси рукава от опоры — pclip_h(). side = 0 — прежняя форма (лапки по оси рукава).
    Возвращает (объект, точка отверстия на наружной грани, нормаль)."""
    t = V(t).normalized(); e = V(foot); e = (e - t * e.dot(t)).normalized(); n = t.cross(e).normalized(); R = r + 0.0002; k = 20; end = Lf + 0.010
    if side:
        rb = th + 0.0008; m = n * side; u = t * side
        line = [(end, -R + 0.0004)] + [(R + rb + rb * math.cos(q), -R + 0.0004 + rb + rb * math.sin(q)) for q in np.linspace(1.5 * math.pi, math.pi, 7)]
        line += [(R * math.cos(q), R * math.sin(q)) for q in np.linspace(0.0, 1.5 * math.pi, 31)] + [(end, -R)]
    else:
        m, u = n, t
        a0 = math.asin(min(0.95, (0.0004 + 0.003) / (R + 0.003))); arc = [(R * math.cos(a0 + (2 * math.pi - 2 * a0) * i / k), R * math.sin(a0 + (2 * math.pi - 2 * a0) * i / k)) for i in range(k + 1)]
        line = [(end, 0.0004)] + [(arc[0][0] + 0.004, 0.0004)] + arc + [(arc[-1][0] + 0.004, -0.0004)] + [(end, -0.0004)]
    # линия — внутренняя поверхность; толщина наружу: ход против часовой, толщина вправо → разворачиваем
    line = line[::-1]; s = 0.0; P = []
    for i, p in enumerate(line):
        if i:
            s += math.hypot(p[0] - line[i - 1][0], p[1] - line[i - 1][1])
        q0, q1 = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]; P.append([s, p[0], p[1], math.atan2(q1[1] - q0[1], q1[0] - q0[0])])
    if side:                                                            # у концов прямых угол — самой прямой, а не среднее с дугой
        P[0][3] = P[1][3] = math.pi; P[-1][3] = P[-2][3] = 0.0
    for i in range(1, len(P)):
        while P[i][3] - P[i - 1][3] > math.pi:
            P[i][3] -= 2 * math.pi
        while P[i][3] - P[i - 1][3] < -math.pi:
            P[i][3] += 2 * math.pi
    S = P[-1][0]; hx = end - Lf; bm = bmesh.new(); hs = [X.circ(hx, 0, dh, 18), X.circ(S - hx, 0, dh, 18)]
    if side:                                                            # отверстие ровной лапки — овал вдоль лапки, в петле — прорезь (фото)
        hs[0] = [(hx + q * 0.0025 + dh * math.cos(z), dh * math.sin(z)) for q, z in [(1, z) for z in np.linspace(-math.pi / 2, math.pi / 2, 9)] + [(-1, z) for z in np.linspace(math.pi / 2, 1.5 * math.pi, 9)]]
        s0 = P[1][0]; h = 0.19 * w; l0, l1 = s0 + 0.9 * R + h, s0 + 3.5 * R - h
        hs.append([(l1 + h * math.cos(z), h * math.sin(z)) for z in np.linspace(-math.pi / 2, math.pi / 2, 7)] + [(l0 + h * math.cos(z), h * math.sin(z)) for z in np.linspace(math.pi / 2, 1.5 * math.pi, 7)])
    X.bent(bm, X.rpoly([(0, -w / 2), (S, -w / 2), (S, w / 2), (0, w / 2)], 0.005, 3), hs, th, [tuple(p) for p in P], lambda a, b, v: V(c) + e * a + m * b + u * v, r=0.0005)
    if not side:
        return X.obj(coll, M, tag, pn, fig, bm, "hyd_zinc"), V(c) + e * Lf + n * (th + 0.0004), n
    o = X.obj(coll, M, tag, pn, fig, bm, "hyd_zinc"); o.data.materials.append(M["hyd_rubber"]); C = V(c); T = o.matrix_world
    for f in o.data.polygons:                                           # петля и её переход к ровной лапке — в чёрном виниле, лапки — цинк
        if e.dot(T @ f.center - C) < R + 0.6 * rb:
            f.material_index = 1
    return o, C + e * Lf + n * ((-R + th + 0.0004) if side > 0 else (R + th)), n


def pclip_h(r, th=0.0025, k=0, side=1):
    """Высота оси рукава над опорой (вдоль нормали к головке болта) у клипсы side = ±1; k — сколько клипс лежит под ней на том же болте."""
    R = r + 0.0002; return k * (2 * th + 0.0004) + ((R + th) if side > 0 else (th + 0.0004 - R))


def ubolt(coll, M, fig, pn, c, t, n, od, pitch, d, leg):
    """Скоба 07283: пруток d вокруг трубы od (центр c, ось трубы t), концы вдоль n на leg от оси, шаг концов pitch; резьба на концах."""
    t, n = V(t).normalized(), V(n).normalized(); e = t.cross(n).normalized(); r = pitch / 2; lt = min(0.022, 0.55 * leg); c = V(c)
    pts = [c - e * r + n * (leg - lt)] + [c - e * (r * math.cos(q)) - n * ((od / 2 + d / 2) * math.sin(q)) for q in np.linspace(0, math.pi, 25)] + [c + e * r + n * (leg - lt)]
    bm = bmesh.new(); solid(bm, pts, d / 2 * 0.93, 18)
    for s in (-1, 1):
        FST.stud(bm, c + e * (s * r) + n * (leg - lt - 0.0005), n, d, lt + 0.0005, conv=_bl)
    return X.obj(coll, M, "clip_u", pn, fig, bm, "hyd_zinc"), [c - e * r, c + e * r]


def frame2(t, up):
    """Пара осей поперёк t: e — «вбок», n — ближе к up."""
    t = V(t).normalized(); n = V(up); n = (n - t * n.dot(t)).normalized(); return t.cross(n).normalized(), n
