# где жгут 75822 задевает опоры и раму — координаты (u, v, w) агрегата, мм; и свободное место вокруг
import bpy, os, re, numpy as np, bmesh, hd785_tx_mount as MN
from mathutils.bvhtree import BVHTree
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/mnt/tf.blend"); bpy.context.view_layer.update(); TI=MN.to_machine().inverted()
def tr(o):
    b=bmesh.new(); b.from_mesh(o.data); b.transform(TI@o.matrix_world); t=BVHTree.FromBMesh(b); c=np.array([f.calc_center_median() for f in b.faces])*1e3; p=np.array([v.co for v in b.verts])*1e3; b.free(); return t,c,p
O=[o for o in bpy.data.objects if o.type=="MESH"]; H=[o for o in O if "561-15-75822" in o.name and o.name.startswith("wiring")][0]; h=tr(H)
f=lambda p:"u %.1f…%.1f v %.1f…%.1f w %.1f…%.1f"%(p[:,0].min(),p[:,0].max(),p[:,2].min(),p[:,2].max(),-p[:,1].max(),-p[:,1].min())
for q in ("561-16-62131","01643-31645@F3810","01010-81690@F3810","561-46-82552"):
    for o in O:
        if q in o.name:
            t=tr(o); a=h[0].overlap(t[0])
            if a: i=sorted({x for x,_ in a}); j=sorted({y for _,y in a}); print(o.name,len(a),"| жгут",f(h[1][i]),"| деталь там",f(t[1][j]),"| вся",f(t[2]))
