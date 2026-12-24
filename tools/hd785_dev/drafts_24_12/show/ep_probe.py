import bpy, numpy as np, hd785_engine_pose as EP
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath='/tmp/claude-0/s/980377828174/scratchpad/w520/show/blk8.blend')
M=EP.matrix().inverted(); T={}
for o in bpy.data.collections['blk'].all_objects:
    if any(k in o.name for k in ('6219-11-4310','6219-21-3110','6219-21-3210')):
        m=M@o.matrix_world; T[o.name[:28]]=BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
def ray(n,X,Z,d=-1):
    h=T[n].ray_cast(Vector((X,-1.5,Z)),Vector((0,1,0))); return None if h[0] is None else (round(h[0].y,3),tuple(round(c,2) for c in h[1]))
for n in T:
    print('==',n)
    if '4310' in n: Xs=[-.56,-.52,-.48,-.44,-.40,-.36,-.32]; Zs=[.56,.52,.48,.44,.40,.36,.32,.28,.24]
    else: Xs=[-.78,-.76,-.74,-.72,-.70,-.67,-.65]; Zs=[.42,.40,.36,.30,.24,.18,.12,.06,0,-.06,-.12]
    print('  Z\\X',Xs)
    for z in Zs: print('  %.2f'%z,[ (lambda r: '--' if r is None else '%.3f/%+.1f%+.1f%+.1f'%(r[0],*r[1]))(ray(n,x,z)) for x in Xs])
