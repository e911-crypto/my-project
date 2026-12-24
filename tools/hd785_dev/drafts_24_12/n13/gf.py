import bpy, mlib, hd785_waterpump as WP
bpy.ops.wm.read_factory_settings(use_empty=True); M=mlib.std_mats(); c=bpy.data.collections.new("w"); bpy.context.scene.collection.children.link(c)
WP.build_tubes(c,M); print("GF",[[round(v,2) for v in q] for q in WP.B27["gf"]], len(c.objects))
