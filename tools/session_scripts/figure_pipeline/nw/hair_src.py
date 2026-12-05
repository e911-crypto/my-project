import bpy, json, numpy as np
from mathutils import Matrix, Vector
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
H = json.load(open(S + "nw/head2.json")); s = H["s"]; T = np.array(H["T"])
T0 = Vector((0.0, T[1] + 0.076 * s, T[2]))             # начало координат старой головы (ось ушей на линии зрачков)
bpy.ops.wm.open_mainfile(filepath=S + "figure_head_best.blend")
for o in list(bpy.data.objects):
    if o.name != "Hair_long01": bpy.data.objects.remove(o)
with bpy.data.libraries.load(S + "nw/head2.blend") as (src, dst): dst.objects = ["mh_body", "face"]
M = Matrix.Scale(1 / s, 4) @ Matrix.Translation(-T0)
for o in dst.objects:
    bpy.context.scene.collection.objects.link(o); o.matrix_world = M @ o.matrix_world
bpy.data.objects["mh_body"].name = "skull"
hair = bpy.data.objects["Hair_long01"]; hair.scale = (1.09, 1.03, 1.0); bpy.context.view_layer.update()
co = np.array([(hair.matrix_world @ v.co)[:] for v in hair.data.vertices]); print("hair box", co.min(0).round(3), co.max(0).round(3))
sk = bpy.data.objects["skull"]; c2 = np.array([(sk.matrix_world @ v.co)[:] for v in sk.data.vertices]); c2 = c2[c2[:, 2] > -0.02]
print("skull above eyes", c2.min(0).round(3), c2.max(0).round(3))
bpy.ops.wm.save_as_mainfile(filepath=S + "nw/hair_src.blend")
