import bpy, bmesh, math
import hd785_frame_v3 as F, hd785_frame_dims as D
import hd785_eng_lib as L
def info(n,bm):
    bm.verts.ensure_lookup_table(); X=[v.co for v in bm.verts]; o=L.open_edges(bm); v=abs(bm.calc_volume())
    print("%-16s верш %5d откр %d масса %.1f кг  x %.4f…%.4f  z %.4f…%.4f  y %.4f…%.4f"%(n,len(X),o,v*7850,min(q.x for q in X),max(q.x for q in X),min(-q.y for q in X),max(-q.y for q in X),min(q.z for q in X),max(q.z for q in X)))
P=F.brackets_118002(); print("деталей",len(P))
for n,m in P:
    if n.startswith("561-"): info(n,m)
bm=bmesh.new()
for s in (1,-1): F.bracket_pads(bm,s)
info("накладки",bm)
c=bpy.data.collections.new("fb"); bpy.context.scene.collection.children.link(c)
for i,(n,m) in enumerate(P):
    me=bpy.data.meshes.new(n); m.to_mesh(me); c.objects.link(bpy.data.objects.new("br%d@%s@J3100-118002"%(i,n),me))
me=bpy.data.meshes.new("pads"); bm.to_mesh(me); c.objects.link(bpy.data.objects.new("pads@frame@J3100",me))
import os; bpy.ops.wm.save_as_mainfile(filepath=os.environ["R"]+"/tx/mnt/br.blend",compress=True)
