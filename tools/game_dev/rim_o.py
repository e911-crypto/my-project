import sys; sys.path.insert(0,'/home/user/my-project/tools/blender')
import bpy, numpy as np, hd785_wheel as W
bpy.ops.wm.read_factory_settings(use_empty=True)
class MM(dict):
    def __missing__(s,k): s[k]=bpy.data.materials.new(k); return s[k]
M=MM(); W._tire=lambda *a,**k:None
for kind in ("front","rear","inner"):
    c=bpy.data.collections.new(kind); bpy.context.scene.collection.children.link(c); W.build_wheel(c,kind,M,W.R_TIRE,W.W_TIRE)
    for o in c.objects:
        if o.type!='MESH' or not len(o.data.vertices): print(kind,o.name,o.type); continue
        v=np.array([(o.matrix_world@x.co)[:] for x in o.data.vertices]); r=np.hypot(v[:,1],v[:,2]); print(kind,o.name[:40],[m.name for m in o.data.materials],len(o.data.polygons),'r %.3f…%.3f x %.3f…%.3f'%(r.min(),r.max(),v[:,0].min(),v[:,0].max()))
