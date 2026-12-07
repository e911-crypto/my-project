"""Ресницы по линии ресниц фото ИИ 1: контур верхнего (и нижнего) века с фото (точки MediaPipe, плотно интерполированы,
сдвиг к тёмной линии ресниц), лучом камеры фото на кожу века (без глазного яблока) — это корни. Верхние: вперёд к зрителю и вверх,
загиб вверх, длиннее к внешнему уголку. Нижние: редкие, короткие, вниз. Цвет — тон линии ресниц на фото (как кожа: свой цвет + свет).
Проверка: точки ресниц не внутри кожи и глаза. python lash_photo.py -- in.blend out.blend  env: NU, NL, LU, LL (мм), UPX, LR"""
import bpy, sys, os, json, math, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d)); rng = np.random.default_rng(5)
ph = Image.open(S + "nw/photo.jpg"); PW, PH = ph.size; phA = np.asarray(ph.convert("RGB")).astype(np.float32) / 255
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
r_ = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(ph.convert("RGB"))))); Lp = np.array([[q.x * PW, q.y * PH] for q in r_.face_landmarks[0]])
A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"])
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); sc = bpy.context.scene
for nm in ("lashes", "lashes3d"):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
bo = bpy.data.objects["body_hunter"]; dg = bpy.context.evaluated_depsgraph_get(); em = bpy.data.meshes.new_from_object(bo.evaluated_get(dg))
eyem = {i for i, m in enumerate(bo.data.materials) if m and m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil")}
V = np.array([v.co[:] for v in em.vertices]); polys = [p.vertices[:] for p in em.polygons]
skinP = [p.vertices[:] for p in em.polygons if p.material_index not in eyem]; eyeP = [p.vertices[:] for p in em.polygons if p.material_index in eyem]
bvhS = BVHTree.FromPolygons(V.tolist(), skinP); bvhA = BVHTree.FromPolygons(V.tolist(), polys)
C = np.array([v.co[:] for v in bo.data.vertices]); Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
toV = -fwd                                                                    # к зрителю (камере фото)
def root_at(u, v):
    o = Xc + (u - PW / 2) / s * rgt + (v - PH / 2) / s * dn - fwd * 0.5
    h = bvhS.ray_cast(Vector(o), Vector(fwd))
    if h[0] is not None:
        hA = bvhA.ray_cast(Vector(o), Vector(fwd))
        if hA[0] is not None and (np.array(hA[0][:]) - o) @ fwd < (np.array(h[0][:]) - o) @ fwd - 0.0003:       # сначала глаз — это не кожа века
            h = (None,)
    if h[0] is None:                                                          # луч в вырез глаза: ближайшая кожа края века
        p = o + fwd * 0.5; loc, nrm, _, _ = bvhS.find_nearest(Vector(p)); return np.array(loc[:]), np.array(nrm[:])
    return np.array(h[0][:]), np.array(h[1][:])
EYES = {-1: ([33, 246, 161, 160, 159, 158, 157, 173, 133], [33, 7, 163, 144, 145, 153, 154, 155, 133]),
        1: ([263, 466, 388, 387, 386, 385, 384, 398, 362], [263, 249, 390, 373, 374, 380, 381, 382, 362])}
def lashcol(P):
    c = np.array([phA[int(np.clip(v, 0, PH - 1)), int(np.clip(u, 0, PW - 1))] for u, v in P]); c = np.sort(c.mean(1)); return c[:max(3, len(c) // 4)].mean()
curves = []; radii = []; nU = nL = 0; darks = []
for sg, (up, lo) in EYES.items():
    for upper in (True, False):
        ids = up if upper else lo; P = Lp[ids]; o_ = np.argsort(P[:, 0]); P = P[o_]
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        n_ = int(E("NU", 55) if upper else E("NL", 10))
        outer_left = sg < 0                                                   # её правый глаз — внешний уголок слева на фото
        for k in range(n_):
            t = (k + 0.2 + 0.6 * rng.random()) / n_; t = min(max(t, 0.02), 0.98)
            u = np.interp(t * seg[-1], seg, P[:, 0]); v = np.interp(t * seg[-1], seg, P[:, 1]) + (-E("UPX", 1.0) if upper else E("LOPX", 1.0))
            darks.append((u, v))
            tt = (1 - t) if outer_left else t                                 # 0 — внутренний уголок, 1 — внешний
            R0, n3 = root_at(u, v)
            side = rgt * (np.sign(u - P[:, 0].mean()))                         # к своему уголку по горизонтали
            prof = math.sin(math.pi * min(1, t)) ** 0.5
            if upper:
                L = E("LU", 7.5) * 1e-3 * (0.45 + 0.55 * prof) * (0.75 + 0.4 * tt) * (0.85 + 0.3 * rng.random())
                d0 = toV * 0.85 + (-dn) * E("LUP", 0.25) + side * E("LFAN", 0.35) * tt * abs(2 * t - 1); d0 /= np.linalg.norm(d0)
                pts = [R0 - n3 * 0.0001, R0 + d0 * L * 0.35, R0 + d0 * L * 0.6 + (-dn) * L * 0.12, R0 + d0 * L * 0.7 + (-dn) * L * E("LCURL", 0.32) - toV * L * 0.02]
                curves.append(np.array(pts)); radii.append(np.array([1.0, 0.85, 0.6, 0.15]) * E("LR", 0.000032)); nU += 1
            else:
                L = E("LL", 2.5) * 1e-3 * (0.5 + 0.5 * prof) * (0.8 + 0.4 * rng.random())
                d0 = toV * 0.7 + dn * 0.55; d0 /= np.linalg.norm(d0)
                pts = [R0 - n3 * 0.0001, R0 + d0 * L * 0.4, R0 + d0 * L * 0.75 + dn * L * 0.1, R0 + d0 * L * 0.9 + dn * L * 0.3]
                curves.append(np.array(pts)); radii.append(np.array([1.0, 0.8, 0.55, 0.15]) * E("LLR", 0.000016)); nL += 1
fixed = 0
for c_ in curves:
    for j in range(1, len(c_)):
        loc, nrm, _, d = bvhA.find_nearest(Vector(c_[j]))
        if loc is not None and (Vector(c_[j]) - loc).dot(nrm) < 0.00012: c_[j] = np.array((loc + nrm * 0.00015)[:]); fixed += 1
bad = sum(1 for c_ in curves for j in range(1, len(c_)) if (lambda r: r[0] is not None and (Vector(c_[j]) - r[0]).dot(r[1]) < 0.0001)(bvhA.find_nearest(Vector(c_[j]))))
print("ресницы: верхних %d, нижних %d; выведено из кожи/глаза %d точек, внутри осталось %d" % (nU, nL, fixed, bad))
hc = bpy.data.hair_curves.new("lashes3d"); hc.add_curves([len(c) for c in curves])
hc.attributes["position"].data.foreach_set("vector", np.concatenate(curves).astype(np.float32).ravel())
if "radius" not in hc.attributes: hc.attributes.new("radius", 'FLOAT', 'POINT')
hc.attributes["radius"].data.foreach_set("value", np.concatenate(radii).astype(np.float32))
o = bpy.data.objects.new("lashes3d", hc); sc.collection.objects.link(o)
lc = lashcol(darks); cl = (lc if lc > 0.04045 else lc / 12.92); cl = ((lc + 0.055) / 1.055) ** 2.4 * E("LCK", 0.8)
m = bpy.data.materials.new("lashes3d_mat"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (cl * 1.1, cl, cl * 0.9, 1); b.inputs["Roughness"].default_value = 0.45
b.inputs["Emission Color"].default_value = (cl * 1.1, cl, cl * 0.9, 1); b.inputs["Emission Strength"].default_value = E("HEM", 0.7); hc.materials.append(m)
print("цвет ресниц (лин.) %.3f" % cl)
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
