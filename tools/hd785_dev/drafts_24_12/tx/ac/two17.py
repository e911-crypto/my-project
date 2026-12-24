import bpy,os,re,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=os.environ["R"]
with bpy.data.libraries.load(R+"/show/show_v15.blend") as (a,b):
    b.objects=[n for n in a.objects if n.startswith("bolt@01010-81225@M3142-003001") or (n.startswith("bolt@") and "@C0120" in n) or n.startswith("bolt@01010-81650@M3141-005001") or n.startswith("of_tube16@")]
OB=list(b.objects)
with bpy.data.libraries.load(R+"/frame_b17/frame_v3.blend") as (a,b): b.objects=["frame_v3"]
b.objects.extend(OB) if hasattr(b.objects,"extend") else None
ALL=list(b.objects)+[o for o in OB if o not in list(b.objects)]
for o in ALL: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
F=[o for o in ALL if o.name=="frame_v3"][0]; mw=F.matrix_world; T=BVHTree.FromPolygons([mw@v.co for v in F.data.vertices],[tuple(p.vertices) for p in F.data.polygons])
dirs=[Vector(d).normalized() for d in ((.3,.5,.81),(-.7,.2,.68),(.1,-.9,.42),(.62,.64,-.45),(-.2,-.33,-.92))]
def inside(p):
    c=0
    for d in dirs:
        n=0;q=p.copy()
        while True:
            h=T.ray_cast(q,d)
            if h[0] is None: break
            n+=1;q=h[0]+d*1e-6
        c+=n%2
    return c>=4
for o in ALL:
    if o is F: continue
    P=[o.matrix_world@v.co for v in o.data.vertices]; r=[]
    for p in P:
        h=T.find_nearest(p,0.012)
        if h[0] is not None and h[3]>4e-4 and inside(p): r.append((h[3]*1000,p,h[1]))
    if r:
        A=np.array([q[1][:] for q in r]); k=max(r,key=lambda t:t[0])
        print("2>",o.name,"вершин",len(r),"из",len(P),"глубже всего %.2f"%k[0],"в точке X %.3f y %.3f z %.3f"%(k[1].x,k[1].z,-k[1].y),"нормаль рамы",[round(x,2) for x in k[2]],"| зона X %.3f…%.3f y %.3f…%.3f z %.3f…%.3f"%(A[:,0].min(),A[:,0].max(),A[:,2].min(),A[:,2].max(),-A[:,1].max(),-A[:,1].min()))
    B=np.array([p[:] for p in P]); 0 and print("   габарит",o.name,"X %.3f…%.3f y %.3f…%.3f z %.3f…%.3f"%(B[:,0].min(),B[:,0].max(),B[:,2].min(),B[:,2].max(),-B[:,1].max(),-B[:,1].min()))
