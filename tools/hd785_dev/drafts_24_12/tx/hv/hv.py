import bpy, bmesh, os, sys, time, collections
t0=time.time()
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
import mlib, hd785_hyd_hoist_valve as V
M=mlib.std_mats(); c=bpy.data.collections.new("hyd_hoist_valve"); bpy.context.scene.collection.children.link(c)
V.build(c,M); bpy.context.view_layer.update()
n=[o for o in c.objects if not o.get("sub")]; print("ИТОГ деталей",len(c.objects),"из каталога",len(n),"надо",V.CATALOG_QTY,"за %.0f с"%(time.time()-t0))
bad=[]
for o in c.objects:
    b=bmesh.new(); b.from_mesh(o.data); e=sum(1 for q in b.edges if len(q.link_faces)!=2); v=b.calc_volume(); b.free()
    if e or v<=0: bad.append((o.name[:44],e,round(v*1e6,2)))
    if o.get("genus") is not None: print("ИТОГ",o.name[:50],"род",o["genus"],"см3 %.0f"%(v*1e6),"масса %.1f"%o["mass"])
print("ИТОГ дефектные",bad); P=[o.matrix_world@q.co for o in c.objects for q in list(o.data.vertices)[::7]]
print("ИТОГ габарит",[(round(min(p[i] for p in P),3),round(max(p[i] for p in P),3)) for i in range(3)],"масса %.0f кг"%sum(o["mass"] for o in c.objects if not o.get("sub")))
bpy.ops.wm.save_as_mainfile(filepath=os.environ["R"]+"/tx/hv/hv.blend",compress=True)
