import bpy,os,numpy as np
from mathutils.bvhtree import BVHTree
R=os.environ["R"]
with bpy.data.libraries.load(R+"/tx/fx/cw.blend") as (a,b): b.objects=[n for n in a.objects if "8B320" in n or "81741" in n or "81813" in n]
O={o.name.split("@")[1]:o for o in b.objects if o.name.split("@")[0] in("guard","baffle")}
def T(o): m=o.matrix_basis; return [m@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons]
g=T(O["561-84-8B320"]); tg=BVHTree.FromPolygons(*g)
for k in ("561-03-81813","561-03-81741"):
    v,f=T(O[k]); t=BVHTree.FromPolygons(v,f); pr=t.overlap(tg)
    q=np.array([np.mean([v[i][:] for i in f[j]],0) for j,_ in pr]); r=np.array([np.mean([g[0][i][:] for i in g[1][j]],0) for _,j in pr])
    for n,c in (("щиток",q),("облицовка",r)): print(k,n,np.round([c[:,0].min(),c[:,0].max(),c[:,2].min(),c[:,2].max(),-c[:,1].max(),-c[:,1].min()],4))
    a=np.array([p[:] for p in v]); print("габарит x %.4f…%.4f y %.4f…%.4f z %.4f…%.4f"%(a[:,0].min(),a[:,0].max(),a[:,2].min(),a[:,2].max(),(-a[:,1]).min(),(-a[:,1]).max()))
