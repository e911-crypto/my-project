import bpy, sys, math
from mathutils import Vector
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
a = sys.argv[sys.argv.index("--")+1:]; blend, tag = a[0], a[1]
cx, cy, cz, D = (float(a[2]), float(a[3]), float(a[4]), float(a[5])) if len(a) > 5 else (0.0, -0.02, -0.02, 0.9)
views = a[6].split(",") if len(a) > 6 else ["front", "tq", "side"]
bpy.ops.wm.open_mainfile(filepath=S + blend)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = 900; sc.render.resolution_y = 1100
sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'TEXTURE'
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.render.film_transparent = False
w = bpy.data.worlds.new("w") if not sc.world else sc.world; sc.world = w; w.color = (0.55, 0.57, 0.60)
cam = bpy.data.objects.new("rcam", bpy.data.cameras.new("rcam")); sc.collection.objects.link(cam)
sc.camera = cam; cam.data.lens = 85
c = Vector((cx, cy, cz))
ang = {"front": 0, "tq": 40, "tq2": -40, "side": 90, "back": 180}
for name in views:
    t = math.radians(ang[name])
    cam.location = Vector((c.x + D * math.sin(t), c.y - D * math.cos(t), c.z))
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = S + "nw/r_%s_%s.png" % (tag, name); bpy.ops.render.render(write_still=True)
print("rendered", tag)
