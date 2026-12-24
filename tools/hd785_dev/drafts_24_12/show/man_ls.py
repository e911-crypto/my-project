import bpy,sys
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update()
import re
for o in bpy.data.objects:
    if o.type=='MESH' and re.search('6219-11-4310|6219-11-4320|engine_nameplate|6219-61-8550|6217-71-9331|intake_manifold',o.name):
        w=[o.matrix_world@Vector(c) for c in o.bound_box]; print(o.name,len(o.data.vertices),[(round(min(p[i] for p in w),3),round(max(p[i] for p in w),3)) for i in range(3)],[c.name for c in o.users_collection],o.data.users)
