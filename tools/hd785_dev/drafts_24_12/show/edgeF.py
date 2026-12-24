"""Передняя кромка кузова: крайняя передняя точка по полосам x на высотах y (луч спереди назад)"""
import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); o=[q for q in bpy.data.objects if q.name.startswith('body_struct')][0]
M=o.matrix_world; T=BVHTree.FromPolygons([M@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
for y in (4.2,4.0,3.7,3.4,3.3,3.1,2.9,2.8,2.7,2.62,2.58,2.5):
    r=[]
    for x in (2.70,2.62,2.577,2.565,2.5,2.0,0.70):
        h=T.ray_cast(Vector((x,-6,y)),Vector((0,1,0)))[0]; r.append('%.3f'%-h.y if h else '  —  ')
    print('y %.2f'%y,'z при x 2,70 / 2,62 / 2,577 / 2,565 / 2,5 / 2,0 / 0,70:',' '.join(r))
