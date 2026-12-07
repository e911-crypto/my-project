"""Верхние ресницы — сплошной ряд настоящих волосков (как у человека и по справке заказчика: 120–200 шт., 8–12 мм, подкручены),
который сам по себе повторяет ресницы фото ИИ 1 (нарисованные стёрты — lash_inpaint.py). По дуге века u (0 — внутренний уголок,
1 — наружный): направление в кадре — сглаженное поле по шипам фото (reom/lash_strands.json: начало и конец шипа отдельно, к уголкам —
веером: внутрь у носа, наружу у виска); видимая длина — огибающая ресниц фото h(u) (reom/lash_field.npz); густота — по тёмности фото
(масса / длина) + минимум. Корни — по кромке века в 2–3 ряда, чуть врозь; в 3D волосок выходит из века вперёд к зрителю и загибается
вверх (вперёд всего F = √(L² − Lвид²)). Пучки по CMIN–CMAX соседних волосков (кончики сходятся, как на фото — шипы). Нижние ресницы берутся из входного файла как есть.
Проверка: ни одна точка не в коже и не в глазу. python lash_row.py -- in.blend out.blend"""
import bpy, sys, os, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d)); rng = np.random.default_rng(int(E("SEED", 5)))
PW, PH = Image.open(S + "nw/photo_clean.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); CJ = json.load(open(S + "reom/eye_contour.json")); ST = json.load(open(S + "reom/lash_strands.json"))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
Xc = np.array(json.load(open(S + "reom/cam_fixed.json"))["Xc"]); FD = np.load(S + "reom/lash_field.npz")
def proj(P): return np.c_[PW / 2 + ((P - Xc) @ rgt) * s, PH / 2 + ((P - Xc) @ dn) * s]
def unproj(uv, t): return Xc + ((uv[:, 0:1] - PW / 2) / s) * rgt + ((uv[:, 1:2] - PH / 2) / s) * dn + t[:, None] * fwd
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); sc = bpy.context.scene
# поверхность для корней и проверки: плотная голова (если есть) или тело со сглаживанием
hd = bpy.data.objects.get("head_dense")
if hd is not None:
    me = hd.data; V = np.array([v.co[:] for v in me.vertices]); polys = [p.vertices[:] for p in me.polygons]; pm = np.array([p.material_index for p in me.polygons]); mats = me.materials
else:
    bo = bpy.data.objects["body_hunter"]; sub = bo.modifiers.get("sub"); lv0 = sub.levels; sub.levels = sub.render_levels
    dg = bpy.context.evaluated_depsgraph_get(); em = bo.evaluated_get(dg).to_mesh(); mats = bo.data.materials
    V = np.array([v.co[:] for v in em.vertices]); polys = [p.vertices[:] for p in em.polygons]; pm = np.array([p.material_index for p in em.polygons]); bo.evaluated_get(dg).to_mesh_clear(); sub.levels = lv0
eyem = {i for i, m in enumerate(mats) if m and m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil", "ny_corner")}
bvhS = BVHTree.FromPolygons(V.tolist(), [p for p, m in zip(polys, pm) if m not in eyem]); bvhA = BVHTree.FromPolygons(V.tolist(), polys)
# нижние ресницы — из входного файла
old = bpy.data.objects.get("lashes3d"); low_c, low_r, low_m = [], [], []
if old is not None:
    hc0 = old.data; npts = np.array([c_.points_length for c_ in hc0.curves]); LP = np.zeros((int(npts.sum()), 3)); hc0.attributes["position"].data.foreach_get("vector", LP.ravel()); LP = LP.reshape(-1, 3)
    RR = np.zeros(len(LP)); hc0.attributes["radius"].data.foreach_get("value", RR); MM = np.zeros(len(npts)); hc0.attributes["melanin"].data.foreach_get("value", MM)
    st0 = np.r_[0, np.cumsum(npts)[:-1]]
    for i, (s0, n_) in enumerate(zip(st0, npts)):
        r = proj(LP[s0][None])[0]; key = "-1" if LP[s0][0] < 0 else "1"; U = np.array(CJ[key]["up"]); Lw = np.array(CJ[key]["lo"])
        if r[1] > 0.5 * (np.interp(r[0], U[:, 0], U[:, 1]) + np.interp(r[0], Lw[:, 0], Lw[:, 1])): low_c.append(LP[s0:s0 + n_].copy()); low_r.append(RR[s0:s0 + n_].copy()); low_m.append(MM[i])
    bpy.data.objects.remove(old)
def ksmooth(x, xi, yi, wi, sg):                                            # ядерное сглаживание по u
    w = wi[None] * np.exp(-0.5 * ((x[:, None] - xi[None]) / sg) ** 2); return (w * yi[None]).sum(1) / np.maximum(w.sum(1), 1e-9)
curves, radii, mel, stat = [], [], [], {}
for key in ("-1", "1"):
    P = FD[key + "_P"]; nr = FD[key + "_nr"]; u = FD[key + "_u"]; h = FD[key + "_h"]; mass = FD[key + "_mass"]; ns = len(P)
    tg = np.gradient(P, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; to = tg * (1 if u[-1] > u[0] else -1)      # касательная к наружному уголку
    # поле направлений по шипам: угол от нормали века к наружному уголку (+), отдельно у корня и у кончика
    us, a_s, a_e = [], [], []
    for st_ in ST[key]["up"]:
        q = np.array(st_["pts"]);
        if len(q) < 4: continue
        i = int(np.argmin(np.linalg.norm(P - q[0], axis=1))); n_, t_ = nr[i], to[i]; m3 = max(2, len(q) // 3)
        d0 = q[m3] - q[0]; d1 = q[-1] - q[-1 - m3]
        us.append(u[i]); a_s.append(np.arctan2(d0 @ t_, d0 @ n_)); a_e.append(np.arctan2(d1 @ t_, d1 @ n_))
    us, a_s, a_e = map(np.array, (us, a_s, a_e))
    anc_u = np.array([0.0, 0.04, 0.97, 1.0]); anc_a = np.radians([E("AIN", -45), E("AIN", -45) * 0.8, E("AOUT", 70), E("AOUT", 70)]); anc_w = np.full(4, E("AW", 0.6))
    xu = np.r_[us, anc_u]; w_ = np.r_[np.ones(len(us)), anc_w]
    fs = ksmooth(u, xu, np.r_[a_s, anc_a], w_, E("SGU", 0.08)); fe = ksmooth(u, xu, np.r_[a_e, anc_a], w_, E("SGU", 0.08))
    hl = np.maximum(ndi.gaussian_filter1d(h, 2 * 3, mode="nearest"), E("HMIN", 1.5))
    Lp = hl / np.maximum(np.cos(0.5 * (fs + fe)), 0.35) * E("EXTU", 1.1)                   # видимая длина вдоль волоска (кончики бледнеют)
    dens = ndi.gaussian_filter1d(mass / np.maximum(hl, 1.0), 3 * 3, mode="nearest"); dens = (dens / dens.max()) ** E("DP", 1.0) + E("DMIN", 0.25)
    dens *= np.clip(np.minimum(u, 1 - u) / E("UEND", 0.03), 0, 1)                           # у самых уголков корней нет
    # цели пучков: шипы фото (как есть, продлены на EXTS — кончики на фото бледнеют) + пучки в промежутках по полю направлений
    Ls_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; ok_ = np.where(dens > 0)[0]
    def resamp(q, n):
        sg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = np.linspace(0, sg[-1], n); return np.c_[np.interp(t, sg, q[:, 0]), np.interp(t, sg, q[:, 1])]
    NPT = int(E("NP", 14)); ff = np.linspace(0, 1, NPT); T_i, T_q, T_k = [], [], []
    for st_ in ST[key]["up"]:
        q = np.array(st_["pts"])
        if len(q) < 4: continue
        i = int(np.argmin(np.linalg.norm(P - q[0], axis=1)))
        if dens[i] <= 0: continue
        sg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; dE = q[-1] - q[max(0, len(q) - 5)]; dE /= np.linalg.norm(dE) + 1e-9
        q = np.r_[q, (q[-1] + dE * sg[-1] * (E("EXTS", 1.2) - 1))[None]]; T_i.append(i); T_q.append(resamp(q, NPT)); T_k.append(1)
    SP = E("SP", 3.6)
    for sv_ in np.arange(Ls_[ok_[0]], Ls_[ok_[-1]] + 1e-6, SP / 4):
        if len(T_i) and np.min(np.abs(Ls_[np.array(T_i)] - sv_)) < SP: continue
        i = int(np.argmin(np.abs(Ls_ - sv_))); lp = Lp[i] * (E("LMIN", 0.75) + (1 - E("LMIN", 0.75)) * rng.random())
        ang = fs[i] + (fe[i] - fs[i]) * ff + rng.normal(0, np.radians(E("AJ", 6)))
        dirs = np.cos(ang)[:, None] * nr[i][None] + np.sin(ang)[:, None] * to[i][None]
        T_i.append(i); T_q.append(P[i][None] + np.r_[np.zeros((1, 2)), np.cumsum(0.5 * (dirs[1:] + dirs[:-1]) * (lp / (NPT - 1)), 0)]); T_k.append(0)
    o_ = np.argsort(Ls_[np.array(T_i)]); T_i = [T_i[k] for k in o_]; T_q = [T_q[k] for k in o_]; T_k = [T_k[k] for k in o_]
    tsv = Ls_[np.array(T_i)]; lo_ = Ls_[ok_[0]]; hi_ = Ls_[ok_[-1]]
    edges = np.r_[lo_, 0.5 * (tsv[1:] + tsv[:-1]), hi_]                     # своя часть кромки у каждого пучка
    share = np.array([dens[(Ls_ >= edges[k]) & (Ls_ < edges[k + 1])].sum() for k in range(len(T_i))]); share /= share.sum()
    N = int(E("NU", 160)); cnt = np.maximum(1, np.round(share * N)).astype(int)
    hairs = []
    for k, (i, q, nc) in enumerate(zip(T_i, T_q, cnt)):
        for _ in range(nc):
            ea = max(edges[k], tsv[k] - E("RSP", 1.0)); eb = min(edges[k + 1], tsv[k] + E("RSP", 1.0))      # корни пучка — кучно у его корня
            sv_ = ea + (eb - ea) * rng.random(); j = int(np.argmin(np.abs(Ls_ - sv_)))
            row = int(rng.integers(0, 3)); root2 = P[j] + nr[j] * (E("R0U", 0.6) + row * E("ROW", 0.3))
            lf = E("LF0", 0.85) + (1 - E("LF0", 0.85)) * rng.random()
            path = q[0][None] + (q - q[0][None]) * lf
            path = path + (root2 - q[0])[None] * ((1 - ff) ** E("CP", 2.0))[:, None] + rng.normal(0, E("TJ", 0.3), 2)[None] * (ff ** 2)[:, None]
            uu = u[j]; L = (E("LU0", 6.0) + (E("LU1", 10.5) - E("LU0", 6.0)) * np.clip(uu / 0.55, 0, 1) - E("LUD", 1.0) * np.clip((uu - 0.85) / 0.15, 0, 1)) * 1e-3 * (0.88 + 0.24 * rng.random())
            fh = E("LH0", 0.55) + (1 - E("LH0", 0.55)) * np.clip(ndi.gaussian_filter1d(h, 6, mode="nearest")[j] / E("LHH", 3.0), 0, 1)   # где на фото ресниц не видно (у внутреннего уголка) — короче и тоньше
            hairs.append([j, root2, path, ff, L * fh, fh])
    us = np.array([t for t in T_k]); us = np.r_[np.where(us == 1)[0]]
    nh = 0; lens = []; miss = 0
    for i, root2, path, ff, L, fh in hairs:
        o = unproj(root2[None], np.array([-0.3]))[0]; hit = bvhS.ray_cast(Vector(o), Vector(fwd))
        if hit[0] is None or hit[1].dot(Vector(fwd)) > 0: miss += 1; continue
        t0 = (np.array(hit[0][:]) - Xc) @ fwd + E("EMB", 0.00012)
        Lpm = np.sum(np.linalg.norm(np.diff(path, axis=0), axis=1)) / s; F = np.sqrt(max(L ** 2 - Lpm ** 2, 0)) * E("FK", 0.95)
        fw = F * (1 - (1 - ff) ** E("FP", 2.2)); P3 = unproj(path, t0 - fw)
        curves.append(P3); radii.append(np.maximum(E("RU", 0.000045) * fh * (1 - ff ** E("TP", 1.6)), 0.000004)); mel.append(E("MU", 0.92)); nh += 1
        lens.append(np.sum(np.linalg.norm(np.diff(P3, axis=0), axis=1)) * 1e3)
    stat[key] = (nh, miss, np.mean(lens), np.percentile(lens, 10), np.percentile(lens, 90), "%d по шипам фото + %d в промежутках" % (sum(T_k), len(T_k) - sum(T_k)))
# ни одной точки в коже / в глазу: поднять к зрителю
fixed = 0
for _ in range(15):
    nf = 0
    for c_ in curves:
        for j in range(1, len(c_)):
            loc, nrm, _, d = bvhA.find_nearest(Vector(c_[j]))
            if loc is not None and (Vector(c_[j]) - loc).dot(nrm) < 0.00004: c_[j:] = c_[j:] - fwd * 0.00005; nf += 1; break
    fixed += nf
    if nf == 0: break
inside = lambda c_: sum(1 for j in range(1, len(c_)) if (lambda r: r[0] is not None and (Vector(c_[j]) - r[0]).dot(r[1]) < 0.00003)(bvhA.find_nearest(Vector(c_[j]))))
bad_up = sum(inside(c_) for c_ in curves); bad_lo = sum(inside(c_) for c_ in low_c)
allc = curves + low_c; allr = radii + low_r; allm = mel + low_m
hc = bpy.data.hair_curves.new("lashes3d"); hc.add_curves([len(c) for c in allc])
hc.attributes["position"].data.foreach_set("vector", np.concatenate(allc).astype(np.float32).ravel())
if "radius" not in hc.attributes: hc.attributes.new("radius", 'FLOAT', 'POINT')
hc.attributes["radius"].data.foreach_set("value", np.concatenate(allr).astype(np.float32))
ma = hc.attributes.new("melanin", 'FLOAT', 'CURVE'); ma.data.foreach_set("value", np.array(allm, np.float32))
ob = bpy.data.objects.new("lashes3d", hc); sc.collection.objects.link(ob)
m = bpy.data.materials.get("lashes3d_mat")
if m is None:
    m = bpy.data.materials.new("lashes3d_mat"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); out = nt.nodes.new("ShaderNodeOutputMaterial"); an = nt.nodes.new("ShaderNodeAttribute"); an.attribute_type = 'GEOMETRY'; an.attribute_name = "melanin"
    hb.parametrization = 'MELANIN'; nt.links.new(an.outputs["Fac"], hb.inputs["Melanin"]); hb.inputs["Melanin Redness"].default_value = 0.5
    hb.inputs["Roughness"].default_value = 0.3; hb.inputs["Radial Roughness"].default_value = 0.3; nt.links.new(hb.outputs[0], out.inputs["Surface"])
hc.materials.append(m)
for k_, (n_, mi, lm, l10, l90, nsp) in stat.items(): print("верхние ресницы, глаз %s: волосков %d (корень мимо кожи: %d), длина сред %.1f мм (10%%: %.1f, 90%%: %.1f), пучков %s" % ("её правый" if k_ == "-1" else "её левый", n_, mi, lm, l10, l90, nsp))
print("нижние ресницы из входного файла: %d; поднято точек: %d; внутри кожи/глаза осталось: верх %d, низ %d" % (len(low_c), fixed, bad_up, bad_lo))
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
