"""Просмотр GLB: gv.py <glb> <выход> [имя-фильтр|-] вид… ; вид = x,y,z:tx,ty,tz:fov в осях Blender (Z вверх) либо «auto»"""
import bpy, sys, math, re
from mathutils import Vector
a = sys.argv[1:]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
sc = bpy.context.scene; ob = [o for o in sc.objects if o.type == "MESH"]
if a[2] != "-":
    for o in ob:
        if not re.search(a[2], o.name): o.hide_render = True
    ob = [o for o in ob if not o.hide_render]
import os
if os.environ.get("BOX"):
    B = list(map(float, os.environ["BOX"].split(",")))
    for o in ob:
        q = sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8
        if not all(B[i] <= q[i] <= B[i + 3] for i in range(3)): o.hide_render = True
    ob = [o for o in ob if not o.hide_render]
mn = Vector((1e9,) * 3); mx = -mn
for o in ob:
    for c in o.bound_box:
        p = o.matrix_world @ Vector(c); mn = Vector(map(min, mn, p)); mx = Vector(map(max, mx, p))
print("ГАБАРИТ", [round(v, 2) for v in mn], [round(v, 2) for v in mx])
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.75, .82, .9, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .9
s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 3.0; s.data.angle = .03; s.rotation_euler = (.8, .15, .6); sc.collection.objects.link(s)
c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera = c
sc.render.engine = "CYCLES"; sc.cycles.samples = 12; sc.cycles.use_denoising = False; sc.render.resolution_x = 960; sc.render.resolution_y = 540; sc.view_settings.view_transform = "Standard"; sc.render.threads_mode = "FIXED"; sc.render.threads = 2; c.data.clip_end = 5000; c.data.clip_start = .02
V = a[3:]
if V == ["auto"]:
    m = (mn + mx) / 2; R = (mx - mn).length
    V = ["%f,%f,%f:%f,%f,%f:40" % (*(m + Vector(d) * R * 1.05), *m) for d in ((.55, -.75, .45), (-.55, .75, .45), (0, -.001, 1.2), (1.1, 0, .1))]
for i, v in enumerate(V):
    p, t, f = v.split(":"); p = Vector(map(float, p.split(","))); t = Vector(map(float, t.split(","))); c.location = p; c.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler(); c.data.angle = math.radians(float(f)); sc.render.filepath = "%s_%d.png" % (a[1], i); bpy.ops.render.render(write_still=True)
