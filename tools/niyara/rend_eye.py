"""Крупный план глаз: python rend_eye.py -- src.blend out.png"""
import bpy, sys, os
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get("SPP", 48)); sc.cycles.device = 'CPU'; sc.cycles.use_denoising = True
w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w; w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.6, 0.6, 0.6, 1); w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x = 1400; sc.render.resolution_y = 520
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = float(os.environ.get("OS", 0.15))
cam.location = (0, -1.0, 1.713); cam.rotation_euler = (1.5707963, 0, 0)
l = bpy.data.lights.new("k", 'AREA'); l.energy = 40; l.size = 1.2; lo = bpy.data.objects.new("k", l); sc.collection.objects.link(lo); lo.location = (-0.6, -1.6, 2.3); lo.rotation_euler = (Vector((0, 0, 1.7)) - Vector(lo.location)).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = a[1]; bpy.ops.render.render(write_still=True)
