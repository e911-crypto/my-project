import bpy,os,sys
import hd785_strut as ST, hd785_susp_front as F
F.reset(); coll=F.collection('chassis'); M=F.std_mats(); K=ST.Kit(); ST.sensor_parts(K); ST._MESH['kit']=K.L
print('кабель, мм: R %.0f, L %.0f'%(ST.LEN['R'],ST.LEN['L']))
for side in ('R','L'): ST.fig_strut(coll,M,side)
bpy.context.view_layer.update(); keep=('F4400-029008','F4400-029021','F4400-029027')
for o in list(coll.objects):
    if not any(k in o.name for k in keep): bpy.data.objects.remove(o)
from mathutils import Vector
for o in coll.objects:
    P=[o.matrix_world@Vector(c) for c in o.bound_box]; q=[(min(f(p) for p in P),max(f(p) for p in P)) for f in (lambda p:p.x,lambda p:p.z,lambda p:-p.y)]
    print(o.name,round(o.get('mass',0),4),' '.join('%.3f…%.3f'%a for a in q))
bpy.ops.wm.save_as_mainfile(filepath=os.environ['R']+'/v22/strut.blend')
