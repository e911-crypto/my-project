import bpy,os,mlib,hd785_cowl as C
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
import hd785_ext_lib as X; M=dict(X.mats(mlib.std_mats())); M["ext_yellow"]=M["yellow"]; c=bpy.data.collections.new("cowl"); bpy.context.scene.collection.children.link(c); o=C.guard(c,M)[0]
import bmesh; b=bmesh.new(); b.from_mesh(o.data); print("ИТОГ щит",o.name,len(b.verts),"незамкнутых",sum(not e.is_manifold for e in b.edges))
bpy.ops.wm.save_as_mainfile(filepath=os.environ["R"]+"/tx/fx/cw.blend",compress=True)
