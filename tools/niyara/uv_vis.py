"""Карта сдвига фото в кадре: для точек кадра (шаг ST px) — луч камеры фото на сглаженную сетку, UV «photoproj» в точке попадания против
самой точки. Картинка: серый — сдвиг < 0.25 px, жёлтый — до 1 px, красный — больше. Печать: по зонам вокруг глаз. python uv_vis.py -- model.blend out.png"""
import bpy, sys, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]
PW, PH = Image.open(S + "nw/photo_clean.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt)
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
C = np.array([v.co[:] for v in me.vertices]); Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
sub = bo.modifiers["sub"]; sub.levels = sub.render_levels
dg = bpy.context.evaluated_depsgraph_get(); m = bo.evaluated_get(dg).to_mesh()
V = np.array([v.co[:] for v in m.vertices]); lv = np.array([l.vertex_index for l in m.loops]); uv = np.zeros(len(m.loops) * 2); m.uv_layers["photoproj"].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
pu = np.c_[uv[:, 0] * PW, (1 - uv[:, 1]) * PH]
m.calc_loop_triangles(); TL = np.array([t_.loops[:] for t_ in m.loop_triangles]); bvh = BVHTree.FromPolygons(V.tolist(), V[lv[TL]].shape and [tuple(lv[x] for x in r) for r in TL])
allp = np.concatenate([np.array(v["up"] + v["lo"]) for v in CJ.values()]); x0, y0 = allp.min(0) - 20; x1, y1 = allp.max(0) + 20; ST = 0.5
TMAT = []; BAD = []; tmat = np.array([m.polygons[t_.polygon_index].material_index for t_ in m.loop_triangles])
xs = np.arange(x0, x1, ST); ys = np.arange(y0, y1, ST); E_ = np.full((len(ys), len(xs)), np.nan)
for iy, y in enumerate(ys):
    for ix, x in enumerate(xs):
        o = Xc + (x - PW / 2) / s * rgt + (y - PH / 2) / s * dn - fwd * 0.5; h = bvh.ray_cast(Vector(o), Vector(fwd))
        if h[0] is None: continue
        TMAT.append(0); ids = TL[h[2]]; T = V[lv[ids]]; hp = np.array(h[0][:]); M_ = np.c_[T[1] - T[0], T[2] - T[0]]; bc, *_ = np.linalg.lstsq(M_, hp - T[0], rcond=None); q = pu[ids]
        E_[iy, ix] = np.linalg.norm(q[0] + bc[0] * (q[1] - q[0]) + bc[1] * (q[2] - q[0]) - np.array([x, y]))
        if E_[iy, ix] > 1: BAD.append((x, y, E_[iy, ix], tmat[h[2]], float((np.array(h[0][:]) - Xc) @ fwd * 1e3), float(np.dot(h[1], fwd))))
img = np.zeros(E_.shape + (3,), np.uint8); img[:] = (40, 40, 40)
img[E_ < 0.25] = (150, 150, 150); img[(E_ >= 0.25) & (E_ < 1)] = (240, 220, 0); img[E_ >= 1] = (255, 30, 30)
for v in CJ.values():
    for q in np.r_[np.array(v["up"]), np.array(v["lo"])]:
        iy, ix = int((q[1] - y0) / ST), int((q[0] - x0) / ST)
        if 0 <= iy < img.shape[0] and 0 <= ix < img.shape[1]: img[iy, ix] = (0, 200, 255)
Image.fromarray(img).resize((img.shape[1] * 3, img.shape[0] * 3), Image.NEAREST).save(S + a[1])
e = E_[np.isfinite(E_)]; print("сдвиг фото в кадре (область глаз): сред %.2f px, 95%% %.2f px, макс %.2f px; доля > 0.5 px: %.1f %%, > 1 px: %.1f %%" % (e.mean(), np.percentile(e, 95), e.max(), 100 * (e > 0.5).mean(), 100 * (e > 1).mean()))
import collections
mn = {i: mm.name for i, mm in enumerate(me.materials) if mm}
c = collections.Counter((mn[b[3]], "изнанка" if b[5] > 0 else "лицом") for b in BAD); print("попадания с ошибкой > 1 px:", dict(c))
for b in BAD[::max(1, len(BAD) // 8)]: print("   ", np.round(b[:3], 1), mn[b[3]], "глубина %.1f мм" % b[4], "изнанка" if b[5] > 0 else "лицом")
