"""Ортографический кадр головы анфас для разметки: python reom_front.py -- src.blend out.png"""
import bpy, sys
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = True
w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w; w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.6, 0.6, 0.6, 1); w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.6
sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x = 1024; sc.render.resolution_y = 1024
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = float(a[2]) if len(a) > 2 else 0.34; cam.location = (0, -1.0, 1.70); cam.rotation_euler = (1.5707963, 0, 0)
import math
if len(a) > 3 and float(a[3]) != 0:            # поворот головы вокруг вертикали через центр головы (сверка с ракурсом 3/4)
    t = math.radians(float(a[3])); cam.location = (-math.sin(t) * 1.0, 0.06 - math.cos(t) * 1.0, 1.70); cam.rotation_euler = (1.5707963, 0, -t)
if len(a) > 4 and a[4] == "plain":             # без текстуры изображения: однотонная кожа — разметка идёт только по форме
    m = bpy.data.materials.new("plain"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.62, 0.42, 0.34, 1); m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.6
    o = bpy.data.objects["cm_reom"]
    for i in range(3, 7): o.data.materials[i] = m
    for h in [x for x in bpy.data.objects if x.name != "cm_reom" and x.type in ("MESH", "CURVES", "CURVE")]: h.hide_render = True
sc.render.filepath = a[1]; bpy.ops.render.render(write_still=True)
