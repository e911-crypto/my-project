import os as _os, sys as _sys
_H = _os.path.dirname(_os.path.abspath(__file__)); _R = _os.path.normpath(_os.path.join(_H, "..", "..", "..")); _sys.path[:0] = [_os.path.join(_R, "tools", "blender"), _H]      # корень проекта — от места файла
import sys,json; pass
import bpy, hd785_ext_lib as X
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import os; bpy.ops.wm.open_mainfile(filepath=os.environ.get("BL","full.blend")); X.pose(list(bpy.data.objects),json.loads(sys.argv[1])); bpy.context.view_layer.update()
def g(n):
    o=[o for o in bpy.data.objects if o.name.startswith(n)][0]; vs=[o.matrix_world@v.co for v in o.data.vertices]; return vs,BVHTree.FromPolygons(vs,[tuple(p.vertices) for p in o.data.polygons])
for a,b in (q.split(":") for q in sys.argv[2].split(",")):
    for x,y in ((a,b),(b,a)):
        vx,_=g(x); _,ty=g(y); P=[]
        for p in vx:
            n=0;q=p.copy();d=Vector((.57,.31,.76)).normalized()
            while n<60:
                h=ty.ray_cast(q,d)
                if h[0] is None: break
                n+=1;q=h[0]+d*1e-6
            if n%2:
                h=ty.find_nearest(p); P.append((h[3]*1000,(round(p.x,3),round(p.z,3),round(-p.y,3)),tuple(round(c,1) for c in (h[1].x,h[1].z,-h[1].y))))
        P.sort(reverse=True); print(x,"в",y,len(P)); [print("  %.1f"%q[0],q[1],q[2]) for q in P[:200:25]]
