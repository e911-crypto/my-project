"""Маска линий на самой модели: рисует положение складок/борозд (кривые из узлов детализации) цветом поверх быстрого рендера той же камерой, чтобы сверить и поправить точечно.
python mask_preview.py -- in.blend out.png angle FZ DIST"""
import bpy, sys, os, math, numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from PIL import Image, ImageDraw
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; ang, FZ, DIST = float(a[2]), float(a[3]), float(a[4])
bpy.ops.wm.open_mainfile(filepath=S + a[0]); sc = bpy.context.scene; o = bpy.data.objects.get("cm_reom") or bpy.data.objects.get("body_hunter")
for nm in ("hair", "hair_t", "hair_strands"):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'SINGLE'; sc.display.shading.single_color = (0.85, 0.7, 0.62); sc.display.shading.show_cavity = bool(int(os.environ.get("CAV", "0")))
sc.render.resolution_x, sc.render.resolution_y = 600, 700; sc.render.filepath = S + "reom/_mp.png"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70
tgt = Vector((0, 0.05, FZ)); t = math.radians(ang); pos = tgt + Vector((math.sin(t) * DIST, -math.cos(t) * DIST, 0)); cam.location = pos; cam.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler(); bpy.context.view_layer.update()
bpy.ops.render.render(write_still=True); im = Image.open(S + "reom/_mp.png").convert("RGB"); dr = ImageDraw.Draw(im, "RGBA")
dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); inv = ev.matrix_world.inverted()
def surf(x, z):      # точка поверхности спины по (x, z): луч сзади
    h = ev.ray_cast(Vector((x, 1.0, z)), Vector((0, -1, 0)))
    return h[1] if h[0] else None
def px(p):
    c = world_to_camera_view(sc, cam, p); return (c.x * 600, (1 - c.y) * 700)
def curve(pts, col, w=3):
    P = [px(p) for p in pts if p is not None]
    if len(P) > 1: dr.line(P, fill=col, width=w)
import os
if os.environ.get("NOLINES"): im.save(S + a[1]); print("маска сохранена", a[1]); raise SystemExit
ax = np.linspace(0.012, 0.19, 60)
for sgn in (1, -1):
    fq = np.maximum(ax - 0.07, 0); fz = 0.822 + 3.2 * fq * fq
    curve([surf(sgn * x, z) for x, z in zip(ax, fz)], (255, 40, 40, 255), 3)                      # складка под ягодицей
    curve([surf(sgn * x, z + 0.024) for x, z in zip(ax[:], fz)], (255, 200, 0, 200), 2)           # валик над складкой
curve([surf(0.0, z) for z in np.linspace(0.80, 1.05, 40)], (40, 120, 255, 255), 3)                # межъягодичная борозда
im.save(S + a[1]); print("маска сохранена", a[1])
