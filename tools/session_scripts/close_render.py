import bpy, os, math
from mathutils import Vector
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + "figure_head_final_v5.blend")
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = 1000; sc.render.resolution_y = 1000
sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'TEXTURE'
face = bpy.data.objects["face"]
for o in bpy.data.objects:
    if o.type == 'MESH' and o.data.shape_keys:
        for kb in o.data.shape_keys.key_blocks: kb.value = 0.0
# центр — нос; камера ближе
nose_c = Vector((0.0, -0.0, 0.0))
cam = bpy.data.objects.new("cam_close", bpy.data.cameras.new("cam_close")); sc.collection.objects.link(cam)
sc.camera = cam; cam.data.lens = 85
import mathutils
mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
for v in face.bound_box:
    w = face.matrix_world @ Vector(v); mn = Vector(min(a,b) for a,b in zip(mn,w)); mx = Vector(max(a,b) for a,b in zip(mx,w))
c = Vector(((mn.x+mx.x)/2, (mn.y+mx.y)/2, (mn.z+mx.z)/2 - 0.012))
cam.location = Vector((c.x, c.y - 0.45, c.z))
cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = S + "close_v5.png"
bpy.ops.render.render(write_still=True); print("rendered close")
