import bpy,sys
import numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update()
def w(o):
    v=np.array([o.matrix_world@x.co for x in o.data.vertices]); return v
print('деталей',len(bpy.data.objects))
for o in bpy.data.objects:
    if o.name.startswith(('damper_shaft@561-01-71140','bearing')) and 'B0000-015002' in o.name:
        v=w(o); print(o.name,len(v),v.min(0).round(4),v.max(0).round(4),o.data.materials[0].name if o.data.materials else None)
