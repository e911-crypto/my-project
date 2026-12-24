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
        F = np.asarray(peval(fn, C * k), float) / k; near = np.abs(F) < hd
        for (a, b, c), (d, e, f), v in zip(ix[~near], hi[~near], F[~near]):
            vol[a:d, b:e, c:f] = v
        I = np.nonzero(near)[0]; q = 0
        while q < len(I):
            blk = I[q:q + max(1, batch // B ** 3)]; q += len(blk); P = []
            for i in blk:
                (a, b, c), (d, e, f) = ix[i], hi[i]; U, V, W = np.meshgrid(self.ax[0][a:d], self.ax[1][b:e], self.ax[2][c:f], indexing='ij'); P.append(np.stack([U.ravel(), V.ravel(), W.ravel()], 1))
            R = np.asarray(peval(fn, np.concatenate(P) * k), float) / k; o = 0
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


def shells(F, n):
    """Связные оболочки сетки: [номера граней] по убыванию; F — (m, 3)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    g = coo_matrix((np.ones(2 * len(F), np.int8), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), shape=(n, n)); _, lab = connected_components(g, directed=False)
    u, c = np.unique(lab[F[:, 0]], return_counts=True); return [np.flatnonzero(lab[F[:, 0]] == k) for k in u[np.argsort(-c)]]


def euler(F):
    """(незамкнутых рёбер, род) сетки (m, 3) из одной оболочки."""
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); _, c = np.unique(e[:, 0].astype(np.int64) << 32 | e[:, 1], return_counts=True)
    return int((c != 2).sum()), 1 - (len(np.unique(F)) - len(c) + len(F)) / 2


def slim_np(X, F, err=0.05e-3, near=12e-3, tries=5, nor=None, dn=0.03):
    """nor — нормали вершин: слияние держит и отклонение нормали ≤ dn (0,03 ≈ 1,7°), иначе длинный треугольник плоскости захватывает начало галтели и блик рвётся.
    Слияние рёбер с отклонением ≤ err (м). Где упрощение сводит два листа поверхности к одному ребру (четыре грани на ребро), участок радиусом near остаётся
    исходным: он вынимается, остальное упрощается с закреплённой границей."""
    try:
        import meshoptimizer as MO
    except ImportError:
        print("разгрузка: нет пакета meshoptimizer, сетка без изменений"); return F
    if nor is not None:                                                                      # в пакете не заданы типы аргументов этой функции
        import ctypes as ct; import meshoptimizer.simplifier as MS; f_, u_, z_ = ct.POINTER(ct.c_float), ct.POINTER(ct.c_uint), ct.c_size_t; q = MS.lib.meshopt_simplifyWithAttributes; q.restype = z_
        q.argtypes = [u_, u_, z_, f_, z_, z_, f_, z_, f_, z_, ct.POINTER(ct.c_ubyte), z_, ct.c_float, ct.c_uint, f_]
    X = X.astype(np.float32); F = F.astype(np.uint32); ext = float((X.max(0) - X.min(0)).max()); C = X[F].mean(1); keep = np.zeros(len(F), bool); H = F
    for _ in range(tries):
        Q = F[~keep]; out = np.zeros(Q.size, np.uint32)
        op = MO.SIMPLIFY_LOCK_BORDER if keep.any() else 0
        n = MO.simplify(out, Q.reshape(-1).copy(), X, target_index_count=3000, target_error=err / ext, options=op) if nor is None else MO.simplify_with_attributes(out, Q.reshape(-1).copy(), X, nor.astype(np.float32).copy(), np.full(3, err / ext / dn, np.float32), target_index_count=3000, target_error=err / ext, options=op)
        H = np.concatenate([F[keep], out[:n].reshape(-1, 3)])
        e = np.sort(np.concatenate([H[:, [0, 1]], H[:, [1, 2]], H[:, [2, 0]]]), 1).astype(np.int64); k, c = np.unique(e[:, 0] << 32 | e[:, 1], return_counts=True); b = k[c != 2]
        if not len(b):
            return H
        for q in b:
            for v in (q >> 32, q & 0xffffffff):
                keep |= np.linalg.norm(C - X[v], axis=1) < near
    return F


def _unit(g):
    return g / np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]


def peval(field, P, block=60000, workers=4):
    """Поле в точках P блоками в нескольких потоках (numpy отпускает блокировку на больших массивах)."""
    if len(P) <= block:
        return field(P) if len(P) else np.zeros(0)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(workers) as ex:
        return np.concatenate(list(ex.map(lambda i: field(P[i:i + block]), range(0, len(P), block))))


def field_grad(field, P, h=0.05):
    """Градиент поля (единицы поля) по четырём точкам правильного тетраэдра."""
    g = np.zeros((len(P), 3))
    for t in ((1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)):
        t = np.array(t, float); g += peval(field, P + t * h)[:, None] * t
    return g / (4 * h)


def on_field(field, P, n=2, lim=0.6, tol=0.004):
    """Сдвиг точек на поверхность поля по градиенту (не дальше lim за шаг): у маршевых кубов вершины у галтелей отходят до 0,7 мм."""
    P = P.copy()
    for _ in range(n):
        v = peval(field, P); w = np.where(np.abs(v) > tol)[0]
        if not len(w):
            break
        g = field_grad(field, P[w]); d = -(v[w] / np.maximum((g * g).sum(1), 0.09))[:, None] * g; P[w] += d * np.minimum(1.0, lim / np.maximum(np.linalg.norm(d, axis=1), 1e-9))[:, None]
    return P


def refine_field(field, P, F, N, ang=8.0, tol=0.08, lmin=2.4, rounds=6, tooth=10.0, cut=False):
    """Деление рёбер, на середине которых нормаль поля расходится со средней нормалью концов больше ang° или поверхность дальше tol (23.12.2026: после облегчения
    длинные треугольники заходили с плоскости в галтель — рваные блики вдоль рёбер). Деление общее для обеих граней ребра, сетка остаётся замкнутой, род тот же."""
    F = F.astype(np.int64); fresh = np.ones(len(F), bool); cast = np.ones(len(F), bool)
    if cut:                                                                                  # после вырезов: делятся только рёбра между двумя литыми гранями
        cast = (np.abs(peval(field, P)) < 0.15)[F].all(1); cast[cast] = np.abs(peval(field, P[F[cast]].mean(1))) < 0.3
    for _ in range(rounds):
        E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); key, inv = np.unique(E[:, 0] * len(P) + E[:, 1], return_inverse=True); inv = inv.reshape(3, -1).T; U = np.stack([key // len(P), key % len(P)], 1)
        new = np.zeros(len(U), bool); new[inv[fresh & cast]] = True; new &= np.bincount(inv[cast].ravel(), minlength=len(U)) == 2; c = np.where(new & (np.linalg.norm(P[U[:, 0]] - P[U[:, 1]], axis=1) > lmin))[0]; M = (P[U[c, 0]] + P[U[c, 1]]) / 2; fv = np.abs(peval(field, M))
        cs = (_unit(field_grad(field, M)) * _unit(N[U[c, 0]] + N[U[c, 1]])).sum(1) if len(M) else np.zeros(0); Lc = np.linalg.norm(P[U[c, 0]] - P[U[c, 1]], axis=1); m = ((cs < np.cos(np.radians(np.minimum(ang, np.maximum(tooth / np.maximum(Lc, 1e-6), 0.7))))) | (fv > tol)) & (fv < 0.6); c = c[m]      # длинное ребро — допуск строже: виден размер «зуба» = угол × длина
        if not len(c):
            break
        Q = on_field(field, M[m]); idx = np.full(len(U), -1); idx[c] = len(P) + np.arange(len(c)); P = np.concatenate([P, Q]); N = np.concatenate([N, _unit(field_grad(field, Q))])
        e = idx[inv]; cnt = (e >= 0).sum(1); out = [F[cnt == 0]]; z = cnt == 3; a, b, d = F[z].T; x, y, w = e[z].T; out += [np.stack(q, 1) for q in ((a, x, w), (x, b, y), (w, y, d), (x, y, w))]
        for r in range(3):                                                                     # одно деление — ребро r; два — рёбра r и r + 1, четырёхугольник по короткой диагонали
            i0, i1, i2 = r, (r + 1) % 3, (r + 2) % 3
            z = (cnt == 1) & (e[:, r] >= 0); a, b, d, x = F[z][:, i0], F[z][:, i1], F[z][:, i2], e[z][:, r]; out += [np.stack((a, x, d), 1), np.stack((x, b, d), 1)]
            z = (cnt == 2) & (e[:, i2] < 0); a, b, d, x, y = F[z][:, i0], F[z][:, i1], F[z][:, i2], e[z][:, i0], e[z][:, i1]; out.append(np.stack((x, b, y), 1)); s = np.linalg.norm(P[a] - P[y], axis=1) < np.linalg.norm(P[x] - P[d], axis=1); q = ~s
            out += [np.stack((a[s], x[s], y[s]), 1), np.stack((a[s], y[s], d[s]), 1), np.stack((a[q], x[q], d[q]), 1), np.stack((x[q], y[q], d[q]), 1)]
        F = np.concatenate(out); fresh = np.arange(len(F)) >= len(out[0]); cast = np.r_[cast[cnt == 0], np.ones(len(F) - len(out[0]), bool)]
    return P, F, N


def refine_cast(X, F, field, k=1e3, log=None, **kw):
    """Деление литых граней готовой детали ПОСЛЕ вырезов (23.12.2026: решатель MANIFOLD склеивает грани на плоских местах, деление до вырезов пропадало)."""
    P = X.astype(float) * k; e = euler(F); P2, F2, _ = refine_field(field, P, F, _unit(field_grad(field, P)), cut=True, **kw); assert euler(F2) == e, "деление изменило топологию"
    if log:
        print("ДЕЛЕНИЕ", log, "граней", len(F), "→", len(F2), flush=True)
    return P2 / k, F2


def cast_np(field, lo, hi, step, err=0.05e-3, k=1e3, log=None, dn=0.005, ang=8.0, tooth=10.0):
    """Отливка по полю без bmesh (1,4 млн граней — меньше 1 ГБ): маршевые кубы → самая большая оболочка → слияние рёбер с отклонением ≤ err, м
    (0,05 мм — допуск заказчика от 21.12.2026). Род и замкнутость до и после обязаны совпасть, иначе допуск уменьшается. → (точки, грани), м."""
    from skimage.measure import marching_cubes
    G = Grid((0, 0, 0), np.eye(3), lo, hi, step); vol = G.eval_fn(field, k).reshape(tuple(G.n)); vol[0] = vol[-1] = 1.0; vol[:, 0] = vol[:, -1] = 1.0; vol[:, :, 0] = vol[:, :, -1] = 1.0
    X, F, _, _ = marching_cubes(vol, 0.0, spacing=(G.step,) * 3); del vol; X = (X + G.lo).astype(np.float32); F = F[:, [0, 2, 1]].astype(np.uint32)
    volume = lambda A, Q: float(np.einsum("ij,ij->i", A[Q[:, 0]].astype(float), np.cross(A[Q[:, 1]].astype(float), A[Q[:, 2]].astype(float))).sum() / 6)
    sh = shells(F, len(X)); F = F[sh[0]]; F = F if volume(X, F) > 0 else F[:, ::-1].copy(); e0, g0 = euler(F); v0 = volume(X, F); ext = float((X.max(0) - X.min(0)).max()); best = F
    nor = None
    if dn:                                                                                    # нормали — градиент поля: нормали по сетке объёма у галтелей ошибаются на десятки градусов
        used = np.zeros(len(X), bool); used[F] = True; P = X.astype(float) * k; P[used] = on_field(field, P[used]); X = (P / k).astype(np.float32); v1 = volume(X, F); nor = np.zeros(P.shape, np.float32); nor[used] = _unit(field_grad(field, P[used]))
        v0 = v1
    best = slim_np(X, F, err, nor=nor, dn=dn or 1); H = best if euler(best) == (e0, g0) and abs(volume(X, best) / v0 - 1) < 3e-4 else F; best = H; nh = len(H)
    if dn and ang:
        P2, F2, _ = refine_field(field, X.astype(float) * k, H, nor.astype(float), ang=ang, tooth=tooth); assert euler(F2) == (e0, g0), "деление изменило топологию"; X, best = (P2 / k).astype(np.float32), F2
    u, inv = np.unique(best, return_inverse=True)
    if log:
        print("ОТЛИВКА", log, "оболочки", [len(s) for s in sh[:5]], "незамкнутых", e0, "род", g0, "граней", len(F), "→", nh, "→", len(best), "объём %.0f см³, %+.4f %%" % (v0 * 1e6, 100 * (volume(X, best) / v0 - 1)), flush=True)
    return X[u], inv.reshape(-1, 3)


def field_normals(me, field, to_local, k=1e3, tol=0.25, amax=40.0, h=0.05, log=None):
    """Нормали углов литой поверхности — из градиента поля (23.12.2026: после слияния рёбер средние нормали длинных треугольников давали «рваные» кромки рёбер на рендере,
    форма при этом верна). to_local(X) — оси сетки → оси поля; поле в мм при k = 1e3. Обработанные грани (поле в середине или вершинах дальше tol от 0) не трогаются."""
    n, m, L = len(me.vertices), len(me.polygons), len(me.loops); X = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", X); X = X.reshape(-1, 3).astype(float); lv = np.empty(L, np.int32); me.loops.foreach_get("vertex_index", lv)
    ls = np.empty(m, np.int32); lt = np.empty(m, np.int32); me.polygons.foreach_get("loop_start", ls); me.polygons.foreach_get("loop_total", lt); fn = np.empty(m * 3, np.float32); me.polygons.foreach_get("normal", fn); fn = fn.reshape(-1, 3)
    P = to_local(X) * k; ev = lambda Q: peval(field, Q)
    fid = np.repeat(np.arange(m), lt); cen = np.zeros((m, 3)); np.add.at(cen, fid, P[lv]); cen /= lt[:, None]; fv = np.abs(ev(P)) < tol; bad = np.zeros(m, int); np.add.at(bad, fid, ~fv[lv]); ok = bad == 0; ok[ok] = np.abs(ev(cen[ok])) < tol
    use = np.zeros(n, bool); use[lv[ok[fid]]] = True; T = np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]], float); g = np.zeros((n, 3)); Q = P[use]
    for t in T:
        g[use] += ev(Q + t * h)[:, None] * t
    A = to_local(np.eye(3)) - to_local(np.zeros((3, 3))); g = g @ A.T; g /= np.maximum(np.linalg.norm(g, axis=1), 1e-12)[:, None]                       # поворот обратно: строки A — образы осей сетки
    N = np.empty(L * 3, np.float32); me.corner_normals.foreach_get("vector", N); N = N.reshape(-1, 3); take = ok[fid] & ((g[lv] * fn[fid]).sum(1) > math.cos(math.radians(amax))); N[take] = g[lv][take]; me.normals_split_custom_set(N.tolist())
    if log:
        print("НОРМАЛИ", log, "граней литья %.1f %%, углов по полю %.1f %%" % (100 * ok.mean(), 100 * take.mean()), flush=True)
    return take


def cut_manifold(X, F, holes, seg=32, log=None, ph=0.0371):
    """Вырезы цилиндрами [(точка, ось внутрь, r, глубина[, r внутр. — кольцевая канавка])] или брусом [(нижний угол, верхний угол)], м, решателем MANIFOLD (быстро, память малая). Пересекающиеся резцы идут разными проходами; объём сверяется
    в каждом проходе, замкнутость и род — в конце. → (точки, грани, род)."""
    import bpy
    seg_ = lambda h: (np.array(h[0], float) - np.array(h[1], float) * 1e-3, np.array(h[0], float) + np.array(h[1], float) * h[3])
    def near(a, b):
        if len(a) == 2 or len(b) == 2:
            return True
        A, B = (np.linspace(*seg_(q), 24) for q in (a, b)); return np.linalg.norm(A[:, None] - B[None], axis=2).min() < a[2] + b[2] + 1.5e-3
    groups = []
    for h in holes:
        for g in groups:
            if not any(near(h, q) for q in g):
                g.append(h); break
        else:
            groups.append([h])
    me = bpy.data.meshes.new("cm"); me.from_pydata(X, [], F); ob = bpy.data.objects.new("cm", me); bpy.context.scene.collection.objects.link(ob)
    def tri(m):
        m.calc_loop_triangles(); Q = np.empty(len(m.loop_triangles) * 3, np.int32); m.loop_triangles.foreach_get("vertices", Q); P = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", P); return P.reshape(-1, 3), Q.reshape(-1, 3)
    volume = lambda A, Q: float(np.einsum("ij,ij->i", A[Q[:, 0]].astype(float), np.cross(A[Q[:, 1]].astype(float), A[Q[:, 2]].astype(float))).sum() / 6)
    v = volume(*tri(me))
    for gi, g in enumerate(groups):
        P, Q = [], []; s = 0.0
        for j, h in enumerate(g):
            if len(h) == 2:                                                                   # плоскость фрезерования: брус
                lo, hi = np.array(h[0], float), np.array(h[1], float); s += np.prod(hi - lo); b = len(P)
                P += [np.array([(lo, hi)[i][0], (lo, hi)[k][1], (lo, hi)[l][2]]) for i in (0, 1) for k in (0, 1) for l in (0, 1)]
                Q += [tuple(b + i for i in q) for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]; continue
            a = np.array(h[1], float); a /= np.linalg.norm(a); q = np.array([1.0, 0, 0]) if abs(a[0]) < 0.9 else np.array([0, 1.0, 0]); x = q - a * (q @ a); x /= np.linalg.norm(x); y = np.cross(a, x)
            sg = seg if h[2] < 0.03 else 144 if h[2] < 0.15 else 288                                                  # расточки — мельче
            b, r, l0 = len(P), h[2], np.array(h[0], float) - a * 1e-3; t = 2 * np.pi * np.arange(sg) / sg + ph + 0.013 * j; s += np.pi * r * r * h[3]
            if len(h) > 4:                                                                    # канавка: кольцо r…h[4]
                m = 96; t = 2 * np.pi * np.arange(m) / m + ph; s -= np.pi * h[4] ** 2 * h[3]
                P += [l0 + a * z + q_ * (np.cos(c) * x + np.sin(c) * y) for z, q_ in ((0.0, r), (h[3] + 1e-3, r), (h[3] + 1e-3, h[4]), (0.0, h[4])) for c in t]
                Q += [(b + m * k + i, b + m * k + (i + 1) % m, b + m * ((k + 1) % 4) + (i + 1) % m, b + m * ((k + 1) % 4) + i) for k in range(4) for i in range(m)]; continue
            P += [l0 + r * (np.cos(c) * x + np.sin(c) * y) for c in t] + [l0 + a * (h[3] + 1e-3) + r * (np.cos(c) * x + np.sin(c) * y) for c in t]
            Q += [tuple(b + i for i in range(sg))[::-1], tuple(b + sg + i for i in range(sg))] + [(b + i, b + (i + 1) % sg, b + sg + (i + 1) % sg, b + sg + i) for i in range(sg)]
        mc = bpy.data.meshes.new("cc"); mc.from_pydata(P, [], Q); oc = bpy.data.objects.new("cc", mc); bpy.context.scene.collection.objects.link(oc)
        m = ob.modifiers.new("b", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "MANIFOLD"; m.object = oc; new = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        ob.modifiers.clear(); old = ob.data; ob.data = new; bpy.data.meshes.remove(old); bpy.data.objects.remove(oc, do_unlink=True); bpy.data.meshes.remove(mc); w = volume(*tri(new))
        if not v - 1.02 * s <= w < v:
            raise RuntimeError("проход %d: объём %.1f → %.1f см³ при вырезах до %.1f" % (gi, v * 1e6, w * 1e6, s * 1e6))
        v = w
    X0, F0 = X, F; X, F = tri(ob.data); me = ob.data; bpy.data.objects.remove(ob, do_unlink=True); bpy.data.meshes.remove(me); e, g = euler(F)
    if e and ph < 0.17:                                                                 # касание рёбер в одной точке лечится поворотом граней резца
        return cut_manifold(X0, F0, holes, seg, log, ph + 0.0171)
    if log:
        print("ВЫРЕЗЫ", log, len(holes), "проходов", len(groups), "незамкнутых", e, "род", g, "граней", len(F), "объём %.0f см³" % (v * 1e6), flush=True)
    return X, F, g
