import bpy, os, math
from mathutils import Vector
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad"
bpy.ops.wm.open_mainfile(filepath=os.path.join(S, "np/figure_head_nosesym_tex.blend"))
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x = 1200; sc.render.resolution_y = 1500
sc.render.image_settings.file_format = 'PNG'
sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'TEXTURE'
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for o in meshes:
    if o.data.shape_keys:
        for kb in o.data.shape_keys.key_blocks: kb.value = 0.0          # нейтральное лицо: рот и веки в покое
mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
for o in meshes:
    for v in o.bound_box:
        w = o.matrix_world @ Vector(v); mn = Vector(min(a, b) for a, b in zip(mn, w)); mx = Vector(max(a, b) for a, b in zip(mx, w))
c = (mn + mx) / 2; size = max(mx - mn)
cam = bpy.data.objects.get("hi_cam") or bpy.data.objects.new("hi_cam", bpy.data.cameras.new("hi_cam"))
if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
sc.camera = cam; cam.data.lens = 70
names = {"front": 0, "left": 90, "right": -90, "threequarter": 45}
for name, ang in names.items():
    a = math.radians(ang)
    d = size * 2.6
    # камера перед лицом: лицо смотрит в −Y (Blender), камера на −Y
    cam.location = Vector((c.x + d * math.sin(a), c.y - d * math.cos(a), c.z + size * 0.12))
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(S, "sym_full_%s.png" % name)
    bpy.ops.render.render(write_still=True)
    print("rendered", name, os.path.getsize(sc.render.filepath))
