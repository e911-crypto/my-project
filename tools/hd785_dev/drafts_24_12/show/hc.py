import sys,bpy,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update()
T=lambda o: BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
m=next(o for o in bpy.data.objects if o.name.startswith('intake_manifold@6219-11-4310')); t=T(m)
for o in bpy.data.objects:
    if o.name.startswith('head_cover@'):
        c=T(o); r=t.overlap(c)
        if r:
            d=0; mw=m.matrix_world
            for i in set(a for a,_ in r):
                for v in m.data.polygons[i].vertices:
                    p=mw@m.data.vertices[v].co; n=[c.ray_cast(p,Vector(k))[0] for k in ((.3,.5,.81),(-.6,.2,.77),(.1,-.9,.42))]
                    if all(n): q=c.find_nearest(p); d=max(d,q[3])
            print(sys.argv[1].split('/')[-1],o.name,len(r),'глубина вершин внутри до %.2f мм'%(d*1e3))
