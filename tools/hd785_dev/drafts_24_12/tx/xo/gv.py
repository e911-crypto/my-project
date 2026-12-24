import bpy, os, numpy as np
R=os.environ["R"]
with bpy.data.libraries.load(R+"/tx/fx/cw.blend") as (a,b): b.objects=[n for n in a.objects if n.startswith("guard@561-84-8B320")]
o=b.objects[0]; v=np.array([(q.co.x,q.co.z,-q.co.y) for q in o.data.vertices])
m=(v[:,0]>-0.99)&(v[:,0]<-0.84)&(v[:,2]>4.50)&(v[:,2]<4.66)&(v[:,1]>3.2)
u=np.unique(v[m].round(4),axis=0); print("ТОЧЕК",len(u)); print(u[::max(1,len(u)//30)])
