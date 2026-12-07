"""Что видно внутри разреза (контур reom/eye_contour.json) в камере фото: луч через каждый пиксель → первое попадание:
глаз (склера/радужка/зрачок), кожа лицевой стороной, кожа изнанкой (внутренность головы), ничего. python eye_rays.py -- model.blend"""
import bpy, sys, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from matplotlib.path import Path
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]
from PIL import Image
PW, PH = Image.open(S + "nw/photo_clean.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]
dg = bpy.context.evaluated_depsgraph_get(); em = bpy.data.meshes.new_from_object(bo.evaluated_get(dg))
V = np.array([v.co[:] for v in em.vertices]); F = [p.vertices[:] for p in em.polygons]; mat = np.array([p.material_index for p in em.polygons])
eyem = {i for i, m in enumerate(bo.data.materials) if m and m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil")}
bvh = BVHTree.FromPolygons(V.tolist(), F)
C = np.array([v.co[:] for v in bo.data.vertices]); Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
for key, v in CJ.items():
    poly = np.r_[np.array(v["up"]), np.array(v["lo"])[::-1]]; x0, y0 = poly.min(0); x1, y1 = poly.max(0)
    xs, ys = np.meshgrid(np.arange(x0, x1, 0.5), np.arange(y0, y1, 0.5)); P = np.c_[xs.ravel(), ys.ravel()]; P = P[Path(poly).contains_points(P)]
    cnt = {"глаз": 0, "кожа лицом": 0, "кожа изнанкой": 0, "ничего": 0}; depth = []
    for u, w in P:
        o = Xc + (u - PW / 2) / s * rgt + (w - PH / 2) / s * dn - fwd * 0.5; h = bvh.ray_cast(Vector(o), Vector(fwd))
        if h[0] is None: cnt["ничего"] += 1; continue
        fi = h[2]
        if mat[fi] in eyem: cnt["глаз"] += 1
        elif Vector(h[1]).dot(Vector(fwd)) < 0: cnt["кожа лицом"] += 1
        else: cnt["кожа изнанкой"] += 1
    n = len(P); print("глаз %s: внутри разреза на фото — %s" % ("её правый" if key == "-1" else "её левый", ", ".join("%s %.0f %%" % (k, 100 * c / n) for k, c in cnt.items())))
# диагностика: какие вершины кожи закрывают глаз — их кольцо (рёбер) от края отверстия века и глубина
import bmesh
me = bo.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
rim = set()
for e in bm.edges:
    if e.is_boundary and not any(f.material_index in eyem for f in e.link_faces) and all(abs(vv.co.x) > 0.008 and 1.66 < vv.co.z < 1.76 and vv.co.y < 0.0 for vv in e.verts):
        rim |= {vv.index for vv in e.verts}
ring = {i: 0 for i in rim}; front = set(rim)
for k in range(1, 9):
    nf = set()
    for i in front:
        for e in bm.verts[i].link_edges:
            j = e.other_vert(bm.verts[i]).index
            if j not in ring: ring[j] = k; nf.add(j)
    front = nf
emv = len(me.vertices)
for key, v in CJ.items():
    poly = np.r_[np.array(v["up"]), np.array(v["lo"])[::-1]]; x0, y0 = poly.min(0); x1, y1 = poly.max(0)
    xs, ys = np.meshgrid(np.arange(x0, x1, 0.5), np.arange(y0, y1, 0.5)); P = np.c_[xs.ravel(), ys.ravel()]; P = P[Path(poly).contains_points(P)]
    rk = []
    for u, w in P:
        o = Xc + (u - PW / 2) / s * rgt + (w - PH / 2) / s * dn - fwd * 0.5; h = bvh.ray_cast(Vector(o), Vector(fwd))
        if h[0] is None or mat[h[2]] in eyem: continue
        hp = np.array(h[0][:]); vids = [i for i in F[h[2]] if i < emv]
        if not vids: continue
        i = min(vids, key=lambda j: np.linalg.norm(V[j] - hp)); rk.append(ring.get(i, 99))
    rk = np.array(rk); print("глаз %s: закрывающая кожа — кольца от края отверстия: %s" % ("её правый" if key == "-1" else "её левый", {int(k): int((rk == k).sum()) for k in np.unique(rk)}))
