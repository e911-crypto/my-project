import bpy, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath="paz_n.blend")
def tree(pred):
    V=[];F=[]
    for o in bpy.context.scene.objects:
        if o.type!='MESH' or not pred(o.name): continue
        b=len(V); V+=[o.matrix_world@v.co for v in o.data.vertices]; F+=[tuple(b+i for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(V,F)
T=tree(lambda n: any(k in n for k in ("Body_.075_Body_color","Plane.110_Body","Body_.075_Grey","Body_.075_Dno","Body_.114","Body_.116")))
ys=[0.5,0.6,0.8,1.0,1.2,1.4,1.5,1.6,1.8,2.0,2.2,2.4,2.6,2.7,2.75,2.8,2.85,2.9]
for z in (2.70,2.60,2.52,2.49,2.40,1.2,-1.0,-3.0):
    r=[];l=[]
    for y in ys:
        h=T.ray_cast(Vector((3,-z,y)),Vector((-1,0,0))); l.append("  -  " if h[0] is None else "%.3f"%h[0].x)
        h=T.ray_cast(Vector((-3,-z,y)),Vector((1,0,0))); r.append("  -  " if h[0] is None else "%.3f"%-h[0].x)
    print("z",z,"L",*l); print("z",z,"R",*r)
xs=[0,0.2,0.4,0.6,0.8,0.9,1.0,1.05,1.1,1.15,1.18]
for z in (2.9,2.85,2.8,2.7,2.6,2.5,2.2,0,-3):
    print("roof z",z,*["  -  " if (h:=T.ray_cast(Vector((x,-z,5)),Vector((0,0,-1))))[0] is None else "%.3f"%h[0].z for x in xs])
print("front z(y) x0/0.7/1.0/1.1:")
A=tree(lambda n: True)
for y in ys: print(y,*["  -  " if (h:=T.ray_cast(Vector((x,-6,y)),Vector((0,1,0))))[0] is None else "%.3f"%-h[0].y for x in (0,0.3,0.7,0.9,1.0,1.05,1.1,1.15,1.19)])
print("bottom", [ (o.name, round(min((o.matrix_world@v.co).z for v in o.data.vertices),3)) for o in bpy.context.scene.objects if "Body_.075" in o.name])
