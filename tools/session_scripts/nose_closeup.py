import bpy, sys, math
from mathutils import Vector
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
blend = sys.argv[sys.argv.index("--") + 1]; tag = sys.argv[sys.argv.index("--") + 2]
bpy.ops.wm.open_mainfile(filepath=S + blend)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = 1000; sc.render.resolution_y = 1000
sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'TEXTURE'
for o in bpy.data.objects:
    if o.type == 'MESH' and o.data.shape_keys:
        for kb in o.data.shape_keys.key_blocks: kb.value = 0.0
    if o.name.startswith("Hair") or o.name == "Collar": o.hide_render = True
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
sc.camera = cam; cam.data.lens = 150
c = Vector((0.0, -0.1, -0.025))                 # нос
for name, ang in {"front": 0, "p45": 45}.items():
    a = math.radians(ang); D = 0.55
    cam.location = Vector((c.x + D * math.sin(a), c.y - D * math.cos(a), c.z))
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = S + "nclose_%s_%s.png" % (tag, name); bpy.ops.render.render(write_still=True)
print("done", tag)
