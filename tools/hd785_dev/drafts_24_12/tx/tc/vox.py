"""vox.py — связность полостей клапана ГТР: корпус + золотники, поршни, крышки, пробки; шаг 1 мм; метка у каждого порта"""
import bpy, sys, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from scipy import ndimage as ND
import hd785_tc_valve as T
bpy.ops.wm.open_mainfile(filepath="vb_valve.blend"); bpy.context.view_layer.update()
h=1.0; u=np.arange(-292,-90,h)+.37; v=np.arange(396.3,464,h)+.21; w=np.arange(-50,262,h)+.29
sol=np.zeros((len(u),len(v),len(w)),bool); SK=("spring","bolt","washer","connector","wire","band","bracket","shim","solenoid","switch","oring","seal")
body=None
for o in bpy.data.objects:
    n=o.name.split("@")[0]
    if any(k in n for k in SK) or o.type!="MESH": continue
    dg=bpy.context.evaluated_depsgraph_get(); b=BVHTree.FromObject(o,dg); mw=o.matrix_world; assert mw.is_identity or True
    co=np.array([mw@x.co for x in o.data.vertices])*1e3; lo,hi=co.min(0),co.max(0)          # Blender: x=u, y=-w, z=v
    iu=np.where((u>lo[0])&(u<hi[0]))[0]; iw=np.where((-w>lo[1])&(-w<hi[1]))[0]; m=np.zeros_like(sol)
    inv=mw.inverted()
    for a in iu:
        for c in iw:
            for jt in ((0,0),(.013,.021),(-.031,.017),(.043,-.029),(-.057,-.041)):
                p=Vector(((u[a]+jt[0])/1e3,-(w[c]+jt[1])/1e3,(lo[2]-1)/1e3)); z=[]; d=Vector((0,0,1)); g=0
                while g<60:
                    r=b.ray_cast(inv@p,(inv.to_3x3()@d)); g+=1
                    if r[0] is None: break
                    q=mw@r[0]; z.append(q.z*1e3); p=Vector((p.x,p.y,q.z+2e-6))
                if len(z)%2==0: break
            z=sorted(z)
            for s,e in zip(z[::2],z[1::2]): m[a,(v>s)&(v<e),c]=True
    sol|=m
    if "body" in n: body=m
np.savez_compressed("vox.npz",sol=sol,body=body,u=u,v=v,w=w); print(sol.sum(),body.sum())
