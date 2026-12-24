import bpy,sys,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update()
def tr(n):
    o=bpy.data.objects[n]; M=o.matrix_world; return BVHTree.FromPolygons([M@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
N=['frame_weldment','cover@561-54-86625@J3220-101012','support@561-54-87560@J3220-111010','ladder_rh@561-54-8B370@J3220-101012','guard@561-84-8B320@M3110-028001','support_cover@561-54-81360']
T={n:tr(n) for n in N if n in bpy.data.objects}; print(list(T)); print([o.name for o in bpy.data.objects if '86625' in o.name or '81360' in o.name][:6])
# луч спереди назад (z от 5.4 назад): в Blender y=-z
for sx in (-1,1):
    print('борт','R' if sx<0 else 'L')
    for y in (1.40,1.6,1.8,2.0,2.2,2.4,2.6,2.8,2.95,3.0,3.08,3.12):
        s='y %.2f '%y
        for x in (1.12,1.20,1.30,1.40,1.50,1.56,1.60,1.66):
            z=[]
            for n in list(T)[:3]:
                h=T[n].ray_cast(Vector((sx*x,-5.45,y)),Vector((0,1,0)),2.0); z.append('%.3f'%-h[0].y if h[0] else '  -  ')
            s+='| %.2f: '%x+' '.join(z)
        print(s)
