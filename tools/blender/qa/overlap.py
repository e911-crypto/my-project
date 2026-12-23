"""Быстрая проверка пересечений (22.12.2026): пересекающиеся треугольники двух деталей ищет BVHTree.overlap (Си, секунды на узел), глубина считается
только по вершинам этих треугольников. Полное вложение (деталь целиком внутри другой) — по нескольким точкам.
  BLEND=… A=коллекции[/regex имени] B=коллекции[/regex] [SKIP=regex] [DEPTH=0.5 мм] [NP=400] python3 overlap.py
A × B, пара из одного узла считается один раз. Вывод: глубина, мм; число вершин; детали. Посадки «болт × резьба» дают ≤ 0,6 шага резьбы."""
import os
import random
import re
import sys
import time

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

t0 = time.time(); bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"]); random.seed(1)


def pick(s):
    c, _, r = s.partition("/"); c = set(c.split(",")) if c else None; r = re.compile(r) if r else None
    return [o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.polygons) and not (o.get('hide') is True or (o.hide_render and any(k.name in ('wheel_front', 'wheel_outer', 'wheel_inner') for k in o.users_collection))) and (not c or any(k.name in c for k in o.users_collection)) and (not r or r.search(o.name))]


skip = re.compile(os.environ["SKIP"]) if os.environ.get("SKIP") else None; dmin = float(os.environ.get("DEPTH", "0.5")) / 1000; NP = int(os.environ.get("NP", "400"))
A = [o for o in pick(os.environ["A"]) if not (skip and skip.search(o.name))]; B = [o for o in pick(os.environ.get("B", "")) if not (skip and skip.search(o.name))]
W, BB, T, TR = {}, {}, {}, {}


def world(o):
    if o.name not in W:
        V = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", V); m = np.array(o.matrix_world); W[o.name] = V.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    return W[o.name]


def box(o):
    if o.name not in BB:
        m = np.array(o.matrix_world); C = np.array([c[:] for c in o.bound_box]) @ m[:3, :3].T + m[:3, 3]; BB[o.name] = (C.min(0), C.max(0))
    return BB[o.name]


def tree(o):
    if o.name not in T:
        me = o.data; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); t = t.reshape(-1, 3); TR[o.name] = t
        T[o.name] = BVHTree.FromPolygons([Vector(p) for p in world(o)], t.tolist(), all_triangles=True)
    return T[o.name]


DIRS = [Vector(d).normalized() for d in ((0.731, 0.412, 0.544), (-0.377, 0.823, 0.425), (0.291, -0.518, 0.804), (-0.642, -0.335, -0.690), (0.517, 0.683, -0.516))]


def inside(t, p):
    v = 0
    for d in DIRS:
        n = 0; q = p.copy()
        for _ in range(200):
            h = t.ray_cast(q, d)
            if h[0] is None:
                break
            n += 1; q = h[0] + d * 1e-5
        v += n % 2
    return v >= 4


la = np.array([box(o)[0] for o in A]); ha = np.array([box(o)[1] for o in A]); lb = np.array([box(o)[0] for o in B]); hb = np.array([box(o)[1] for o in B])
res = []; done = set(); nc = 0
for i, a in enumerate(A):
    for j in np.nonzero(((la[i] < hb) & (lb < ha[i])).all(1))[0]:
        b = B[j]
        if a is b or (b.name, a.name) in done:
            continue
        done.add((a.name, b.name)); nc += 1; ta, tb = tree(a), tree(b); ov = ta.overlap(tb); worst, cnt = 0.0, 0
        if ov:
            S = ((a, tb, b, {k for f, _ in ov for k in TR[a.name][f]}), (b, ta, a, {k for _, f in ov for k in TR[b.name][f]}))
        else:
            S = tuple((s, t, d, set(random.sample(range(len(world(s))), min(6, len(world(s)))))) for s, t, d in ((a, tb, b), (b, ta, a)))
        for s, t, d, I in S:
            c0, w0 = cnt, worst; I = list(I); I = I if len(I) <= NP else random.sample(I, NP); lo, hi = box(d)
            for k in I:
                p = world(s)[k]
                if (p < lo).any() or (p > hi).any():
                    continue
                q = Vector(p); near = t.find_nearest(q)[3]
                if near > dmin and inside(t, q):
                    cnt += 1; worst = max(worst, near)
            if not ov and cnt - c0 < 0.7 * len(I):          # треугольники не пересекаются: деталь либо целиком внутри, либо снаружи — 1–2 вершины ложные
                cnt, worst = c0, w0
        if cnt:
            res.append((worst, cnt, a.name, b.name))
for w, c, a, b in sorted(res, reverse=True)[:int(os.environ.get("TOP", "80"))]:
    print("IN %6.2f мм  %4d верш.  %s  x  %s" % (w * 1000, c, a[:62], b[:62]))
print("PAIRS", len(res), "из", nc, "соседних;", len(A), "×", len(B), "деталей; %.0f с" % (time.time() - t0))
