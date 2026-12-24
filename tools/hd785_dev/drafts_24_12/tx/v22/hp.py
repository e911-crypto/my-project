import bpy,os,sys
bpy.ops.wm.read_factory_settings(use_empty=True)
from mlib import collection, std_mats
import hd785_hyd_sh_filter as F
C=collection('hyd_sh_filter'); M=std_mats(); F.build(C,M); n=sum(1 for o in C.objects if not o.get('sub')); print('основных деталей',n,'всех',len(C.objects))
from mathutils import Vector
bpy.context.view_layer.update()
for o in C.objects:
    if any(k in o.name for k in ('bracket','plate','filter','hose')) and not o.get('sub'):
        P=[o.matrix_world@Vector(c) for c in o.bound_box]; print(o.name,' '.join('%.3f…%.3f'%(min(f(p) for p in P),max(f(p) for p in P)) for f in (lambda p:p.x,lambda p:p.z,lambda p:-p.y)))
bpy.ops.wm.save_as_mainfile(filepath=os.environ['R']+'/v22/hp.blend')
