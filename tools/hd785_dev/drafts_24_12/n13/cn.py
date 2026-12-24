import bpy,sys,numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(sys.argv[1]) as (a,d): d.objects=[n for n in a.objects if any(k in n for k in sys.argv[2:])]
for o in d.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
for o in sorted(d.objects,key=lambda o:o.name):
    v=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get("co",v); m=np.array(o.matrix_world); v=(v.reshape(-1,3)@m[:3,:3].T+m[:3,3])*1e3; print(o.name[:60],v.min(0).round(1),v.max(0).round(1))
