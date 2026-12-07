"""Что видно внутри разреза — по сглаженной сетке (как в кадре): глаз / уголок (грани с атрибутом eye_corner) / кожа лицом / кожа изнанкой /
ничего. По каждому глазу — доли; картинка reom/_rays3.png (серый — глаз, зелёный — уголок, красный — кожа лицом, синий — изнанка).
python eye_rays3.py -- model.blend [out.png]"""
import bpy, sys, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from matplotlib.path import Path
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]
PW, PH = Image.open(S + "nw/photo_clean.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
C = np.array([v.co[:] for v in me.vertices]); Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
sub = bo.modifiers.get("sub")
if sub: sub.levels = sub.render_levels
dg = bpy.context.evaluated_depsgraph_get(); ev = bo.evaluated_get(dg); m = ev.to_mesh()
V = np.array([v.co[:] for v in m.vertices]); F = [p.vertices[:] for p in m.polygons]; mat = np.array([p.material_index for p in m.polygons])
cor = np.zeros(len(F), np.int32)
if "eye_corner" in m.attributes: m.attributes["eye_corner"].data.foreach_get("value", cor)
eyem = {i for i, mm in enumerate(me.materials) if mm and mm.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil")}
bvh = BVHTree.FromPolygons(V.tolist(), F)
COL = {"глаз": (230, 230, 230), "уголок": (80, 220, 80), "кожа лицом": (240, 60, 60), "кожа изнанкой": (60, 60, 240), "ничего": (0, 0, 0)}
allp = np.concatenate([np.array(v["up"] + v["lo"]) for v in CJ.values()]); gx0, gy0 = allp.min(0) - 6; gx1, gy1 = allp.max(0) + 6; Z = 6
img = np.zeros((int((gy1 - gy0) * Z), int((gx1 - gx0) * Z), 3), np.uint8)
for key, v in CJ.items():
    poly = np.r_[np.array(v["up"]), np.array(v["lo"])[::-1]]; x0, y0 = poly.min(0); x1, y1 = poly.max(0)
    xs, ys = np.meshgrid(np.arange(x0, x1, 1 / Z), np.arange(y0, y1, 1 / Z)); P = np.c_[xs.ravel(), ys.ravel()]; P = P[Path(poly).contains_points(P)]
    cnt = dict.fromkeys(COL, 0)
    for u, w in P:
        o = Xc + (u - PW / 2) / s * rgt + (w - PH / 2) / s * dn - fwd * 0.5; h = bvh.ray_cast(Vector(o), Vector(fwd))
        if h[0] is None: k = "ничего"
        elif mat[h[2]] in eyem: k = "глаз"
        elif cor[h[2]]: k = "уголок"
        elif Vector(h[1]).dot(Vector(fwd)) < 0: k = "кожа лицом"
        else: k = "кожа изнанкой"
        cnt[k] += 1; img[int((w - gy0) * Z), int((u - gx0) * Z)] = COL[k]
    n = len(P); print("глаз %s: %s" % ("её правый" if key == "-1" else "её левый", ", ".join("%s %.1f %%" % (k, 100 * c / n) for k, c in cnt.items() if c)))
    cen = poly.mean(0); BW = 5.0                                          # полоса снаружи контура (0..BW px): должна быть кожа лицом
    polyO = cen + (poly - cen) * (1 + BW / np.linalg.norm(poly - cen, axis=1, keepdims=True)); x0, y0 = polyO.min(0); x1, y1 = polyO.max(0)
    xs, ys = np.meshgrid(np.arange(x0, x1, 0.5), np.arange(y0, y1, 0.5)); Q = np.c_[xs.ravel(), ys.ravel()]; Q = Q[Path(polyO).contains_points(Q) & ~Path(poly).contains_points(Q)]
    cb = dict.fromkeys(COL, 0)
    for u, w in Q:
        o = Xc + (u - PW / 2) / s * rgt + (w - PH / 2) / s * dn - fwd * 0.5; h = bvh.ray_cast(Vector(o), Vector(fwd))
        k = "ничего" if h[0] is None else ("глаз" if mat[h[2]] in eyem else "уголок" if cor[h[2]] else "кожа лицом" if Vector(h[1]).dot(Vector(fwd)) < 0 else "кожа изнанкой")
        if k == "кожа лицом" and ((np.array(h[0][:]) - Xc) @ fwd) > 0.0: k = "ничего"          # попали в затылок — дыра
        cb[k] += 1
        if k != "кожа лицом":
            yy, xx = int((w - gy0) * Z), int((u - gx0) * Z)
            if 0 <= yy < img.shape[0] and 0 <= xx < img.shape[1]: img[yy, xx] = (255, 0, 255)
    print("   полоса снаружи %d px: %s" % (BW, ", ".join("%s %.1f %%" % (k, 100 * c / len(Q)) for k, c in cb.items() if c)))
for v in CJ.values():                                                    # контур поверх
    for q in np.r_[np.array(v["up"]), np.array(v["lo"])]:
        yy, xx = int((q[1] - gy0) * Z), int((q[0] - gx0) * Z)
        if 0 <= yy < img.shape[0] and 0 <= xx < img.shape[1]: img[yy, xx] = (255, 200, 0)
Image.fromarray(img).save(S + (a[1] if len(a) > 1 else "reom/_rays3.png")); ev.to_mesh_clear()
