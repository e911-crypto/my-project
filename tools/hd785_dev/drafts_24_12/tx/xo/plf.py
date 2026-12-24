import bpy, os, numpy as np
R=os.environ["R"]
want=("platform@561-98-8A140","bolt@01010-8","cap@09415","guard@561-84-8B320")
with bpy.data.libraries.load(R+"/show/show_v16.blend") as (a,b): b.objects=[n for n in a.objects if n.startswith("platform@561-98-8A140")]
for o in b.objects:
    v=np.array([(o.matrix_basis@q.co)[:] for q in o.data.vertices]); v=np.c_[v[:,0],v[:,2],-v[:,1]]
    print(o.name,len(v),v.min(0).round(3),v.max(0).round(3))
    from mathutils import Vector as V
    from mathutils.bvhtree import BVHTree
    t=BVHTree.FromPolygons([V(p) for p in v],[tuple(p.vertices) for p in o.data.polygons])
    for y in (3.03,3.06,3.095,3.10):
        r=[]
        for z in np.arange(3.7,5.0,0.05):
            h=t.ray_cast(V((-0.9,y,z)),V((-1,0,0)),0.6); r.append("%.2f:%s"%(z,"—" if h[0] is None else "%.3f"%h[0].x))
        print(y," ".join(r))
    for x in (-1.09,-1.12,-1.16,-1.2,-1.25,-1.3): 
        h=t.ray_cast(V((x,3.3,4.38)),V((0,-1,0)),0.6); print("верх при x",x,None if h[0] is None else round(h[0].y,3))
