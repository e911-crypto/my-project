"""Шов шеи: сброс заданных нормалей (свет не ломается на стыке головы и тела) и разглаживание полосы шва (Таубин).
python neck_seam.py -- in.blend out.blend"""
import bpy, bmesh, sys, os, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
had = me.has_custom_normals
try:
    with bpy.context.temp_override(object=bo, active_object=bo, selected_objects=[bo], selected_editable_objects=[bo]): bpy.ops.mesh.customdata_custom_splitnormals_clear()
except Exception as ex: print("нормали:", ex)
if "custom_normal" in me.attributes:
    try: me.attributes.remove(me.attributes["custom_normal"])
    except Exception: pass
for p in me.polygons: p.use_smooth = True
for e in me.edges: e.use_edge_sharp = False
C = np.array([v.co[:] for v in me.vertices]); N = len(C); ZO = E("ZO", 1.559)
w = np.clip(1 - np.abs(C[:, 2] - ZO) / E("BW", 0.018), 0, 1); w = w * w * (3 - 2 * w)
adj = [[] for _ in range(N)]
for ed in me.edges: i, j = ed.vertices; adj[i].append(j); adj[j].append(i)
band = np.array([i for i in np.where(w > 0.01)[0] if adj[i]], dtype=int); nb = [np.array(adj[i], dtype=int) for i in band]; P = C.copy()
for _ in range(int(E("IT", 20))):
    for lam in (0.5, -0.53):
        L = np.array([P[n].mean(0) - P[i] for i, n in zip(band, nb)]); P[band] += (lam * w[band])[:, None] * L
me.vertices.foreach_set("co", P.astype(np.float32).ravel()); me.update()
print("шов: заданные нормали были %s — сброшены; полоса %d вершин, правка макс %.2f мм" % (had, len(band), np.linalg.norm(P - C, axis=1).max() * 1e3))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
