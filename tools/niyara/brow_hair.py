"""Брови из настоящих волосков (как на макрофото заказчика): тонкие, сужаются к кончику, плавные дуги, густо и внахлёст.
Направление роста — с фото: поле из найденных штрихов (reom/brow_strands.json, корень→кончик), сглажено (σ=FS px). Корни — по области брови
(reom/brow_mask_*.npz) с плотностью по тёмности брови на фото, с наименьшим шагом MD px; число — NB на 1000 px² области. Волосок растёт
по полю (шаг 0.4 px) на длину LB мм (±25 %, у головки короче), затем сглаживается. Каждая точка — лучом камеры фото на кожу; над кожей
волос поднят навстречу камере (проекция не сдвигается): корень в коже, середина на HB мм, кончик ниже. Толщина: RB0 у корня → тонкий кончик.
Материал — волосяной (Principled Hair, цвет с фото под волоском, ×BK). python brow_hair.py -- in.blend out.blend"""
import bpy, sys, os, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d)); rng = np.random.default_rng(7)
ph = Image.open(S + "nw/photo_clean.jpg"); PW, PH = ph.size; phA = np.asarray(ph.convert("RGB")).astype(np.float32) / 255
A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); ST = json.load(open(S + "reom/brow_strands.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
Xc = np.array(json.load(open(S + "reom/cam_fixed.json"))["Xc"])
def unproj(uv, t): return Xc + ((uv[:, 0:1] - PW / 2) / s) * rgt + ((uv[:, 1:2] - PH / 2) / s) * dn + t[:, None] * fwd
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); sc = bpy.context.scene
for nm in ("brows3d", "brows3d_R", "brows3d_L", "brows", "brows_R", "brows_L"):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
bo = bpy.data.objects["body_hunter"]; me = bo.data
sub = bo.modifiers.get("sub"); lv0 = sub.levels; sub.levels = sub.render_levels
dg = bpy.context.evaluated_depsgraph_get(); em = bo.evaluated_get(dg).to_mesh()
eyem = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil", "ny_corner")}
V = np.array([v.co[:] for v in em.vertices]); polys = [p.vertices[:] for p in em.polygons]; pm = np.array([p.material_index for p in em.polygons])
bvhS = BVHTree.FromPolygons(V.tolist(), [p for p, m in zip(polys, pm) if m not in eyem]); bvhA = BVHTree.FromPolygons(V.tolist(), polys)
bo.evaluated_get(dg).to_mesh_clear(); sub.levels = lv0
def skin_depth(q):
    o = unproj(q[None], np.array([-0.3]))[0]; h = bvhS.ray_cast(Vector(o), Vector(fwd))
    return None if (h[0] is None or h[1].dot(Vector(fwd)) > 0) else (np.array(h[0][:]) - Xc) @ fwd
def samp(img, P): return ndi.map_coordinates(img, [P[..., 1], P[..., 0]], order=1, mode="nearest")
curves = []; radii = []; cols = []; stat = {}
for side in ("R", "L"):
    Z = np.load(S + "reom/brow_mask_%s.npz" % side); M = Z["mask"]; x0, y0 = int(Z["x0"]), int(Z["y0"]); T = Z["T"]; H, W = M.shape
    # поле направлений из штрихов фото (корень → кончик)
    num = np.zeros((H, W, 2)); den = np.zeros((H, W))
    for st_ in ST[side]:
        q = np.array(st_["pts"]); tv = np.gradient(q, axis=0); tv /= np.linalg.norm(tv, axis=1, keepdims=True) + 1e-9
        for (x, y), t_ in zip(q, tv):
            ix, iy = int(x - x0), int(y - y0)
            if 0 <= ix < W and 0 <= iy < H: num[iy, ix] += t_; den[iy, ix] += 1
    fs = E("FS", 3.0); nx_ = ndi.gaussian_filter(num[..., 0], fs); ny_ = ndi.gaussian_filter(num[..., 1], fs); dd = ndi.gaussian_filter(den, fs)
    nx2 = ndi.gaussian_filter(num[..., 0], fs * 3); ny2 = ndi.gaussian_filter(num[..., 1], fs * 3); dd2 = ndi.gaussian_filter(den, fs * 3)
    wv = np.clip(dd / (dd.max() * 0.05 + 1e-9), 0, 1); fx = wv * nx_ / (dd + 1e-9) + (1 - wv) * nx2 / (dd2 + 1e-9); fy = wv * ny_ / (dd + 1e-9) + (1 - wv) * ny2 / (dd2 + 1e-9)
    nn = np.hypot(fx, fy) + 1e-9; fx /= nn; fy /= nn
    # корни: плотность по тёмности брови
    Dn = np.clip(T / (np.percentile(T[M], 90) + 1e-9), 0, 1) ** E("GAM", 1.2) * M; N = int(E("NB", 110) * M.sum() / 1000)
    cand = np.argwhere(Dn > 0.05); w = Dn[cand[:, 0], cand[:, 1]]; pick = rng.choice(len(cand), size=min(len(cand), N * 4), replace=False, p=w / w.sum())
    roots = []
    for k in pick:
        p = cand[k][::-1] + rng.random(2)
        if all(np.hypot(*(p - r)) >= E("MD", 0.7) for r in roots[-400:]): roots.append(p)
        if len(roots) >= N: break
    head = Z["head"] - [x0, y0]; tail = Z["tail"] - [x0, y0]; ax = (tail - head); BL = np.linalg.norm(ax); ax /= BL
    Md = ndi.binary_dilation(M, iterations=int(E("MDIL", 2))) if int(E("MDIL", 2)) > 0 else M.copy()
    nh = 0; lens = []
    for r in roots:
        f_ax = ((r - head) @ ax) / BL; Lmm = E("LB", 5.5) * (0.75 + 0.5 * rng.random()) * (0.7 if f_ax < 0.15 else 1.0); Lp = Lmm * s / 1000
        pts = [r.copy()]; jit = np.radians(rng.normal(0, E("JIT", 4)))
        cj, sj = np.cos(jit), np.sin(jit)
        for _ in range(int(Lp / 0.4)):
            q = pts[-1]; d1 = np.array([samp(fx, q[None])[0], samp(fy, q[None])[0]]); d1 = np.array([cj * d1[0] - sj * d1[1], sj * d1[0] + cj * d1[1]])
            qm = q + d1 * 0.2; d2 = np.array([samp(fx, qm[None])[0], samp(fy, qm[None])[0]]); d2 = np.array([cj * d2[0] - sj * d2[1], sj * d2[0] + cj * d2[1]])
            nq = q + d2 / (np.linalg.norm(d2) + 1e-9) * 0.4
            if not (0 <= nq[0] < W - 1 and 0 <= nq[1] < H - 1) or not Md[int(nq[1]), int(nq[0])]: break
            pts.append(nq)
        P = np.array(pts) + [x0, y0]
        if len(P) < 6: continue
        sg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; ff = np.linspace(0, 1, int(E("NP", 10)))
        P = np.c_[ndi.gaussian_filter1d(P[:, 0], 2, mode="nearest"), ndi.gaussian_filter1d(P[:, 1], 2, mode="nearest")]
        Qs = np.c_[np.interp(ff * sg[-1], sg, P[:, 0]), np.interp(ff * sg[-1], sg, P[:, 1])]
        tz = [skin_depth(q) for q in Qs]
        if any(t_ is None for t_ in tz): continue
        lift = E("HB", 0.00035) * np.sin(np.pi * np.clip(ff * 0.85, 0, 1)) ** 0.8; lift[0] = -E("EMB", 0.0001)
        P3 = unproj(Qs, np.array(tz) - lift); curves.append(P3)
        radii.append(np.maximum(E("RB0", 0.000035) * (1 - ff ** 2.0), 0.000003))
        c_ = np.stack([ndi.map_coordinates(phA[..., ch], [Qs[:, 1] - .5, Qs[:, 0] - .5], order=1) for ch in range(3)], 1); lum = c_.mean(1); cs = c_[lum <= np.median(lum)].mean(0)
        cols.append(np.tile(np.where(cs > 0.04045, ((cs + 0.055) / 1.055) ** 2.4, cs / 12.92) * E("BK", 0.6), (len(Qs), 1))); nh += 1; lens.append(np.sum(np.linalg.norm(np.diff(P3, axis=0), axis=1)) * 1e3)
    stat[side] = (nh, len(roots), np.mean(lens))
fixed = 0
for _ in range(8):
    nf = 0
    for c_ in curves:
        for j in range(1, len(c_)):
            loc, nrm, _, d = bvhA.find_nearest(Vector(c_[j]))
            if loc is not None and (Vector(c_[j]) - loc).dot(nrm) < 0.00003: c_[j] = c_[j] - fwd * 0.00004; nf += 1
    fixed += nf
    if nf == 0: break
hc = bpy.data.hair_curves.new("brows3d"); hc.add_curves([len(c) for c in curves])
hc.attributes["position"].data.foreach_set("vector", np.concatenate(curves).astype(np.float32).ravel())
if "radius" not in hc.attributes: hc.attributes.new("radius", 'FLOAT', 'POINT')
hc.attributes["radius"].data.foreach_set("value", np.concatenate(radii).astype(np.float32))
ca = hc.attributes.new("hair_col", 'FLOAT_COLOR', 'POINT'); CC = np.concatenate(cols); ca.data.foreach_set("color", np.c_[CC, np.ones(len(CC))].astype(np.float32).ravel())
ob = bpy.data.objects.new("brows3d", hc); sc.collection.objects.link(ob)
m = bpy.data.materials.new("brows3d_mat"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); out = nt.nodes.new("ShaderNodeOutputMaterial"); an = nt.nodes.new("ShaderNodeAttribute"); an.attribute_type = 'GEOMETRY'; an.attribute_name = "hair_col"
if os.environ.get("BPAR", "MELANIN") == "COLOR": hb.parametrization = 'COLOR'; nt.links.new(an.outputs["Color"], hb.inputs["Color"])
else:                                                                           # тёмно-коричневый волос (как на макрофото заказчика)
    hb.parametrization = 'MELANIN'; hb.inputs["Melanin"].default_value = E("BMEL", 0.8); hb.inputs["Melanin Redness"].default_value = E("BRED", 0.55)
hb.inputs["Roughness"].default_value = E("HR", 0.4); hb.inputs["Radial Roughness"].default_value = 0.35
nt.links.new(hb.outputs[0], out.inputs["Surface"]); hc.materials.append(m)
print("брови волосками: её правая — %d волосков (корней %d), длина сред %.1f мм; её левая — %d (корней %d), длина %.1f мм; подняты над кожей %d точек" % (*stat["R"], *stat["L"], fixed))
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
