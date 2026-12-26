import bpy, sys, numpy as np
# обмер мест: лобовой лист, фары, номер, борта под знак, салон у водителя (оси игры: x влево, y вверх, z вперёд)
bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
from mathutils.bvhtree import BVHTree
from mathutils import Vector
V=[];F=[]
for o in bpy.context.scene.objects:
    if "Glass" in o.name and "Glass" in o.data.materials[0].name: pass
    b=len(V); V+= [v.co.copy() for v in o.data.vertices]; F+= [tuple(b+i for i in p.vertices) for p in o.data.polygons]
T=BVHTree.FromPolygons(V,F)
def ray(o,d):   # оси игры
    h=T.ray_cast(Vector((o[0],-o[2],o[1])),Vector((d[0],-d[2],d[1]))); return None if h[0] is None else (round(h[0].x,3),round(h[0].z,3),round(-h[0].y,3))
print("перед по высотам x=0", [(y,ray((0,y,6),(0,0,-1))) for y in (0.55,0.6,0.65,0.7,0.75,0.8,0.9,1.0,1.2,1.4,1.5)])
print("перед x=.35", [(y,ray((0.35,y,6),(0,0,-1))) for y in (0.55,0.65,0.7,0.9,1.0,1.2,1.4,1.5)])
print("зад x=0", [(y,ray((0,y,-6),(0,0,1))) for y in (0.5,0.6,0.7,0.8,0.9,1.0,1.2,1.4,1.6,1.7)])
print("зад x=-.7", [(y,ray((-0.7,y,-6),(0,0,1))) for y in (0.6,0.9,1.1,1.3,1.5)])
for sx in (1,-1):
    print("борт", sx, [(z,y,ray((3*sx,y,z),(-sx,0,0))[0]) for z in (-2.9,-2.4,-1.0,-0.6,-0.2,0.0) for y in (0.85,1.1,1.25,1.4,1.55)])
print("щиток сверху", [(x,z,ray((x,2.3,z),(0,-1,0))) for x in (0.35,0.55,0.8,1.0,0,-0.6) for z in (2.25,2.5,2.65,2.75,2.85,2.95)])
print("пол водителя", [(x,z,ray((x,1.0,z),(0,-1,0))) for x in (0.5,0.8,1.0) for z in (2.0,2.4,2.6,2.8)])
