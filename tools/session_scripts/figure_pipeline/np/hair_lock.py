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
tab = np.array([[0.080, -0.030], [0.060, -0.036], [0.020, -0.047], [-0.020, -0.046], [-0.060, -0.041], [-0.085, -0.029], [-0.105, -0.022]])
z_top, z_bot = tab[0, 0], tab[-1, 0]
NT, NS = 40, 10
X_OUT = -0.072; OFF = 0.0025
verts = []; uvs = []
for i in range(NT):
    t = i / (NT - 1); z = z_top + (z_bot - z_top) * t
    xin = float(np.interp(-z, -tab[:, 0], tab[:, 1]))
    tp = min(1.0, math.sin(math.pi * t) * 1.7) ** 0.7                        # заострение концов пряди
    xin_e = X_OUT + (xin - X_OUT) * tp
    row = []; last = None
    for j in range(NS):
        s = j / (NS - 1); x = X_OUT + (xin_e - X_OUT) * s
        hit = bvh.ray_cast(Vector((x, -0.5, z)), Vector((0, 1, 0)))
        if hit[0] is not None:
            p = hit[0] + hit[1] * OFF; last = (x, p.y); row.append((p.x, p.y, p.z))
        else:
            row.append(None)
    # промахи (за силуэтом): продолжаем назад от последней точки попадания
    hits = [r for r in row if r is not None]
    ref = max(hits, key=lambda r: -r[0]) if hits else (xin_e, 0.0, z)       # самая левая точка попадания
    for j in range(NS):
        if row[j] is None:
            x = X_OUT + (xin_e - X_OUT) * j / (NS - 1)
            row[j] = (x, ref[1] + 1.8 * (ref[0] - x), z)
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
