"""Объёмные брови и ресницы отдельными волосками (кривые).
Брови: корни ставятся на поверхность модели там, где на изображении бровь тёмная (густота по яркости пикселей), направление —
по ходу роста (у переносицы вверх, дальше вдоль брови, верхний и нижний край сходятся к оси). Ресницы: по краю век.
python brows_lashes.py -- src.blend dst.blend"""
import bpy, sys, os, json, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
for nm in ("brows", "lashes"):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
o = bpy.data.objects["cm_reom"]; dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh(); ev.calc_loop_triangles()
co = np.array([v.co[:] for v in ev.vertices]); tri = np.array([t.vertices[:] for t in ev.loop_triangles]); tm = np.array([t.material_index for t in ev.loop_triangles])
ft = tri[tm == 3]; bvh = BVHTree.FromPolygons(co.tolist(), ft.tolist())
eyec = {sg: co[np.unique(tri[tm == 0])][(co[np.unique(tri[tm == 0])][:, 0] * sg > 0)].mean(0) for sg in (-1, 1)}
D = json.load(open(S + "nw/lm.json")); lm = np.array(D["lm"]); W, H = D["w"], D["h"]
Qc = np.load(S + "reom/Qc.npy"); qi = list(np.load(S + "reom/Qidx.npy")); Q = {i: Qc[k] for k, i in enumerate(qi)}
A, *_ = np.linalg.lstsq(np.c_[Qc, np.ones(len(Qc))], lm[qi, :2], rcond=None); RES = lm[qi, :2] - np.c_[Qc, np.ones(len(Qc))] @ A
def proj(X, sig=0.010):
    out = np.c_[X, np.ones(len(X))] @ A; d2 = ((X[:, None, :] - Qc[None]) ** 2).sum(-1); Wt = np.exp(-d2 / (2 * sig * sig)); return out + (Wt @ RES) / (Wt.sum(1, keepdims=True) + 0.05)
ph = np.asarray(Image.open(S + "nw/photo.jpg").convert("RGB")).astype(np.float32) / 255; lum = ph @ np.array([0.3, 0.59, 0.11])
def sm(x, a_, b_): t = np.clip((x - a_) / (b_ - a_), 0, 1); return t * t * (3 - 2 * t)
rng = np.random.default_rng(5)
def surf(p):
    l_, n_, _, _ = bvh.find_nearest(Vector(p)); n_ = np.array(n_); l_ = np.array(l_)
    return l_, n_
def poly_param(P, x):
    """Ближайшая точка ломаной P: параметр 0..1 вдоль длины, сама точка, касательная."""
    seg = P[1:] - P[:-1]; L = np.linalg.norm(seg, axis=1); cum = np.r_[0, np.cumsum(L)]; best = (1e9, 0, None, None)
    for k in range(len(seg)):
        t = np.clip(np.dot(x - P[k], seg[k]) / (L[k] ** 2), 0, 1); q = P[k] + seg[k] * t; d = np.linalg.norm(x - q)
        if d < best[0]: best = (d, (cum[k] + t * L[k]) / cum[-1], q, seg[k] / L[k])
    return best
strands = {"brows": [], "lashes": []}
# ------------------------------------------------ брови
BROWS = [([107, 66, 105, 63, 70], [55, 65, 52, 53, 46]), ([336, 296, 334, 293, 300], [285, 295, 282, 283, 276])]      # от переносицы к виску: верхний и нижний ряд
P0, P1, P2 = co[ft[:, 0]], co[ft[:, 1]], co[ft[:, 2]]; cen = (P0 + P1 + P2) / 3; area = np.linalg.norm(np.cross(P1 - P0, P2 - P0), axis=1) / 2
for up_ids, lo_ids in BROWS:
    U = np.array([Q[i] for i in up_ids]); Lo = np.array([Q[i] for i in lo_ids]); mid = (U + Lo) / 2
    ext = mid[-1] + (mid[-1] - mid[-2]) * 0.9; mid = np.vstack([mid[0] + (mid[0] - mid[1]) * 0.25, mid, ext])           # хвост брови длиннее разметки
    near = np.array([poly_param(mid, c)[0] for c in cen]) < 0.010; idx = np.nonzero(near)[0]; pr = area[idx] / area[idx].sum()
    NCAND = 26000; fi = idx[rng.choice(len(idx), NCAND, p=pr)]; u, v = rng.random(NCAND), rng.random(NCAND); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
    X = P0[fi] + (P1[fi] - P0[fi]) * u[:, None] + (P2[fi] - P0[fi]) * v[:, None]
    uv = proj(X); px = np.clip((uv[:, 0] * W).astype(int), 0, W - 1); py = np.clip((uv[:, 1] * H).astype(int), 0, H - 1)
    ref = np.percentile(lum[py, px], 80); dark = np.clip((ref - lum[py, px]) / (0.40 * ref) - 0.18, 0, 1) / 0.82                      # 0 — кожа, 1 — самая густая часть брови
    thick = np.linalg.norm(U - Lo, axis=1).mean()
    pp = [poly_param(mid, x_) for x_ in X]; tt = np.array([q_[1] for q_ in pp]); dd = np.array([q_[0] for q_ in pp])
    band = (dd < 0.62 * thick * (1.0 - 0.45 * sm(tt, 0.55, 1.0))) & (tt > 0.02) & (tt < 0.985)          # полоса брови; к хвосту уже
    hairpx = lum[py, px] < 0.30                                                                         # пиксели причёски (почти чёрные) — не бровь
    acc = (rng.random(NCAND) < dark ** 1.6 * 0.20) & band & ~(hairpx & (tt > 0.7)); X = X[acc]; dk = dark[acc]
    if len(X) > 620: sel_ = rng.choice(len(X), 620, replace=False); X = X[sel_]; dk = dk[sel_]
    for x, d_ in zip(X, dk):
        dist, t, q, tan = poly_param(mid, x); l_, n_ = surf(x)
        if n_[1] > 0: n_ = -n_
        al = tan - n_ * np.dot(tan, n_); al /= np.linalg.norm(al)                                # вдоль брови (к виску), в касательной плоскости
        ac = np.cross(n_, al); ac = ac if ac[2] > 0 else -ac                                      # поперёк, вверх
        vv = np.clip(np.dot(x - q, ac) / (0.5 * thick), -1, 1)                                    # −1 нижний край … +1 верхний
        head = 1 - sm(t, 0.08, 0.32)                                                              # у переносицы волоски растут вверх
        beta = math.radians(head * 52 + (1 - head) * (-24 * vv) + rng.normal(0, 5))
        dvec = al * math.cos(beta) + ac * math.sin(beta)
        Ln = (0.0056 - 0.0022 * t) * (0.85 + 0.3 * d_) * (1 + 0.10 * rng.normal())
        pts = []
        for tau in np.linspace(0, 1, 6):
            l2, n2 = surf(x + dvec * Ln * tau)
            if n2[1] > 0: n2 = -n2
            pts.append(l2 + n2 * (0.00012 + 0.00055 * math.sin(math.pi * min(1.0, tau * 0.9)) * (0.5 + 0.5 * rng.random())))
        strands["brows"].append((np.array(pts), 0.000045))
    print("бровь: волосков", len(X))
# ------------------------------------------------ ресницы
EYES = [(-1, [33, 246, 161, 160, 159, 158, 157, 173, 133], [33, 7, 163, 144, 145, 153, 154, 155, 133]),
        (1, [263, 466, 388, 387, 386, 385, 384, 398, 362], [263, 249, 390, 373, 374, 380, 381, 382, 362])]               # от наружного угла к внутреннему
UPV = np.array([0, 0, 1.0]); FW = np.array([0, -1.0, 0])
for sg, up_ids, lo_ids in EYES:
    c = eyec[sg]; lat = np.array([float(sg), 0, 0])
    for ids, upper, n_l in ((up_ids, True, 140), (lo_ids, False, 50)):
        Pm = np.array([Q[i] for i in ids if i in Q]); seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Pm, axis=0), axis=1))]; seg /= seg[-1]
        for j in range(n_l):
            t = (0.05 + 0.85 * (j + rng.random()) / n_l) if upper else (0.10 + 0.72 * (j + rng.random()) / n_l)        # 0 — наружный угол
            p = np.array([np.interp(t, seg, Pm[:, k]) for k in range(3)])
            root, nrm = surf(p + FW * 0.0006)                                                     # край века (кожа), не яблоко
            out = root - c; out /= np.linalg.norm(out)
            prof = math.sin(math.pi * min(1.0, (1 - t) * 0.95 + 0.10)) ** 0.6                      # длиннее к наружной трети
            Ln = ((0.0062 + 0.0030 * prof) if upper else (0.0034 + 0.0016 * prof)) * 1.06 * (1 + 0.10 * rng.normal())
            phi = math.radians((38 - 50 * t) + 6 * rng.normal())                                   # веер: к наружному углу — в сторону виска
            d0 = FW * math.cos(phi) + lat * math.sin(phi)
            if upper: B1 = root + d0 * 0.50 * Ln - UPV * 0.12 * Ln; B2 = root + d0 * 0.82 * Ln + UPV * 0.42 * Ln
            else:     B1 = root + d0 * 0.45 * Ln - UPV * 0.16 * Ln; B2 = root + d0 * 0.66 * Ln - UPV * 0.48 * Ln
            taus = np.linspace(0, 1, 7); pts = np.array([(1 - u_) ** 2 * root + 2 * u_ * (1 - u_) * B1 + u_ * u_ * B2 for u_ in taus])
            strands["lashes"].append((pts, 0.000055 if upper else 0.000040))
    print("глаз %s: ресниц верхних 120, нижних 60" % ("Л" if sg < 0 else "П"))
# контроль: волоски не уходят в кожу и в глазное яблоко
def clearance(name):
    full = BVHTree.FromPolygons(co.tolist(), tri.tolist()); bad = 0; dmin = 1e9
    for pts, _ in strands[name]:
        for p in pts[1:]:
            l_, n_, _, d_ = full.find_nearest(Vector(p)); sd = (Vector(p) - l_).dot(n_); dmin = min(dmin, sd); bad += sd < 0
    print("КОНТРОЛЬ %s: точек под поверхностью %d, минимальное расстояние %.2f мм" % (name, bad, dmin * 1e3))
def fix(name):
    full = BVHTree.FromPolygons(co.tolist(), tri.tolist())
    for pts, _ in strands[name]:
        for k in range(1, len(pts)):
            l_, n_, _, d_ = full.find_nearest(Vector(pts[k])); sd = (Vector(pts[k]) - l_).dot(n_)
            if sd < 0.00015: pts[k] = np.array(l_ + n_ * 0.00015)
for nm in ("brows", "lashes"): fix(nm); clearance(nm)
def mat(name, col, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    hb.parametrization = 'COLOR'; hb.inputs["Color"].default_value = (*col, 1); hb.inputs["Roughness"].default_value = rough; hb.inputs["Radial Roughness"].default_value = 0.5; nt.links.new(hb.outputs[0], out.inputs[0]); return m
for nm, col in (("brows", (0.020, 0.014, 0.011)), ("lashes", (0.012, 0.009, 0.008))):
    st = strands[nm]; n = len(st); npt = len(st[0][0]); hc = bpy.data.hair_curves.new(nm); hc.add_curves([npt] * n)
    hc.attributes["position"].data.foreach_set("vector", np.concatenate([p for p, _ in st]).reshape(-1).astype(np.float32))
    rad = hc.attributes.get("radius") or hc.attributes.new("radius", 'FLOAT', 'POINT')
    rad.data.foreach_set("value", np.concatenate([r * (1 - 0.8 * np.linspace(0, 1, npt) ** 1.5) for _, r in st]).astype(np.float32))
    ob = bpy.data.objects.new(nm, hc); bpy.context.scene.collection.objects.link(ob); hc.materials.append(mat("ny_" + nm, col, 0.4))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
