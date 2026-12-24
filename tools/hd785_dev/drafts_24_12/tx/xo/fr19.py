import bpy, os
R = os.environ["R"]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene
for f, src, dst in ((R + "/tx/fx/rad.blend", "cooling", "cooling"), (R + "/tx/fx/rs.blend", "cooling", "tankres"), (R + "/tx/fx/cw.blend", "cowl", "cowl"), (R + "/tx/fx/gd.blend", "guards", "guards"), (R + "/frame_b19/frame_v3.blend", "frame", "chassis")):
    with bpy.data.libraries.load(f) as (a, b):
        n = src if src in a.collections else a.collections[0]; b.collections = [n]
    c = b.collections[0]; objs = list(c.all_objects); d = bpy.data.collections.new("u_" + dst); sc.collection.children.link(d)
    for o in objs: d.objects.link(o)
    print(dst, n, len(objs))
bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=R + "/tx/xo/fr19.blend")
