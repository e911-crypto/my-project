# что стоит над задними опорами кабины: лучи вверх и вниз
import bpy,sys,os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
for x in (1.10,1.225,1.258,1.40,2.40,2.55,2.65):
    for z in (1.95,2.03,2.057,2.12):
        p=Vector((x,-z,3.30)); r=[]
        for k in range(3):
            h,l,n,i,o,m=sc.ray_cast(dg,p,Vector((0,0,1)),distance=1.2)
            if not h: break
            r.append('%s %.3f'%(o.name[:38],l.z)); p=l+Vector((0,0,1e-4))
        print(x,z,r)
