"""Проверка пересечений деталей заднего колеса HD785-7 по геометрии (не по ограничивающим объёмам).

  export PYTHONPATH=bpy_site:mp_site   (модуль bpy; см. docs/hd785_twin.md)
  python tools/blender/check_penetration.py -- <папка для отчёта>

Для каждой пары деталей:
  1) кандидаты — пересечения BVH-деревьев треугольников;
  2) точное пересечение — рёбра одного треугольника против другого (тест Меллера–Трумбора, векторно, numpy);
  3) глубина — для вершин одной детали, лежащих внутри другой (чётность лучей), расстояние до ближайшей поверхности.

Касание по общей поверхности (посадка без зазора, сетка с хордами) даёт глубину ~0,06 мм и считается посадкой.
Порог проникновения — 0,5 мм. Пары с глубиной ≥ 0,5 мм выводятся в отчёт; код возврата 1, если такие есть.
"""
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402  (модуль Blender)
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
import hd785_wheel as HW  # noqa: E402
from mlib import reset, std_mats, collection  # noqa: E402

PEN_MM = 0.5                     # порог проникновения, мм
EPS = 1e-6
RAY_DIR = Vector((0.5774, 0.5774, 0.5774))


def geom(o):
    """Вершины (мировые), треугольники и BVH-дерево."""
    me = o.data
    me.calc_loop_triangles()
    mw = o.matrix_world
    V = np.array([tuple(mw @ v.co) for v in me.vertices], dtype=np.float64)
    T = np.array([tuple(t.vertices) for t in me.loop_triangles], dtype=np.int64)
    tree = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(t) for t in T], all_triangles=True)
    return V, T, tree


def seg_hits(P, Q, A, B, C):
    """Ребро PQ пересекает треугольник ABC строго внутри (векторно)."""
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


def tri_hits(TA, TB):
    mask = np.zeros(len(TA), dtype=bool)
    for k in range(3):
        mask |= seg_hits(TA[:, k], TA[:, (k + 1) % 3], TB[:, 0], TB[:, 1], TB[:, 2])
        mask |= seg_hits(TB[:, k], TB[:, (k + 1) % 3], TA[:, 0], TA[:, 1], TA[:, 2])
    return mask


def inside(tree, p):
    """Чётность пересечений луча с поверхностью: True — точка внутри тела."""
    n, o = 0, Vector(p)
    for _ in range(200):
        loc, _, _, _ = tree.ray_cast(o, RAY_DIR)
        if loc is None:
            break
        n += 1
        o = loc + RAY_DIR * 1e-7
    return n % 2 == 1


def depth_of(Va, Pb, bb):
    """Максимальная глубина вершин A внутри B, м, и их число."""
    lo, hi = bb
    dmax, cnt = 0.0, 0
    for i, v in enumerate(Va):
        if not (np.all(v >= lo) and np.all(v <= hi)):
            continue
        p = Vector(tuple(v))
        if inside(Pb, p):
            cnt += 1
            dmax = max(dmax, Pb.find_nearest(p)[3])
    return dmax, cnt


def main():
    out = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '.'
    reset()
    M = std_mats()
    c = collection("w")
    HW.build_wheel(c, "rear", M, 1.345, HW.W_TIRE)
    # шины и протектор не проверяются: контакт обода с шиной по конструкции
    objs = [o for o in c.objects if o.type == 'MESH' and not o.name.startswith(('wheel_tire', 'wheel_lug'))]
    G = {o.name: geom(o) for o in objs}
    names = list(G)
    rows = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            Va, Ta, Pa = G[a]
            Vb, Tb, Pb = G[b]
            ov = Pa.overlap(Pb)
            if not ov:
                continue
            ia = np.array([p[0] for p in ov])
            ib = np.array([p[1] for p in ov])
            m = tri_hits(Va[Ta[ia]], Vb[Tb[ib]])
            if not m.any():
                continue
            d1, c1 = depth_of(Va, Pb, (Vb.min(axis=0), Vb.max(axis=0)))
            d2, c2 = depth_of(Vb, Pa, (Va.min(axis=0), Va.max(axis=0)))
            rows.append((max(d1, d2) * 1000.0, c1 + c2, int(m.sum()), a, b))
    rows.sort(reverse=True)
    deep = [r for r in rows if r[0] >= PEN_MM]
    lines = ["ПАРЫ С ПЕРЕСЕЧЕНИЕМ: %d; из них с глубиной >= %.1f мм: %d" % (len(rows), PEN_MM, len(deep))]
    for d, cnt, h, a, b in rows:
        tag = "ПРОНИКНОВЕНИЕ" if d >= PEN_MM else "посадка"
        lines.append("%-12s глубина %7.3f мм, вершин внутри %4d, рёбер %5d | %s | %s" % (tag, d, cnt, h, a, b))
    text = "\n".join(lines) + "\n"
    print(text)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "penetration.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    sys.exit(1 if deep else 0)


if __name__ == "__main__":
    main()
