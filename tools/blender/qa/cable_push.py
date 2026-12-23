"""Касания кабелей с соседями → плавные отводы (tools/blender/data/cable_moves.json, читает hd785_eng_lib.moves).
BLEND=<двигатель или вырезка соседей> [WRITE=1] python3 cable_push.py  — печатает пару, место, глубину; своё крепление кабеля (скобы, стяжки, разъёмы, датчики) только печатается."""
import json
import os
import re

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

J = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "cable_moves.json"); LIM = float(os.environ.get("LIM", 0.4)); GAP = float(os.environ.get("GAP", 1.5))
bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"])
def W(o):
    c = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", c); M = np.array(o.matrix_world); return c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
E = lambda p: np.array([p[0], p[2], -p[1]]) * 1e3
OWN = r"clip|tie_|connector@|clamp@|sensor@|heater11|spacer|plug@|grommet|xs_bolt|xs_washer"
O = [o for o in bpy.data.objects if o.type == "MESH" and len(o.data.polygons)]; P = {o.name: W(o) for o in O}; box = {n: (p.min(0), p.max(0)) for n, p in P.items()}
cab = [o for o in O if re.search(r"cable|harness(@|_cable)|conduit", o.name) and re.match(r"(hs|hm|hi|xs|bb|fs)_", o.name)]; T = {}; mv = json.load(open(J)) if os.path.exists(J) else {}; n = 0
def tree(o):
    if o.name not in T: T[o.name] = BVHTree.FromPolygons(P[o.name].tolist(), [tuple(f.vertices) for f in o.data.polygons])
    return T[o.name]
for x in cab:
    a = P[x.name]; lo, hi = box[x.name]; key = x.name[:3]
    for y in O:
        if y is x or y in cab: continue
        l2, h2 = box[y.name]
        if (l2 > hi).any() or (h2 < lo).any(): continue
        idx = np.where(((a > l2 - 5e-4) & (a < h2 + 5e-4)).all(1))[0]
        if not len(idx): continue
        t = tree(y); R = []
        for i in idx:
            q, nr, _, d = t.find_nearest(Vector(a[i]), 0.006)
            if q is None or (Vector(a[i]) - q).dot(nr) >= 0 or d * 1e3 < LIM: continue
            odd = 0                                          # подтверждение «внутри»: 3 луча, большинство нечётных
            for dr in ((.31, .52, .79), (-.67, .21, .71), (.12, -.83, .54)):
                c, s = 0, Vector(a[i])
                while c < 60:
                    h = t.ray_cast(s, Vector(dr))
                    if h[0] is None: break
                    c += 1; s = h[0] + Vector(dr) * 1e-6
                odd += c & 1
            if odd >= 2: R.append((d * 1e3, E(a[i]), E(nr) / 1e3))
        while R:
            R.sort(key=lambda r: -r[0]); d, c, nr = R[0]; g = [r for r in R if np.linalg.norm(r[1] - c) < 14]; R = [r for r in R if np.linalg.norm(r[1] - c) >= 14]; own = bool(re.search(OWN, y.name)); n += 1
            print("%5.2f мм %3d т. %s%-34s × %-44s %s наружу %s" % (d, len(g), "СВОЁ " if own else "", x.name[:34], y.name[:44], c.round(), nr.round(2)))
            if not own:
                v = nr * (d + GAP); e = next((m for m in mv.setdefault(key, []) if np.linalg.norm(np.array(m[0]) - c) < 8), None)
                if e: e[1] = (np.array(e[1]) + v).round(2).tolist()
                else: mv[key].append([c.round(1).tolist(), v.round(2).tolist()])
print("КАСАНИЙ", n, "кабелей", len(cab))
if os.environ.get("WRITE"): json.dump(mv, open(J, "w"), indent=0)
