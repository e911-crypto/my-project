import bpy, sys, time; t=time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); c=bpy.data.collections.new("tx_out"); bpy.context.scene.collection.children.link(c)
import hd785_tx_out as O; import mlib; M=mlib.std_mats(); print("мат", sorted(M)[:30]); k=O.build(c,M); import bmesh, numpy as np
for o in c.objects:
    b=bmesh.new(); b.from_mesh(o.data); n=sum(len(e.link_faces)!=2 for e in b.edges); b.free()
    if n: print("ОТКРЫТО",o.name,n)
print("деталей",len(c.objects),"%.0f с"%(time.time()-t)); bpy.ops.wm.save_as_mainfile(filepath=sys.argv[1])
