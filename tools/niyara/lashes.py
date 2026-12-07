"""Ресницы верхнего века: лента вдоль края верхнего века (граница отверстия глаза в сетке), наружу-вперёд-вверх,
длиннее и гуще к внешнему уголку; тёмный матовый материал. python lashes.py -- in.blend out.blend  env: LL (длина, мм), LW"""
import bpy, bmesh, sys, os, math, numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False); sc = bpy.context.scene
if "lashes" in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects["lashes"])
bo = bpy.data.objects["body_hunter"]; sub = bo.modifiers.get("sub"); lv0 = sub.levels if sub else 0
if sub: sub.levels = sub.render_levels
dg = bpy.context.evaluated_depsgraph_get(); emx = bpy.data.meshes.new_from_object(bo.evaluated_get(dg))
if sub: sub.levels = lv0
bm = bmesh.new(); bm.from_mesh(emx); bm.verts.ensure_lookup_table()
eyev = {i for i, m in enumerate(bo.data.materials) if m and m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil")}
be = [e for e in bm.edges if e.is_boundary and all(abs(v.co.x) > 0.008 and 1.66 < v.co.z < 1.75 and v.co.y < 0.0 for v in e.verts)
      and not any(f.material_index in eyev for f in e.link_faces)]
# связные петли
loops = []; seen = set()
for e0 in be:
    if e0 in seen: continue
    st = [e0]; g = []
    while st:
        e = st.pop()
        if e in seen: continue
        seen.add(e); g.append(e)
        for v in e.verts:
            for e2 in v.link_edges:
                if e2 in be and e2 not in seen: st.append(e2)
    loops.append(g)
loops = [g for g in loops if len(g) > 20]
print("петель края глаз: %d (рёбер %s)" % (len(loops), [len(g) for g in loops]))
V = []; F = []
for g in loops:
    vs = {v for e in g for v in e.verts}; P = np.array([v.co[:] for v in vs]); c = P.mean(0); sg = 1 if c[0] > 0 else -1
    # верхняя часть петли: вершины выше линии уголков
    xin, xout = (P[:, 0].min(), P[:, 0].max()) if sg > 0 else (P[:, 0].max(), P[:, 0].min())
    pin = P[np.argmin(np.abs(P[:, 0] - xin))]; pout = P[np.argmin(np.abs(P[:, 0] - xout))]
    upv = [v for v in vs if v.co.z >= (pin[2] + (pout[2] - pin[2]) * (v.co.x - pin[0]) / (pout[0] - pin[0] + 1e-9)) - 0.0003]
    upv.sort(key=lambda v: sg * v.co.x)
    n = len(upv); base0 = len(V)
    for k, v in enumerate(upv):
        t = k / max(1, n - 1)                                              # 0 — внутренний уголок, 1 — внешний
        L = E("LL", 7.0) * 1e-3 * (0.35 + 0.65 * math.sin(math.pi * min(1, t * 1.15)) ** 0.6) * (0.6 + 0.5 * t)
        d = Vector((sg * (0.15 + 0.5 * t), -1.0, 0.75)).normalized()      # вперёд, вверх, к виску у внешнего уголка
        p0 = v.co + Vector((0, -0.0004, 0.0001)); p1 = p0 + d * L * 0.55 + Vector((0, 0, L * 0.25)); 
        V += [p0[:], p1[:]]
    for k in range(n - 1):
        i0 = base0 + 2 * k; F.append((i0, i0 + 2, i0 + 3, i0 + 1))
me = bpy.data.meshes.new("lashes"); me.from_pydata(V, [], F); me.update()
o = bpy.data.objects.new("lashes", me); sc.collection.objects.link(o)
m = bpy.data.materials.new("lash_mat"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.018, 0.013, 0.011, 1); b.inputs["Roughness"].default_value = 0.55
me.materials.append(m)
sol = o.modifiers.new("th", 'SOLIDIFY'); sol.thickness = E("LW", 0.0004); sol.offset = 0
print("ресницы: граней %d" % len(F)); bpy.ops.wm.save_as_mainfile(filepath=a[1])
