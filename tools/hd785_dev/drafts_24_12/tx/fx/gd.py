import bpy,bmesh,os,sys,time
t0=time.time()
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
import mlib, hd785_guards as G, hd785_eng_lib as L
M=mlib.std_mats(); c=bpy.data.collections.new("guards"); bpy.context.scene.collection.children.link(c)
G.build_guards(c,M); bpy.context.view_layer.update()
print("ИТОГ деталей",len(c.objects),"за %.0f с"%(time.time()-t0))
for o in c.objects:
    if "side_ubox" in o.name:
        b=bmesh.new(); b.from_mesh(o.data); oe=sum(1 for e in b.edges if len(e.link_faces)!=2); v=b.calc_volume(); b.free()
        W=[o.matrix_world@q.co for q in o.data.vertices]; r=[(round(min(w[i] for w in W),3),round(max(w[i] for w in W),3)) for i in range(3)]
        print("ИТОГ",o.name,"откр.рёбер",oe,"см3 %.0f"%(v*1e6),r,o.get("node"))
bpy.ops.wm.save_as_mainfile(filepath=os.environ["R"]+"/tx/fx/gd.blend",compress=True)
