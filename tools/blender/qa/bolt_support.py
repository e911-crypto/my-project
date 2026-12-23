"""Во что вкручен каждый болт узла (23.12.2026): python3 bolt_support.py <узел.blend> <regex болтов> <сосед.blend> …
Вдоль стержня через 2 мм берутся точки: на оси (металл на оси = нет отверстия) и кольцо из 8 точек на 0,9 мм снаружи стержня
(металл кольцом = отверстие в этой детали). Вывод по болту: зажатые детали, длина в последней детали / d, «НЕТ ОТВЕРСТИЯ», «ВИСИТ».
Точка внутри детали — чётность по 3 лучам общего положения, 2 из 3."""
import math
import re
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

DD = [Vector(v).normalized() for v in ((.31, .52, .79), (-.71, .33, .62), (.45, -.81, .37))]
bpy.ops.wm.read_factory_settings(use_empty=True)
O = []
for i, f in enumerate([sys.argv[1]] + sys.argv[3:]):
    with bpy.data.libraries.load(f) as (s, d):
        d.objects = list(s.objects)
    for o in d.objects:
        if o is not None and o.type == "MESH" and len(o.data.polygons):
            bpy.context.scene.collection.objects.link(o); O.append((i, o))
bpy.context.view_layer.update()
rx = re.compile(sys.argv[2]); T, B = [], []
for i, o in O:
    n = len(o.data.vertices); v = np.empty(n * 3); o.data.vertices.foreach_get("co", v); M = np.array(o.matrix_world); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    if i == 0 and rx.search(o.name.split("@")[0]):
        B.append((o.name, v))
    elif not re.search(r"bolt|washer|nut|ring|screw", o.name.split("@")[0]):
        T.append((o.name, v.min(0), v.max(0), o, v))
tree = {}


def bvh(t):
    if t[0] not in tree:
        o = t[3]; tree[t[0]] = BVHTree.FromPolygons(t[4].tolist(), [p.vertices[:] for p in o.data.polygons])
    return tree[t[0]]


def inside(t, p):
    if (p < t[1] - 1e-5).any() or (p > t[2] + 1e-5).any():
        return False
    b = bvh(t); k = 0
    for d in DD:
        q = Vector(p); n = 0
        while n < 300:
            h = b.ray_cast(q, d)
            if h[0] is None:
                break
            n += 1; q = h[0] + d * 1e-6
        k += n % 2
    return k >= 2


bad = 0
for name, v in sorted(B, key=lambda b: b[0]):
    pn = name.split("@")[1]; m = re.match(r"0\d{4}-(\d{5})", pn); dn = int(m.group(1)[1:3]) if m else 0
    c = v.mean(0); w, E = np.linalg.eigh(np.cov((v - c).T)); k = 2 if abs(w[2] - w[1]) > abs(w[1] - w[0]) else 0; a = E[:, k]
    s = (v - c) @ a; r = np.linalg.norm((v - c) - np.outer(s, a), axis=1)
    if r[s < s.min() + .2 * np.ptp(s)].max() > r[s > s.max() - .2 * np.ptp(s)].max():
        a = -a; s = -s
    c0 = v[r < 0.6 * r.max()].mean(0); c0 = c + (c0 - c) - a * ((c0 - c) @ a)
    r = np.linalg.norm((v - c0) - np.outer((v - c0) @ a, a), axis=1); s = (v - c0) @ a
    rs = r[s < s.min() + .35 * np.ptp(s)].max(); hd = s[r > rs * 1.25].min() if (r > rs * 1.25).any() else s.max(); L = hd - s.min()
    e1 = np.cross(a, [1, 0, 0] if abs(a[0]) < .8 else [0, 1, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(a, e1)
    near = [t for t in T if (c0 + a * hd > t[1] - .06).all() and (c0 + a * s.min() < t[2] + .2).all() and (v.min(0) < t[2]).all() and (v.max(0) > t[1]).all()]
    seq, ax = [], {}
    for q in np.arange(hd - .001, s.min() + .0005, -.002):
        p = c0 + a * q; hit = []
        for t in near:
            g = sum(inside(t, p + (e1 * math.cos(x) + e2 * math.sin(x)) * (rs + .0009)) for x in np.arange(8) * math.pi / 4 + .2)
            if g >= 5: hit.append(t[0])
            if inside(t, p): ax[t[0]] = ax.get(t[0], 0) + 2
        seq.append(hit)
    ln = {}
    for h in seq:
        for n in h: ln[n] = ln.get(n, 0) + 2
    last = next((h for h in reversed(seq) if h), []); sh = lambda n: "@".join(n.split("@")[:2])[:34]
    tip = c0 + a * s.min(); fl = []
    if not last: fl.append("ВИСИТ")
    if ax: fl.append("НЕТ ОТВЕРСТИЯ: " + ", ".join("%s %d мм" % (sh(n), q) for n, q in ax.items()))
    eng = max((ln[n] for n in last), default=0); free = 2 * next((i for i, h in enumerate(reversed(seq)) if h), len(seq))
    if last and eng < 0.9 * (dn or rs * 2e3): fl.append("МАЛО РЕЗЬБЫ %d мм" % eng)
    bad += bool(fl)
    print("%s %-26s Ø%.0f L%.0f конец (%.0f, %.0f, %.0f) | %s | конец свободен %d | %s" % ("!!" if fl else "ок", "@".join(name.split("@")[:2])[:26] + name[-4:], rs * 2e3, L * 1e3,
          tip[0] * 1e3, tip[2] * 1e3, -tip[1] * 1e3, "; ".join("%s %d" % (sh(n), q) for n, q in ln.items()) or "—", free, "; ".join(fl)))
print("ИТОГО болтов", len(B), "замечаний", bad)
