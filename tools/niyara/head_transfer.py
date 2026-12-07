"""Перенос правок головы (геометрия cm_reom, текстура лица, радужка) с отдельной головы на полную модель (body_hunter).
Вершины головы в body_hunter совпадают с вершинами cm_reom исходной головы (src_old) — по ним и переносится сдвиг.
python head_transfer.py -- model.blend head_old.blend head_new.blend out.blend"""
import bpy, sys, numpy as np
from mathutils.kdtree import KDTree
a = sys.argv[sys.argv.index("--") + 1:]
def load_co(path):
    with bpy.data.libraries.load(path) as (s, d): d.meshes = []; d.objects = ["cm_reom"]
    o = d.objects[0]; c = np.array([v.co[:] for v in o.data.vertices]); return o, c
bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False)
o_old, c_old = load_co(a[1]); o_new, c_new = load_co(a[2])
kd = KDTree(len(c_old))
for i, p in enumerate(c_old): kd.insert(p, i)
kd.balance()
bo = bpy.data.objects["body_hunter"]; me = bo.data; n = 0; dmax = 0
for v in me.vertices:
    if v.co.z < 1.5: continue
    p, i, d = kd.find(v.co)
    if d < 2e-5:
        dv = c_new[i] - c_old[i]; dmax = max(dmax, float(np.linalg.norm(dv))); v.co = v.co + __import__("mathutils").Vector(dv); n += 1
me.update(); print("голова: перенесено вершин %d, наибольший сдвиг %.1f мм" % (n, dmax * 1e3))
# материалы: текстура лица и радужка — как в новой голове
newm = {m.name: m for m in o_new.data.materials if m}
for m in me.materials:
    if not m: continue
    src = newm.get(m.name) or newm.get(m.name.split(".")[0])
    if src is None: continue
    for nd in m.node_tree.nodes:
        if nd.type == 'TEX_IMAGE' and nd.image and (nd.image.name.startswith("head_merged") or nd.image.name.startswith("iris")):
            for sn in src.node_tree.nodes:
                if sn.type == 'TEX_IMAGE' and sn.image and sn.image.name.split(".")[0][:5] == nd.image.name.split(".")[0][:5]: nd.image = sn.image; print("материал %s: %s" % (m.name, sn.image.name))
bpy.ops.wm.save_as_mainfile(filepath=a[3])
