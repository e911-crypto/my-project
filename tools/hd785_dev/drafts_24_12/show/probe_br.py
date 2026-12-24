# проба кронштейнов рис. 442: габарит, незамкнутые рёбра, род, объём; объекты — в br.blend
import bpy, sys, os, math
import bmesh
from mathutils import Vector
import hd785_frame_v3 as F, hd785_frame_dims as D
bpy.ops.wm.read_factory_settings(use_empty=True)
def rep(n,bm):
    bm.normal_update(); P=[v.co for v in bm.verts]; mn=[min(p[i] for p in P) for i in range(3)]; mx=[max(p[i] for p in P) for i in range(3)]
    o=sum(1 for e in bm.edges if len(e.link_faces)!=2)
    # оболочки
    print('%-26s x %.3f…%.3f  y %.3f…%.3f  z %.3f…%.3f  открытых %d  V %.2f дм³ %.1f кг'%(n,mn[0],mx[0],mn[2],mx[2],-mx[1],-mn[1],o,bm.calc_volume()*1e3,bm.calc_volume()*7850))
    me=bpy.data.meshes.new(n); bm.to_mesh(me); ob=bpy.data.objects.new(n,me); bpy.context.scene.collection.objects.link(ob)
for s in (1,-1):
    o,u,v,n,W=F.eng_shelf(s); print('полка o',[round(q,4) for q in o],'v',[round(q,4) for q in v],'W %.4f'%W)
    rep('eng_%+d'%s,F.eng_rear_bracket(s)); rep('txr_%+d'%s,F.tx_rear_bracket(s))
    m=bmesh.new(); F.bracket_pads(m,s); rep('pads_%+d'%s,m)
for num,bm in F.brackets_118002(): pass
for i,(num,bm) in enumerate(F.brackets_118002()):
    x=sum(v.co.x for v in bm.verts)/len(bm.verts)
    if num.startswith('561-'): rep('%s_%s_%d'%('L' if x>0 else 'R',num,i),bm)
    else:
        me=bpy.data.meshes.new(num); bm.to_mesh(me); ob=bpy.data.objects.new('%s_%s_%d'%('L' if x>0 else 'R',num,i),me); bpy.context.scene.collection.objects.link(ob)
for o in list(bpy.data.objects):
    if o.name[:4] in ('eng_','txr_'): bpy.data.objects.remove(o)
bpy.ops.wm.save_as_mainfile(filepath=os.environ['R']+'/show/br.blend')
