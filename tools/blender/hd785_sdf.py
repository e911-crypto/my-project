"""Литые и кованые формы через поле знакового расстояния (SDF) + marching cubes; сварные валики.

Зачем: призмы из плоских граней дают острые клинья и ступеньки на стыках (замечания заказчика 18.12.2026, IMG_2425…2431).
Настоящие отливки и поковки имеют галтели R 8…30 мм, скруглённые кромки и плавные переходы. В поле расстояний это делается
«гладким объединением» (smin): радиус галтели ≈ k. Точные посадочные поверхности (расточки, торцы) после этого режутся
обычными булевыми операциями EXACT — поле даёт только «тело» отливки.

Локальная система: точка P = O + E @ (u, v, w), E — столбцы осей (3 × 3). Все примитивы считаются в (u, v, w).
Сварной валик (bead): труба вдоль линии стыка, центр — на ребре стыка, радиус = катет; половина тела валика уходит в листы,
видна выпуклая часть — как настоящий угловой шов. Чешуя — модуляция радиуса с шагом 5…6 мм, концы скруглены.
"""
import math

import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


# ------------------------------ сетка ------------------------------
class Grid:
    def __init__(self, O, E, lo, hi, step):
        self.O = np.asarray(O, float)
        self.E = np.asarray(E, float)            # столбцы — оси u, v, w в мировых координатах
        self.lo = np.asarray(lo, float) - 2 * step
        self.hi = np.asarray(hi, float) + 2 * step
        self.step = step
        self.n = np.ceil((self.hi - self.lo) / step).astype(int) + 1
        self.ax = [self.lo[i] + step * np.arange(self.n[i]) for i in range(3)]
        self._P = None

    @property
    def P(self):
        """Все локальные точки сетки (N, 3) — создаются только по требованию (для больших сеток — гигабайты)."""
        if self._P is None:
            U, V, W = np.meshgrid(*self.ax, indexing='ij'); self._P = np.stack([U.ravel(), V.ravel(), W.ravel()], 1)
        return self._P

    def eval_fn(self, fn, k=1.0, B=8, safe=1.4, batch=600000):
        """Поле fn(точки × k) / k по блокам B³: блок считается, только если поверхность может через него проходить (|поле| в центре меньше
        полудиагонали блока × safe: поле расстояний меняется не быстрее 1 на единицу длины; safe — запас на сглаживания). Остальные блоки — знак
        центра. Точки поверхности те же, что при полном расчёте; память — на пачку блоков, а не на всю сетку (22.12.2026)."""
        n = self.n; vol = np.empty(tuple(n), np.float32); st = [np.arange(0, n[i], B) for i in range(3)]; hd = 0.5 * B * self.step * math.sqrt(3.0) * safe
        ix = np.stack(np.meshgrid(*st, indexing='ij'), -1).reshape(-1, 3); hi = np.minimum(ix + B, n)
        C = np.stack([0.5 * (self.ax[i][ix[:, i]] + self.ax[i][hi[:, i] - 1]) for i in range(3)], 1)
        F = np.concatenate([np.asarray(fn(C[q:q + batch] * k), float) for q in range(0, len(C), batch)]) / k; near = np.abs(F) < hd
        for (a, b, c), (d, e, f), v in zip(ix[~near], hi[~near], F[~near]):
            vol[a:d, b:e, c:f] = v
        I = np.nonzero(near)[0]; q = 0
        while q < len(I):
            blk = I[q:q + max(1, batch // B ** 3)]; q += len(blk); P = []
            for i in blk:
                (a, b, c), (d, e, f) = ix[i], hi[i]; U, V, W = np.meshgrid(self.ax[0][a:d], self.ax[1][b:e], self.ax[2][c:f], indexing='ij'); P.append(np.stack([U.ravel(), V.ravel(), W.ravel()], 1))
            R = np.asarray(fn(np.concatenate(P) * k), float) / k; o = 0
            for i, p in zip(blk, P):
                (a, b, c), (d, e, f) = ix[i], hi[i]; vol[a:d, b:e, c:f] = R[o:o + len(p)].reshape(d - a, e - b, f - c); o += len(p)
        return vol

    def mesh_fn(self, fn, k=1.0, bm=None):
        return self.mesh(self.eval_fn(fn, k), bm)

    def world(self, L):
        return self.O + L @ self.E.T

    def mesh(self, F, bm=None):
        """Изоповерхность F = 0 (F < 0 — внутри) → bmesh в мировых координатах, нормали наружу."""
        from skimage.measure import marching_cubes
        vol = F.reshape(tuple(self.n))
        vol[0, :, :] = vol[-1, :, :] = vol[:, 0, :] = vol[:, -1, :] = vol[:, :, 0] = vol[:, :, -1] = 1.0   # замкнуть
        verts, faces, _, _ = marching_cubes(vol, 0.0, spacing=(self.step,) * 3)
        W = self.world(verts + self.lo)
        bm = bm or bmesh.new()
        vs = [bm.verts.new(Vector(p)) for p in W]
        for f in faces:
            try:
                bm.faces.new((vs[f[0]], vs[f[2]], vs[f[1]]))
            except ValueError:
                pass
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        return bm


# ------------------------------ операции ------------------------------
def smin(a, b, k):
    """Гладкое объединение: галтель радиусом ≈ k."""
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    """Гладкое пересечение (для вычитания: smax(a, -b, k)) — внутренняя галтель."""
    return -smin(-a, -b, k)


# ------------------------------ примитивы (локальные координаты) ------------------------------
def box(P, c, half, r=0.0):
    """Прямоугольный брус со скруглёнными кромками r."""
    q = np.abs(P - np.asarray(c)) - (np.asarray(half) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r


def cyl(P, c, axis, R, h0, h1, r=0.0):
    """Цилиндр: ось — индекс 0/1/2 локальной системы, центр c (в двух других осях), высота h0…h1; кромки скруглены r."""
    oth = [i for i in range(3) if i != axis]
    rad = np.hypot(P[:, oth[0]] - c[oth[0]], P[:, oth[1]] - c[oth[1]])
    hm, hh = 0.5 * (h0 + h1), 0.5 * (h1 - h0)
    d = np.stack([rad - (R - r), np.abs(P[:, axis] - hm) - (hh - r)], 1)
    return np.minimum(np.maximum(d[:, 0], d[:, 1]), 0) + np.linalg.norm(np.maximum(d, 0), axis=1) - r


def capsule(P, a, b, r):
    a, b = np.asarray(a), np.asarray(b)
    pa, ba = P - a, b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(pa - h[:, None] * ba, axis=1) - r


def poly2d(Q, poly):
    """Знаковое расстояние до простого многоугольника (любой формы) в плоскости; Q (N, 2)."""
    V = np.asarray(poly, float)
    d = np.sum((Q - V[0]) ** 2, 1)
    s = np.ones(len(Q))
    n = len(V)
    for i in range(n):
        a, b = V[i - 1], V[i]
        e = a - b
        w = Q - b
        t = np.clip((w @ e) / (e @ e), 0, 1)
        dd = w - t[:, None] * e
        d = np.minimum(d, np.sum(dd * dd, 1))
        c1 = Q[:, 1] >= b[1]
        c2 = Q[:, 1] < a[1]
        c3 = e[0] * w[:, 1] > e[1] * w[:, 0]
        flip = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
        s[flip] *= -1
    return s * np.sqrt(d)


def extrude(d2, z, z0, z1, r=0.0):
    """Выдавливание плоского поля d2 по координате z (z0…z1) со скруглением кромок r."""
    hm, hh = 0.5 * (z0 + z1), 0.5 * (z1 - z0)
    w = np.stack([d2 + r, np.abs(z - hm) - (hh - r)], 1)
    return np.minimum(np.maximum(w[:, 0], w[:, 1]), 0) + np.linalg.norm(np.maximum(w, 0), axis=1) - r


def hull_circles(circles, n=24):
    """Выпуклая оболочка набора окружностей [(x, y, R)] → многоугольник (против часовой)."""
    pts = [(x + R * math.cos(2 * math.pi * k / n), y + R * math.sin(2 * math.pi * k / n)) for x, y, R in circles for k in range(n)]
    pts = sorted(set(pts))

    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


# ------------------------------ поле готовой сетки ------------------------------
def mesh_sdf(bm_or_obj, Pw, band=0.12):
    """Знаковое расстояние до замкнутой сетки (знак — по нормали ближайшей грани); дальше band — ±band."""
    if hasattr(bm_or_obj, "data"):
        b = bmesh.new(); b.from_mesh(bm_or_obj.data); b.transform(bm_or_obj.matrix_world)
    else:
        b = bm_or_obj.copy()
    bmesh.ops.triangulate(b, faces=b.faces[:])
    tree = BVHTree.FromBMesh(b)
    out = np.empty(len(Pw))
    for i, p in enumerate(Pw):
        loc, nrm, idx, dist = tree.find_nearest(Vector(p), band)
        if loc is None:
            out[i] = band
            continue
        sgn = 1.0 if (Vector(p) - loc).dot(nrm) >= 0 else -1.0
        out[i] = sgn * dist
    # знак «вне полосы» уточняется лучом (внутри толстых стенок find_nearest не находит грань ближе band)
    far = np.where(out >= band)[0]
    if len(far):
        d = Vector((0.3713, 0.5521, 0.7466)).normalized()
        for i in far:
            p = Vector(Pw[i]); cnt = 0
            q = p
            for _ in range(64):
                loc, nrm, idx, dist = tree.ray_cast(q, d)
                if loc is None:
                    break
                cnt += 1
                q = loc + d * 1e-6
            if cnt % 2:
                out[i] = -band
    b.free()
    return out


# ------------------------------ сварной валик ------------------------------
def bead(bm, pts, leg, pitch=0.0055, amp=0.10, seg=12):
    """Угловой сварной шов вдоль ломаной pts (центр — на ребре стыка), катет leg; чешуя: радиус ± amp·leg с шагом pitch;
    концы — полусферы (плавный конец шва)."""
    P = [Vector(p) for p in pts]
    L = [0.0]
    for a, b in zip(P[:-1], P[1:]):
        L.append(L[-1] + (b - a).length)
    tot = L[-1]
    ns = max(2, int(tot / (pitch / 4)) + 1)
    samp = []
    j = 0
    for k in range(ns + 1):
        s = tot * k / ns
        while j < len(P) - 2 and L[j + 1] < s:
            j += 1
        t = (s - L[j]) / max(L[j + 1] - L[j], 1e-12)
        samp.append((P[j].lerp(P[j + 1], t), (P[j + 1] - P[j]).normalized(), s))
    rings = []
    ref = Vector((0, 0, 1))
    for p, d, s in samp:
        if abs(d.dot(ref)) > 0.9:
            ref = Vector((1, 0, 0))
        e1 = d.cross(ref).normalized(); e2 = d.cross(e1)
        ph = (s % pitch) / pitch
        r = leg * (1.0 + amp * (0.5 - abs(ph - 0.5)) * 2 - amp * 0.5)     # пилообразная чешуя (вершина — свежий валик)
        end = min(s, tot - s)
        if end < leg:
            r *= math.sqrt(max(0.0, 1 - ((leg - end) / leg) ** 2)) * 0.95 + 0.05 * (end < leg)
        rings.append([bm.verts.new(p + (e1 * math.cos(2 * math.pi * i / seg) + e2 * math.sin(2 * math.pi * i / seg)) * max(r, 1e-4))
                      for i in range(seg)])
    for A, Bv in zip(rings[:-1], rings[1:]):
        for i in range(seg):
            bm.faces.new((A[i], A[(i + 1) % seg], Bv[(i + 1) % seg], Bv[i]))
    for R_, rev in ((rings[0], True), (rings[-1], False)):
        c = bm.verts.new(sum((v.co for v in R_), Vector()) / seg)
        for i in range(seg):
            f = (R_[i], R_[(i + 1) % seg], c)
            bm.faces.new(f[::-1] if not rev else f)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


# ------------------------------ булева разность готовых сеток ------------------------------
def bool_bm(bm, cutter, op='DIFFERENCE', self_=True):
    """EXACT-булева операция над двумя bmesh (bm меняется на месте)."""
    import bpy
    me1, me2 = bpy.data.meshes.new("sdf_a"), bpy.data.meshes.new("sdf_b")
    bm.to_mesh(me1); cutter.to_mesh(me2)
    o1, o2 = bpy.data.objects.new("sdf_a", me1), bpy.data.objects.new("sdf_b", me2)
    bpy.context.scene.collection.objects.link(o1); bpy.context.scene.collection.objects.link(o2)
    m = o1.modifiers.new("b", 'BOOLEAN'); m.operation = op; m.solver = 'EXACT'; m.use_self = self_; m.object = o2
    new = bpy.data.meshes.new_from_object(o1.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bm.clear(); bm.from_mesh(new)
    for o in (o1, o2):
        bpy.data.objects.remove(o, do_unlink=True)
    for me in (me1, me2, new):
        bpy.data.meshes.remove(me)
    return bm


def _cyl_bm(c, a, r, L, seg=48):
    """Сплошной цилиндр (центр c, ось a, длина L по обе стороны поровну)."""
    a = Vector(a).normalized()
    ref = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
    e1 = a.cross(ref).normalized(); e2 = a.cross(e1)
    bm = bmesh.new()
    rings = []
    for s in (-L / 2, L / 2):
        rings.append([bm.verts.new(Vector(c) + a * s + (e1 * math.cos(2 * math.pi * i / seg) + e2 * math.sin(2 * math.pi * i / seg)) * r)
                      for i in range(seg)])
    for i in range(seg):
        bm.faces.new((rings[0][i], rings[0][(i + 1) % seg], rings[1][(i + 1) % seg], rings[1][i]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def forged_rod(A, Fp, n, eye_ro, eye_hw, bore_r, prof, web_hw, pocket=None, step=0.003, r_edge=0.006, fillet=0.03):
    """Кованая штанга между проушинами A и Fp (оси проушин — n): проушины — диски R eye_ro шириной 2·eye_hw, кромки скруглены;
    стержень — профиль prof [(t, полувысота)] толщиной 2·web_hw, переход в проушины галтелью fillet; pocket [(t, полувысота)] —
    карманы двутавра глубиной до стенки (полутолщина стенки pocket_hw) с обеих сторон. Расточки — точные (EXACT)."""
    A, Fp, n = Vector(A), Vector(Fp), Vector(n).normalized()
    u = (Fp - A); L = u.length; u.normalize()
    v = n.cross(u).normalized()
    E = np.array([list(u), list(v), list(n)]).T
    g = Grid(A, E, (-eye_ro, -eye_ro, -eye_hw), (L + eye_ro, eye_ro, eye_hw), step)
    P = g.P
    eyes = np.minimum(cyl(P, (0, 0, 0), 2, eye_ro, -eye_hw, eye_hw, r_edge), cyl(P, (L, 0, 0), 2, eye_ro, -eye_hw, eye_hw, r_edge))
    poly = [(t, h) for t, h in prof] + [(t, -h) for t, h in prof[::-1]]
    shank = extrude(poly2d(P[:, :2], poly), P[:, 2], -web_hw, web_hw, r_edge)
    F = smin(eyes, shank, fillet)
    if pocket:
        pts, pw = pocket
        pp = [(t, h) for t, h in pts] + [(t, -h) for t, h in pts[::-1]]
        d2 = poly2d(P[:, :2], pp)
        for sg in (1, -1):
            pk = extrude(d2, P[:, 2], pw if sg > 0 else -web_hw - 0.02, web_hw + 0.02 if sg > 0 else -pw, 0.004)
            F = smax(F, -pk, 0.006)
    for t in (0.0, L):                                       # черновая расточка (дальше — точная EXACT)
        F = np.maximum(F, -cyl(P, (t, 0, 0), 2, bore_r - 0.004, -eye_hw - 0.01, eye_hw + 0.01))
    bm = g.mesh(F)
    for c in (A, Fp):
        bool_bm(bm, _cyl_bm(c, n, bore_r, 2 * eye_hw + 0.02), 'DIFFERENCE')
    return bm


def slim(bm, err=0.05e-3, log=None):
    """Разгрузка сетки поля расстояний: слияние рёбер с отклонением формы ≤ err (м), 0,05 мм — допуск заказчика от 21.12.2026. Возвращает новую сетку;
    если она незамкнута или объём ушёл больше чем на 0,02 % — исходную. Нужна до булевых операций: EXACT на сетке 1,3 млн граней берёт 10 ГБ."""
    import bmesh
    try:
        import meshoptimizer as MO
    except ImportError:
        print("разгрузка: нет пакета meshoptimizer, сетка без изменений"); return bm
    bm.verts.index_update()
    X = np.array([v.co[:] for v in bm.verts], np.float32); F = np.array([[l.vert.index for l in q] for f in bm.faces for q in ([f.loops] if len(f.verts) == 3 else [[f.loops[0], f.loops[i], f.loops[i + 1]] for i in range(1, len(f.verts) - 1)])], np.uint32)
    def vol(A, G):
        P = A[G].astype(float); return float(np.einsum('ij,ij->i', P[:, 0], np.cross(P[:, 1], P[:, 2])).sum() / 6.0)
    ext = float((X.max(0) - X.min(0)).max()); out = np.zeros(F.size, np.uint32); er = np.zeros(1, np.float32)
    n = MO.simplify(out, F.reshape(-1).copy(), X, target_index_count=3000, target_error=err / ext, result_error=er)
    G = out[:n].reshape(-1, 3); use = np.unique(G); mp = np.full(len(X), -1, np.int64); mp[use] = np.arange(len(use)); nb = bmesh.new()
    vs = [nb.verts.new(tuple(map(float, X[i]))) for i in use]
    for a, b, c in mp[G]:
        try:
            nb.faces.new((vs[a], vs[b], vs[c]))
        except ValueError:
            pass
    bad = sum(len(e.link_faces) != 2 for e in nb.edges); dv = vol(X, G) / vol(X, F) - 1
    if log:
        print("разгрузка", log, len(F), "→", len(nb.faces), "ошибка %.3f мм" % (float(er[0]) * ext * 1e3), "незамкнутых", bad, "объём %+.4f %%" % (dv * 100))
    if bad or abs(dv) > 2e-4:
        nb.free(); return bm
    return nb
