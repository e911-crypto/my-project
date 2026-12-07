"""Форма черепа, затылка и шеи сзади по силуэтам всех кадров без волос (камеры ref3/cams.json): сдвиг каждой вершины головы
по нормали (плотное поле, сглаживание по соседям), лицо спереди не трогается. python dense_skull.py -- src dst [проходов=4]"""
import bpy, sys, os, json, numpy as np
from scipy import ndimage as ndi, sparse
from scipy.sparse.linalg import lsqr
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; NIT = int(a[2]) if len(a) > 2 else 4; CB = json.load(open(S + "ref3/cams.json"))
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co0 = np.array([v.co[:] for v in me.vertices]); n = len(co0)
Qc = np.load(S + "reom/Qc.npy"); qi = list(np.load(S + "reom/Qidx.npy")); zbrow = Qc[[qi.index(105), qi.index(334)], 2].mean(); zchin = Qc[:, 2].min() + 0.005          # низ лица (подбородок) по опорным точкам
mi = np.zeros(n, int)
for p in me.polygons:
    for v in p.vertices: mi[v] = max(mi[v], p.material_index)
ew = np.zeros(n)
for nm_, (i_, w_) in RL.weights().items():
    if nm_.startswith("DEF-ear"): ew[i_] += w_
sm_ = lambda x, a_, b_: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a_) / (b_ - a_), 0, 1))
hv = co0[(mi == 3) & (co0[:, 2] > zbrow)]; C0 = np.array([0.0, float(np.median(hv[:, 1])), zbrow - 0.01])
d_ = co0 - C0; frontness = -d_[:, 1] / (np.linalg.norm(d_[:, :2], axis=1) + 1e-9)
wface = sm_(frontness, 0.45, 0.75) * (1 - sm_(co0[:, 2], zbrow + 0.015, zbrow + 0.035)) * (1 - sm_(np.abs(co0[:, 0]), float(os.environ.get('FACEX', 9)), float(os.environ.get('FACEX', 9)) + 0.015))      # FACEX: бока лица (скулы, челюсть) тоже по силуэтам          # лицо (спереди ниже лба) — не трогать
wv = (mi >= 3) * sm_(co0[:, 2], zchin - 0.06, zchin - 0.02) * (1 - wface) * (1 - np.clip(ew * 2, 0, 1)); act = np.nonzero(wv > 0.02)[0]
edges = np.array([e.vertices[:] for e in me.edges]); ea = np.isin(edges[:, 0], act) & np.isin(edges[:, 1], act); E2 = edges[ea]; pos = {v: k for k, v in enumerate(act)}
rr = np.r_[np.arange(len(E2)), np.arange(len(E2))]; cc = np.r_[[pos[v] for v in E2[:, 0]], [pos[v] for v in E2[:, 1]]]; vals = np.r_[np.ones(len(E2)), -np.ones(len(E2))]
Lm = sparse.csr_matrix((vals, (rr, cc)), shape=(len(E2), len(act)))
masks = {bn: np.load(S + "ref3/seg_%s_prob.npy" % bn).astype(np.float32)[0] < 0.5 for bn in CB}
def evaluated():
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); ev = o.evaluated_get(dg).to_mesh(); ev.calc_loop_triangles()
    E = np.array([v.co[:] for v in ev.vertices]); T = np.array([t.vertices[:] for t in ev.loop_triangles]); tm = np.array([t.material_index for t in ev.loop_triangles]); o.evaluated_get(dg).to_mesh_clear(); return E, T, tm
disp = np.zeros(n); me.update(); nrm = np.array([v.normal[:] for v in me.vertices])
for it in range(NIT + 1):
    E, T, tm = evaluated(); cur = co0 + nrm * disp[:, None]; rows_r, rows_c, rows_v, rhs = [], [], [], []; nr = 0; rep = []
    for bn, cb in CB.items():
        if bn in os.environ.get("SKIP", "").split(","): continue
        X, Y = np.array(cb["X"]), np.array(cb["Y"]); s_ = cb["s"]; W_, H_ = cb["w"], cb["h"]; uv = np.c_[E @ X * s_ + cb["tx"], -(E @ Y) * s_ + cb["ty"]]
        im = Image.new("L", (W_, H_), 0); dr = ImageDraw.Draw(im)
        for t in T[tm >= 3]: dr.polygon([tuple(uv[i]) for i in t], fill=255)
        mm = np.asarray(im) > 0; pm = masks[bn]; mmpx = 1e3 / s_
        uh = np.c_[cur[act] @ X * s_ + cb["tx"], -(cur[act] @ Y) * s_ + cb["ty"]]; ymin = uh[:, 1].min() - 60; yneck = np.c_[co0[:, 2]][0]
        zc_pix = -(np.array([0, 0, zchin - 0.04]) @ Y) * s_ + cb["ty"] if abs(Y[2]) > 0.5 else H_
        roi = np.zeros((H_, W_), bool); roi[int(max(0, ymin)):int(min(H_, zc_pix))] = True
        em = mm ^ ndi.binary_erosion(mm); sdi = ndi.distance_transform_edt(~pm) - ndi.distance_transform_edt(pm); pts = np.argwhere(em & roi)
        if not len(pts): continue
        tr = cKDTree(uh); dd, j = tr.query(pts[:, ::-1].astype(float)); ok = dd < 4; vi = act[j[ok]]; dsil = sdi[pts[ok, 0], pts[ok, 1]] * mmpx
        n2 = np.c_[nrm[vi] @ X, -(nrm[vi] @ Y)]; g = np.linalg.norm(n2, axis=1); keep = (g > 0.35) & (np.abs(dsil) < 25); vi, dsil, g = vi[keep], dsil[keep], g[keep]
        rep.append("%s %+.1f/|%.1f|" % (bn, dsil.mean() if len(dsil) else 0, np.abs(dsil).mean() if len(dsil) else 0))
        for v_, d__, g_ in zip(vi, dsil, g): rows_r.append(nr); rows_c.append(pos[v_]); rows_v.append(1e3 * g_ * wv[v_]); rhs.append(-d__); nr += 1
    print("проход %d, силуэт модели − снимок (среднее/|среднее|, мм): %s" % (it, "; ".join(rep)))
    if it == NIT: break
    A = sparse.csr_matrix((rows_v, (rows_r, rows_c)), shape=(nr, len(act))); lam = float(os.environ.get("LAM", 400.0))
    M = sparse.vstack([A, lam * Lm, 20.0 * sparse.identity(len(act))]); b = np.r_[rhs, -lam * (Lm @ disp[act]), np.zeros(len(act))]
    dx = lsqr(M, b, atol=1e-8, btol=1e-8, iter_lim=3000)[0]; disp[act] += 0.7 * dx * wv[act]; disp = np.clip(disp, -0.02, 0.02)
    new = co0 + nrm * disp[:, None]
    for v, c in zip(me.vertices, new): v.co = c
    me.update()
print("сдвиг вершин головы: от %+.1f до %+.1f мм" % (disp.min() * 1e3, disp.max() * 1e3)); bpy.ops.wm.save_as_mainfile(filepath=a[1])
