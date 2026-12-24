import bpy, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import hd785_engine_pose as EP
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/mnt/ef.blend"); bpy.context.view_layer.update()
t=[o for o in bpy.data.objects if o.name.startswith("wp_tube18")][0]; b=[o for o in bpy.data.objects if o.name.startswith("bracket@561-46-82490")][0]
def W(o): return [o.matrix_world@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons]
tv,tf=W(t); bv,bf=W(b); T=BVHTree.FromPolygons(tv,tf); B=BVHTree.FromPolygons(bv,bf); I=EP.matrix().inverted()
pr=T.overlap(B); print("пар граней",len(pr))
P=np.array([sum((tv[i] for i in tf[a]),Vector())/len(tf[a]) for a,_ in pr]); print("машина",P.min(0).round(4),P.max(0).round(4))
E=np.array([I@Vector(p) for p in P])*1e3; print("eng мм",E.min(0).round(1),E.max(0).round(1))
Q=np.array([B.ray_cast(Vector(p),Vector((0,0,1)))[1] for p in P[:1]]); fb=sorted({b_ for _,b_ in pr}); N=[b.matrix_world.to_3x3()@b.data.polygons[i].normal for i in fb]
from collections import Counter; print("нормали кронштейна",Counter(tuple(np.round(n,1)) for n in N).most_common(5))
c=[sum((bv[i] for i in bf[k]),Vector())/len(bf[k]) for k in fb]; c=np.array(c); print("грани кронштейна",c.min(0).round(4),c.max(0).round(4))
