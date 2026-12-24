import bpy, os, sys
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
import mlib, hd785_ext_lib as X, hd785_deck as D
M=mlib.std_mats(); X.mats(M)
c=bpy.data.collections.new("deck"); bpy.context.scene.collection.children.link(c)
o=D.platform_inner(c,M); 
import bmesh
b=bmesh.new(); b.from_mesh(o.data); e=sum(1 for q in b.edges if len(q.link_faces)!=2); v=b.calc_volume(); b.free()
P=[q.co for q in o.data.vertices]
print("ПЛАТФ",o.name,len(o.data.polygons),"дефектных рёбер",e,"объём %.0f см3"%(1e6*v),[ (round(min(p[i] for p in P),3),round(max(p[i] for p in P),3)) for i in range(3)],len(c.objects))
bpy.ops.wm.save_as_mainfile(filepath=os.environ["R"]+"/tx/fx/pl.blend",compress=True)
