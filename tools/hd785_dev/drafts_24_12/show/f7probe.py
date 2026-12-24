# место бугра рамы у выреза 8A140, болты листов у стоек и соседи в fr12
import bpy,sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); O=bpy.data.objects
w=[o for o in O if o.name.startswith('frame_weldment')][0]; me=w.data; M=w.matrix_world
P=[M@v.co for v in me.vertices]; T=BVHTree.FromPolygons(P,[tuple(p.vertices) for p in me.polygons])
print('рама верх у выреза: x, z → y')
for z in (2.56,2.58,2.59,2.60,2.61,2.62,2.64):
    print(' z %.3f:'%z,' '.join('%.4f'%((T.ray_cast(Vector((x,-z,3.6)),Vector((0,0,-1)))[0] or Vector((0,0,0))).z) for x in (-.90,-.93,-.945,-.952,-.958,-.97,-1.0,-1.03)))
for o in O:
    if o.type!='MESH' or 'bolt' not in o.name.lower(): continue
    c=sum((o.matrix_world@v.co for v in o.data.vertices),Vector())/len(o.data.vertices); x,y,z=c.x,c.z,-c.y
    if 1.2<abs(x)<1.56 and 4.80<z<5.02 and 1.3<y<2.9: print('%-46s x %.3f y %.3f z %.3f'%(o.name[:46],x,y,z))
p=[o for o in O if '8A140' in o.name][0]; print(p.name,'низ y %.4f'%min((p.matrix_world@v.co).z for v in p.data.vertices))
