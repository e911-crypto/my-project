"""Проверочный рендер: python rend.py -- src.blend out.png [head|full] [углы…]"""
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; src, out, mode = a[0], a[1], a[2]; angs = [float(x) for x in a[3:]] or [0, 40, 90]
bpy.ops.wm.open_mainfile(filepath=src)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = int(__import__("os").environ.get("SPP", 48)); sc.cycles.device = 'CPU'; sc.cycles.use_denoising = True
w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w; w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.62, 0.62, 0.62, 1); w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
sc.view_settings.view_transform = 'Standard'
if __import__("os").environ.get("THREADS"): sc.render.threads_mode = 'FIXED'; sc.render.threads = int(__import__("os").environ["THREADS"])
tgt = Vector((0, float(__import__("os").environ.get("TY", -0.05)), float(__import__("os").environ.get("TZ", 1.70)))) if mode == "head" else Vector((0, 0.05, float(__import__("os").environ.get("FZ", 1.02)))); dist = 1.15 if mode == "head" else float(__import__("os").environ.get("DIST", 5.6))
sc.render.resolution_x = 700 if mode == "head" else int(__import__("os").environ.get("RESX", 560)); sc.render.resolution_y = 800 if mode == "head" else int(__import__("os").environ.get("RESY", 1120))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = float(__import__("os").environ.get("HLENS", 85)) if mode == "head" else 70
for nm, loc, e, sz in (("k", (-1.6, -2.0, 2.6), 90, 0.7), ("f", (2.0, -1.6, 1.4), 12, 2.5), ("r", (1.6, 1.8, 1.8), 45, 0.8), ("r2", (-1.8, 1.6, 1.6), 35, 0.8)):
    l = bpy.data.lights.new(nm, 'AREA'); l.energy = e; l.size = sz; lo = bpy.data.objects.new(nm, l); sc.collection.objects.link(lo); lo.location = loc
    lo.rotation_euler = (tgt - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
if __import__("os").environ.get("FLOOR", "1") == "1" and mode != "head":      # пол: контактные тени под ступнями
    import numpy as _np; _zs = [min((o.matrix_world @ __import__('mathutils').Vector(c)).z for c in o.bound_box) for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render]; bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, (min(_zs) if _zs else 0) - 0.001)); fl = bpy.context.active_object; fm = bpy.data.materials.new("floor"); fm.use_nodes = True; fb = fm.node_tree.nodes["Principled BSDF"]
    fb.inputs["Base Color"].default_value = (0.50, 0.50, 0.50, 1); fb.inputs["Roughness"].default_value = 0.9; fl.data.materials.append(fm)
tiles = []
for i, ang in enumerate(angs):
    t = math.radians(ang); pos = tgt + Vector((math.sin(t) * dist, -math.cos(t) * dist, 0.0))
    cam.location = pos; cam.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler()
    fp = out + ".%d.png" % i; sc.render.filepath = fp; bpy.ops.render.render(write_still=True); tiles.append(fp)
from PIL import Image
ims = [Image.open(t).convert("RGB") for t in tiles]; sh = Image.new("RGB", (sum(i.width for i in ims), ims[0].height)); x = 0
for im in ims: sh.paste(im, (x, 0)); x += im.width
sh.save(out)
