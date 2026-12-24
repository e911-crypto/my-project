import bpy,os,sys
import hd785_strut as ST, hd785_susp_front as F
F.reset(); coll=F.collection('chassis'); M=F.std_mats(); K=ST.Kit(); ST.sensor_parts(K); ST._MESH['kit']=K.L
for side in ('R','L'): ST.fig_strut(coll,M,side)
bpy.context.view_layer.update(); keep=('F4400-029008','F4400-029021','F4400-029027')
for o in list(coll.objects):
    if not any(k in o.name for k in keep): bpy.data.objects.remove(o)
for o in coll.objects: print(o.name,round(o.get('mass',0),4))
bpy.ops.wm.save_as_mainfile(filepath=os.environ['R']+'/tx/clip/unit.blend')
