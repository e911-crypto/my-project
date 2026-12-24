# где именно касаются рамы пять деталей: точки деталей внутри рамы, габариты, соседние размеры
import bpy,os,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ["R"]+"/show/show_v13.blend",load_ui=False); bpy.context.view_layer.update()
fr=[o for o in bpy.data.objects if o.name.startswith("frame_weldment")][0]
def W(o): n=len(o.data.vertices); v=np.empty(n*3); o.data.vertices.foreach_get("co",v); M=np.array(o.matrix_world); return v.reshape(-1,3)@M[:3,:3].T+M[:3,3]
F=W(fr); 
tri=[p.vertices[:] for p in fr.data.polygons]; T=BVHTree.FromPolygons([Vector(q) for q in F],tri)
N=["side_ubox@561-84-83160@M3142-003001","side_ubox@561-84-83170@M3142-003002","hose_overflow@09483-10332@C0120-009001","valve_drain@195-03-13241@C0120-009001","bolt@01010-81020@C0120-009001.005","bolt@01010-81020@C0120-009001.009","frame_pads@561-46-8A001@J3100-118001","boss@561-46-61390@J3100-118001"]
def inside(p):
    k=0
    for d in ((.31,.52,.79),(-.61,.33,.72),(.17,-.83,.53)):
        d=Vector(d).normalized(); o=Vector(p); c=0; 
        for _ in range(60):
            h=T.ray_cast(o,d)
            if h[0] is None: break
            c+=1 if h[1].dot(d)>0 else -1; o=h[0]+d*1e-6
        k+=c>0
    return k>=2
for o in bpy.data.objects:
    if o.type!="MESH" or not any(o.name.startswith(n) for n in N): continue
    P=W(o); near=[(T.find_nearest(Vector(p)),p) for p in P[::max(1,len(P)//6000)]]; Q=[(r[3],p,r[0],r[1]) for r,p in near if r[3]<0.02 and inside(p)]
    m=lambda v:[round(float(a),3) for a in v]
    print("ДЕТ",o.name[:52],"рамка X %s Y %s Z %s"%tuple(str(m(q)) for q in zip(P.min(0),P.max(0))),"внутри",len(Q))
    if Q:
        q=max(Q,key=lambda t:t[0]); A=np.array([t[1] for t in Q]); print("     глубина %.1f мм в"%(q[0]*1e3),m(q[1]),"ближняя грань рамы",m(q[2]),"нормаль",m(q[3]),"| зона",m(A.min(0)),m(A.max(0)))
