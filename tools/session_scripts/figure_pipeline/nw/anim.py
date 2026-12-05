"""Кадры анимации: моргание, взгляд в стороны, открытый рот (ключи формы + поворот глазных яблок)."""
import bpy, sys, math
from mathutils import Vector
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + "nw/figure_new.blend")
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 40; sc.cycles.use_denoising = True
sc.cycles.transparent_max_bounces = 24; sc.cycles.max_bounces = 8
sc.render.resolution_x = 640; sc.render.resolution_y = 520
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.60, 0.60, 0.61, 1); bg.inputs[1].default_value = 0.85
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 1.6; sun.data.angle = math.radians(12); sun.rotation_euler = (Vector((0.45, -0.7, 0.55))).to_track_quat('Z', 'Y').to_euler()
cam = bpy.data.objects.new("rcam", bpy.data.cameras.new("rcam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85
c = Vector((0, -0.11, 1.705)); cam.location = c + Vector((0, -0.62, 0)); cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
def key(obj, name, v):
    o = bpy.data.objects.get(obj)
    if o and o.data.shape_keys and name in o.data.shape_keys.key_blocks: o.data.shape_keys.key_blocks[name].value = v
def pose(blink=0.0, mouth=0.0, yaw=0.0, pitch=0.0):
    for o in ("face", "lashes", "decal_L", "decal_R"): key(o, "blink", blink)
    for o in ("face", "teeth", "mh_body"): key(o, "mouth_open", mouth)
    for o in ("eye_L", "eye_R"): bpy.data.objects[o].rotation_euler = (math.radians(pitch), 0, math.radians(yaw))
FR = [("a_rest", {}), ("b_blink", {"blink": 1.0}), ("c_left", {"yaw": 22}), ("d_right", {"yaw": -22}), ("e_mouth", {"mouth": 1.0}), ("f_talk", {"mouth": 0.5, "blink": 0.35, "yaw": 10})]
for nm, kw in FR:
    pose(**kw); sc.render.filepath = S + "nw/an_%s.png" % nm; bpy.ops.render.render(write_still=True)
print("anim frames done")
