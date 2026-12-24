import bpy,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=os.environ["R"]
with bpy.data.libraries.load(R+"/tx/fx/cw.blend") as (a,b): b.objects=[n for n in a.objects if "8B320" in n]
G=b.objects[0]; bpy.context.scene.collection.objects.link(G)
with bpy.data.libraries.load(R+"/frame_b18/frame_v3.blend") as (a,b): b.objects=["frame_v3"]
F=b.objects[0]; bpy.context.scene.collection.objects.link(F); bpy.context.view_layer.update()
tr=lambda o: BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
TF,TG=tr(F),tr(G); pr=TF.overlap(TG); print("ПАР ГРАНЕЙ",len(pr))
C=np.array([(F.matrix_world@F.data.polygons[i].center)[:] for i,j in pr]); C=np.c_[C[:,0],C[:,2],-C[:,1]] if len(pr) else np.zeros((0,3))
if len(C):
    for s in (1,-1):
        Q=C[np.sign(C[:,0])==s]
        if len(Q): print("БОРТ",s,len(Q),"x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f"%(Q[:,0].min(),Q[:,0].max(),Q[:,1].min(),Q[:,1].max(),Q[:,2].min(),Q[:,2].max()))
    H=np.unique(np.round(C,2),axis=0); print(len(H)); print(H[:40].tolist())
for nm,T in (("РАМА",TF),("ЩИТ",TG)):
    for x in (0.97,1.0,1.03,1.06,1.075,1.10):
        L=[]
        for z in np.arange(4.58,4.80,0.02):
            q=Vector((x,-z,1.55)); r=[]
            for _ in range(4):
                h=T.ray_cast(q,Vector((0,0,-1)),0.30)
                if h[0] is None: break
                r.append("%.3f"%h[0].z); q=h[0]-Vector((0,0,1e-4))
            L.append("%.2f:%s"%(z,"/".join(r[:3]) or "—"))
        print(nm,"x %.3f"%x," ".join(L))
