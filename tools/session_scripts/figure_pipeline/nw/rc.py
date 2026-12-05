"""Рендер Cycles: лицо — как на фото (без пересвета), остальное освещено солнцем с той же стороны, что на снимке."""
import bpy, sys, math
from mathutils import Vector
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
a = sys.argv[sys.argv.index("--")+1:]; blend, tag = a[0], a[1]
cx, cy, cz, D = float(a[2]), float(a[3]), float(a[4]), float(a[5])
views = a[6].split(","); RX, RY = (int(a[7]), int(a[8])) if len(a) > 8 else (900, 1100); SPP = int(a[9]) if len(a) > 9 else 48
bpy.ops.wm.open_mainfile(filepath=S + blend)
import os as _os
for _n in [x for x in _os.environ.get("RC_HIDE", "").split(",") if x]:
    if _n in bpy.data.objects: bpy.data.objects[_n].hide_render = True
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.transparent_max_bounces = 24; sc.cycles.max_bounces = 8; sc.cycles.transmission_bounces = 8; sc.cycles.glossy_bounces = 6
sc.render.resolution_x = RX; sc.render.resolution_y = RY; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.60, 0.60, 0.61, 1); bg.inputs[1].default_value = 0.85
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 1.6; sun.data.angle = math.radians(12)
sun.rotation_euler = (Vector((0.45, -0.7, 0.55))).to_track_quat('Z', 'Y').to_euler()
cam = bpy.data.objects.new("rcam", bpy.data.cameras.new("rcam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85
cam.data.clip_start = 0.05; cam.data.clip_end = 50
c = Vector((cx, cy, cz)); ang = {"front": 0, "tq": 35, "tq2": -35, "side": 90, "side2": -90, "back": 180}
for name in views:
    az, el = {"top": (0, 89.9), "low": (0, -38), "lowtq": (35, -38), "high": (0, 40)}.get(name, (ang.get(name, 0), 0))
    t = math.radians(az); e = math.radians(el)
    cam.location = Vector((c.x + D * math.sin(t) * math.cos(e), c.y - D * math.cos(t) * math.cos(e), c.z + D * math.sin(e)))
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    if name == "top": cam.rotation_euler = (0, 0, 0)
    sc.render.filepath = S + "nw/r_%s_%s.png" % (tag, name)
    if name == "front" and "eye_L" in bpy.data.objects:
        import json
        from bpy_extras.object_utils import world_to_camera_view
        bpy.context.view_layer.update(); ep = {}
        for en in ("eye_L", "eye_R"):
            o_ = bpy.data.objects[en]; w_ = o_.matrix_world.translation.copy(); w_.y -= 0.0135 * o_.matrix_world.to_scale().x * 1.09
            q = world_to_camera_view(sc, cam, w_); ep[en] = [q.x * RX, (1 - q.y) * RY]
        json.dump(ep, open(S + "nw/r_%s_eyes.json" % tag, "w"))
    bpy.ops.render.render(write_still=True)
print("rendered", tag)
