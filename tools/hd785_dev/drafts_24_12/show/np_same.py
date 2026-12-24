import sys,bpy,bmesh,numpy as np
from mathutils import Vector
import hd785_cabin_base as CB, hd785_nameplate as NP
def dump(objs): 
    r={}
    for o in objs:
        a=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',a); a=a.reshape(-1,3)@np.array(o.matrix_world.to_3x3()).T+np.array(o.matrix_world.translation)
        r.setdefault(o.name.split('.')[0],[]).append((a,len(o.data.polygons)))
    return r
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update()
old=dump([o for o in bpy.data.objects if o.name.startswith('nameplate') or o.name.startswith('screw@04418-13060')])
src=open('/home/user/my-project/tools/blender/hd785_front_support.py',encoding='utf8').read(); i=src.index('def nameplate('); print(src[i:i+900])
for n,v in old.items(): print(n,[(len(a),p,a.min(0).round(4).tolist(),a.max(0).round(4).tolist()) for a,p in v][:2],len(v))
