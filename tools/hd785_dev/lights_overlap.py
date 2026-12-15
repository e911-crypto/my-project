"""Пересечения треугольников: узел освещения (lights) × шасси (chassis). Работает на bpy-объектах в памяти.

Метод (как tools/blender/check_penetration.py):
  1) кандидаты — пары треугольников с пересекающимися ограничивающими боксами (BVH overlap);
  2) точное пересечение — рёбра одного треугольника против другого (Меллер–Трумбор, векторно, numpy);
  3) глубина пары — максимум по вершинам каждого треугольника, лежащим внутри другой детали
     (чётность лучей), расстояние до ближайшей поверхности другой детали.
Пара считается проникновением при глубине >= THR (2 мм). Отдельно считаются все точные пересечения (любая глубина).
Ограничение: чётность лучей и глубина по вершинам — оценка; тонкая пластина, пересечённая ребром без вершин внутри,
даёт глубину 0 (поэтому выводится и число точных пересечений).
"""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

EPS = 1e-6
THR = 0.002                                   # порог глубины, м (2 мм)
RAY = Vector((0.31, 0.57, 0.76)).normalized()  # луч общего направления (без осевых совпадений с рёбрами)


def mesh_tris(objs):
    """Мировые вершины, треугольники (индексы в общем массиве) и номер объекта для каждого треугольника."""
    Vs, Ts, OWN = [], [], []
    off = 0
    for k, o in enumerate(objs):
        me = o.data
        me.calc_loop_triangles()
        mw = o.matrix_world
        V = np.array([tuple(mw @ v.co) for v in me.vertices], dtype=np.float64).reshape(-1, 3)
        T = np.array([tuple(t.vertices) for t in me.loop_triangles], dtype=np.int64).reshape(-1, 3)
        Vs.append(V)
        if len(T):
            Ts.append(T + off)
            OWN.append(np.full(len(T), k, dtype=np.int64))
        off += len(V)
    return np.vstack(Vs), np.vstack(Ts), np.concatenate(OWN)


def seg_hits(P, Q, A, B, C):
    """Отрезок PQ пересекает треугольник ABC строго внутри (векторно, по строкам)."""
    e1, e2 = B - A, C - A
    d = Q - P
    h = np.cross(d, e2)
    det = np.einsum('ij,ij->i', e1, h)
    ok = np.abs(det) > 1e-18
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    tv = P - A
    u = np.einsum('ij,ij->i', tv, h) * inv
    q = np.cross(tv, e1)
    v = np.einsum('ij,ij->i', d, q) * inv
    t = np.einsum('ij,ij->i', e2, q) * inv
    return ok & (u > EPS) & (v > EPS) & (u + v < 1 - EPS) & (t > EPS) & (t < 1 - EPS)


def inside(tree, p):
    """Точка внутри закрытой поверхности дерева: нечётное число пересечений луча."""
    n = 0
    origin = Vector(p)
    for _ in range(1000):
        loc, nrm, idx, dist = tree.ray_cast(origin, RAY)
        if idx is None:
            break
        n += 1
        origin = loc + RAY * 1e-6
    return n % 2 == 1


def analyze(lights, chassis, thr=THR):
    VL, TL, OL = mesh_tris(lights)
    VC, TC, OC = mesh_tris(chassis)
    tL = BVHTree.FromPolygons([tuple(v) for v in VL], [tuple(t) for t in TL], all_triangles=True)
    tC = BVHTree.FromPolygons([tuple(v) for v in VC], [tuple(t) for t in TC], all_triangles=True)
    cand = tL.overlap(tC)
    res = dict(tris_lights=int(len(TL)), tris_chassis=int(len(TC)), candidates=len(cand),
               isect_pairs=0, deep_pairs=0, max_depth_mm=0.0, by_light_object={})
    if not cand:
        return res
    P = np.array(cand, dtype=np.int64)
    a, b = P[:, 0], P[:, 1]
    A = VL[TL[a]]
    B = VC[TC[b]]
    hit = np.zeros(len(P), dtype=bool)
    for k in range(3):
        hit |= seg_hits(A[:, k], A[:, (k + 1) % 3], B[:, 0], B[:, 1], B[:, 2])
        hit |= seg_hits(B[:, k], B[:, (k + 1) % 3], A[:, 0], A[:, 1], A[:, 2])
    H = np.where(hit)[0]
    res['isect_pairs'] = int(len(H))
    cacheL, cacheC = {}, {}
    deep = 0
    maxd = 0.0
    per = {}
    for h in H:
        d = 0.0
        for vi in TL[a[h]]:
            vi = int(vi)
            if vi not in cacheL:
                p = VL[vi]
                cacheL[vi] = tC.find_nearest(tuple(p))[3] if inside(tC, p) else 0.0
            d = max(d, cacheL[vi])
        for vj in TC[b[h]]:
            vj = int(vj)
            if vj not in cacheC:
                p = VC[vj]
                cacheC[vj] = tL.find_nearest(tuple(p))[3] if inside(tL, p) else 0.0
            d = max(d, cacheC[vj])
        maxd = max(maxd, d)
        if d >= thr:
            deep += 1
            nm = lights[int(OL[a[h]])].name
            per[nm] = per.get(nm, 0) + 1
    res['deep_pairs'] = int(deep)
    res['max_depth_mm'] = round(float(maxd) * 1000.0, 3)
    res['by_light_object'] = dict(sorted(per.items(), key=lambda kv: -kv[1])[:15])
    return res
