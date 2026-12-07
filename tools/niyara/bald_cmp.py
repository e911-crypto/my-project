"""Попиксельная сверка головы без волос с каждым снимком ИИ: модель снимается камерой этого снимка (ортографической),
рядом снимок и карта расхождений (силуэт: красный — модель лишняя, синий — модели не хватает; цвет кожи — разница яркости).
python bald_cmp.py -- model.blend out_prefix"""
import bpy, sys, json, numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; CB = json.load(open(S + __import__("os").environ.get("CAMS", "ref3/cams.json"))); R = 640
bpy.ops.wm.open_mainfile(filepath=a[0]); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w; w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.62, 0.62, 0.62, 1); w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
for nm in ("hair", "hair_t", "hair_strands"):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16); rows = []; stats = []
for bn, cb in [(k, v) for k, v in CB.items() if not __import__("os").environ.get("ONLY") or k in __import__("os").environ["ONLY"].split(",")]:
    X, Y, Z = Vector(cb["X"]), Vector(cb["Y"]), Vector(cb["Z"]); s_, W_, H_ = cb["s"], cb["w"], cb["h"]
    im = Image.open(S + "ref3/%s.png" % bn).convert("RGB"); msk = np.load(S + "ref3/seg_%s_prob.npy" % bn).astype(np.float32)[0] < 0.5
    # область головы: квадрат вокруг головы модели в этом кадре
    o = bpy.data.objects.get("cm_reom") or bpy.data.objects["body_hunter"]; co = np.array([v.co[:] for v in o.data.vertices]); hv = co[co[:, 2] > co[:, 2].max() - 0.30]
    u = hv @ np.array(X) * s_ + cb["tx"]; v = -(hv @ np.array(Y)) * s_ + cb["ty"]; cx, cy = (u.min() + u.max()) / 2, (v.min() + v.max()) / 2 + 0.02 * s_; side = max(u.max() - u.min(), v.max() - v.min()) * 1.15
    x0, y0 = cx - side / 2, cy - side / 2
    # камера: центр кадра (cx, cy) в пикселях снимка → точка в мире
    ctr = (cx - cb["tx"]) / s_ * X - (cy - cb["ty"]) / s_ * Y; M = Matrix((X, Y, Z)).transposed().to_4x4(); M.translation = ctr + Z * 1.0; cam.matrix_world = M; cam.data.ortho_scale = side / s_
    sc.render.resolution_x = R; sc.render.resolution_y = R; sc.render.filepath = a[1] + "_%s_r.png" % bn; bpy.ops.render.render(write_still=True)
    ren = np.asarray(Image.open(sc.render.filepath).convert("RGB")).astype(np.float32)
    ph = np.asarray(im.crop((int(x0), int(y0), int(x0 + side), int(y0 + side))).resize((R, R), Image.LANCZOS)).astype(np.float32)
    Image.fromarray(ph.astype(np.uint8)).save(a[1] + "_%s_p.png" % bn)
    pm = np.asarray(Image.fromarray(msk.astype(np.uint8) * 255).crop((int(x0), int(y0), int(x0 + side), int(y0 + side))).resize((R, R))) > 127
    sc.render.film_transparent = True; bpy.ops.render.render(write_still=True); rm = np.asarray(Image.open(sc.render.filepath).convert("RGBA"))[..., 3] > 127; sc.render.film_transparent = False          # силуэт модели — по прозрачности кадра
    roi = np.zeros((R, R), bool); roi[: int(R * 0.80)] = True                       # голова и шея (без одежды внизу)
    dm = (ph * 0.35 + 255 * 0.65 * 0.4); dm[rm & ~pm & roi] = (230, 40, 40); dm[pm & ~rm & roi] = (40, 90, 240)
    both = rm & pm & roi; dl = (ren.mean(2) - ph.mean(2)); dm[both] = np.clip(128 + np.stack([dl, dl * 0.2, -dl], -1)[both] * 1.5, 0, 255)
    iou = (both).sum() / max(1, ((rm | pm) & roi).sum()); mmpx = 1e3 / s_ * side / R; ex = (rm ^ pm) & roi
    stats.append("%s: совпадение силуэта %.3f, площадь расхождений %.1f см², средняя разница яркости кожи %.0f" % (bn, iou, ex.sum() * mmpx * mmpx / 100, np.abs(dl[both]).mean()))
    row = Image.new("RGB", (R * 3 + 12, R + 26), (255, 255, 255)); d = ImageDraw.Draw(row)
    for k, (t, cap) in enumerate(((ph, "снимок ИИ: " + bn), (ren, "модель той же камерой"), (dm, "расхождения: красный — лишнее, синий — не хватает"))):
        row.paste(Image.fromarray(np.clip(t, 0, 255).astype(np.uint8)), (k * (R + 6), 26)); d.text((k * (R + 6) + 4, 4), cap, fill=(0, 0, 0), font=FONT)
    rows.append(row)
sh = Image.new("RGB", (rows[0].width, sum(r.height for r in rows)), (255, 255, 255)); y = 0
for r in rows: sh.paste(r, (0, y)); y += r.height
sh.save(a[1] + ".png"); print("\n".join(stats))
