import bpy,os,sys,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=os.environ["R"]; f=sys.argv[1]; prs=[a.split("~") for a in sys.argv[2:]]
bpy.ops.wm.open_mainfile(filepath=f); bpy.context.view_layer.update()
D=[Vector(d).normalized() for d in ((.3,.5,.81),(-.7,.2,.68),(.1,-.9,.42),(.62,.64,-.45),(-.2,-.33,-.92))]
def ins(T,p):
    c=0
    for d in D:
        n=0; q=p.copy()
        while True:
            h=T.ray_cast(q,d)
            if h[0] is None: break
            n+=1; q=h[0]+d*1e-6
        c+=n%2
    return c>=4
O=list(bpy.data.objects)
for a,b in prs:
    for x in [o for o in O if a in o.name and o.type=="MESH"]:
        for y in [o for o in O if b in o.name and o.type=="MESH"]:
            T=BVHTree.FromPolygons([y.matrix_world@v.co for v in y.data.vertices],[tuple(p.vertices) for p in y.data.polygons]); r=[]
            for v in x.data.vertices:
                p=x.matrix_world@v.co; h=T.find_nearest(p,0.03)
                if h[0] is not None and h[3]>3e-4 and ins(T,p): r.append((h[3]*1000,p))
            if r:
                r.sort(key=lambda t:-t[0]); print("2>",x.name[:46],"×",y.name[:46],len(r),"верш.",[("%.2f"%d,"x %.3f y %.3f z %.3f"%(p.x,p.z,-p.y)) for d,p in r[:4]])
