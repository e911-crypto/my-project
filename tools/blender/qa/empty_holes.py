"""Отверстия, в которых ничего нет (24.12.2026, замечание заказчика «на ступицах не хватает шпилек и гаек»).
  BLEND=сцена.blend A='<регэксп коллекций|имён деталей>' [RMIN=3 RMAX=30 EX='<регэксп имён, которые не смотреть>'] python3 empty_holes.py
Ищет круглые контуры острых рёбер (ось — любая) и лучами из центра проверяет, есть ли внутри контура или у его края чужая деталь
(болт, шпилька, пробка, трубка). Печатает пустые: деталь, центр (x; y; z) в осях машины, ось, R. Счёт деталей по каталогу пустых отверстий не видит."""
import math, os, re, sys, time
import bpy  # первым: bmesh без него не находится
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

E = os.environ; rx = re.compile(E["A"]); ex = re.compile(E.get("EX", r"hose|tube|рукав|трубк|кольцо|oring|seal|уплотн|пружин|clip|clamp|болт|bolt|tire|spiral|cushion")); r0, r1 = float(E.get("RMIN", 3)) / 1e3, float(E.get("RMAX", 30)) / 1e3; T0 = time.time()
bpy.ops.wm.open_mainfile(filepath=E["BLEND"]); O = []
for o in bpy.data.objects:
    if o.type != "MESH" or not o.data.vertices or o.hide_render: continue
    a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", a); M = np.array(o.matrix_world); p = a.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    if p[:, 2].min() < -0.5: continue                      # шаблоны под землёй
    O.append((o, p.min(0) - 1e-3, p.max(0) + 1e-3, p))
LO, HI = np.array([t[1] for t in O]), np.array([t[2] for t in O]); BV = {}


def bvh(i):
    if i not in BV:
        me = O[i][0].data; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t)
        BV[i] = BVHTree.FromPolygons(O[i][3].tolist(), t.reshape(-1, 3).tolist())
    return BV[i]


def loops(o, p):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    for v, q in zip(bm.verts, p): v.co = q
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-6); bm.normal_update(); A = {}
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(40):
            for v in e.verts: A.setdefault(v, []).append(e)
    seen = set(); out = []
    for s in A:
        if s in seen: continue
        st = [s]; c = []
        while st:
            v = st.pop()
            if v in seen: continue
            seen.add(v); c.append(v); st += [e.other_vert(v) for e in A[v]]
        if len(c) < 10 or any(len(A[v]) != 2 for v in c): continue
        q = np.array([v.co for v in c]); m = q.mean(0); d = np.linalg.norm(q - m, axis=1); R = d.mean()
        if not r0 < R < r1 or d.std() > 0.03 * R: continue
        n = np.linalg.svd(q - m)[2][2]
        if np.abs((q - m) @ n).max() > 0.05 * R: continue
        # отверстие или стержень: стенка (грань вдоль оси) смотрит к центру
        w = [f.normal.dot(Vector(m) - v.co) for v in c for f in v.link_faces if abs(f.normal.dot(Vector(n))) < 0.3]
        if w and np.mean(w) > 0: out.append((m, n, R))
    bm.free(); return out


def filled(i, m, n, R):
    e = np.cross(n, [1, 0, 0] if abs(n[0]) < 0.8 else [0, 1, 0]); e /= np.linalg.norm(e); f = np.cross(n, e); by = set()
    for j in np.where(((LO <= m + R) & (HI >= m - R)).all(1))[0]:
        if j == i: continue
        for t in (-0.014, -0.007, -0.0025, 0.0025, 0.007, 0.014):
            hit = sum(1 for k in range(8) if (h := bvh(j).ray_cast(Vector(m + n * t), Vector(e * math.cos(k * math.pi / 4) + f * math.sin(k * math.pi / 4)), 1.06 * R))[0] is not None)
            if hit >= 5: return O[j][0].name
        if any((h := bvh(j).ray_cast(Vector(m - s * n * 0.001), Vector(s * n), 0.012))[0] is not None for s in (1, -1)): return O[j][0].name
    return None


N = 0; K = 0; seen = []
for i, (o, lo, hi, p) in enumerate(O):
    c = o.users_collection[0].name if o.users_collection else ""
    if not rx.search(c + "/" + o.name) or ex.search(o.name): continue
    G = []                                                    # контуры одного отверстия (устье, зенковка, дно резьбы) — на одной оси
    for m, n, R in loops(o, p):
        for g in G:
            d = m - g[0][0]
            if abs(n @ g[0][1]) > 0.996 and np.linalg.norm(d - (d @ n) * n) < 0.0015 and abs(d @ n) < 0.09: g.append((m, n, R)); break
        else: G.append([(m, n, R)])
    for g in G:
        N += 1
        if any(filled(i, *l) for l in g): continue
        m, n, R = min(g, key=lambda l: l[2])
        K += 1; print("ПУСТО %-62s (%.3f; %.3f; %.3f) ось (%.2f; %.2f; %.2f) R %.1f" % (c + "/" + o.name, m[0], m[2], -m[1], n[0], n[2], -n[1], R * 1e3), flush=True)
print("отверстий %d, пустых %d, %.0f с" % (N, K, time.time() - T0))
