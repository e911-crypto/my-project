import bpy,sys,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V
with bpy.data.libraries.load(sys.argv[1]) as (a,b): b.objects=[n for n in a.objects if n.startswith("frame_v3")]
o=max((q for q in b.objects if q.type=="MESH"),key=lambda q:len(q.data.vertices)); T=BVHTree.FromPolygons([o.matrix_basis@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
X=[.862,.88,.90,.92,.94,.96,.98,1.0,1.02,1.04,1.06]; print("ИТОГ лицо башни z, L.H. | y \\ x "+" ".join("%.3f"%x for x in X))
for y in (1.90,1.94,1.98,2.0,2.02,2.04,2.06,2.08,2.10,2.14,2.18,2.24,2.30,2.36,2.42,2.48,2.54):
    r=[]
    for x in X:
        h=T.ray_cast(V((x,-3.35,y)),V((0,1,0)),0.6); r.append("%5.3f"%(-h[0].y) if h[0] else "  -  ")
    print("ИТОГ y%.2f                        "%y+" ".join(r))
