import bpy,os,numpy as np
from mathutils.bvhtree import BVHTree
R=os.environ["R"]
with bpy.data.libraries.load(R+"/tx/fx/bn.blend") as (a,b): b.objects=[n for n in a.objects if n.startswith(("hood_stay@561-46-81681","tee@561-03-81340"))]
def T(o): me=o.data; me.calc_loop_triangles(); return [o.matrix_basis@v.co for v in me.vertices],[t.vertices[:] for t in me.loop_triangles]
D={o.name[:4]:T(o) for o in b.objects}; A,B=BVHTree.FromPolygons(*D["tee@"]),BVHTree.FromPolygons(*D["hood"])
pts=[]
for i,j in A.overlap(B): pts+= [D["tee@"][0][k][:] for k in D["tee@"][1][i]]
p=np.array(pts); print("ИТОГ пар",len(p)//3,"тройник там",np.round(p.min(0),4),np.round(p.max(0),4))
pts=[]
for i,j in A.overlap(B): pts+= [D["hood"][0][k][:] for k in D["hood"][1][j]]
p=np.array(pts); print("ИТОГ стойка там",np.round(p.min(0),4),np.round(p.max(0),4))
