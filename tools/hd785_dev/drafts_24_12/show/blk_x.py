import bpy, sys, numpy as np, time
t=time.time(); src,out=sys.argv[1:3]
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(src,link=False) as (a,b): b.collections=[c for c in a.collections if c=='blk']
c=bpy.data.collections['blk']; bpy.context.scene.collection.children.link(c); bpy.context.view_layer.update()
print('blk',len(c.all_objects),round(time.time()-t,1))
bpy.ops.wm.save_as_mainfile(filepath=out,compress=False); print('saved',round(time.time()-t,1))
import hd785_engine_pose as EP
for o in c.all_objects:
    if any(k in o.name for k in ('6219-11-4310','6219-21-3110','6219-21-3210')):
        V=np.array([o.matrix_world@v.co for v in o.data.vertices]); a,b=V.min(0),V.max(0); print(o.name,'x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f'%(a[0],b[0],a[2],b[2],-b[1],-a[1]),len(V))
