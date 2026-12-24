import bpy,os,json,math
from mathutils import Matrix,Vector as V
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=os.environ["R"]+"/tx/fx/bn.blend")
def tree(o,m):
    return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
B=[o for o in bpy.data.objects if o.type=="MESH"]
for d in [o for o in B if o.name.startswith("side_ubox_door")]:
    j=json.loads(d["joint"]); p=j["pivot"]; a=j["axis"]; P=V((p[0],-p[2],p[1])); A=V((a[0],-a[2],a[1])); print("ИТОГ",d.name,j["node"],"ось",A[:],"точка",P[:])
    bpy.context.view_layer.update(); M0=d.matrix_world.copy(); c=P
    N=[]
    for o in B:
        if o is d or o.name.startswith("frame_v3"): continue
        q=[o.matrix_world@V(k) for k in o.bound_box]; e=max(0,min(x.x for x in q)-c.x,c.x-max(x.x for x in q)); f=max(0,min(x.y for x in q)-c.y,c.y-max(x.y for x in q)); g=max(0,min(x.z for x in q)-c.z,c.z-max(x.z for x in q))
        if (e*e+f*f+g*g)**.5<0.6: N.append((o.name,tree(o,o.matrix_world)))
    fr=[o for o in B if o.name.startswith("frame_v3")][0]; N.append(("frame_v3",tree(fr,fr.matrix_world)))
    for t in range(0,101,10):
        m=Matrix.Translation(P)@Matrix.Rotation(math.radians(t),4,A)@Matrix.Translation(-P)@M0; T=tree(d,m); hit=[(n,len(T.overlap(k))) for n,k in N]; hit=[h for h in hit if h[1]]
        w=[m@v.co for v in d.data.vertices]; print("ИТОГ %3d°"%t,"x %.3f…%.3f y %.3f…%.3f"%(min(q.x for q in w),max(q.x for q in w),min(q.y for q in w),max(q.y for q in w)),hit[:6])
# тройник и стойка капота
for n in ("tee@561-03-81340","clamp@07281-10167@C0120-009001","hood_stay@561-46-81681","hose_overflow","side_cover_slant@561-89-85141"):
    for o in B:
        if o.name.startswith(n) and "00" not in o.name[-4:]:
            q=[o.matrix_world@v.co for v in o.data.vertices]; print("ИТОГ",o.name,[(round(min(w[i] for w in q),3),round(max(w[i] for w in q),3)) for i in range(3)])
