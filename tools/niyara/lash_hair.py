"""Ресницы как настоящие (по справке заказчика): верхние — NU на глаз, 2–3 ряда, длина 7–11 мм (длиннее к внешнему краю), загиб вверх;
нижние — NL, 5–7 мм, тоньше, вниз. Корни — на кромке века по контуру заказчика (снаружи на R0 px, лучом камеры на кожу, чуть в коже).
Веер и видимая длина в кадре — по волоскам фото (reom/lash_strands.json: угол к нормали века и длина в кадре, сглажены вдоль века).
Форма: из века вперёд к зрителю, затем загиб; угол от «вперёд» растёт φ0 → φ0+CURL; φ0 подбирается так, чтобы длина в кадре совпала
с фото. Сужение к кончику. Материал — волосяной (меланин). Проверка: ни одна точка не в коже и не в глазу. python lash_hair.py -- in out"""
import bpy, sys, os, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d)); rng = np.random.default_rng(11)
PW, PH = Image.open(S + "nw/photo_clean.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json")); ST = json.load(open(S + "reom/lash_strands.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
Xc = np.array(json.load(open(S + "reom/cam_fixed.json"))["Xc"]); toV = -fwd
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
def kreg(u, U, Y, sig):                                                     # сглаживание вдоль века (ядерная регрессия)
    w = np.exp(-(u[:, None] - U[None]) ** 2 / (2 * sig ** 2)); return (w @ Y) / (w.sum(1) + 1e-12)
curves = []; radii = []; mel = []; stat = {}
for key in ("-1", "1"):
    U = np.array(CJ[key]["up"]); Lw = np.array(CJ[key]["lo"]); cen = np.r_[U, Lw].mean(0)
    for br, Pl in (("up", U), ("lo", Lw)):
        Ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Pl, axis=0), axis=1))]
        def at(sv):
            p = np.c_[np.interp(sv, Ls, Pl[:, 0]), np.interp(sv, Ls, Pl[:, 1])]; tg = np.c_[np.interp(sv + .5, Ls, Pl[:, 0]) - np.interp(sv - .5, Ls, Pl[:, 0]), np.interp(sv + .5, Ls, Pl[:, 1]) - np.interp(sv - .5, Ls, Pl[:, 1])]
            tg /= np.linalg.norm(tg, axis=1, keepdims=True); nr = np.c_[-tg[:, 1], tg[:, 0]]; nr *= np.sign(((p - cen) * nr).sum(1))[:, None]; return p, tg, nr
        def uin_of(sv): f = sv / Ls[-1]; return (1 - f) if key == "-1" else f
        # профили с фото: угол к нормали (+ к внешнему уголку) и длина в кадре
        uu, al, lp = [], [], []
        for st_ in ST[key][br]:
            q = np.array(st_["pts"]); j = np.argmin(np.linalg.norm(Pl - q[0], axis=1)); sv = Ls[j]; p, tg, nr = at(np.array([sv]))
            outer = -1 if key == "-1" else 1                                         # её правый: внешний уголок слева (−x)
            tvo = tg[0] * np.sign(tg[0, 0] * outer + 1e-9); v_ = q[-1] - q[0]; v_ /= np.linalg.norm(v_)
            uu.append(uin_of(sv)); al.append(np.arctan2(v_ @ tvo, v_ @ nr[0])); lp.append(np.sum(np.linalg.norm(np.diff(q, axis=0), axis=1)))
        uu, al, lp = np.array(uu), np.array(al), np.array(lp)
        N = int(E("NU", 150) if br == "up" else E("NL", 70)); up = br == "up"
        # корни вдоль века: плотность ниже у внутреннего уголка (у нижнего — и у внешнего)
        sv_all = np.linspace(1.5, Ls[-1] - 1.5, 4000); ui = uin_of(sv_all)
        dens = np.clip((ui - (0.04 if up else 0.18)) / (0.2 if up else 0.2), 0, 1) * (1 if up else np.clip((0.98 - ui) / 0.08, 0, 1))
        cdf = np.cumsum(dens); cdf /= cdf[-1]; svs = np.interp((np.arange(N) + rng.random(N)) / N, cdf, sv_all)
        made = 0; lens = []
        for sv in svs:
            u = uin_of(sv); p, tg, nr = at(np.array([sv])); p, tg, nr = p[0], tg[0], nr[0]
            row = rng.integers(0, 3 if up else 2); r0 = (E("R0U", 0.7) if up else E("R0L", 1.6)) + row * E("ROW", 0.35) + rng.normal(0, 0.1)
            q0 = p + nr * r0; o = unproj(q0[None], np.array([-0.3]))[0]; h = bvhS.ray_cast(Vector(o), Vector(fwd))
            if h[0] is None or h[1].dot(Vector(fwd)) > 0: continue
            R = np.array(h[0][:]) + fwd * E("EMB", 0.00012)
            al_u = float(kreg(np.array([u]), uu, al, 0.07)[0]) if len(uu) else 0.0; lp_u = float(kreg(np.array([u]), uu, lp, 0.07)[0]) if len(uu) else 8.0
            outer = -1 if key == "-1" else 1; tvo = tg * np.sign(tg[0] * outer + 1e-9)
            ang = al_u + np.radians(rng.normal(0, E("AJ", 5))); d2 = np.cos(ang) * nr + np.sin(ang) * tvo; aa = d2[0] * rgt + d2[1] * dn; aa /= np.linalg.norm(aa)
            if up: L = (E("LU0", 7.0) + E("LU1", 4.0) * np.clip((u - 0.1) / 0.6, 0, 1) - 1.0 * np.clip((u - 0.9) / 0.1, 0, 1)) * 1e-3 * (0.9 + 0.2 * rng.random())
            else: L = (E("LL0", 5.0) + E("LL1", 2.0) * np.clip((u - 0.3) / 0.4, 0, 1)) * 1e-3 * (0.9 + 0.2 * rng.random())
            curl = np.radians(E("CURLU", 55) if up else E("CURLL", 22)); Lp_m = lp_u / s * (0.85 + 0.3 * rng.random())
            ns = int(E("NP", 12)); ss = np.linspace(0, 1, ns)
            def shape(phi0):
                phi = phi0 + curl * ss ** 1.5; ds = L / (ns - 1); d = np.cos(phi)[:, None] * toV[None] + np.sin(phi)[:, None] * aa[None]
                P = R + np.r_[np.zeros((1, 3)), np.cumsum(d[:-1] * ds, axis=0)]; return P
            lo_, hi_ = 0.0, np.radians(85)
            for _ in range(30):                                                   # φ0: длина в кадре = как на фото
                mid = 0.5 * (lo_ + hi_); P = shape(mid); pl = np.sum(np.linalg.norm(np.diff((P - Xc) @ np.c_[rgt, dn], axis=0), axis=1))
                if pl < Lp_m: lo_ = mid
                else: hi_ = mid
            P = shape(0.5 * (lo_ + hi_)); curves.append(P); made += 1; lens.append(L * 1e3)
            r0_ = E("RU", 0.00005) if up else E("RL", 0.00003); radii.append(np.maximum(r0_ * (1 - ss ** 1.6), 0.000004)); mel.append(E("MU", 0.93) if up else E("ML", 0.8))
        stat[(key, br)] = (made, np.mean(lens) if lens else 0)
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
hb.parametrization = 'MELANIN'; nt.links.new(an.outputs["Fac"], hb.inputs["Melanin"]); hb.inputs["Melanin Redness"].default_value = E("MR", 0.45)
hb.inputs["Roughness"].default_value = E("HR", 0.3); hb.inputs["Radial Roughness"].default_value = 0.3; nt.links.new(hb.outputs[0], out.inputs["Surface"]); hc.materials.append(m)
for (k_, b_), (n_, l_) in stat.items(): print("ресницы, глаз %s, %s: %d шт., длина сред %.1f мм" % ("её правый" if k_ == "-1" else "её левый", "верх" if b_ == "up" else "низ", n_, l_))
print("подняты из кожи/глаза точек %d, внутри осталось %d" % (fixed, bad))
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
