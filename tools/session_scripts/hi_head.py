import bpy, os
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="/home/user/my-project/game/assets/heads/head_a.glb")
for o in bpy.data.objects:
    if o.type == 'MESH' and o.data.shape_keys:
        for kb in o.data.shape_keys.key_blocks: kb.value = 0.0          # нейтральное лицо до запекания
dg = bpy.context.evaluated_depsgraph_get()
n = 0
for o in [x for x in bpy.data.objects if x.type == 'MESH']:
    m = o.modifiers.new("hi_sub", 'SUBSURF'); m.levels = 2; m.render_levels = 2
    ev = o.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    o.modifiers.remove(m)
    old = o.data; o.data = me; o.shape_key_clear() if False else None
    bpy.data.meshes.remove(old)
    o.shape_key_clear() if o.data.shape_keys else None
    n += 1
print("meshes:", n, "verts:", sum(len(o.data.vertices) for o in bpy.data.objects if o.type == 'MESH'))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(S, "figure_head_hi.blend"))
bpy.ops.export_scene.gltf(filepath=os.path.join(S, "figure_head_hi.glb"), export_format='GLB')
print("saved")
