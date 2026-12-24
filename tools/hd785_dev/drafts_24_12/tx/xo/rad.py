import bpy, bmesh, os, time, mlib, re, collections
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
import hd785_ext_lib as X, hd785_radiator as RD
R = os.environ["R"]; t = time.time()
M = dict(X.mats(mlib.std_mats())); M["ext_yellow"] = M["yellow"]
c = bpy.data.collections.new("cooling"); bpy.context.scene.collection.children.link(c)
RD.build_radiator(c, M, chargeair=False)
for o in list(bpy.data.objects):
    if o.name not in c.objects: bpy.data.objects.remove(o)
bpy.context.view_layer.update()
bad = []
for o in c.objects:
    b = bmesh.new(); b.from_mesh(o.data); n = sum(len(e.link_faces) != 2 for e in b.edges); v = b.calc_volume(signed=True); b.free()
    if n or v <= 0: bad.append((o.name, n, round(v * 1e6, 1)))
F = collections.Counter(o.name.split("@")[2].split(".")[0] for o in c.objects if o.name.count("@") >= 2)
print("ИТОГ рисунки", dict(F)); print("ИТОГ дефектные сетки", len(bad), bad[:14])
bpy.ops.wm.save_as_mainfile(filepath=R + "/tx/fx/rad.blend", compress=True); print("ИТОГ записано", len(c.objects), "за", round(time.time() - t), "с")
