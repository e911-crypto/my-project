"""3D-ресницы строго по фото ИИ 1: каждый волосок с фото (reom/lash_strands.json — от корня на контуре заказчика до кончика) становится
кривой, которая в камере фото ложится точно на свой волосок. Корень — на коже кромки века (луч камеры фото на кожу лицом, без яблока и
уголков), чуть в коже. Глубина вдоль волоска: вперёд к зрителю на F(f) = KF·(длина в кадре)·(1−(1−f)²) — сначала вперёд, к кончику загиб
(верх: KFU, низ: KFL). Толщина: RR у корня → к кончику тоньше. Цвет — тон ресниц на фото. Проверка: точки не в коже/глазу, длины.
python lash_contour.py -- in.blend out.blend"""
import bpy, sys, os, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
ph = Image.open(S + "nw/photo_clean.jpg"); PW, PH = ph.size; phA = np.asarray(ph.convert("RGB")).astype(np.float32) / 255
A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); ST = json.load(open(S + "reom/lash_strands.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); sc = bpy.context.scene
for nm in ("lashes", "lashes3d"):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
bo = bpy.data.objects["body_hunter"]; me = bo.data
C = np.array([v.co[:] for v in me.vertices]); Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
def unproj(uv, t): return Xc + ((uv[:, 0:1] - PW / 2) / s) * rgt + ((uv[:, 1:2] - PH / 2) / s) * dn + t[:, None] * fwd
def depth(P): return (P - Xc) @ fwd
sub = bo.modifiers.get("sub"); lv0 = sub.levels; sub.levels = sub.render_levels
dg = bpy.context.evaluated_depsgraph_get(); em = bo.evaluated_get(dg).to_mesh()
eyem = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil", "ny_corner")}
V = np.array([v.co[:] for v in em.vertices]); polys = [p.vertices[:] for p in em.polygons]; pm = np.array([p.material_index for p in em.polygons])
skinP = [p for p, m in zip(polys, pm) if m not in eyem]; bvhS = BVHTree.FromPolygons(V.tolist(), skinP); bvhA = BVHTree.FromPolygons(V.tolist(), polys)
bo.evaluated_get(dg).to_mesh_clear(); sub.levels = lv0
curves = []; radii = []; cols = []; stat = {}; miss = 0; lens3 = {"up": [], "lo": []}; darks = []
for key, br_ in ST.items():
    for br, strands in br_.items():
        KF = E("KFU", 1.5) if br == "up" else E("KFL", 0.9)
        for st_ in strands:
            st = st_["pts"]; Q = np.array(st); dk = st_["dark"]
            if dk < E("DKMIN", 0.05): continue                                                     # на фото волоска почти не видно
            darks += st
            o = unproj(Q[:1], np.array([-0.5]))[0]; h = bvhS.ray_cast(Vector(o), Vector(fwd))
            if h[0] is None or h[1].dot(Vector(fwd)) > 0: miss += 1; continue
            t0 = depth(np.array(h[0][:])[None])[0] + E("EMB", 0.0001)                                  # корень чуть в коже
            seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; f = seg / seg[-1]; Lmm = seg[-1] / s
            # плавная кривая: 8 точек равномерно по длине
            ff = np.linspace(0, 1, int(E("NP", 8))); Qs = np.c_[np.interp(ff, f, Q[:, 0]), np.interp(ff, f, Q[:, 1])]
            t = t0 - KF * Lmm * (1 - (1 - ff) ** 2)
            from scipy import ndimage as _ndi
            smp = np.stack([_ndi.map_coordinates(phA[..., c], [Qs[:, 1] - .5, Qs[:, 0] - .5], order=1) for c in range(3)], 1)   # цвет волоска на фото по длине
            lum = smp.mean(1); k_ = lum <= np.median(lum); cs = smp[k_].mean(0)
            cols.append(np.tile(np.where(cs > 0.04045, ((cs + 0.055) / 1.055) ** 2.4, cs / 12.92) * E("LCK", 0.8), (len(Qs), 1)))
            P3 = unproj(Qs, t); curves.append(P3); r = E("RR", 0.00009) * np.clip(dk / E("DREF", 0.18), E("DMIN", 0.4), 1.2) * (1 - 0.85 * ff ** 1.5); radii.append(r)
            lens3[br].append(np.sum(np.linalg.norm(np.diff(P3, axis=0), axis=1)) * 1e3)
# проверка: точки (кроме корня) не в коже и не в глазу
bad = 0; fixed = 0
for c_ in curves:
    for j in range(1, len(c_)):
        loc, nrm, _, d = bvhA.find_nearest(Vector(c_[j]))
        if loc is not None and (Vector(c_[j]) - loc).dot(nrm) < 0.00005: c_[j] = np.array((loc + nrm * 0.0001)[:]); fixed += 1
for c_ in curves:
    for j in range(1, len(c_)):
        loc, nrm, _, d = bvhA.find_nearest(Vector(c_[j]))
        if loc is not None and (Vector(c_[j]) - loc).dot(nrm) < 0.00004: bad += 1
print("ресницы: верхних %d, нижних %d (без кожи под корнем %d); длина 3D: верх сред %.1f мм (%.1f…%.1f), низ сред %.1f мм; выведено из кожи %d точек, внутри осталось %d" % (
    len(lens3["up"]), len(lens3["lo"]), miss, np.mean(lens3["up"]), min(lens3["up"]), max(lens3["up"]), np.mean(lens3["lo"]) if lens3["lo"] else 0, fixed, bad))
hc = bpy.data.hair_curves.new("lashes3d"); hc.add_curves([len(c) for c in curves])
hc.attributes["position"].data.foreach_set("vector", np.concatenate(curves).astype(np.float32).ravel())
if "radius" not in hc.attributes: hc.attributes.new("radius", 'FLOAT', 'POINT')
hc.attributes["radius"].data.foreach_set("value", np.concatenate(radii).astype(np.float32))
ca = hc.attributes.new("lash_col", 'FLOAT_COLOR', 'POINT'); CC = np.concatenate(cols); ca.data.foreach_set("color", np.c_[CC, np.ones(len(CC))].astype(np.float32).ravel())
ob = bpy.data.objects.new("lashes3d", hc); sc.collection.objects.link(ob)
D = np.array(darks); col = np.array([phA[int(np.clip(y, 0, PH - 1)), int(np.clip(x, 0, PW - 1))] for x, y in D]); lum = col.mean(1); dk = col[lum <= np.percentile(lum, 30)].mean(0)
lin = np.where(dk > 0.04045, ((dk + 0.055) / 1.055) ** 2.4, dk / 12.92) * E("LCK", 0.8)
m = bpy.data.materials.new("lashes3d_mat"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
an = m.node_tree.nodes.new("ShaderNodeAttribute"); an.attribute_type = 'GEOMETRY'; an.attribute_name = "lash_col"          # цвет каждой ресницы — с её волоска на фото
m.node_tree.links.new(an.outputs["Color"], b.inputs["Base Color"]); m.node_tree.links.new(an.outputs["Color"], b.inputs["Emission Color"])
b.inputs["Roughness"].default_value = 0.45; b.inputs["Emission Strength"].default_value = E("HEM", 0.7); hc.materials.append(m)
for br in ("up", "lo"): pass
print("цвет ресниц с фото (лин., ×LCK): сред %s, светлее всех %s, темнее всех %s" % (np.round(CC.mean(0), 3), np.round(CC[CC.sum(1).argmax()], 3), np.round(CC[CC.sum(1).argmin()], 3)))
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
