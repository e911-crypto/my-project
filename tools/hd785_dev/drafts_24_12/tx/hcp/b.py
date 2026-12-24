import bpy,os,time,collections,bmesh
t=time.time()
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
import mlib, hd785_hyd_cooler_pipes as PP
M=mlib.std_mats(); c=bpy.data.collections.new("hyd_cooler_pipes"); bpy.context.scene.collection.children.link(c)
PP.build(c,M); bpy.context.view_layer.update(); print("ДЕТАЛЕЙ",len(c.objects),"%.0f с"%(time.time()-t),"масса %.1f"%sum(o.get("mass",0) for o in c.objects))
n=collections.Counter((o.name.split("@")[2].split(".")[0],o.name.split("@")[1]) for o in c.objects)
for k in sorted(n): print(k,n[k])
print({f:sum(v for k,v in n.items() if k[0]==f) for f in PP.CATALOG_QTY},PP.CATALOG_QTY)
bad=[]
for o in c.objects:
    b=bmesh.new(); b.from_mesh(o.data); e=sum(1 for q in b.edges if len(q.link_faces)!=2); v=b.calc_volume(signed=True); b.free()
    if e or v<=0: bad.append((o.name,e,round(v*1e6,2)))
print("ДЕФЕКТНЫЕ",bad)
for s in list(bpy.data.scenes):
    pass
bpy.context.preferences.filepaths.save_version=0; bpy.ops.wm.save_as_mainfile(filepath=os.environ["R"]+"/tx/hcp/pipes.blend",compress=True)
