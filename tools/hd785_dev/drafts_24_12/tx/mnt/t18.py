import bpy, os, numpy as np
from mathutils.bvhtree import BVHTree
import hd785_engine_pose as EP
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/mnt/ef.blend"); bpy.context.view_layer.update()
t=[o for o in bpy.data.objects if o.name.startswith("wp_tube18")][0]; b=[o for o in bpy.data.objects if o.name.startswith("bracket@561-46-82490")][0]
def W(o): return [o.matrix_world@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons]
tv,tf=W(t); bv,bf=W(b); T=BVHTree.FromPolygons(tv,tf); B=BVHTree.FromPolygons(bv,bf)
P=np.array(tv); print("труба габарит",P.min(0).round(3),P.max(0).round(3)); Q=np.array(bv); print("кронштейн",Q.min(0).round(3),Q.max(0).round(3))
I=EP.matrix().inverted(); In=[]
for v in tv:
    c,n,i,d=B.find_nearest(v)
    if d<0.03 and (v-c).dot(n)<0: In.append((d,v,c,n))
for v in bv:
    c,n,i,d=T.find_nearest(v)
    if d<0.03 and (v-c).dot(n)<0: In.append((d,v,c,-n))
In.sort(key=lambda q:-q[0]); print(len(In))
for d,v,c,n in In[:6]: e=I@v; print("%.1f мм точка машины (%.3f %.3f %.3f) нормаль кронштейна (%.2f %.2f %.2f) двигатель (%.1f %.1f %.1f)"%(d*1e3,*v,*n,*(q*1e3 for q in e)))
# ось трубы рядом с местом касания: сечения
E=np.array([I@v for v in tv])*1e3; print("труба в осях eng",E.min(0).round(1),E.max(0).round(1))
# ближайшие соседи трубы среди двигателя
for o in bpy.data.objects:
    if o.type!="MESH" or o in(t,) or not any(c.name=="eng" for c in o.users_collection): continue
    M=np.array([o.matrix_world@v.co for v in o.data.vertices]) if len(o.data.vertices)<400000 else None
    if M is None or (M.min(0)>P.max(0)+0.02).any() or (M.max(0)<P.min(0)-0.02).any(): continue
    S=M[::max(1,len(M)//4000)]; d=min((T.find_nearest(__import__("mathutils").Vector(q))[3] for q in S)); 
    if d<0.02: print("  сосед %.1f мм %s"%(d*1e3,o.name))
