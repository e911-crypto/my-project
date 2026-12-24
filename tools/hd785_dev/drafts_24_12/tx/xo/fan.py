import bpy, os, numpy as np
R=os.environ["R"]
with bpy.data.libraries.load(R+"/show/show_v16.blend") as (a,b): b.objects=[n for n in a.objects if "600-645" in n or n.startswith("shroud@561-03-81411")]
import hd785_engine_pose as EP
M=np.array(EP.matrix()); Mi=np.linalg.inv(M)
for o in b.objects:
    v=np.array([(o.matrix_basis@q.co)[:] for q in o.data.vertices]); m=np.c_[v[:,0],v[:,2],-v[:,1]]; e=(np.c_[v,np.ones(len(v))]@Mi.T)[:,:3]
    print(o.name[:50],"машина",m.min(0).round(3),m.max(0).round(3),"двиг.",e.min(0).round(3),e.max(0).round(3),"ось",((e.min(0)+e.max(0))/2).round(4))
