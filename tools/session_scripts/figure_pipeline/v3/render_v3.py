import bpy, os, math
from mathutils import Vector
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/v3/"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=S + "head_a3.glb")
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x = 1200; sc.render.resolution_y = 1500
sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for o in meshes:
    if o.data.shape_keys:
        for kb in o.data.shape_keys.key_blocks: kb.value = 0.0
mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
for o in meshes:
    for v in o.bound_box:
        w = o.matrix_world @ Vector(v); mn = Vector(min(a, b) for a, b in zip(mn, w)); mx = Vector(max(a, b) for a, b in zip(mx, w))
c = (mn + mx) / 2; size = max(mx - mn)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
sc.camera = cam; cam.data.lens = 70
for name, ang in {"front": 0, "left": 90, "right": -90, "threequarter": 45}.items():
    a = math.radians(ang); d = size * 2.6
    cam.location = Vector((c.x + d * math.sin(a), c.y - d * math.cos(a), c.z + size * 0.12))
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = S + "v3_%s.png" % name
    bpy.ops.render.render(write_still=True)
    print("rendered", name)
