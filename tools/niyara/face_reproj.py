"""Лицо заново с основного фото ИИ (nw/photo.jpg) на ТЕКУЩУЮ геометрию головы. Опоры: 478 точек MediaPipe анфас-снимка ИИ
(b4panelA_0) лучами камеры этого снимка ложатся на сетку → 3D-точки черт; те же 478 точек на основном фото → проекция
(аффинная + плавная поправка). Каждый тексель лица берёт цвет с фото, если обращён к камере фото и не заслонён.
python face_reproj.py -- head.blend out.png   (пишет также reom/face_cov2.png — вес покрытия)"""
import bpy, sys, os, json, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from PIL import Image
from scipy import ndimage as ndi
from mathutils import Vector
from mathutils.bvhtree import BVHTree
Image.MAX_IMAGE_PIXELS = None
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d)); N = int(E("N", 4096))
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
def lms(path):
    im = Image.open(path).convert("RGB"); r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.asarray(im))); return np.array([[q.x * im.width, q.y * im.height] for q in r.face_landmarks[0]]), im
BN = os.environ.get("BN", "b4panelA_0"); cb = json.load(open(S + "ref3/cams.json"))[BN]; Lb, _ = lms(S + "ref3/%s.png" % BN)
Lp, ph = lms(S + "nw/photo.jpg"); phA = np.asarray(ph).astype(np.float32) / 255; Hp, Wp = phA.shape[:2]
bpy.ops.wm.open_mainfile(filepath=S + a[0]); o = bpy.data.objects["cm_reom"]; dg = bpy.context.evaluated_depsgraph_get(); em = o.evaluated_get(dg).to_mesh(); em.calc_loop_triangles()
V = np.array([v.co[:] for v in em.vertices]); Nv = np.array([v.normal[:] for v in em.vertices]); UVd = np.array([d.uv[:] for d in em.uv_layers["UVMap"].data])
tris = [t.vertices[:] for t in em.loop_triangles]; skinT = [t.material_index >= 3 for t in em.loop_triangles]
bvh = BVHTree.FromPolygons(V.tolist(), tris); bvhS = BVHTree.FromPolygons(V.tolist(), [t for t, s in zip(tris, skinT) if s])
X, Y, Z = np.array(cb["X"]), np.array(cb["Y"]), np.array(cb["Z"]); Z = Z / np.linalg.norm(Z)
Q = np.full((478, 3), np.nan)
for i, (u, v) in enumerate(Lb):
    org = (u - cb["tx"]) / cb["s"] * X - (v - cb["ty"]) / cb["s"] * Y + Z * 1.0; h = bvhS.ray_cast(Vector(org), Vector(-Z))
    if h[0] is not None: Q[i] = h[0][:]
ok = ~np.isnan(Q[:, 0]); EYE = set(range(468, 478)); ok &= np.array([i not in EYE for i in range(478)]); print("опорных точек на сетке: %d" % ok.sum())
Qo, Lo = Q[ok], Lp[ok]; A, *_ = np.linalg.lstsq(np.c_[Qo, np.ones(len(Qo))], Lo, rcond=None); RES = Lo - np.c_[Qo, np.ones(len(Qo))] @ A
print("аффинная проекция: остаток сред %.1f px фото" % np.linalg.norm(RES, axis=1).mean())
sg = E("SIG", 0.008)
def proj(P):
    out = np.c_[P, np.ones(len(P))] @ A
    for s_ in range(0, len(P), 4000):
        d2 = ((P[s_:s_ + 4000, None, :] - Qo[None]) ** 2).sum(-1); Wt = np.exp(-d2 / (2 * sg * sg)); out[s_:s_ + 4000] += (Wt @ RES) / (Wt.sum(1, keepdims=True) + E("REG", 0.05))
    return out
chk = proj(Qo) - Lo; print("после поправки: точки ложатся с ошибкой %.2f px (макс %.1f)" % (np.linalg.norm(chk, axis=1).mean(), np.linalg.norm(chk, axis=1).max()))
vd = np.cross(A[:3, 0], A[:3, 1]); vd /= np.linalg.norm(vd); vd = vd if vd @ np.array([0, -1, 0]) > 0 else -vd; print("направление на камеру фото:", np.round(vd, 3))
# растеризация развёртки лица
P3 = np.zeros((N, N, 3), np.float32); NN = np.zeros((N, N, 3), np.float32); VI = np.zeros((N, N, 3), np.int32); BC = np.zeros((N, N, 3), np.float32); cov = np.zeros((N, N), bool)
for t in em.loop_triangles:
    if t.material_index != 3: continue
    uv = UVd[list(t.loops)] * N; lo = np.clip(np.floor(uv.min(0)).astype(int), 0, N - 1); hi = np.clip(np.ceil(uv.max(0)).astype(int), 0, N - 1)
    Xg, Yg = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1)); q = np.c_[Xg.ravel() + 0.5, Yg.ravel() + 0.5]; M2 = np.c_[uv[1] - uv[0], uv[2] - uv[0]]
    if abs(np.linalg.det(M2)) < 1e-12: continue
    b = np.linalg.solve(M2, (q - uv[0]).T).T; b = np.c_[1 - b.sum(1), b]; ins = (b >= -0.01).all(1)
    if not ins.any(): continue
    xs, ys, b = Xg.ravel()[ins], Yg.ravel()[ins], b[ins]; vv = list(t.vertices); P3[ys, xs] = b @ V[vv]; nn = b @ Nv[vv]; NN[ys, xs] = nn / np.linalg.norm(nn, axis=1, keepdims=True); VI[ys, xs] = vv; BC[ys, xs] = b; cov[ys, xs] = True
ys, xs = np.nonzero(cov); Pc = P3[ys, xs]; Nc = NN[ys, xs]
need = np.unique(VI[ys, xs].ravel()); visv = np.zeros(len(V), np.float32); zv = Vector(vd)
for i in need: visv[i] = 0.0 if bvh.ray_cast(Vector(V[i]) + Vector(Nv[i]) * 0.0004 + zv * 0.0004, zv)[0] is not None else 1.0
vis = (visv[VI[ys, xs]] * BC[ys, xs]).sum(1)
uvp = proj(Pc); u, v = uvp[:, 0], uvp[:, 1]; inb = (u > 1) & (u < Wp - 2) & (v > 1) & (v < Hp - 2); ui = np.clip(u, 0, Wp - 1.001); vi = np.clip(v, 0, Hp - 1.001)
x0 = ui.astype(int); y0 = vi.astype(int); fx = (ui - x0)[:, None]; fy = (vi - y0)[:, None]
col = (phA[y0, x0] * (1 - fx) + phA[y0, x0 + 1] * fx) * (1 - fy) + (phA[y0 + 1, x0] * (1 - fx) + phA[y0 + 1, x0 + 1] * fx) * fy
# кожа лица на фото (без волос/фона): выпуклая оболочка овала лица по точкам, сжатая
from matplotlib.path import Path
oval = [10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
inside = Path(Lp[oval]).contains_points(uvp); cosv = np.clip(Nc @ vd, 0, 1)
hm = np.load(S + "nw/seg_photo_hair.npy"); hm = ndi.binary_dilation(hm, iterations=int(E("HD", 14))); hf = 1 - ndi.gaussian_filter(hm.astype(np.float32), 5)      # волосы с фото — не брать
w = inside * vis * inb * np.clip((cosv - 0.30) / 0.45, 0, 1) * hf[y0, x0]; print("отброшено из-за волос: %.1f %% лица" % (100 * ((hf[y0, x0] < 0.5) & (inside > 0)).sum() / max(1, inside.sum())))
out = np.zeros((N, N, 3), np.float32); out[ys, xs] = col; wm = np.zeros((N, N), np.float32); wm[ys, xs] = w
wm = ndi.gaussian_filter(ndi.grey_erosion(wm, size=(9, 9)), 6)
Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)[::-1]).save(a[1]); Image.fromarray((wm * 255).astype(np.uint8)[::-1]).save(S + "reom/face_cov2.png")
print("лицо с фото: покрыто %.1f %% головы" % (100 * (wm[cov] > 0.5).mean()))
