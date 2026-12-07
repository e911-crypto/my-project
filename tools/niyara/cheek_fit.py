"""Щёки как на фото ИИ 1: точки лица (MediaPipe) с фото лучами камеры фото ложатся на сетку; зона щёк (вокруг скул,
носогубной и нижней части щёк, без носа, губ, глаз) разглаживается без усадки (Таубин) — бугры уходят, форма круглая и гладкая.
python cheek_fit.py -- in.blend out.blend   env: IT, R (радиус зоны, м), PROT (защита черт, м)"""
import bpy, sys, os, json, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
ph = Image.open(S + "nw/photo.jpg"); PW, PH = ph.size
r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(ph.convert("RGB"))))); Lp = np.array([[q.x * PW, q.y * PH] for q in r.face_landmarks[0]])
A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"])
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
C = np.array([v.co[:] for v in me.vertices]); N = len(C)
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
Hh = C[C[:, 2] > 1.55]; UV = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UV[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UV[:, 1].mean() - PH / 2) / s) * dn
polys = [p.vertices[:] for p in me.polygons]; bvh = BVHTree.FromPolygons(C.tolist(), polys)
def hit(u, v):
    o = Xc + (u - PW / 2) / s * rgt + (v - PH / 2) / s * dn - fwd * 0.5; h = bvh.ray_cast(Vector(o), Vector(fwd))
    return np.array(h[0][:]) if h[0] is not None else None
L3 = {i: hit(*Lp[i]) for i in range(468)}
CHEEK = [50, 280, 205, 425, 187, 411, 147, 376, 123, 352, 116, 345, 117, 346, 118, 347, 101, 330, 36, 266, 142, 371, 207, 427, 192, 416, 213, 433, 216, 436, 206, 426]
PROT = [1, 4, 5, 195, 197, 6, 48, 278, 64, 294, 98, 327, 129, 358, 61, 291, 0, 17, 13, 14, 37, 267, 84, 314, 40, 270, 91, 321, 33, 133, 263, 362, 159, 145, 386, 374, 70, 300, 105, 334]
cp = np.array([L3[i] for i in CHEEK if L3[i] is not None]); pp = np.array([L3[i] for i in PROT if L3[i] is not None])
def mind(P, Q):
    out = np.full(len(P), 9.0)
    for k in range(0, len(Q)): out = np.minimum(out, np.linalg.norm(P - Q[k], axis=1))
    return out
head = C[:, 2] > 1.5; dc = mind(C, cp); dpz = mind(C, pp)
w = np.clip((E("R", 0.018) - dc) / 0.010, 0, 1) * np.clip((dpz - E("PROT", 0.007)) / 0.006, 0, 1) * head
print("точек щёк на сетке %d, защищённых %d; зона: вершин %d" % (len(cp), len(pp), int((w > 0.05).sum())))
adj = [[] for _ in range(N)]
for e in me.edges: i, j = e.vertices; adj[i].append(j); adj[j].append(i)
band = np.array([i for i in np.where(w > 0.01)[0] if len(adj[i]) > 0], dtype=int); nb = [np.array(adj[i], dtype=int) for i in band]; P = C.copy()
for it in range(int(E("IT", 60))):
    for lam in (0.5, -0.53):
        Lp_ = np.array([P[n].mean(0) - P[i] for i, n in zip(band, nb)]); P[band] += (lam * w[band])[:, None] * Lp_
d = np.linalg.norm(P - C, axis=1); print("щёки: сглажено, правка сред %.2f мм, макс %.2f мм" % (d[band].mean() * 1e3, d.max() * 1e3))
me.vertices.foreach_set("co", P.astype(np.float32).ravel()); me.update()
np.save(S + "reom/cheek_w.npy", w); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
