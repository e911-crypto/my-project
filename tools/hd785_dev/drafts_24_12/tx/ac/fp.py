import bpy,os
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import mlib; M=mlib.std_mats()
import hd785_ext_lib as X; X.mats(M)
import hd785_stairway as ST
R=os.environ["R"]
with bpy.data.libraries.load(R+"/frame_b16/frame_v3.blend") as (a,b): b.objects=["frame_v3"]
F=b.objects[0]; bpy.context.scene.collection.objects.link(F); bpy.context.view_layer.update()
T=BVHTree.FromPolygons([F.matrix_world@v.co for v in F.data.vertices],[tuple(p.vertices) for p in F.data.polygons])
c=bpy.data.collections.new("t"); bpy.context.scene.collection.children.link(c)
o=ST.frame_pads(c,M)[0]; bpy.context.view_layer.update()
def ins(p):
    k=0
    for d in ((.3,.5,.81),(-.7,.2,.68),(.1,-.9,.42),(.62,.64,-.45),(-.2,-.33,-.92)):
        d=Vector(d).normalized(); n=0;q=p.copy()
        while 1:
            h=T.ray_cast(q,d)
            if h[0] is None: break
            n+=1;q=h[0]+d*1e-6
        k+=n%2
    return k>=4
r=[]
for v in o.data.vertices:
    p=o.matrix_world@v.co; h=T.find_nearest(p,.02)
    if h[0] is not None and h[3]>4e-4 and ins(p): r.append((round(h[3]*1000,2),round(p.x,4),round(p.z,4),round(-p.y,4),round(ST.zC(p.z)-(-p.y),4)*1000, [round(t,2) for t in h[1]]))
print("ПЛ вершин",len(o.data.vertices),"внутри",len(r))
for q in sorted(r,reverse=True): print("ПЛ",q)
