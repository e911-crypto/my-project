import bpy,os,numpy as np
from mathutils.bvhtree import BVHTree
R=os.environ["R"]
with bpy.data.libraries.load(R+"/tx/fx/cw.blend") as (a,b): b.objects=[n for n in a.objects if "81741" in n]
A=b.objects[0]
with bpy.data.libraries.load(R+"/show/show_v16.blend") as (a,b): b.objects=[n for n in a.objects if "09483-10407" in n or ("83130" in n) or "81350@" in n]
def T(o): m=o.matrix_basis; return [m@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons]
v,f=T(A); t=BVHTree.FromPolygons(v,f)
for o in b.objects:
    w,g=T(o); a=np.array([p[:] for p in w]); u=BVHTree.FromPolygons(w,g); pr=t.overlap(u)
    print(o.name,"x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f"%(a[:,0].min(),a[:,0].max(),a[:,2].min(),a[:,2].max(),(-a[:,1]).min(),(-a[:,1]).max()),"пар",len(pr))
    if pr:
        q=np.array([np.mean([w[i][:] for i in g[j]],0) for _,j in pr]); print("   место x %.4f…%.4f y %.4f…%.4f z %.4f…%.4f"%(q[:,0].min(),q[:,0].max(),q[:,2].min(),q[:,2].max(),(-q[:,1]).min(),(-q[:,1]).max()))
