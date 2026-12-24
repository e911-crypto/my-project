# что за тело опоры снаружи стенки x −0,9285 (|x| > 0,9285) в зоне полки щитка 81871 / 81861
import bpy, os, numpy as np
R=os.environ["R"]
with bpy.data.libraries.load(R+"/tx/fx/rad.blend") as (a,b): b.objects=["baffle@561-03-81871@C0110-019004","support@561-03-81131@C0110-019001"]
for o in b.objects:
    v=np.array([(q.co.x,q.co.z,-q.co.y) for q in o.data.vertices]); print("Г",o.name,v.min(0).round(4),v.max(0).round(4))
    m=(v[:,1]>1.40)&(v[:,1]<2.05)&(v[:,2]>4.62)&(v[:,2]<4.70)&(v[:,0]<-0.915)
    u=np.unique(v[m].round(4),axis=0); print("  вершин",len(u)); print(u[::max(1,len(u)//18)])
