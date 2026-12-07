"""Проверка разреза: маска видимого глазного яблока модели в камере фото (Workbench, плоский цвет: глаз — белый, остальное — чёрное)
против маски разреза на фото (между линиями reom/eye_contour.json). Печатает совпадение (IoU) и среднее/наибольшее расхождение края
в пикселях фото по каждому глазу; сохраняет наложение. python eye_iou.py -- model.blend out.png"""
import bpy, sys, os, json, numpy as np
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw
from matplotlib.path import Path
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]
ph = Image.open(S + "nw/photo_clean.jpg"); PW, PH = ph.size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); up = -dn; fwd = np.cross(up, rgt); fwd /= np.linalg.norm(fwd)
bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False); sc = bpy.context.scene; bo = bpy.data.objects["body_hunter"]
for o in bpy.data.objects:
    if o.type in ('MESH', 'CURVES') and o != bo: o.hide_render = True
C = np.array([v.co[:] for v in bo.data.vertices]); Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
allp = np.concatenate([np.array(v["up"] + v["lo"]) for v in CJ.values()]); x0, y0 = allp.min(0) - 12; x1, y1 = allp.max(0) + 12
K = 8; Wr, Hr = int((x1 - x0) * K), int((y1 - y0) * K); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
ctr = Xc + (cx - PW / 2) / s * rgt + (cy - PH / 2) / s * dn
Mr = Matrix((rgt.tolist(), up.tolist(), (-fwd).tolist())).transposed(); cam.matrix_world = Matrix.Translation(Vector(ctr - fwd * 2.0)) @ Mr.to_4x4(); cam.data.ortho_scale = (x1 - x0) / s
sc.render.resolution_x, sc.render.resolution_y = Wr, Hr; sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'FLAT'; sh.color_type = 'MATERIAL'
w = bpy.data.worlds.new("w"); sc.world = w; w.color = (0, 0, 0); sc.view_settings.view_transform = 'Standard'
for m in bo.data.materials:
    if m: m.diffuse_color = (1, 1, 1, 1) if m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil") else (0, 0, 0, 1)
sc.render.filepath = S + "reom/_eyeiou.png"; bpy.ops.render.render(write_still=True)
M = np.asarray(Image.open(sc.render.filepath).convert("L")) > 127
yy, xx = np.mgrid[0:Hr, 0:Wr]; P = np.c_[(xx.ravel() + .5) / K + x0, (yy.ravel() + .5) / K + y0]; ov = np.zeros((Hr, Wr, 3), np.uint8)
for key, v in CJ.items():
    poly = np.r_[np.array(v["up"]), np.array(v["lo"])[::-1]]; T = Path(poly).contains_points(P).reshape(Hr, Wr)
    bb = np.zeros_like(T); px0, py0 = ((poly.min(0) - 6 - [x0, y0]) * K).astype(int); px1, py1 = ((poly.max(0) + 6 - [x0, y0]) * K).astype(int); bb[max(0, py0):py1, max(0, px0):px1] = True
    Mi = M & bb; iou = (Mi & T).sum() / max(1, (Mi | T).sum())
    eT = T ^ ndi.binary_erosion(T); eM = Mi ^ ndi.binary_erosion(Mi); dT = ndi.distance_transform_edt(~eT)
    d = dT[eM] / K if eM.any() else np.array([99.0])
    print("глаз %s: совпадение разреза %.3f, край модели от края фото: сред %.2f px, макс %.1f px фото" % ("её правый" if key == "-1" else "её левый", iou, d.mean(), d.max()))
    ov[T & ~Mi] = (40, 90, 255); ov[Mi & ~T] = (255, 40, 40); ov[Mi & T] = (200, 200, 200)
bg = np.asarray(ph.crop((int(x0), int(y0), int(x0) + int(x1 - x0), int(y0) + int(y1 - y0))).resize((Wr, Hr))).astype(np.float32)
Image.fromarray((bg * 0.5 + ov * 0.5).astype(np.uint8)).resize((Wr // 2, Hr // 2)).save(a[1])
