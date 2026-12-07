"""Портрет камерой фото ИИ 1 (reom/cam_photo.json — по 478 точкам лица) при мягком студийном свете (большой софтбокс спереди-сверху,
заполняющий свет, серый фон как на фото); рядом — фото того же кадра. python portrait_photo.py -- in.blend out.png"""
import bpy, sys, os, json, numpy as np
from mathutils import Vector, Matrix
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
ph = Image.open(S + "nw/photo.jpg"); PW, PH = ph.size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"])
bpy.ops.wm.open_mainfile(filepath=a[0]); sc = bpy.context.scene; bo = bpy.data.objects["body_hunter"]
for o in list(bpy.data.objects):
    if o.type == 'LIGHT' or o.type == 'CAMERA': bpy.data.objects.remove(o)
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); up = -dn; fwd = np.cross(up, rgt); fwd /= np.linalg.norm(fwd)
Hh = np.array([bo.matrix_world @ v.co for v in bo.data.vertices if v.co.z > 1.55]); X0 = Hh.mean(0); UV = np.c_[Hh, np.ones(len(Hh))] @ A_; u0 = UV[:, 0].mean() - ((Hh - X0) @ rgt).mean() * s; v0 = UV[:, 1].mean() - ((Hh - X0) @ dn).mean() * s
# кадр: голова и плечи как на фото; обрезка по окну фото (x0..x1, y0..y1 в пикселях фото)
x0, x1, y0, y1 = [E(k, d) for k, d in (("PX0", 700), ("PX1", 1990), ("PY0", 0), ("PY1", 1300))]
cxp, cyp = (x0 + x1) / 2, (y0 + y1) / 2; Xc = X0 + ((cxp - u0) / s) * rgt + ((cyp - v0) / s) * dn
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
Mr = Matrix((rgt.tolist(), up.tolist(), (-fwd).tolist())).transposed(); cam.matrix_world = Matrix.Translation(Vector(Xc - fwd * 3.0)) @ Mr.to_4x4()
if E("YAW", 0) or E("PITCH", 0):                                              # проверочный ракурс: поворот камеры вокруг центра кадра
    Ry = Matrix.Rotation(np.radians(E("YAW", 0)), 3, Vector(up.tolist())); r2 = Ry @ Vector(rgt.tolist()); f2 = Ry @ Vector(fwd.tolist())
    Rp = Matrix.Rotation(np.radians(E("PITCH", 0)), 3, r2); f2 = Rp @ f2; u2 = Rp @ Vector(up.tolist())
    Mr2 = Matrix((r2, u2, -f2)).transposed(); cam.matrix_world = Matrix.Translation(Vector(Xc.tolist()) - f2 * 3.0) @ Mr2.to_4x4()
cam.data.ortho_scale = max(x1 - x0, y1 - y0) / s; R = int(E("RES", 900)); asp = (x1 - x0) / (y1 - y0)
sc.render.resolution_x, sc.render.resolution_y = (R, int(R / asp)) if asp >= 1 else (int(R * asp), R)
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(E("SPP", 64)); sc.cycles.use_denoising = os.environ.get("DN", "1") == "1"; sc.cycles.device = 'CPU'; sc.view_settings.view_transform = os.environ.get("VT", "Standard"); sc.view_settings.exposure = E("EXP", 0.0)
w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w; w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.42, 0.42, 0.42, 1); w.node_tree.nodes["Background"].inputs["Strength"].default_value = E("AMB", 0.9)
head = Vector(X0)
def area(name, off, size, power):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = size; l.size_y = size * 0.75; l.energy = power
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = head + off; o.rotation_euler = (head - o.location).to_track_quat('-Z', 'Y').to_euler(); return o
F = Vector((-fwd).tolist())                     # от лица к камере
area("key", F * 1.6 + Vector((0.5, 0, 0.6)), 1.6, E("KEY", 260))
area("fill", F * 1.6 + Vector((-0.8, 0, 0.1)), 1.6, E("FILL", 120))
area("top", Vector((0, 0.3, 1.4)), 1.2, E("TOP", 80))
bg = bpy.data.objects.new("bg", bpy.data.meshes.new("bg")); sc.collection.objects.link(bg)
import bmesh
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=3.0); bm.to_mesh(bg.data); bm.free()
bg.matrix_world = Matrix.Translation(Vector(X0) - Vector(fwd.tolist()) * -0.6) @ Mr.to_4x4()
mbg = bpy.data.materials.new("bgm"); mbg.use_nodes = True; mbg.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (E("BGV", 0.33),) * 3 + (1,); mbg.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1; bg.data.materials.append(mbg)
if os.environ.get("GREY"):
    gm = bpy.data.materials.new("grey"); gm.use_nodes = True; gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.6, 0.6, 0.6, 1)
    for i in range(len(bo.data.materials)):
        if bo.data.materials[i] and bo.data.materials[i].name.split(".")[0] not in ("ny_sclera", "ny_iris", "ny_pupil"): bo.data.materials[i] = gm
for nm in ("leggings", "top"):
    if nm in bpy.data.objects: bpy.data.objects[nm].hide_render = True
if os.environ.get("SAVESCENE"): bpy.ops.wm.save_as_mainfile(filepath=S + os.environ["SAVESCENE"]); print("сцена сохранена"); sys.exit(0)
sc.render.filepath = S + "reom/_pp.png"; bpy.ops.render.render(write_still=True)
ren = Image.open(sc.render.filepath).convert("RGB"); crop = ph.crop((int(cxp - (x1 - x0) / 2), int(cyp - (y1 - y0) / 2), int(cxp + (x1 - x0) / 2), int(cyp + (y1 - y0) / 2))).resize(ren.size)
out = Image.new("RGB", (ren.width * 2, ren.height), (255, 255, 255)); out.paste(crop, (0, 0)); out.paste(ren, (ren.width, 0)); out.save(a[1]); print("сохранено", a[1])
