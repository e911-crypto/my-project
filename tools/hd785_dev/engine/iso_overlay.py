"""Наложение модели на изометрию каталога (точная изометрия, оси модуля двигателя):
python3 iso_overlay.py <blend> <рисунок.png> <out.png> <k пкс/мм> <x,y,z мм> <u,v пкс> <u0,v0,u1,v1> [увеличение] [регулярное выражение имён]
Точка (x, y, z) модели стоит в пикселе (u, v): +x → (+0,866k; −0,5k), +z → (+0,866k; +0,5k), +y → (0; −k). Линии рисунка — красным поверх глиняной модели."""
import re
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image

f, fig, out = sys.argv[1:4]; k = float(sys.argv[4]); P0 = [float(v) for v in sys.argv[5].split(",")]; uv = [float(v) for v in sys.argv[6].split(",")]
box = [int(v) for v in sys.argv[7].split(",")]; Z = float(sys.argv[8]) if len(sys.argv) > 8 else 2.0; rx = re.compile(sys.argv[9]) if len(sys.argv) > 9 else None
bpy.ops.wm.open_mainfile(filepath=f); sc = bpy.context.scene
q = 2 ** -0.5; r = Vector((q, -q, 0)); u = Vector((6 ** -0.5, 6 ** -0.5, (2 / 3) ** 0.5)); b = r.cross(u); S = k / (2 / 3) ** 0.5 * 1e3        # пкс на метр
m = bpy.data.materials.new("clay"); m.use_nodes = True; n = m.node_tree.nodes["Principled BSDF"]; n.inputs["Base Color"].default_value = (.66, .68, .71, 1); n.inputs["Roughness"].default_value = .6
for o in sc.objects:
    if o.type != "MESH": continue
    if rx and not rx.search(o.name): o.hide_render = True; continue
    o.data.materials.clear(); o.data.materials.append(m)
p0 = Vector((P0[0], -P0[2], P0[1])) / 1e3; W, H = box[2] - box[0], box[3] - box[1]
c = p0 + r * (((box[0] + box[2]) / 2 - uv[0]) / S) - u * (((box[1] + box[3]) / 2 - uv[1]) / S) + b * 6
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.clip_end = 20; cam.sensor_fit = "HORIZONTAL"; cam.ortho_scale = W / S; co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
M = Matrix((r, u, b)).transposed().to_4x4(); M.translation = c; co.matrix_world = M
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .8
s = bpy.data.lights.new("s", "SUN"); s.energy = 2.6; s.angle = .05; so = bpy.data.objects.new("s", s); so.rotation_euler = (-b * 0.7 + r * 0.55 - u * 0.75).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(so)
sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = int(W * Z), int(H * Z); sc.render.filepath = out; bpy.ops.render.render(write_still=True)
A = np.array(Image.open(out).convert("RGB")); L = np.array(Image.open(fig).convert("L").crop(box).resize((A.shape[1], A.shape[0]), Image.LANCZOS)) < 140
A[L] = (225, 20, 20); Image.fromarray(A).save(out)
