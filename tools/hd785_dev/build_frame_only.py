import sys, os
sys.path.insert(0, '/home/user/my-project/tools/blender')
import bpy
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
import mlib
M = mlib.std_mats(); C = mlib.collection('frame')
import hd785_frame as HF
objs = HF.build_frame(C, M)
for o in bpy.data.objects: o.select_set(False)
for o in C.all_objects: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
bpy.ops.export_scene.gltf(filepath=os.path.join(out, 'frame.glb'), use_selection=True, export_apply=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'frame.blend'), copy=True)
print('FRAME OK', len(objs))
