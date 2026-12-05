"""Итог: рост 168 см (по макушке, без объёма причёски) — вся модель под общим корнем с единым масштабом."""
import bpy, numpy as np
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + "nw/figure_new.blend")
body = bpy.data.objects["mh_body"]
top = max((body.matrix_world @ v.co).z for v in body.data.vertices); k = 1.68 / top
root = bpy.data.objects.new("Figure", None); bpy.context.scene.collection.objects.link(root)
for o in list(bpy.data.objects):
    if o is not root and o.parent is None: o.parent = root
root.scale = (k, k, k); bpy.context.view_layer.update()
top2 = max((body.matrix_world @ v.co).z for v in body.data.vertices)
eL = bpy.data.objects["eye_L"].matrix_world.translation
print("height before %.3f m, scale %.4f, height now %.3f m, eye level %.3f m" % (top, k, top2, eL.z))
bpy.ops.wm.save_as_mainfile(filepath=S + "nw/figure_168.blend"); print("saved figure_168")
