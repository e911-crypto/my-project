import bpy, os, sys, re, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/case/all.blend"); bpy.context.view_layer.update()
def geo(o):
    me=o.data; n=len(me.vertices); v=np.empty(n*3,np.float32); me.vertices.foreach_get("co",v); m=np.array(o.matrix_world); P=v.reshape(-1,3)@m[:3,:3].T+m[:3,3]; me.calc_loop_triangles(); F=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get("vertices",F); return np.stack([P[:,0],P[:,2],-P[:,1]],1)*1e3,F.reshape(-1,3)
rx=re.compile(sys.argv[1]); mind=float(sys.argv[2]); B={}
def tree(o):
    if o.name not in B: P,F=geo(o); B[o.name]=(BVHTree.FromPolygons(P.tolist(),F.tolist()),P.min(0),P.max(0))
    return B[o.name]
oth=[o for o in bpy.data.objects if o.type=="MESH" and o.users_collection[0].name in ("tx","inner")]
bb={o.name:(lambda q:(np.stack([q[:,0],q[:,2],-q[:,1]],1).min(0),np.stack([q[:,0],q[:,2],-q[:,1]],1).max(0)))(np.array([o.matrix_world@Vector(c) for c in o.bound_box])*1e3) for o in oth}
for a in [o for o in bpy.data.collections["ctrl"].objects if rx.search(o.name)]:
    P,F=geo(a); c=P[F].mean(1); Q=np.r_[P,c]; hit=[]
    for o in oth:
        lo,hi=bb[o.name]; k=((Q>lo-.1)&(Q<hi+.1)).all(1)
        if not k.any(): continue
        t=tree(o)[0]; W=Q[k]; d=[]
        for p in W:
            q=t.find_nearest(Vector(p),40)
            s=0 if q[0] is None else (Vector(p)-q[0]).dot(q[1]); d.append(q[3] if q[0] is not None and s<0 else 0)
        d=np.array(d); z=d>mind
        if z.sum()>2: X=W[z]; hit.append("   %5.2f мм в %-34s u %.0f…%.0f v %.0f…%.0f w %.0f…%.0f"%((d.max(),o.name[:34])+tuple(np.stack([X.min(0),X.max(0)],1).ravel())))
    if hit: print("%-40s рамка u %.0f…%.0f v %.0f…%.0f w %.0f…%.0f"%((a.name[:40],)+tuple(np.stack([P.min(0),P.max(0)],1).ravel()))); print("\n".join(hit))
