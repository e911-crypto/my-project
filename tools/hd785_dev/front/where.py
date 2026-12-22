"""Где пересекаются детали: where.py <blend> 'regexA×regexB' … — число пар граней и габарит места в осях машины."""
import bpy,sys,re,numpy as np
from mathutils import Vector; from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
def T(o):
    me=o.data; me.calc_loop_triangles(); return BVHTree.FromPolygons([o.matrix_world@v.co for v in me.vertices],[tuple(t.vertices) for t in me.loop_triangles],all_triangles=True)
for a in sys.argv[2:]:
    x,y=a.split('×'); A=[o for o in bpy.data.objects if re.search(x,o.name)]; Bb=[o for o in bpy.data.objects if re.search(y,o.name)]
    for o in A:
        t=T(o)
        for q in Bb:
            if o is q: continue
            t2=T(q); ov=t.overlap(t2)
            if ov:
                P=np.array([(o.matrix_world@o.data.vertices[k].co)[:] for f,_ in ov for k in o.data.loop_triangles[f].vertices]); P=np.c_[P[:,0],P[:,2],-P[:,1]]; print(o.name[:40],'×',q.name[:40],len(ov),'мин',P.min(0).round(3),'макс',P.max(0).round(3))
