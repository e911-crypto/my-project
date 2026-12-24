"""ov.py <blend> <папка> [spp] — глина в четырёх видах мануала (масштаб 0,9555 пкс/мм) и контур рисунка поверх."""
import bpy, sys, math, numpy as np
from mathutils import Matrix, Vector
from PIL import Image
f, out = sys.argv[1:3]; spp = int(sys.argv[3]) if len(sys.argv) > 3 else 12; T = "/tmp/claude-0/s/980377828174/scratchpad/w520/tx/"
bpy.ops.wm.open_mainfile(filepath=f); sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = spp; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 2; sc.render.threads_mode = "FIXED"; sc.render.threads = 2
m = bpy.data.materials.new("clay"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.62, .64, .67, 1)
for o in bpy.data.objects:
    if o.type == "MESH": o.data.materials.clear(); o.data.materials.append(m)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .55
sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); sun.data.energy = 3.2; sun.data.angle = .15; sc.collection.objects.link(sun)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_end = 50; sc.view_settings.view_transform = "Standard"
s = 0.9555e3
# вид: файл, (вправо, вверх, на зрителя) в осях Blender (u, −w, v), пиксель начала (ось; u = 0)
V = {"Y": ("v_Y", (-1, 0, 0), (0, 0, 1), (1152, 598)), "K": ("v_K", (1, 0, 0), (0, 0, 1), (365, 582)), "Z": ("v_Z", (0, -1, 0), (0, 0, 1), (642, 598)), "S": ("v_S", (0, 1, 0), (0, 0, 1), (642, 582))}
if len(sys.argv) > 4: V = {k: V[k] for k in sys.argv[4]}
for k, (n, r, up, (cx, cy)) in V.items():
    im = Image.open(T + n + ".png").convert("L"); W, H = im.size; r, up = Vector(r), Vector(up); b = r.cross(up); cam.data.type = "ORTHO"; cam.data.ortho_scale = max(W, H) / s
    c = r * ((W / 2 - cx) / s) + up * ((cy - H / 2) / s) + b * 5; M = Matrix((r, up, b)).transposed().to_4x4(); M.translation = c; cam.matrix_world = M
    d = (-r * .5 - up * .75 - b * 1.0).normalized(); sun.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.filepath = out + "/c%s.png" % k; bpy.ops.render.render(write_still=True)
    a = np.array(Image.open(out + "/c%s.png" % k).convert("RGB")); a[np.array(im) < 110] = (200, 0, 0); Image.fromarray(a).save(out + "/o%s.png" % k)
