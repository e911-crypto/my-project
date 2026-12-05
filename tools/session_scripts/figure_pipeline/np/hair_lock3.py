import bpy, sys, numpy as np, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
src, out = sys.argv[sys.argv.index("--")+1:][:2]
bpy.ops.wm.open_mainfile(filepath=S + src)
face = bpy.data.objects["face"]; hair = bpy.data.objects["Hair_long01"]
dg = bpy.context.evaluated_depsgraph_get()
bvh = BVHTree.FromObject(face, dg)
# внутренняя граница пряди X_in(z): по контуру с рисунка пользователя
tab = np.array([[0.080, -0.030], [0.060, -0.036], [0.020, -0.047], [-0.020, -0.046], [-0.060, -0.041], [-0.085, -0.027], [-0.108, -0.028], [-0.135, -0.045], [-0.165, -0.068]])
z_top, z_bot = tab[0, 0], tab[-1, 0]
NT, NS = 60, 10
X_OUT = -0.086; OFF = 0.0025
verts = []; uvs = []; prev = None; prev_z = 0
for i in range(NT):
    t = i / (NT - 1); z = z_top + (z_bot - z_top) * t
    xin = float(np.interp(-z, -tab[:, 0], tab[:, 1]))
    sm = lambda a: max(0.0, min(1.0, a)) ** 2 * (3 - 2 * max(0.0, min(1.0, a)))
    tp = sm(t / 0.07) * sm((1 - t) / 0.14)                                  # заострение концов пряди
    xin_e = X_OUT + (xin - X_OUT) * tp
    row = []; last = None
    for j in range(NS):
        s = j / (NS - 1); x = X_OUT + (xin_e - X_OUT) * s
        hit = bvh.ray_cast(Vector((x, -0.5, z)), Vector((0, 1, 0)))
        if hit[0] is not None:
            p = hit[0] + hit[1] * OFF; last = (x, p.y); row.append((p.x, p.y, p.z))
        else:
            row.append(None)
    hits = [r for r in row if r is not None]
    for j in range(NS):
        if row[j] is None:
            x = X_OUT + (xin_e - X_OUT) * j / (NS - 1)
            if hits:
                ref = min(hits, key=lambda r: r[0]); row[j] = (x, ref[1] + 1.8 * (ref[0] - x), z)
            elif prev is not None:
                row[j] = (x, prev[j][1] + 0.35 * abs(z - prev_z), z)          # ниже челюсти: уходим назад к волосам
            else:
                row[j] = (x, 0.0, z)
    prev = row; prev_z = z
    verts += row
    for j in range(NS):
        uvs.append((0.04 + 0.10 * j / (NS - 1), 0.86 - 0.46 * t))
faces = [(i * NS + j, i * NS + j + 1, (i + 1) * NS + j + 1, (i + 1) * NS + j) for i in range(NT - 1) for j in range(NS - 1)]
me = bpy.data.meshes.new("hair_lock"); me.from_pydata(verts, [], faces); me.update()
uvl = me.uv_layers.new(name="UVMap")
for p in me.polygons:
    for li, vi in zip(p.loop_indices, p.vertices): uvl.data[li].uv = uvs[vi]
for p in me.polygons: p.use_smooth = True
me.materials.append(hair.data.materials[0])
ob = bpy.data.objects.new("Hair_lock", me); bpy.context.scene.collection.objects.link(ob)
bpy.ops.wm.save_as_mainfile(filepath=S + out); print("lock ok", len(verts))
