import sys, bpy, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=sys.argv[1])
for o in bpy.data.objects:
    if o.type != "MESH": continue
    for i, m in enumerate(o.data.materials):
        if m and m.name.split(".")[0] == sys.argv[2]:
            v = sorted({k for p in o.data.polygons if p.material_index == i for k in p.vertices}); P = np.array([o.matrix_world @ o.data.vertices[k].co for k in v]); P = np.c_[P[:, 0], P[:, 2], -P[:, 1]]; c = (P.min(0) + P.max(0)) / 2; u, s, w = np.linalg.svd(P - P.mean(0)); print(o.name, "центр", c.round(4), "мин", P.min(0).round(4), "макс", P.max(0).round(4), "нормаль", w[2].round(4))
