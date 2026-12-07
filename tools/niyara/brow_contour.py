"""3D-брови строго по штрихам фото ИИ 1 (reom/brow_strands.json): каждый волосок в камере фото лежит точно на своём штрихе. Точки штриха —
лучом камеры фото на кожу (сглаженная сетка), корень чуть в коже; к кончику волос приподнят над кожей навстречу камере на LIFT·f (f — доля
длины), так что в проекции фото он не сдвигается. Толщина по тёмности штриха на фото, цвет — с фото вдоль штриха. Старые брови удаляются.
Проверка: точки не в коже. python brow_contour.py -- in.blend out.blend"""
import bpy, sys, os, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
ph = Image.open(S + "nw/photo_clean.jpg"); PW, PH = ph.size; phA = np.asarray(ph.convert("RGB")).astype(np.float32) / 255
A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); ST = json.load(open(S + "reom/brow_strands.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); sc = bpy.context.scene
for nm in ("brows3d", "brows3d_R", "brows3d_L", "brows", "brows_R", "brows_L"):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
bo = bpy.data.objects["body_hunter"]; me = bo.data
Xc = np.array(json.load(open(S + "reom/cam_fixed.json"))["Xc"]) if os.path.exists(S + "reom/cam_fixed.json") else None
def unproj(uv, t): return Xc + ((uv[:, 0:1] - PW / 2) / s) * rgt + ((uv[:, 1:2] - PH / 2) / s) * dn + t[:, None] * fwd
sub = bo.modifiers.get("sub"); lv0 = sub.levels; sub.levels = sub.render_levels
dg = bpy.context.evaluated_depsgraph_get(); em = bo.evaluated_get(dg).to_mesh()
eyem = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil", "ny_corner")}
V = np.array([v.co[:] for v in em.vertices]); polys = [p.vertices[:] for p in em.polygons]; pm = np.array([p.material_index for p in em.polygons])
bvhS = BVHTree.FromPolygons(V.tolist(), [p for p, m in zip(polys, pm) if m not in eyem]); bvhA = BVHTree.FromPolygons(V.tolist(), polys)
bo.evaluated_get(dg).to_mesh_clear(); sub.levels = lv0
curves = []; radii = []; cols = []; miss = 0; n_in = 0; lens = []
pieces = []
for side, strands in ST.items():
    for st_ in strands:
        Q = np.array(st_["pts"]); sg_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; k_ = int(np.ceil(sg_[-1] / E("LSPLIT", 22.0)))
        for j in range(k_):                                                     # длинный штрих на фото — несколько волосков подряд
            a0, a1_ = sg_[-1] * j / k_, sg_[-1] * (j + 1) / k_ + (1.0 if j < k_ - 1 else 0)
            sel = (sg_ >= a0) & (sg_ <= a1_)
            if sel.sum() >= 3: pieces.append((Q[sel], st_["dark"]))
for Q, dk in pieces:
        if dk < E("DKMIN", 0.03): continue
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; f = seg / seg[-1]
        n = max(4, min(int(E("NP", 10)), int(seg[-1] / 1.5) + 2)); ff = np.linspace(0, 1, n); Qs = np.c_[np.interp(ff, f, Q[:, 0]), np.interp(ff, f, Q[:, 1])]
        P3 = []; ok = True
        for k, q in enumerate(Qs):
            o = unproj(q[None], np.array([-0.3]))[0]; h = bvhS.ray_cast(Vector(o), Vector(fwd))
            if h[0] is None or h[1].dot(Vector(fwd)) > 0: ok = False; break
            t = (np.array(h[0][:]) - Xc) @ fwd + (E("EMB", 0.0001) if k == 0 else 0) - E("LIFT", 0.0005) * ff[k] ** E("LP", 1.3) - (E("GAP", 0.00006) if k > 0 else 0)
            P3.append(unproj(q[None], np.array([t]))[0])
        if not ok: miss += 1; continue
        P3 = np.array(P3); curves.append(P3); lens.append(seg[-1] / s * 1e3)
        radii.append(E("RRB", 0.00005) * np.clip(dk / E("DREF", 0.12), E("DMIN", 0.5), 1.3) * (1 - 0.8 * ff ** 1.5))
        smp = np.stack([ndi.map_coordinates(phA[..., c], [Qs[:, 1] - .5, Qs[:, 0] - .5], order=1) for c in range(3)], 1); lum = smp.mean(1); cs = smp[lum <= np.median(lum)].mean(0)
        cols.append(np.tile(np.where(cs > 0.04045, ((cs + 0.055) / 1.055) ** 2.4, cs / 12.92) * E("BCK", 0.85), (n, 1)))
fixed = 0
for _ in range(8):                                                              # над кожей: подъём навстречу камере (проекция та же)
    nfix = 0
    for c_ in curves:
        for j in range(1, len(c_)):
            loc, nrm, _, d = bvhA.find_nearest(Vector(c_[j]))
            if loc is not None and (Vector(c_[j]) - loc).dot(nrm) < 0.00003: c_[j] = c_[j] - fwd * 0.00004; nfix += 1
    fixed += nfix
    if nfix == 0: break
bad = sum(1 for c_ in curves for j in range(1, len(c_)) if (lambda r: r[0] is not None and (Vector(c_[j]) - r[0]).dot(r[1]) < 0.00002)(bvhA.find_nearest(Vector(c_[j]))))
hc = bpy.data.hair_curves.new("brows3d"); hc.add_curves([len(c) for c in curves])
hc.attributes["position"].data.foreach_set("vector", np.concatenate(curves).astype(np.float32).ravel())
if "radius" not in hc.attributes: hc.attributes.new("radius", 'FLOAT', 'POINT')
hc.attributes["radius"].data.foreach_set("value", np.concatenate(radii).astype(np.float32))
ca = hc.attributes.new("hair_col", 'FLOAT_COLOR', 'POINT'); CC = np.concatenate(cols); ca.data.foreach_set("color", np.c_[CC, np.ones(len(CC))].astype(np.float32).ravel())
ob = bpy.data.objects.new("brows3d", hc); sc.collection.objects.link(ob)
m = bpy.data.materials.new("brows3d_mat"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
an = m.node_tree.nodes.new("ShaderNodeAttribute"); an.attribute_type = 'GEOMETRY'; an.attribute_name = "hair_col"
m.node_tree.links.new(an.outputs["Color"], b.inputs["Base Color"]); m.node_tree.links.new(an.outputs["Color"], b.inputs["Emission Color"])
b.inputs["Roughness"].default_value = 0.5; b.inputs["Emission Strength"].default_value = E("HEM", 0.7); hc.materials.append(m)
print("брови 3D: волосков %d (без кожи под штрихом %d), длина сред %.1f мм (%.1f…%.1f); подняты из кожи %d точек, в коже осталось %d; цвет сред (лин.) %s" % (
    len(curves), miss, np.mean(lens), min(lens), max(lens), fixed, bad, np.round(CC.mean(0), 3)))
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
