"""Что видно внутри разреза: глаз / уголки (новые вершины ≥ NOLD) / кожа лицом / кожа изнанкой — и где (по каждому глазу; картинка)."""
import bpy, sys, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from matplotlib.path import Path
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; NOLD = int(a[1])
PW, PH = Image.open(S + "nw/photo_clean.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
V = np.array([v.co[:] for v in me.vertices]); F = [p.vertices[:] for p in me.polygons]; mat = np.array([p.material_index for p in me.polygons])
eyem = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil")}
bvh = BVHTree.FromPolygons(V.tolist(), F)
Hh = V[V[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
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
        elif min(F[h[2]]) >= NOLD: k = "уголок"
        elif Vector(h[1]).dot(Vector(fwd)) < 0: k = "кожа лицом"
        else: k = "кожа изнанкой"
        cnt[k] += 1; img[int((w - gy0) * Z), int((u - gx0) * Z)] = COL[k]
    n = len(P); print("глаз %s: %s" % ("её правый" if key == "-1" else "её левый", ", ".join("%s %.1f %%" % (k, 100 * c / n) for k, c in cnt.items() if c)))
Image.fromarray(img).save(S + "reom/_rays2.png")
