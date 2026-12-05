import bpy, math, sys
from mathutils import Vector
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
blend = sys.argv[sys.argv.index("--") + 1]; tag = sys.argv[sys.argv.index("--") + 2]
bpy.ops.wm.open_mainfile(filepath=S + blend)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = 900; sc.render.resolution_y = 900
sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
sc.display.shading.show_shadows = True
face = bpy.data.objects["face"]
for o in bpy.data.objects:
    if o.type == 'MESH' and o.data.shape_keys:
        for kb in o.data.shape_keys.key_blocks: kb.value = 0.0
for o in bpy.data.objects:                                   # на крупных планах прячем волосы и воротник
    if o.name.startswith("Hair") or o.name == "Collar": o.hide_render = True
mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
for v in face.bound_box:
    w = face.matrix_world @ Vector(v); mn = Vector(min(a,b) for a,b in zip(mn,w)); mx = Vector(max(a,b) for a,b in zip(mx,w))
c = Vector(((mn.x+mx.x)/2, (mn.y+mx.y)/2, (mn.z+mx.z)/2 - 0.02))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
sc.camera = cam; cam.data.lens = 110
D = 0.62
for name, ang in {"front": 0, "p45": 45, "profile": 90}.items():
    a = math.radians(ang)
    cam.location = Vector((c.x + D * math.sin(a), c.y - D * math.cos(a), c.z))
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = S + "nosegeo_%s_%s.png" % (tag, name); bpy.ops.render.render(write_still=True)
print("done", tag)
