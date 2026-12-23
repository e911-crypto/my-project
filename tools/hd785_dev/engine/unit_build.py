"""Сборка одного узла двигателя отдельным файлом (оси двигателя): python3 unit_build.py <выход.blend> <модуль.функция> [<модуль.функция> …]
Печатает по каждой детали: число, открытые края, масса, габарит в осях двигателя (x назад, y вверх, z влево), мм. Полная сборка — build_engine.py."""
import os
import resource
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import bpy  # noqa: E402
import bmesh  # noqa: E402
import importlib  # noqa: E402
import numpy as np  # noqa: E402
from mlib import collection, reset, std_mats  # noqa: E402

t0 = time.time(); reset(); M0 = std_mats()


class Mats(dict):
    def __missing__(s, k):
        m = bpy.data.materials.new(k); s[k] = m; print("МАТЕРИАЛ не задан:", k); return m


M = Mats(M0); c = collection(os.path.basename(sys.argv[1])[:-6])
for a in sys.argv[2:]:
    m, f = a.rsplit(".", 1); n = len(c.objects); r = getattr(importlib.import_module(m), f)(c, M); print("%s: деталей %d, %.0f с" % (a, len(c.objects) - n, time.time() - t0), flush=True)
bpy.context.view_layer.update(); L = {}; bad = 0
for o in c.objects:
    if o.type != "MESH":
        continue
    bm = bmesh.new(); bm.from_mesh(o.data); n = sum(1 for e in bm.edges if len(e.link_faces) != 2); bm.free(); bad += n > 0
    v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); W = np.array(o.matrix_world); P = (v.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]) * 1e3
    L.setdefault(o.name.split(".")[0], []).append((n, float(o.get("mass", 0)), P.min(0), P.max(0), len(o.data.polygons)))
if os.environ.get("LIST", "1") == "1":
    for k, q in L.items():
        lo = np.min([i[2] for i in q], 0); hi = np.max([i[3] for i in q], 0)
        print("%-60s ×%-3d край %-4d %8.3f кг  x %.0f…%.0f  y %.0f…%.0f  z %.0f…%.0f  гр %d" % (k[:60], len(q), sum(i[0] for i in q), q[0][1], lo[0], hi[0], lo[2], hi[2], -hi[1], -lo[1], q[0][4]))
print("ИТОГО деталей %d, с открытыми краями %d, масса %.1f кг, %.0f с, память %.1f ГБ" % (len(c.objects), bad, sum(float(o.get("mass", 0)) for o in c.objects), time.time() - t0, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6))
for me in list(bpy.data.meshes):
    if me.users == 0: bpy.data.meshes.remove(me)
bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[1]))
L_ = sys.modules.get("hd785_eng_lib")                          # заявки узла на отверстия в соседях — рядом с файлом
if L_ is not None:
    import json
    json.dump(list(L_.REQ), open(os.path.abspath(sys.argv[1])[:-6] + ".req.json", "w"), default=lambda q: q.tolist() if hasattr(q, "tolist") else float(q))
