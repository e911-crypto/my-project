import bpy,sys,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); O=bpy.data.objects
b=[o for o in O if o.name.startswith('body_struct')][0]; me=b.data
def tr(o):
    me=o.data; me.calc_loop_triangles(); M=o.matrix_world; return [M@v.co for v in me.vertices],[tuple(t.vertices) for t in me.loop_triangles]
bv,bt=tr(b); T=BVHTree.FromPolygons(bv,bt)
for n in ('bolt@01010-81430@T3120-002001.001','bolt@01010-81635@T3120-008001.001'):
    o=O[n]; v,_=tr(o); c=sum(v,Vector())/len(v); x0=min(p.x for p in v); x1=max(p.x for p in v); print(n,'x %.4f..%.4f'%(x0,x1),'ось y %.4f z %.4f'%(c.z,-c.y))
    # луч вдоль оси болта снаружи внутрь: все поверхности
    p=Vector((x1+.02,c.y,c.z)); d=Vector((-1,0,0)); r=[]
    for k in range(12):
        l,nn,i,dd=T.ray_cast(p,d,.09)
        if l is None: break
        r.append('%.4f%s'%(l.x,'+' if nn.x>0 else '-')); p=l+d*1e-5
    print('  по оси:',r)
    p=Vector((x1+.02,c.y,c.z+.0075)); r=[]
    for k in range(12):
        l,nn,i,dd=T.ray_cast(p,d,.09)
        if l is None: break
        r.append('%.4f%s'%(l.x,'+' if nn.x>0 else '-')); p=l+d*1e-5
    print('  на r 7,5:',r)
