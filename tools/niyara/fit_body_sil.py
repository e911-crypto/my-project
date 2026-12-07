"""Тело по силуэтам образца (7 ракурсов, камеры как у наших серых кадров): контурные вершины сдвигаются к контуру образца,
поле сдвигов сглаживается по сетке, симметрия лево/право. Голова и шея (выше ~1,47 м), кисти и стопы НЕ меняются.
python fit_body_sil.py -- in.blend out.blend   (env IT — итерации, STEP, SMI)"""
import bpy, sys, os, json, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)); a = sys.argv[sys.argv.index("--") + 1:]
sys.path.insert(0, S + "work"); import reomlib as RL
AL = json.load(open(S + "ref_body/align.json")); RW, RH = 600, 700
bpy.ops.wm.open_mainfile(filepath=S + a[0]); sc = bpy.context.scene; o = bpy.data.objects["cm_reom"]; me = o.data; n = len(me.vertices)
sc.render.resolution_x, sc.render.resolution_y = RW, RH
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70
pair = np.load(S + "reom/mirror_pair.npy")
c0 = np.array([v.co[:] for v in me.vertices]); x0 = c0.copy()
W = RL.weights(); fix = np.zeros(n)
for nm, (i, w) in W.items():
    if any(nm.startswith(p) for p in ("DEF-hand", "DEF-f_", "DEF-thumb", "DEF-palm", "DEF-foot", "DEF-toe", "DEF-upper_arm", "DEF-forearm")): fix[i] += w
sm = lambda v, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((v - lo) / (hi - lo), 0, 1))
wmove = (1 - sm(c0[:, 2], E("ZH0", 1.42), E("ZH1", 1.48))) * np.clip(1 - 1.5 * fix, 0, 1) * sm(c0[:, 2], 0.06, 0.12)
ed = np.array([e.vertices[:] for e in me.edges]); A = coo_matrix((np.ones(2 * len(ed)), (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), (n, n)).tocsr(); dg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
tris = [p.vertices[:] for p in me.polygons]
# цели: силуэт образца, переведённый в наши пиксели, и знаковое расстояние (плюс — снаружи образца)
T = {}
for p, al in AL.items():
    R = np.asarray(Image.open(S + "ref_body/%s.png" % p).convert("L")) > 90; s = al["s"]
    Rt = ndi.affine_transform(R.astype(np.float32), [1 / s, 1 / s], offset=[350 - (350 + al["ty"]) / s, 300 - (300 + al["tx"]) / s], order=1) > 0.5
    D = ndi.distance_transform_edt(~Rt) - ndi.distance_transform_edt(Rt); T[al["ang"]] = (Rt, D)
def setcam(ang):
    tgt = Vector((0, 0.05, 0.95)); t = math.radians(ang); pos = tgt + Vector((math.sin(t) * 3.4, -math.cos(t) * 3.4, 0)); cam.location = pos; cam.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler(); bpy.context.view_layer.update()
    P = np.array(cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=RW, y=RH)) @ np.array(cam.matrix_world.inverted()); return P, np.array(pos)
def proj(P, X):
    h = np.c_[X, np.ones(len(X))] @ P.T; ndc = h[:, :3] / h[:, 3:4]; return np.c_[(ndc[:, 0] + 1) / 2 * RW, (1 - ndc[:, 1]) / 2 * RH], h[:, 3]
def sil(P, X):
    uv, _ = proj(P, X); im = Image.new("L", (RW, RH), 0); dr = ImageDraw.Draw(im)
    for t in tris: dr.polygon([tuple(uv[i]) for i in t], fill=255)
    return np.asarray(im) > 127
from scipy.sparse import csr_matrix
GX, GY, GZ = int(E("GX", 7)), int(E("GY", 5)), int(E("GZ", 18)); lo_ = np.array([-0.40, -0.25, 0.0]); hi_ = np.array([0.40, 0.35, 1.55])
def bsp(t):
    t = np.clip(t, 0, 1); return np.stack([(1 - t) ** 3 / 6, (3 * t ** 3 - 6 * t ** 2 + 4) / 6, (-3 * t ** 3 + 3 * t ** 2 + 3 * t + 1) / 6, t ** 3 / 6], -1)
def basis(P):
    G = np.array([GX, GY, GZ]); u = (P - lo_) / (hi_ - lo_) * (G - 3) + 1.0; i0 = np.floor(u).astype(int) - 1; f = u - np.floor(u)
    wx, wy, wz = bsp(f[:, 0]), bsp(f[:, 1]), bsp(f[:, 2]); R_, C_, V_ = [], [], []
    for a_ in range(4):
        for b_ in range(4):
            for c_ in range(4):
                ix, iy, iz = np.clip(i0[:, 0] + a_, 0, GX - 1), np.clip(i0[:, 1] + b_, 0, GY - 1), np.clip(i0[:, 2] + c_, 0, GZ - 1)
                R_.append(np.arange(len(P))); C_.append((ix * GY + iy) * GZ + iz); V_.append(wx[:, a_] * wy[:, b_] * wz[:, c_])
    return csr_matrix((np.concatenate(V_), (np.concatenate(R_), np.concatenate(C_))), shape=(len(P), GX * GY * GZ))
Bm = basis(c0); K = GX * GY * GZ; Lr, Lc, Lv = [], [], []; r_ = 0
for ix in range(GX):
    for iy in range(GY):
        for iz in range(GZ):
            j = (ix * GY + iy) * GZ + iz
            for dx, dy, dz in ((1, 0, 0), (0, 1, 0), (0, 0, 1)):
                jx, jy, jz = ix + dx, iy + dy, iz + dz
                if jx < GX and jy < GY and jz < GZ: Lr += [r_, r_]; Lc += [j, (jx * GY + jy) * GZ + jz]; Lv += [1, -1]; r_ += 1
Lg = csr_matrix((Lv, (Lr, Lc)), shape=(r_, K))
print("гладкий базис: решётка %d×%d×%d" % (GX, GY, GZ), flush=True)
X = c0.copy(); IT = int(E("IT", 8)); STEP = E("STEP", 0.7)
if E("PRE", 0) > 0:                                                    # сглаживание тела (Taubin, без усадки): ступеньки, ободы, линии уходят; соски и пупок защищены
    prot = np.zeros(n); zz_ = np.load(RL.R + "morphs/L2/Chest_Nipple_Protrusion.npz"); prot[zz_["idx"]] = 1
    prot = np.maximum(prot, (np.linalg.norm(c0 - c0[6184], axis=1) < 0.022).astype(float))
    for _ in range(2): prot = np.maximum(prot, (A @ prot) / dg)
    swp = wmove * (1 - prot); Lp = lambda p_: (A @ p_) / dg[:, None] - p_
    for _ in range(int(E("PRE", 0))): X = X + 0.5 * swp[:, None] * Lp(X); X = X - 0.53 * swp[:, None] * Lp(X)
    print("сглаживание тела: сред %.1f мм, макс %.1f мм" % (np.linalg.norm(X - c0, axis=1)[swp > 0.5].mean() * 1e3, np.linalg.norm(X - c0, axis=1).max() * 1e3), flush=True)
if os.environ.get("NOGN"): o.modifiers["glute_ring"].show_viewport = False; o.modifiers["glute_ring"].show_render = False
for it in range(IT + 1):
    me.vertices.foreach_set("co", X.astype(np.float32).ravel()); me.update(); Nv = np.array([v.normal[:] for v in me.vertices]); bvh = BVHTree.FromPolygons(X.tolist(), tris)
    acc = np.zeros((n, 3)); cnt = np.zeros(n); ious = []
    for ang, (Rt, D) in T.items():
        P, cp = setcam(ang); uv, depth = proj(P, X); M = sil(P, X); ious.append("%d°:%.3f" % (ang, (M & Rt).sum() / (M | Rt).sum()))
        if it == IT: continue
        vdir = X - cp; dist = np.linalg.norm(vdir, axis=1); vdir /= dist[:, None]; cth = (Nv * vdir).sum(1)
        cont = np.nonzero((np.abs(cth) < 0.28) & (uv[:, 0] > 1) & (uv[:, 0] < RW - 2) & (uv[:, 1] > 1) & (uv[:, 1] < RH - 2) & (wmove > 0.01))[0]
        for i in cont:
            h = bvh.ray_cast(Vector(cp), Vector(vdir[i]), dist[i] - 0.004)
            if h[0] is not None: continue                                        # заслонено (например, рукой)
            d = float(np.clip(ndi.map_coordinates(D, [[uv[i, 1]], [uv[i, 0]]], order=1)[0], -E("DMAX", 8), E("DMAX", 8)))
            nperp = Nv[i] - cth[i] * vdir[i]; L_ = np.linalg.norm(nperp)
            if L_ < 1e-6: continue
            mpp = 0.0514 / 70 * depth[i]; acc[i] += -d * mpp * nperp / L_; cnt[i] += 1
    mi = np.mean([float(q.split(":")[1]) for q in ious]); print("итерация %d: совпадение силуэта %s (среднее %.3f)" % (it, " ".join(ious), mi), flush=True)
    if it == 0 or mi > best[0]: best = (mi, X.copy(), it)
    if it == IT: break
    src = cnt > 0; dsp = np.zeros((n, 3)); dsp[src] = acc[src] / cnt[src][:, None]
    m_ = dsp[pair].copy(); m_[:, 0] *= -1; c2 = cnt[pair]; tot = cnt + c2; both = tot > 0
    dsp[both] = (dsp[both] * cnt[both, None] + m_[both] * c2[both, None]) / tot[both, None]; src = both            # симметрия
    from scipy.sparse.linalg import lsqr
    Bs = Bm[src]; rows = []
    fld = np.zeros((n, 3))
    for k in range(3):
        Aug = __import__("scipy.sparse", fromlist=["vstack"]).vstack([Bs, E("LAM", 0.3) * Lg]).tocsr(); rhs = np.r_[dsp[src, k], np.zeros(Lg.shape[0])]
        ck = lsqr(Aug, rhs, atol=1e-8, btol=1e-8, iter_lim=400)[0]; fld[:, k] = Bm @ ck
    X = X + STEP * fld * wmove[:, None]
X = best[1]; print("лучшая итерация %d (среднее %.3f)" % (best[2], best[0])); d = X - c0; print("сдвиг: сред %.1f мм, макс %.1f мм" % (np.linalg.norm(d, axis=1)[wmove > 0.5].mean() * 1e3, np.linalg.norm(d, axis=1).max() * 1e3))
rc = me.attributes.get("rest_co")
if rc is not None:
    R_ = np.zeros(n * 3, np.float32); rc.data.foreach_get("vector", R_); R_ = R_.reshape(-1, 3) + d; rc.data.foreach_set("vector", R_.astype(np.float32).ravel())
me.update(); bpy.data.objects.remove(cam); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
