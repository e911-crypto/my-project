# front_only.py <сцена> <выход> <deck.blend> <rails.blend>: передок без тяжёлых узлов, с новой палубой
import bpy,sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.preferences.filepaths.save_version=0
K={'front_support','stairway','guards','cowl','exterior','cab','cab_step','wheel_front','greasepump','wheels','wheel_outer','wheel_inner','rear_panel','exhaust','body_exhaust','guards'}
bpy.data.batch_remove([o for o in bpy.data.objects if o.type=='MESH' and not (any(c.name in K for c in o.users_collection) or o.name.startswith('frame_weldment'))])
for f in sys.argv[3:]:
    with bpy.data.libraries.load(f) as (s,d): d.objects=list(s.objects)
    for o in d.objects:
        if o: bpy.context.scene.collection.objects.link(o)
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2]); print('деталей',len(bpy.data.objects))
