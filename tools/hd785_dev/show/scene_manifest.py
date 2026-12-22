"""Снимок сцены для сверки пересборки (22.12.2026): по каждой сетке — коллекция, число вершин и граней, рамка вершин в мировых
координатах (мм, округление 0,1), скрыта ли в рендере, масса.

  python3 scene_manifest.py <scene.blend> <out.json>

Снимок текущей сцены лежит в assets_src/hd785_scene/show_manifest.json. После пересборки из репозитория (tools/hd785_dev/
rebuild_from_git.sh) новый снимок сравнивается с ним: tools/hd785_dev/show/scene_manifest_diff.py. Суффиксы имён Blender (.001 …)
зависят от порядка загрузки, поэтому сравнение идёт по имени без суффикса и по набору рамок деталей с этим именем."""
import json
import sys

import bpy
import numpy as np

src, out = sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=src)
bpy.context.view_layer.update()
rows = []
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    me = o.data
    n = len(me.vertices)
    if n:
        V = np.empty(n * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
        M = np.array(o.matrix_world); W = V @ M[:3, :3].T + M[:3, 3]
        bb = [round(float(x) * 1000.0, 1) for x in list(W.min(0)) + list(W.max(0))]
    else:
        bb = []
    rows.append({"name": o.name, "coll": o.users_collection[0].name if o.users_collection else "",
                 "v": n, "f": len(me.polygons), "bb": bb, "hide": bool(o.hide_render), "mass": round(float(o.get("mass", 0.0)), 3)})
rows.sort(key=lambda r: r["name"])
json.dump({"file": src.split("/")[-1], "objects": len(rows), "rows": rows}, open(out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
from collections import Counter
print("MANIFEST", len(rows), "сеток;", dict(Counter(r["coll"] for r in rows).most_common(40)))
