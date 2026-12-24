import bpy,sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); K={'chassis','front_support','front_brakes_L','front_brakes_R','wheels'}
bpy.data.batch_remove([o for o in bpy.data.objects if o.type=='MESH' and o.users_collection[0].name not in K]); bpy.data.batch_remove([m for m in bpy.data.meshes if not m.users])
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2]); print('ОСТАЛОСЬ',len(bpy.data.objects))
