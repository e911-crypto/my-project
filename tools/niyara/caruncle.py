"""Слёзное мясцо (как у человека) — только во ВНУТРЕННИХ уголках: где внутри контура заказчика яблоко не видно (яблоко по анатомии
доходит до наружного уголка, у носа остаётся место мясцу). Форма — округлый бугорок: края — у кромки век (за кожей) и на белке (плавно),
середина выпуклая (вперёд на HB мм по расстоянию до края). Дальше — как прежде: Уголки глаз — поверхность «слизистой»: там, где внутри контура заказчика (reom/eye_contour.json) сейчас первой видна не глазное яблоко
(кожа складки, изнанка, пустота), ставится гладкая поверхность. Область — эти места, расширенные на DIL px (заходит на яблоко) и на EXP px
за контур (под кромку века). Глубина — мембрана (уравнение Лапласа по сетке): у кромки века — за кожей кромки (+BEH), у глаза — чуть перед
яблоком (−FR), внутри — гладко; и везде внутри контура — перед кожей складки (−FR). Материал ny_corner (копия белка: цвет с фото), грани
с атрибутом eye_corner=1, вес — кость головы. Печать: размеры, глубины. python eye_corner2.py -- in.blend out.blend"""
import bpy, bmesh, sys, os, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
from matplotlib.path import Path
from scipy import ndimage as ndi
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
PW, PH = Image.open(S + "nw/photo_clean.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
C = np.array([v.co[:] for v in me.vertices]); Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
def unproj(uv, t): return Xc + ((uv[:, 0:1] - PW / 2) / s) * rgt + ((uv[:, 1:2] - PH / 2) / s) * dn + t[:, None] * fwd
eyem = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil")}
sub = bo.modifiers.get("sub"); lv0 = sub.levels; sub.levels = sub.render_levels
dg = bpy.context.evaluated_depsgraph_get(); ev = bo.evaluated_get(dg); m = ev.to_mesh()
V = np.array([v.co[:] for v in m.vertices]); F = [p.vertices[:] for p in m.polygons]; mat = np.array([p.material_index for p in m.polygons])
cor = np.zeros(len(F), np.int32)
if "eye_corner" in m.attributes: m.attributes["eye_corner"].data.foreach_get("value", cor)
bvh = BVHTree.FromPolygons(V.tolist(), F); ev.to_mesh_clear(); sub.levels = lv0
ST = E("ST", 0.5); EXP = E("EXP", 1.5); DIL = E("DIL", 2.0); FR = E("FR", 0.0001); BEH = E("BEH", 0.0002)
# материал: копия белка
if "ny_corner" not in bpy.data.materials:
    mc = bpy.data.materials["ny_sclera"].copy(); mc.name = "ny_corner"
mc = bpy.data.materials["ny_corner"]
if mc.name not in [x.name for x in me.materials if x]: me.materials.append(mc)
mci = [i for i, x in enumerate(me.materials) if x and x.name == "ny_corner"][0]
bm = bmesh.new(); bm.from_mesh(me); dl = bm.verts.layers.deform.verify(); head_g = bo.vertex_groups["DEF-spine.006"].index
fa = bm.faces.layers.int.get("eye_corner") or bm.faces.layers.int.new("eye_corner")
total = 0
for sg in (-1, 1):
    U = np.array(CJ[str(sg)]["up"]); poly = np.r_[U, np.array(CJ[str(sg)]["lo"])[::-1]]; cen = poly.mean(0)
    polyE = cen + (poly - cen) * (1 + EXP / np.linalg.norm(poly - cen, axis=1, keepdims=True))
    x0, y0 = np.floor(polyE.min(0) - 2); x1, y1 = np.ceil(polyE.max(0) + 2)
    xs = np.arange(x0, x1 + 1e-6, ST); ys = np.arange(y0, y1 + 1e-6, ST); gx, gy = np.meshgrid(xs, ys); G = np.c_[gx.ravel(), gy.ravel()]
    H, W = gx.shape; ins = Path(poly).contains_points(G).reshape(H, W); inE = Path(polyE).contains_points(G).reshape(H, W)
    cls = np.zeros(H * W, np.int8); th = np.full(H * W, np.nan)                # 0 пусто, 1 глаз, 2 кожа лицом, 3 изнанка, 4 уголок
    for k in np.where(inE.ravel())[0]:
        o = unproj(G[k:k + 1], np.array([-0.5]))[0]; h = bvh.ray_cast(Vector(o), Vector(fwd))
        if h[0] is None: continue
        t = (np.array(h[0][:]) - Xc) @ fwd
        if t > 0.0: continue                                                  # затылок — считаем пустотой
        th[k] = t; cls[k] = 4 if cor[h[2]] else 1 if mat[h[2]] in eyem else 2 if h[1].dot(Vector(fwd)) < 0 else 3
    cls = cls.reshape(H, W); th = th.reshape(H, W)
    bad = ins & (cls != 1)
    lab, nl = ndi.label(bad); sizes = ndi.sum(bad, lab, range(1, nl + 1)); keep = np.isin(lab, 1 + np.where(sizes * ST * ST >= E("MINA", 2.0))[0])
    ixc = (U[0, 0] + U[-1, 0]) / 2; nasal = (gx > ixc) if sg < 0 else (gx < ixc)             # только со стороны носа (внутренний уголок)
    keep &= nasal
    M = ndi.binary_dilation(keep, iterations=int(round(DIL / ST))) & inE
    M = ndi.binary_fill_holes(M)
    # граничные условия мембраны
    fixed = np.zeros_like(M); val = np.zeros((H, W))
    rimz = M & ~ins & np.isfinite(th) & (cls >= 2)                            # за контуром, под кромкой века — за кожей
    fixed |= rimz; val[rimz] = th[rimz] + BEH
    edge = M & ~ndi.binary_erosion(M, border_value=0)                         # край области
    eyez = edge & (cls == 1); fixed |= eyez; val[eyez] = th[eyez] - FR          # на яблоке — чуть перед ним
    if not fixed.any(): continue
    idx = -np.ones((H, W), int); fr = M & ~fixed; idx[fr] = np.arange(fr.sum()); n = fr.sum()
    L = lil_matrix((n, n)); b = np.zeros(n)
    for (r, c) in zip(*np.where(fr)):
        i = idx[r, c]; deg = 0
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            rr, cc = r + dr, c + dc
            if not (0 <= rr < H and 0 <= cc < W) or not M[rr, cc]: continue
            deg += 1
            if fixed[rr, cc]: b[i] += val[rr, cc]
            else: L[i, idx[rr, cc]] -= 1
        L[i, i] += max(deg, 1)
    z = val.copy(); z[fr] = spsolve(L.tocsr(), b)
    # внутри контура — перед кожей складки и перед яблоком
    thf = np.where(np.isfinite(th) & (cls >= 2), th, np.inf)                 # кожа складки: с запасом по соседству (MF px) — без просветов
    thf = ndi.minimum_filter(thf, size=2 * int(round(E("MF", 1.5) / ST)) + 1)
    front = M & ins & np.isfinite(thf); z[front] = np.minimum(z[front], thf[front] - E("FRS", 0.0003))
    front = M & ins & np.isfinite(th); z[front] = np.minimum(z[front], th[front] - FR)
    zs = ndi.gaussian_filter(np.where(M, z, 0), E("ZS", 1.0) / ST) / np.maximum(ndi.gaussian_filter(M.astype(float), E("ZS", 1.0) / ST), 1e-6)
    z = np.where(M & ~rimz, np.minimum(zs, z), z)                             # сгладить ступени, не отступая назад
    dist = ndi.distance_transform_edt(M) * ST; ph_ = np.clip(dist / (dist.max() + 1e-9), 0, 1) ** E("BP", 0.6)          # выпуклость бугорка
    z = np.where(M, z - E("HB", 0.0008) * ph_, z)
    thb = ndi.maximum_filter(np.where(np.isfinite(th) & (cls >= 2), th, -np.inf), size=2 * int(round(E("MF", 1.5) / ST)) + 1)
    out_ = M & ~ins & np.isfinite(thb); z[out_] = np.maximum(z[out_], thb[out_] + BEH)          # за контуром — всегда за кожей кромки
    # сетка: квады по ячейкам, все 4 угла в M
    vid = -np.ones((H, W), int); vs = []
    for (r, c) in zip(*np.where(M)):
        p = unproj(np.array([[gx[r, c], gy[r, c]]]), np.array([z[r, c]]))[0]; v = bm.verts.new(p); v[dl][head_g] = 1.0; vid[r, c] = len(vs); vs.append(v)
    nf = 0
    for r in range(H - 1):
        for c in range(W - 1):
            q = [vid[r, c], vid[r, c + 1], vid[r + 1, c + 1], vid[r + 1, c]]
            if min(q) < 0: continue
            f = bm.faces.new([vs[q[0]], vs[q[3]], vs[q[2]], vs[q[1]]]); f.material_index = mci; f.smooth = True; f[fa] = 1; nf += 1
    lone = [v for v in vs if not v.link_faces]; bmesh.ops.delete(bm, geom=lone, context='VERTS')
    total += nf
    zi = z[M & ins]; print("глаз %s: место без глаза внутри контура %.1f px², поверхность %.1f px², граней %d; глубина у кромки %.1f мм, у яблока %.1f мм, внутри %.1f…%.1f мм; пустоты было %.1f px²" % (
        "её правый" if sg < 0 else "её левый", bad.sum() * ST * ST, M.sum() * ST * ST, nf, np.nanmean(val[rimz]) * 1e3 if rimz.any() else np.nan, np.nanmean(val[eyez]) * 1e3 if eyez.any() else np.nan, zi.min() * 1e3, zi.max() * 1e3, (ins & (cls == 0)).sum() * ST * ST))
bm.to_mesh(me); me.update()
bpy.ops.wm.save_as_mainfile(filepath=S + a[1]); print("граней уголков: %d" % total)
