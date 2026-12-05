import bpy, sys, math
from mathutils import Vector
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
blend, tag, hide = sys.argv[sys.argv.index("--")+1:][:3]
bpy.ops.wm.open_mainfile(filepath=S + blend)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = 900; sc.render.resolution_y = 900
sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'TEXTURE'
for o in bpy.data.objects:
    if hide == "1" and o.name.startswith("Hair"): o.hide_render = True
cam = bpy.data.objects.new("cam2", bpy.data.cameras.new("cam2")); sc.collection.objects.link(cam)
sc.camera = cam; cam.data.lens = 85
c = Vector((0.0, -0.01, -0.07))
for name, ang in {"side": 90, "tq": 45, "tq2": -45, "low": 20}.items():
    a = math.radians(ang); D = 0.95
    dz = -0.25 if name == "low" else 0.0
    cam.location = Vector((c.x + D * math.sin(a), c.y - D * math.cos(a), c.z + dz))
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = S + "side_%s_%s.png" % (tag, name); bpy.ops.render.render(write_still=True)
print("done")
