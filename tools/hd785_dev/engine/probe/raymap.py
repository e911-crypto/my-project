"""raymap.py <blend> <regex> <сторона -1|1> x0,x1,шаг y0,y1,шаг — |z| наружной поверхности блока лучом снаружи (мм)."""
import bpy, sys, re, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); s=int(sys.argv[3]); xs=np.arange(*map(float,sys.argv[4].split(","))); ys=np.arange(*map(float,sys.argv[5].split(",")))[::-1]
T=[]
for o in bpy.data.objects:
    if o.type=="MESH" and re.search(sys.argv[2],o.name): T.append((o.name,BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[p.vertices for p in o.data.polygons])))
print("      "+"".join("%6d"%x for x in xs))
for y in ys:
    r=[]
    for x in xs:
        b=None
        for n,t in T:
            h=t.ray_cast(Vector((x/1e3,-s*0.8,y/1e3)),Vector((0,s,0)))
            if h[0] is not None:
                z=-h[0].y*1e3*s
                if b is None or z>b: b=z
        r.append("   ---" if b is None else "%6.0f"%b)
    print("%5d "%y+"".join(r))
