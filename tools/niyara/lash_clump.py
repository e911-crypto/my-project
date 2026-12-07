"""Ресницы пучками, как на фото ИИ 1 (и по справке заказчика): каждый шип ресниц на фото (reom/lash_strands.json — от корня на контуре до
кончика) — пучок из NCU (верх) / NCL (низ) волосков. Корни волосков пучка — на кромке века вокруг корня шипа (±RSP px вдоль века, 2–3 ряда),
к кончику они сходятся на линию шипа (в камере фото пучок ложится на шип). Видимая длина — длина шипа ×EXT (кончики на фото бледнеют).
3D: волосок выходит из века вперёд к зрителю и загибается (вперёд всего F = √(L²−Lвид²), больше в начале). Длина L — верх LU0..LU1 мм
(длиннее к внешнему краю), низ LL0..LL1. Сужение к кончику. Волосяной материал (меланин). Проверка: не в коже и не в глазу."""
import bpy, sys, os, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d)); rng = np.random.default_rng(3)
PW, PH = Image.open(S + "nw/photo_clean.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json")); ST = json.load(open(S + "reom/lash_strands.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
Xc = np.array(json.load(open(S + "reom/cam_fixed.json"))["Xc"])
def unproj(uv, t): return Xc + ((uv[:, 0:1] - PW / 2) / s) * rgt + ((uv[:, 1:2] - PH / 2) / s) * dn + t[:, None] * fwd
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); sc = bpy.context.scene
for nm in ("lashes", "lashes3d"):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
bo = bpy.data.objects["body_hunter"]; me = bo.data
sub = bo.modifiers.get("sub"); lv0 = sub.levels; sub.levels = sub.render_levels
dg = bpy.context.evaluated_depsgraph_get(); em = bo.evaluated_get(dg).to_mesh()
eyem = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil", "ny_corner")}
V = np.array([v.co[:] for v in em.vertices]); polys = [p.vertices[:] for p in em.polygons]; pm = np.array([p.material_index for p in em.polygons])
bvhS = BVHTree.FromPolygons(V.tolist(), [p for p, m in zip(polys, pm) if m not in eyem]); bvhA = BVHTree.FromPolygons(V.tolist(), polys)
bo.evaluated_get(dg).to_mesh_clear(); sub.levels = lv0
curves = []; radii = []; mel = []; stat = {}
for key in ("-1", "1"):
    U = np.array(CJ[key]["up"]); Lw = np.array(CJ[key]["lo"]); cen = np.r_[U, Lw].mean(0)
    for br, Pl in (("up", U), ("lo", Lw)):
        up = br == "up"; Ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Pl, axis=0), axis=1))]
        def at(sv):
            p = np.array([np.interp(sv, Ls, Pl[:, 0]), np.interp(sv, Ls, Pl[:, 1])]); tg = np.array([np.interp(sv + .5, Ls, Pl[:, 0]) - np.interp(sv - .5, Ls, Pl[:, 0]), np.interp(sv + .5, Ls, Pl[:, 1]) - np.interp(sv - .5, Ls, Pl[:, 1])])
            tg /= np.linalg.norm(tg); nr = np.array([-tg[1], tg[0]]); nr *= np.sign((p - cen) @ nr); return p, tg, nr
        nh = 0; ncl = 0; lens = []
        nsp = sum(1 for st_ in ST[key][br] if st_.get("dark", 1) >= E("DKMIN", 0.0) and len(st_["pts"]) >= 4); per = (E("NUT", 140) if up else E("NLT", 55)) / max(nsp, 1)
        for st_ in ST[key][br]:
            q = np.array(st_["pts"])
            if st_.get("dark", 1) < E("DKMIN", 0.0) or len(q) < 4: continue
            # продлить шип на EXT (кончики на фото бледнеют), по направлению конца
            seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; Lp = seg[-1]; dE = q[-1] - q[max(0, len(q) - 5)]; dE /= np.linalg.norm(dE) + 1e-9
            ext = Lp * (E("EXTU", 1.25) if up else E("EXTL", 1.1)) - Lp; q = np.r_[q, (q[-1] + dE * ext)[None]]; seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; Lp = seg[-1]
            j0 = np.argmin(np.linalg.norm(Pl - q[0], axis=1)); sv0 = Ls[j0]; f_ = sv0 / Ls[-1]; uin = (1 - f_) if key == "-1" else f_
            ncl += 1; nc = int(np.floor(per + rng.random())) + int(rng.integers(-1, 2))                # волосков в пучке: всего на веко NUT/NLT
            for k in range(max(1, nc)):
                sv = sv0 + rng.normal(0, E("RSP", 0.8)); p, tg, nr = at(sv)
                row = rng.integers(0, 3 if up else 2); r0 = (E("R0U", 0.7) if up else E("R0L", 1.6)) + row * E("ROW", 0.3)
                root2 = p + nr * r0; o = unproj(root2[None], np.array([-0.3]))[0]; h = bvhS.ray_cast(Vector(o), Vector(fwd))
                if h[0] is None or h[1].dot(Vector(fwd)) > 0: continue
                t0 = (np.array(h[0][:]) - Xc) @ fwd + E("EMB", 0.00012)
                ns = int(E("NP", 12)); ff = np.linspace(0, 1, ns)
                path = np.c_[np.interp(ff * Lp, seg, q[:, 0]), np.interp(ff * Lp, seg, q[:, 1])]
                tipj = rng.normal(0, E("TJ", 0.35), 2)                                   # кончики пучка чуть врозь
                path = path + (root2 - q[0])[None] * ((1 - ff) ** 2)[:, None] + tipj[None] * (ff ** 2)[:, None]
                if up: L = (E("LU0", 7.5) + E("LU1", 3.0) * np.clip((uin - 0.2) / 0.5, 0, 1)) * 1e-3 * (0.9 + 0.2 * rng.random())
                else: L = (E("LL0", 5.0) + E("LL1", 1.5) * np.clip((uin - 0.35) / 0.4, 0, 1)) * 1e-3 * (0.9 + 0.2 * rng.random())
                Lpm = np.sum(np.linalg.norm(np.diff(path, axis=0), axis=1)) / s; F = np.sqrt(max(L ** 2 - Lpm ** 2, 0)) * E("FK", 0.95)
                fw = F * (1 - (1 - ff) ** E("FP", 2.2))
                P3 = unproj(path, t0 - fw); curves.append(P3); nh += 1; lens.append(np.sum(np.linalg.norm(np.diff(P3, axis=0), axis=1)) * 1e3)
                r0_ = E("RU", 0.000045) if up else E("RL", 0.00003); radii.append(np.maximum(r0_ * (1 - ff ** 1.6), 0.000004)); mel.append(E("MU", 0.9) if up else E("ML", 0.75))
        stat[(key, br)] = (ncl, nh, np.mean(lens) if lens else 0)
fixed = 0
for _ in range(10):
    nf = 0
    for c_ in curves:
        for j in range(1, len(c_)):
            loc, nrm, _, d = bvhA.find_nearest(Vector(c_[j]))
            if loc is not None and (Vector(c_[j]) - loc).dot(nrm) < 0.00004: c_[j] = c_[j] - fwd * 0.00005; nf += 1
    fixed += nf
    if nf == 0: break
bad = sum(1 for c_ in curves for j in range(1, len(c_)) if (lambda r: r[0] is not None and (Vector(c_[j]) - r[0]).dot(r[1]) < 0.00003)(bvhA.find_nearest(Vector(c_[j]))))
hc = bpy.data.hair_curves.new("lashes3d"); hc.add_curves([len(c) for c in curves])
hc.attributes["position"].data.foreach_set("vector", np.concatenate(curves).astype(np.float32).ravel())
if "radius" not in hc.attributes: hc.attributes.new("radius", 'FLOAT', 'POINT')
hc.attributes["radius"].data.foreach_set("value", np.concatenate(radii).astype(np.float32))
ma = hc.attributes.new("melanin", 'FLOAT', 'CURVE'); ma.data.foreach_set("value", np.array(mel, np.float32))
ob = bpy.data.objects.new("lashes3d", hc); sc.collection.objects.link(ob)
m = bpy.data.materials.new("lashes3d_mat"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); out = nt.nodes.new("ShaderNodeOutputMaterial"); an = nt.nodes.new("ShaderNodeAttribute"); an.attribute_type = 'GEOMETRY'; an.attribute_name = "melanin"
hb.parametrization = 'MELANIN'; nt.links.new(an.outputs["Fac"], hb.inputs["Melanin"]); hb.inputs["Melanin Redness"].default_value = E("MR", 0.5)
hb.inputs["Roughness"].default_value = E("HR", 0.3); hb.inputs["Radial Roughness"].default_value = 0.3; nt.links.new(hb.outputs[0], out.inputs["Surface"]); hc.materials.append(m)
for (k_, b_), (c_, n_, l_) in stat.items(): print("ресницы, глаз %s, %s: пучков %d, волосков %d, длина сред %.1f мм" % ("её правый" if k_ == "-1" else "её левый", "верх" if b_ == "up" else "низ", c_, n_, l_))
print("подняты из кожи/глаза точек %d, внутри осталось %d" % (fixed, bad))
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
