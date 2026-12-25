import bpy,os,math,numpy as np
from mathutils import Vector,Matrix
R0=os.environ['R']; bpy.ops.wm.open_mainfile(filepath=R0+'/v23/upc.blend'); bpy.context.preferences.filepaths.save_version=0
ang=48.0+math.degrees(math.atan2(3.88-2.60,1.00+5.29)); PIV=Vector((0,2.64,2.88)); R=Matrix.Translation(PIV)@Matrix.Rotation(math.radians(-ang),4,'X')@Matrix.Translation(-PIV)
L=[o for o in bpy.data.objects if 'U0100-044001' in o.name]
for o in L: o.matrix_world=R@o.matrix_world
bpy.context.view_layer.update(); print('надписей',len(L)); bb=[]
for o in bpy.data.objects:
    if o.type!='MESH' or o.hide_render: continue
    b=np.array([(o.matrix_world@Vector(c))[:] for c in o.bound_box]); lo,hi=b.min(0),b.max(0)
    if (hi>=(-9,.75,4.0)).all() and (lo<=(9,1.5,4.65)).all() and hi[1]<2.2 and o.users_collection[0].name in('body','exterior','rear_panel','power_tx'): print(o.name[:70],o.users_collection[0].name,lo.round(2),hi.round(2))
bpy.ops.wm.save_as_mainfile(filepath=R0+'/v23/upm.blend')
