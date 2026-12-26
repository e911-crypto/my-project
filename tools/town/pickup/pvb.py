"""Вид готовой сцены: pvb.py <сцена.blend|glb> <out.png> "ex,ey,ez,tx,ty,tz,fov" [w h spp] — оси игры (x влево, y вверх, z вперёд)"""
import bpy, sys, math; from mathutils import Vector
f, out, v = sys.argv[1:4]; W, H, N = (int(q) for q in (sys.argv[4:7] or (1600, 900, 24))); G = lambda x, y, z: Vector((x, -z, y))
if f.endswith(".blend"): bpy.ops.wm.open_mainfile(filepath=f)
else: bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f)
s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.samples = N; s.cycles.use_denoising = False; s.view_settings.view_transform = "Standard"; s.view_settings.exposure = .3; s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = W, H, 100
w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = (.82, .88, 1, 1); b.inputs[1].default_value = .9
l = bpy.data.lights.new("s", "SUN"); l.energy = 3.2; l.angle = .12; o = bpy.data.objects.new("s", l); s.collection.objects.link(o); o.rotation_euler = (math.radians(48), 0, math.radians(35))
for o in s.collection.all_objects: o.hide_render = False
for i, q in enumerate(v.split(";")):
    q = [float(x) for x in q.split(",")]; c = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", c); s.collection.objects.link(co); s.camera = co; c.angle = math.radians(q[6]); c.clip_start = .02; co.location = G(*q[:3]); co.rotation_euler = (G(*q[3:6]) - co.location).to_track_quat("-Z", "Y").to_euler(); s.render.filepath = out.replace(".png", "_%d.png" % i); bpy.ops.render.render(write_still=True)
