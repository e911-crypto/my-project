import bpy,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/case/all3.blend"); dg=bpy.context.evaluated_depsgraph_get()
c=bpy.data.objects["tx_case@561-15-81031@F3300-008018A"]; bv=BVHTree.FromObject(c,dg); o=bpy.data.objects["collar@561-15-71261@F3300-008013"]
L=[]
for v in o.data.vertices:
    p=o.matrix_world@v.co; q,n,i,d=bv.find_nearest(p,0.004)
    if q is not None: L.append((((p-q).dot(n))*1000,p,q,n))
L.sort(key=lambda t:t[0])
f=lambda p:(round(p.x*1000,2),round(p.z*1000,2),round(-p.y*1000,2),"r %.2f"%(1000*(p.y**2+p.z**2)**.5))
for d,p,q,n in L[:5]: print("%.3f"%d,"обойма",f(p),"корпус",f(q),"нормаль",[round(t,2) for t in n])
print(len(L))
