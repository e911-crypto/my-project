import bpy,sys,numpy as np
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='/tmp/claude-0/s/980377828174/scratchpad/w520/show/nf2.blend'); bpy.context.view_layer.update()
pos=Vector((-4.15,-6.75,1.75)); tg=Vector((-2.42,-4.55,2.66)); L=50; W,H=1500,1050
q=(tg-pos).normalized().to_track_quat('-Z','Y'); dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
from collections import Counter
C={}
for u in range(1090,1500,3):
    for v in range(290,1050,3):
        d=q@Vector(((u+.5-W/2)/W*36/L,-(v+.5-H/2)/W*36/L,-1)).normalized(); ok,loc,n,i,o,m=sc.ray_cast(dg,pos,d)
        if ok: C.setdefault(o.name,[]).append((u,v,round(loc.x,3),round(loc.z,3),round(-loc.y,3)))
for k,v in sorted(C.items(),key=lambda t:-len(t[1])):
    o=bpy.data.objects[k]; bb=[o.matrix_world@w.co for w in o.data.vertices]; x=[p.x for p in bb]; y=[p.z for p in bb]; z=[-p.y for p in bb]
    print(len(v),k,o.users_collection[0].name,v[0],'габ x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f'%(min(x),max(x),min(y),max(y),min(z),max(z)))
