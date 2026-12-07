"""Волосы для готовой позы (без пересчёта тела): python pose_hair_apply.py -- posed.blend rest.blend out.blend [pose.npz]
rest.blend — та же фигура в исходной стойке (причёска в исходной форме); голова в позе находится жёстким совмещением."""
import bpy, sys, os, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work")
import pose_common as PC, pose_hair as PH, reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; E = os.environ.get; ZM = 0.006; MAT_W, MAT_L = 0.61, 1.83
bpy.ops.wm.open_mainfile(filepath=a[1]); B = PC.Body(bpy.data.objects["cm_reom"]); co = B.co; n = len(co)
_ho = bpy.data.objects["hair"]; HSHIFT = np.array(_ho.matrix_world.translation[:]); _mw = np.array(_ho.matrix_world); hv0 = np.array([v.co[:] for v in _ho.data.vertices]); hv0 = hv0 @ _mw[:3, :3].T + _mw[:3, 3]
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; Pb = np.array([v.co[:] for v in o.data.vertices]); ho = bpy.data.objects["hair"]; hm_ = ho.data; ho.matrix_world = Matrix.Identity(4)
gar = [bpy.data.objects[k] for k in ("top", "leggings") if k in bpy.data.objects]
# голова в позе: жёсткое совмещение вершин головы
Z_ = np.load(a[3]) if len(a) > 3 else None
if Z_ is not None: Rh = Z_["head_R"]; th = Z_["head_t"]
else:
    A_ = co[B.head]; B_ = Pb[B.head]; ca, cb = A_.mean(0), B_.mean(0); U, _, Vt = np.linalg.svd((A_ - ca).T @ (B_ - cb)); Dm = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); Rh = Vt.T @ Dm @ U.T; th = cb - Rh @ ca
hm0 = B.head & (B.w_head > 0.99); print("голова в позе: остаток совмещения (чистые вершины головы) %.2f мм" % (np.abs(co[hm0] @ Rh.T + th - Pb[hm0]).max() * 1e3))
ZEYE = float(co[np.unique([v for q, m in zip(B.polys, B.pmat) if m <= 2 for v in q])][:, 2].mean()); head_polys = [q for q in B.skin_polys if all(B.w_head[v] > 0.3 for v in q)]; bv_head0 = BVHTree.FromPolygons(co.tolist(), head_polys)
P478 = np.load(S + "reom/P478.npy") + [0, 0, HSHIFT[2]]; OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
from matplotlib.path import Path as _Path
oval = _Path(P478[OVAL][:, [0, 2]]); Y_EAR = float(P478[[234, 454], 1].mean()); ear_w = np.zeros(n)
for _k, (_vi, _ww) in RL.weights().items():
    if _k.startswith("DEF-ear"): np.add.at(ear_w, _vi, _ww)
kd_head = cKDTree(co[B.head]); hidx = np.nonzero(B.head)[0]
def face_fn(s_): return bool(s_[1] < Y_EAR + 0.008 and oval.contains_point((s_[0], s_[2])))
def scalp_fn(s_):
    if face_fn(s_): return False
    if ear_w[hidx[kd_head.query(s_)[1]]] > 0.3: return False
    if s_[1] < Y_EAR + 0.012: return s_[2] > ZEYE - 0.015
    return s_[2] > ZEYE - 0.075
# поверхности столкновения в позе: кожа (2 мм) и наружная поверхность одежды (1,5 мм)
dg = bpy.context.evaluated_depsgraph_get(); Vc = [Pb]; Tc = [np.array([q[:3] for q in B.skin_polys] + [[q[0], q[2], q[3]] for q in B.skin_polys if len(q) == 4])]; off = [np.full(len(Tc[0]), 0.002)]; k0 = len(Pb)
for g_ in gar:
    m = g_.evaluated_get(dg).to_mesh(); m.calc_loop_triangles(); Vg = np.array([v.co[:] for v in m.vertices]); Tg = np.array([t.vertices[:] for t in m.loop_triangles]); Vc.append(Vg); Tc.append(Tg + k0); off.append(np.full(len(Tg), 0.0015)); k0 += len(Vg)
coll = BVHTree.FromPolygons(np.vstack(Vc).tolist(), np.vstack(Tc).tolist()); coff = np.concatenate(off)
MATBOX = (-MAT_W / 2, MAT_W / 2, -MAT_L / 2, MAT_L / 2); zplane = lambda x, y: np.where((x > MATBOX[0]) & (x < MATBOX[1]) & (y > MATBOX[2]) & (y < MATBOX[3]), ZM, 0.0)
img_ = [nd.image for nd in hm_.materials[0].node_tree.nodes if nd.type == 'TEX_IMAGE' and nd.image and nd.image.name.startswith("hair_tex.png")][0]
# нижний край причёски: прозрачность края сглажена вдоль среза (без рваных лоскутов)
TWi, THi = img_.size; PX = np.array(img_.pixels[:], np.float32).reshape(THi, TWi, 4); rowpix = (1 - (np.arange(THi) + 0.5) / THi) * (PH.NR - 1); band = rowpix >= PH.NZ - 8
al = PX[..., 3]; als = ndi.gaussian_filter(al, (2, 14), mode=("nearest", "wrap")); al[band] = np.clip((als[band] - 0.2) / 0.6, 0, 1); PX[..., 3] = al; img_.pixels.foreach_set(PX.ravel()); img_.pack()
opq, ATEX = PH.alpha_grid(hm_, img_); Gd = PH.read_grid(hm_); V0 = hv0[Gd]
head_c = Rh @ co[B.head & (co[:, 2] > ZEYE)].mean(0) + th
Vh, info = PH.settle3(V0, Rh, th, scalp_fn, face_fn, bv_head0, coll, coff, zplane, opq, head_c, ROOT=float(E("HROOT", 0.015)), ZS=float(E("ZS", 0.30)), TURN=float(E("TURN", 0.035)), NSM=int(E("NSM", 12)))
acc = np.zeros_like(hv0); cnt = np.zeros(len(hv0)); np.add.at(acc, Gd.ravel(), Vh.reshape(-1, 3)); np.add.at(cnt, Gd.ravel(), 1.0); new = acc / np.maximum(cnt, 1)[:, None]
for v, c in zip(hm_.vertices, new): v.co = c
hm_.update()
print("ВОЛОСЫ: под поверхностью тела и одежды %d точек (мин. зазор %+.2f мм), ниже опоры %d (мин. зазор %+.2f мм); растяжение звеньев: 1%% %.3f, медиана %.3f, 99%% %.3f, макс %.3f; длиннее 1,05 — %d из %d" % (info["under_body"], info["min_gap_body_mm"], info["under_plane"], info["min_gap_plane_mm"], *info["stretch_q"], info["stretch_max"], info["n_stretched"], info["n_links"]))
# --- закрытие лица волосами (брови — подбородок): сверху и с боков
hm_.calc_loop_triangles(); HV = np.array([v.co[:] for v in hm_.vertices]); HT = np.array([t.vertices[:] for t in hm_.loop_triangles]); uvd = hm_.uv_layers[0].data; HUV = np.array([[uvd[l].uv[:] for l in t.loops] for t in hm_.loop_triangles])
bvhair = BVHTree.FromPolygons(HV.tolist(), HT.tolist()); THh, TWh = ATEX.shape
def opaque_hit(p, d):
    org = Vector(p) + Vector(d) * 0.0005
    for _ in range(8):
        h_ = bvhair.ray_cast(org, Vector(d), 1.0)
        if h_[0] is None: return False
        t_ = HT[h_[2]]; A_, B_, C_ = HV[t_]; v0, v1, v2 = B_ - A_, C_ - A_, np.array(h_[0]) - A_; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01
        bb = (d11 * d20 - d01 * d21) / den; cc = (d00 * d21 - d01 * d20) / den; uv = HUV[h_[2]][0] * (1 - bb - cc) + HUV[h_[2]][1] * bb + HUV[h_[2]][2] * cc
        if ATEX[int(np.clip(uv[1], 0, 0.9999) * THh), int((uv[0] % 1.0) * TWh)] > 0.5: return True
        org = h_[0] + Vector(d) * 0.0003
    return False
for m_ in o.modifiers:
    if m_.type == 'MASK': m_.show_viewport = False
dg = bpy.context.evaluated_depsgraph_get(); m = o.evaluated_get(dg).to_mesh(); Vf = np.array([v.co[:] for v in m.vertices]); Nf = np.array([v.normal[:] for v in m.vertices])
for m_ in o.modifiers:
    if m_.type == 'MASK': m_.show_viewport = True
kdp = cKDTree(Pb); nnf = kdp.query(Vf)[1]; zbrow = float(P478[[105, 334], 2].mean()); zchin = float(P478[152, 2])
facev = np.array([(co[k][1] < Y_EAR and oval.contains_point((co[k][0], co[k][2])) and zchin - 0.002 <= co[k][2] <= zbrow + 0.004 and B.head[k] and ear_w[k] < 0.3) for k in nnf])
zforehead = float(P478[10, 2]); forev = np.array([(co[k][1] < Y_EAR and oval.contains_point((co[k][0], co[k][2])) and zbrow < co[k][2] <= zforehead and B.head[k]) for k in nnf])
for nmv, dv in (("сверху", (0, 0, 1.0)), ("сбоку (+X)", (1.0, 0, 0)), ("сбоку (−X)", (-1.0, 0, 0))):
    for zn, msk in (("лицо (брови — подбородок)", facev), ("лоб (брови — верх лба)", forev)):
        idx = np.nonzero(msk & (Nf @ np.array(dv) > 0.05))[0]; cv = sum(opaque_hit(Vf[k], dv) for k in idx); print("   %s, вид %s: закрыто волосами %.1f %% (%d из %d)" % (zn, nmv, 100.0 * cv / max(len(idx), 1), cv, len(idx)))
opq_v = np.zeros(len(hv0)); np.maximum.at(opq_v, Gd.ravel(), opq.ravel()); zocc = float(Vf[B.head[nnf], 2].min()); gapm = new[:, 2] - zplane(new[:, 0], new[:, 1]); lowh = (opq_v > 0.5) & (new[:, 2] < zocc)
print("   волосы ниже уровня затылка: точек %d, с зазором до опоры 1–3 мм %.0f %%, наибольший зазор %.1f мм" % (int(lowh.sum()), ((gapm[lowh] >= 0.001) & (gapm[lowh] <= 0.003)).mean() * 100, gapm[lowh].max() * 1e3))
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=a[2]); print("HAIR_SAVED")
