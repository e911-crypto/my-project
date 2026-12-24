import bpy, bmesh, sys, os, collections
R=os.environ["R"]
bpy.ops.wm.read_factory_settings(use_empty=True)
import mlib, hd785_hyd_sh_filter as H
M=mlib.std_mats(); c=bpy.data.collections.new("hyd_sh_filter"); bpy.context.scene.collection.children.link(c)
L=H.build(c,M); print("объектов",len(c.objects),"основных",H.count_main(L),"по каталогу",H.CATALOG_QTY)
bpy.context.view_layer.update(); bad=0
for o in c.objects:
    b=bmesh.new(); b.from_mesh(o.data); n=sum(len(e.link_faces)!=2 for e in b.edges); v=b.calc_volume(); 
    if n or v<=0: bad+=1; print("  плохая сетка",o.name,n,"%.2e"%v)
    if o.name.split("@")[0].startswith(("hyd_sh_bracket","hyd_sh_plate")):
        q=[o.matrix_world@w.co for w in o.data.vertices]; print("  ",o.name,[round(min(p[i] for p in q),4) for i in range(3)],[round(max(p[i] for p in q),4) for i in range(3)],"кг %.2f"%o.get("mass",0))
    b.free()
print("плохих",bad)
src=R+"/frame_b13/frame_v3.blend"
with bpy.data.libraries.load(src) as (a,b): b.collections=list(a.collections)
for k in b.collections:
    if k.name not in [q.name for q in bpy.context.scene.collection.children_recursive]: bpy.context.scene.collection.children.link(k)
print("коллекции",[(k.name,len(k.objects)) for k in bpy.data.collections][:8])
bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/pm/shf.blend",compress=True)
