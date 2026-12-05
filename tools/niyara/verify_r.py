"""Сверка: кадры модели из тех же ракурсов, что и изображения (ортографическая камера по матрице поворота каждого изображения),
плюс анфас без текстуры (только форма). python verify_r.py -- model.blend outdir"""
import bpy, sys, os, numpy as np
from mathutils import Matrix, Vector
S = "/tmp/claude-0/s/704453742176/scratchpad/"
a = sys.argv[sys.argv.index("--") + 1:]; os.makedirs(a[1], exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=a[0])
G = np.load(S + "nw/views_G.npy")
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = True
w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w; w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.6, 0.6, 0.6, 1); w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.3
sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x = 1024; sc.render.resolution_y = 1024
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = 0.40
o = bpy.data.objects["cm_reom"]; co = np.array([v.co[:] for v in o.data.vertices])
ctr = Vector((0.0, 0.05, 1.70))
for nm_, loc_, e_, sz_ in (("softkey", (-0.5, -2.2, 2.5), 34, 2.2), ("fill", (1.6, -1.6, 1.7), 12, 2.0)):
    l_ = bpy.data.lights.new(nm_, 'AREA'); l_.energy = e_; l_.size = sz_; lo_ = bpy.data.objects.new(nm_, l_); sc.collection.objects.link(lo_); lo_.location = loc_
    lo_.rotation_euler = (Vector((0, 0, 1.7)) - Vector(loc_)).to_track_quat('-Z', 'Y').to_euler()
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.75; sc.cycles.samples = 64
tb = lambda v: Vector((v[0], -v[2], v[1]))                 # оси лица (x, вверх, к зрителю) → оси Blender
for i in range(4):
    X, Y, Z = tb(G[i][0]), tb(G[i][1]), tb(G[i][2])
    M = Matrix((X, Y, Z)).transposed().to_4x4(); M.translation = ctr + Z * 1.0; cam.matrix_world = M
    sc.render.filepath = os.path.join(a[1], "v%d" % i, "front.png"); bpy.ops.render.render(write_still=True)
    np.save(os.path.join(a[1], "v%d_cam.npy" % i), np.array([list(ctr), list(X), list(Y), list(Z)]))
m = bpy.data.materials.new("plain"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.62, 0.42, 0.34, 1); m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.6
for k in range(3, 7): o.data.materials[k] = m
for h in bpy.data.objects:
    if h is not o and h.type in ("MESH", "CURVE", "CURVES"): h.hide_render = True
cam.matrix_world = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))).to_4x4(); cam.location = (0, -1.0, 1.70); cam.data.ortho_scale = 0.34
import math; cam.rotation_euler = (math.pi / 2, 0, 0)
sc.render.filepath = os.path.join(a[1], "plain", "front.png"); bpy.ops.render.render(write_still=True)
