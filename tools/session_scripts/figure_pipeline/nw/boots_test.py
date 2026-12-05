import bpy, sys, math, numpy as np
from mathutils import Vector
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
sys.path.insert(0, S + "nw"); import boots
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
me = boots.build_object(bpy, [(0.10, 0.115, 0.07, -0.225), (-0.10, -0.115, 0.07, -0.225)])
import bmesh
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
o = bpy.data.objects.new("shoes", me); sc.collection.objects.link(o)
print("verts", len(me.vertices), "faces", len(me.polygons))
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0)); pl = bpy.context.active_object
m = bpy.data.materials.new("fl"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.5, 0.5, 0.5, 1); pl.data.materials.append(m)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24; sc.cycles.use_denoising = True
sc.render.resolution_x = 760; sc.render.resolution_y = 560; sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.6, 0.6, 0.61, 1); bg.inputs[1].default_value = 0.85
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 1.6; sun.data.angle = math.radians(12)
sun.rotation_euler = (Vector((0.45, -0.7, 0.55))).to_track_quat('Z', 'Y').to_euler()
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70; cam.data.clip_start = 0.01
for nm, d in (("tq", (0.75, -1.0, 0.45)), ("side", (1, -0.05, 0.12)), ("front", (0.1, -1, 0.35)), ("under", (0.5, -0.7, -0.6)), ("top", (0.2, -0.35, 1))):
    if nm == "under": pl.hide_render = True
    c = Vector((0.03 if nm != "side" else 0.10, -0.08, 0.08)); d = Vector(d).normalized(); cam.location = c + d * (0.95 if nm != "side" else 0.8)
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = S + "nw/bt_%s.png" % nm; bpy.ops.render.render(write_still=True)
print("BT_OK")
