"""Кадры позы с четырёх сторон: python pose_rend.py -- src.blend out_prefix [sheet|side|all]
Свет как в rend.py (ключевой, заполняющий, контровой), но привязан к камере; пол и коврик — из сцены. Камера на высоте центра фигуры."""
import bpy, sys, os, math, numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; src, out = a[0], a[1]; mode = a[2] if len(a) > 2 else "all"; E = os.environ.get
bpy.ops.wm.open_mainfile(filepath=src); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = int(E("SPP", 48)); sc.cycles.device = 'CPU'; sc.cycles.use_denoising = True
sc.render.threads_mode = 'FIXED'; sc.render.threads = int(E("THREADS", 2)); sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w; w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.62, 0.62, 0.62, 1); w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
P = np.array([v.co[:] for v in bpy.data.objects["cm_reom"].data.vertices]); lo, hi = P.min(0), P.max(0); ctr = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2 - 0.02)); H = hi[2] - lo[2]
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70
lights = []
for nm, e, sz in (("k", 60, 1.6), ("f", 24, 2.0), ("r", 30, 1.0)):
    l = bpy.data.lights.new(nm, 'AREA'); l.energy = e * float(E("LIGHT", 1.6)); l.size = sz; lo_ = bpy.data.objects.new(nm, l); sc.collection.objects.link(lo_); lights.append(lo_)
def view(ang, fp, rx, ry, dist, tz=None):
    t = math.radians(ang); fwd = Vector((-math.sin(t), math.cos(t), 0.0)); right = Vector((math.cos(t), math.sin(t), 0.0)); c = ctr.copy()
    if tz is not None: c.z = tz
    pos = c - fwd * dist; cam.location = pos; cam.rotation_euler = (c - pos).to_track_quat('-Z', 'Y').to_euler()
    for lo_, (dr, df, dz_) in zip(lights, ((-1.3, -2.3, 1.9), (1.9, -1.9, 0.9), (0.3, 2.0, 1.7))):
        lp = c + right * dr + fwd * df + Vector((0, 0, dz_)); lo_.location = lp; lo_.rotation_euler = (c - lp).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x = rx; sc.render.resolution_y = ry; sc.render.filepath = fp; bpy.ops.render.render(write_still=True)
from PIL import Image, ImageDraw, ImageFont
if mode in ("sheet", "all"):
    tiles = []; names = (("спереди", float(E("FRONT", 180))), ("сзади", float(E("FRONT", 180)) + 180), ("слева", 90), ("справа", -90))
    for k, (nm, ang) in enumerate(names):
        fp = out + "_v%d.png" % k; view(ang, fp, 560, 700, float(E("DIST", 5.0))); tiles.append((nm, fp))
    F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20); sh = Image.new("RGB", (560 * 4, 700 + 30), (255, 255, 255)); d = ImageDraw.Draw(sh)
    for k, (nm, fp) in enumerate(tiles): sh.paste(Image.open(fp).convert("RGB"), (560 * k, 30)); d.text((560 * k + 8, 4), nm, fill=(0, 0, 0), font=F)
    sh.save(out + "_sheet.png")
if mode in ("side", "all"): view(90, out + "_side.png", 1000, 1120, float(E("DIST2", 3.6)))
if mode == "head":                                                   # голова крупно: сбоку и спереди-снизу (по центру головы)
    hv_ = np.array([v.co[:] for v in bpy.data.objects["hair"].data.vertices]); hc = Vector(hv_.mean(0)); tiles = []
    F0_ = float(E("FRONT", 180))
    for k, (nm, ang, dz) in enumerate((("сбоку", 90, 0.0), ("спереди", F0_, -0.12), ("три четверти", F0_ + (45 if F0_ < 90 else -45), -0.04))):
        t = math.radians(ang); fwd = Vector((-math.sin(t), math.cos(t), 0.0)); right = Vector((math.cos(t), math.sin(t), 0.0)); c = hc.copy(); pos = c - fwd * 1.1 + Vector((0, 0, dz)); cam.location = pos; cam.rotation_euler = (c - pos).to_track_quat('-Z', 'Y').to_euler()
        for lo_, (dr, df, dz_) in zip(lights, ((-0.6, -1.0, 0.8), (0.8, -0.8, 0.4), (0.2, 0.9, 0.7))): lp = c + right * dr + fwd * df + Vector((0, 0, dz_)); lo_.location = lp; lo_.rotation_euler = (c - lp).to_track_quat('-Z', 'Y').to_euler()
        sc.render.resolution_x = 600; sc.render.resolution_y = 520; fp = out + "_hd%d.png" % k; sc.render.filepath = fp; bpy.ops.render.render(write_still=True); tiles.append((nm, fp))
    from PIL import Image, ImageDraw, ImageFont
    F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18); sh = Image.new("RGB", (600 * len(tiles), 520 + 26), (255, 255, 255)); d = ImageDraw.Draw(sh)
    for k, (nm, fp) in enumerate(tiles): sh.paste(Image.open(fp).convert("RGB"), (600 * k, 26)); d.text((600 * k + 6, 3), nm, fill=(0, 0, 0), font=F)
    sh.save(out + "_head.png")
if mode == "hands":                                                  # кисти крупно сбоку и спереди
    P_ = np.array([v.co[:] for v in bpy.data.objects["cm_reom"].data.vertices]); hc = Vector(P_[P_[:, 2] < 0.08].mean(0)) if (P_[:, 2] < 0.08).any() else ctr; tiles = []
    hs = P_[(P_[:, 2] < 0.10)]; hc = Vector((0.0, float(np.percentile(hs[:, 1], 5)), 0.05))
    for k, (nm, ang) in enumerate((("сбоку", 90), ("спереди", 180))):
        t = math.radians(ang); fwd = Vector((-math.sin(t), math.cos(t), 0.0)); c = hc.copy(); pos = c - fwd * 1.2 + Vector((0, 0, 0.02)); cam.location = pos; cam.rotation_euler = (c - pos).to_track_quat('-Z', 'Y').to_euler()
        for lo_, (dr, df, dz_) in zip(lights, ((-0.6, -1.0, 0.8), (0.8, -0.8, 0.4), (0.2, 0.9, 0.7))): right = Vector((math.cos(t), math.sin(t), 0.0)); lp = c + right * dr + fwd * df + Vector((0, 0, dz_)); lo_.location = lp; lo_.rotation_euler = (c - lp).to_track_quat('-Z', 'Y').to_euler()
        sc.render.resolution_x = 700; sc.render.resolution_y = 300; fp = out + "_hn%d.png" % k; sc.render.filepath = fp; bpy.ops.render.render(write_still=True); tiles.append(fp)
    from PIL import Image
    ims = [Image.open(f).convert("RGB") for f in tiles]; sh = Image.new("RGB", (700, 600)); sh.paste(ims[0], (0, 0)); sh.paste(ims[1], (0, 300)); sh.save(out + "_hands.png")
if mode in ("headtop", "head4"):                                  # голова сверху и с трёх сторон (проверка волос)
    hv_ = np.array([v.co[:] for v in bpy.data.objects["hair"].data.vertices]); hc = Vector(hv_.mean(0)); hc.z = 0.08; bc = Vector(P.mean(0)); cd = Vector((hc.x - bc.x, hc.y - bc.y, 0)).normalized(); sd_ = Vector((-cd.y, cd.x, 0)); tiles = []
    for k, (nm, pos) in enumerate((("сверху", hc + Vector((0.001, 0, 0.9))), ("сбоку (+)", hc + sd_ * 0.9 + Vector((0, 0, 0.05))), ("сбоку (−)", hc - sd_ * 0.9 + Vector((0, 0, 0.05))), ("со стороны макушки", hc + cd * 0.9 + Vector((0, 0, 0.25))))):
        cam.location = pos; d_ = hc - pos; cam.rotation_euler = d_.to_track_quat('-Z', 'Y' if nm != "сверху" else 'Y').to_euler(); cam.data.lens = 70
        for lo_, off in zip(lights, (Vector((-0.5, -0.6, 0.9)), Vector((0.7, -0.5, 0.5)), Vector((0.2, 0.7, 0.8)))): lo_.location = hc + off; lo_.rotation_euler = (hc - lo_.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.resolution_x = 520; sc.render.resolution_y = 420; fp = out + "_h%d.png" % k; sc.render.filepath = fp; bpy.ops.render.render(write_still=True); tiles.append((nm, fp))
        if mode == "headtop": break
    F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18); sh = Image.new("RGB", (520 * len(tiles), 420 + 26), (255, 255, 255)); d = ImageDraw.Draw(sh)
    for k, (nm, fp) in enumerate(tiles): sh.paste(Image.open(fp).convert("RGB"), (520 * k, 26)); d.text((520 * k + 6, 3), nm, fill=(0, 0, 0), font=F)
    sh.save(out + "_head4.png")
