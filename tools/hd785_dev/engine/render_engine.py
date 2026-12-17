"""Светлые виды двигателя из $OUT/eng.blend (Cycles CPU, белый фон). VIEWS — имя:азимут,возвышение,дистанция[,префикс цели].
Запуск: OUT=<папка> [SAMPLES=24] python3 render_engine.py"""
import bpy, os, math
from mathutils import Vector
OUT = os.environ.get("OUT", ".")
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, os.environ.get("BLEND", "eng.blend")))
scn = bpy.context.scene; scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = int(os.environ.get("SAMPLES", "24"))
scn.cycles.use_denoising = True; scn.cycles.max_bounces = 3
w = bpy.data.worlds.new("w"); scn.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.9
scn.view_settings.view_transform = 'Standard'; scn.render.film_transparent = False
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN')); sun.data.energy = 3.0; sun.data.angle = 0.3; sun.rotation_euler = (math.radians(50), 0, math.radians(35)); scn.collection.objects.link(sun)
ms = [o for o in scn.objects if o.type == 'MESH']
def center(pref=None):
    pts = [o.matrix_world @ Vector(c) for o in ms if (pref is None or o.name.startswith(pref)) for c in o.bound_box]
    lo = Vector((min(p[i] for p in pts) for i in range(3))); hi = Vector((max(p[i] for p in pts) for i in range(3)))
    return (lo + hi) / 2, (hi - lo).length
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); scn.collection.objects.link(cam); scn.camera = cam; cam.data.lens = 60; cam.data.clip_start = 0.01
VIEWS = os.environ.get("VIEWS", "iso_front:35,28,1.6;iso_rear:145,28,1.6;top:0,89,1.5;turbo_R:60,25,2.2,turbo_;turbo_top:0,89,2.0,turbo_").split(";")
scn.render.resolution_x, scn.render.resolution_y = 1500, 1100
for v in VIEWS:
    name, rest = v.split(":"); a = rest.split(","); az, el, k = math.radians(float(a[0])), math.radians(float(a[1])), float(a[2])
    c, d = center(a[3] if len(a) > 3 else None)
    cam.location = c + Vector((math.cos(el) * math.cos(az), -math.cos(el) * math.sin(az), math.sin(el))) * d * k
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scn.render.filepath = os.path.join(OUT, "r_%s.png" % name); bpy.ops.render.render(write_still=True); print("VIEW", name, flush=True)
