"""Кадр модели из камеры изображения (вид 0..3) при мягком студийном свете: python shot.py -- model.blend out.png вид [spp]"""
import bpy, sys, os, numpy as np
from mathutils import Matrix, Vector
S = "/tmp/claude-0/s/704453742176/scratchpad/"
a = sys.argv[sys.argv.index("--") + 1:]; vi = int(a[2]); spp = int(a[3]) if len(a) > 3 else 48
bpy.ops.wm.open_mainfile(filepath=a[0])
if "hair_t" in bpy.data.objects:                          # анфасы (наклон головы вперёд) — причёска со свесом; поворот — ровная
    bpy.data.objects["hair_t"].hide_render = vi == 3; bpy.data.objects["hair"].hide_render = vi != 3
G = np.load(S + "nw/views_G.npy")[vi]
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = spp; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x = 1024; sc.render.resolution_y = 1024
w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w; w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.66, 0.65, 0.65, 1); w.node_tree.nodes["Background"].inputs["Strength"].default_value = float(os.environ.get("WORLD", 0.70))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = 0.40
tb = lambda v: Vector((v[0], -v[2], v[1])); ctr = Vector((0.0, 0.05, 1.70)); X, Y, Z = tb(G[0]), tb(G[1]), tb(G[2])
M = Matrix((X, Y, Z)).transposed().to_4x4(); M.translation = ctr + Z * 1.0; cam.matrix_world = M
# мягкий фронтальный свет, как на изображении: большой источник спереди-сверху и заполняющий снизу-сбоку
for nm, off, e, sz in (("key", Z * 2.2 + Y * 0.9 - X * 0.3, float(os.environ.get("KEY", 15)), 3.0), ("fill", Z * 2.0 - Y * 0.6 + X * 1.2, float(os.environ.get("FILL", 5)), 2.5)):
    l = bpy.data.lights.new(nm, 'AREA'); l.energy = e; l.size = sz; lo = bpy.data.objects.new(nm, l); sc.collection.objects.link(lo); lo.location = ctr + off
    lo.rotation_euler = (ctr - lo.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = a[1]; bpy.ops.render.render(write_still=True)
