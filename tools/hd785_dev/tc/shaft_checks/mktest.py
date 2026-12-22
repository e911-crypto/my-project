import bpy
bpy.ops.wm.open_mainfile(filepath='stand0.blend')
c=bpy.data.collections['none']; c.name='power_tx'
f=[o for o in bpy.data.objects if o.name.startswith('frame_weldment')]; print(f,[k.name for k in f[0].users_collection])
for o in f:
    for k in list(o.users_collection): k.objects.unlink(o)
    bpy.data.collections['chassis'].objects.link(o)
for k in bpy.data.collections: print(k.name,len(k.objects))
print([o.name for o in bpy.data.collections['chassis'].objects if 'F3500-011002' not in o.name])
bpy.ops.wm.save_as_mainfile(filepath='test_show.blend')
