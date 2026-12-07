"""Объёмные брови и ресницы (кривые-волоски) по контуру фото ИИ 1.
Брови: корни — по пикселям брови на фото (многоугольник точек брови MediaPipe, плотность — по темноте), лучом камеры фото на кожу;
её левая бровь — зеркало правой (на фото хвост левой закрыт прядью). Рост: у начала брови вверх, к хвосту — вдоль дуги, к виску;
волосок прилегает к коже. Ресницы: по краю верхнего и нижнего века (граница выреза глаза в сетке), верхние загибаются вверх,
длиннее к внешнему уголку, нижние короткие вниз. Проверка: точки волосков не внутри головы и глаз.
python brow_lash.py -- in.blend out.blend   env: NB (волосков в брови), BL (мм), NU, NL, LU, LL (мм)"""
import bpy, bmesh, sys, os, json, math, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
from matplotlib.path import Path
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d)); rng = np.random.default_rng(7)
ph = Image.open(S + "nw/photo.jpg"); PW, PH = ph.size; phA = np.asarray(ph.convert("RGB")).astype(np.float32) / 255
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
r_ = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(ph.convert("RGB"))))); Lp = np.array([[q.x * PW, q.y * PH] for q in r_.face_landmarks[0]])
A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"])
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); sc = bpy.context.scene
for nm in ("brows", "lashes", "brows3d", "lashes3d"):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
bo = bpy.data.objects["body_hunter"]; me = bo.data
dg = bpy.context.evaluated_depsgraph_get(); em = bpy.data.meshes.new_from_object(bo.evaluated_get(dg))
V = np.array([v.co[:] for v in em.vertices]); bvh = BVHTree.FromPolygons(V.tolist(), [p.vertices[:] for p in em.polygons])
C = np.array([v.co[:] for v in me.vertices]); Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
def ray(u, v):
    o = Xc + (u - PW / 2) / s * rgt + (v - PH / 2) / s * dn - fwd * 0.5; h = bvh.ray_cast(Vector(o), Vector(fwd)); return h
def to2d(d3): return np.array([d3 @ rgt, d3 @ dn])
# ---------- брови: её правая (на фото слева)
UP_R = [70, 63, 105, 66, 107]; LO_R = [46, 53, 52, 65, 55]                       # от хвоста к началу
poly = np.r_[Lp[UP_R], Lp[LO_R][::-1]]; cen = poly.mean(0); poly = cen + (poly - cen) * E("BEXP", 1.15)
x0, y0 = poly.min(0).astype(int) - 2; x1, y1 = poly.max(0).astype(int) + 2
yy, xx = np.mgrid[y0:y1, x0:x1]; ins = Path(poly).contains_points(np.c_[xx.ravel() + 0.5, yy.ravel() + 0.5]).reshape(xx.shape)
L = phA[y0:y1, x0:x1].mean(2); bg = np.percentile(L[ins], 85); dark = np.clip((bg - L) / E("BDK", 0.18), 0, 1) * ins
dark = ndi.gaussian_filter(dark, 1.0)
tail = (Lp[46] + Lp[70]) / 2; head = (Lp[55] + Lp[107]) / 2; axis = (tail - head) / np.linalg.norm(tail - head); blen = np.linalg.norm(tail - head)
dk2 = np.where(dark > E("BTH", 0.3), dark, 0) ** E("BPOW", 1.5); p = dk2.ravel() / dk2.sum(); NB = int(E("NB", 380)); pick = rng.choice(len(p), NB, p=p)
roots2 = np.c_[xx.ravel()[pick] + rng.random(NB), yy.ravel()[pick] + rng.random(NB)]
mid = np.interp((roots2 - head) @ axis, [0, blen], [0, 1])
print("бровь на фото: %d px, корней %d" % (int(ins.sum()), NB))
def tangent_dir(n3, d2):
    d3 = d2[0] * rgt + d2[1] * dn; d3 = d3 - n3 * (d3 @ n3); return d3 / (np.linalg.norm(d3) + 1e-9)
curves = []; radii = []
upv = -dn
for k in range(NB):
    h = ray(*roots2[k])
    if h[0] is None: continue
    P0 = np.array(h[0][:]); n3 = np.array(h[1][:]); t = mid[k]
    # направление роста на фото: начало брови — вверх и чуть к виску, дальше — вдоль оси к хвосту, в хвосте слегка вниз
    up2 = np.array([0.0, -1.0]); along = axis
    d2 = along * min(1, 0.25 + 1.2 * t) + up2 * max(0, 0.9 - 1.6 * t) + np.array([0, 1.0]) * max(0, t - 0.75) * 0.6
    d2 = d2 / np.linalg.norm(d2) + rng.normal(0, E("BJ", 0.06), 2)
    d3 = tangent_dir(n3, d2); Lh = E("BL", 7.0) * 1e-3 * (0.65 + 0.5 * rng.random()) * (0.75 if t < 0.15 else 1.0)
    pts = [P0 - n3 * 0.0002]
    for f in (0.33, 0.66, 1.0):
        lift = E("BLIFT", 0.0003) * math.sin(math.pi * f) + 0.00012
        pts.append(P0 + d3 * Lh * f + n3 * lift)
    curves.append(np.array(pts)); radii.append([E("BR", 0.00003), E("BR", 0.00003) * 0.85, E("BR", 0.00003) * 0.6, 0.000006])
nR = len(curves)
# её левая бровь: зеркально (x → −x), корень — на кожу
for c_ in curves[:nR]:
    m = c_.copy(); m[:, 0] *= -1
    loc, nrm, _, _ = bvh.find_nearest(Vector(m[0])); dv = np.array(loc[:]) - m[0]; m = m + dv
    curves.append(m); radii.append([E("BR", 0.00003), E("BR", 0.00003) * 0.85, E("BR", 0.00003) * 0.6, 0.000006])
nBrow = len(curves); print("брови: волосков %d (по %d)" % (nBrow, nR))
# ---------- ресницы
eyem = {i for i, mm in enumerate(me.materials) if mm and mm.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil")}
bm = bmesh.new(); bm.from_mesh(em); bm.verts.ensure_lookup_table()
eyev = np.zeros(len(V), bool)
for f in bm.faces:
    if f.material_index in eyem:
        for v in f.verts: eyev[v.index] = True
rim = {1: set(), -1: set()}
for e in bm.edges:
    if e.is_boundary and not any(f.material_index in eyem for f in e.link_faces) and all(abs(v.co.x) > 0.008 and 1.66 < v.co.z < 1.76 and v.co.y < 0.01 for v in e.verts):
        for v in e.verts: rim[1 if v.co.x > 0 else -1].add(v.index)
nUp = nLo = 0
for sg in (1, -1):
    ids = np.array(sorted(rim[sg])); R = V[ids]
    if len(R) < 8: continue
    E_ = V[eyev & (sg * V[:, 0] > 0)]; Ac = np.c_[2 * E_, np.ones(len(E_))]; xs, *_ = np.linalg.lstsq(Ac, (E_ ** 2).sum(1), rcond=None); ec = xs[:3]
    xin, xout = (R[:, 0].min(), R[:, 0].max()) if sg > 0 else (R[:, 0].max(), R[:, 0].min())
    pin = R[np.argmin(np.abs(R[:, 0] - xin))]; pout = R[np.argmin(np.abs(R[:, 0] - xout))]
    zl = pin[2] + (pout[2] - pin[2]) * (R[:, 0] - pin[0]) / (pout[0] - pin[0] + 1e-9)
    for upper in (True, False):
        Q = R[(R[:, 2] >= zl - 0.0002) if upper else (R[:, 2] < zl + 0.0002)]; Q = Q[np.argsort(sg * Q[:, 0])]
        if len(Q) < 4: continue
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; n_ = int(E("NU", 95) if upper else E("NL", 45))
        for k in range(n_):
            tt = (k + rng.random() * 0.8) / n_; tt = min(tt, 0.999); P0 = np.array([np.interp(tt * seg[-1], seg, Q[:, j]) for j in range(3)])
            rad = P0 - ec; rad[0] *= 0.6; rad /= np.linalg.norm(rad); fw = np.array([0, -1.0, 0]); outw = np.array([sg, 0, 0])
            prof = math.sin(math.pi * min(1, tt * 1.05)) ** 0.5
            if upper:
                Lh = E("LU", 8.0) * 1e-3 * (0.45 + 0.55 * prof) * (0.7 + 0.45 * tt) * (0.85 + 0.3 * rng.random())
                base = P0 + rad * E("LRAD", 0.0009) + fw * E("LFW", 0.0003); _l, _n, _, _ = bvh.find_nearest(Vector(base)); base = np.array(_l[:]) + np.array(_n[:]) * 0.00008   # кромка века, не белок
                d1 = (fw * 0.75 + rad * 0.55 + outw * 0.25 * tt); d1 /= np.linalg.norm(d1)
                pts = [base, base + d1 * Lh * 0.35, base + d1 * Lh * 0.62 + np.array([0, 0, 1.0]) * Lh * 0.18,
                       base + d1 * Lh * 0.72 + np.array([0, 0, 1.0]) * Lh * 0.48 + fw * Lh * 0.02]
                curves.append(np.array(pts)); radii.append([E("LR", 0.00003), E("LR", 0.00003) * 0.85, E("LR", 0.00003) * 0.55, 0.000005]); nUp += 1
            else:
                Lh = E("LL", 3.0) * 1e-3 * (0.4 + 0.6 * prof) * (0.6 + 0.6 * tt) * (0.8 + 0.4 * rng.random())
                base = P0 + rad * E("LRAD", 0.0009) + fw * E("LFW", 0.0003); _l, _n, _, _ = bvh.find_nearest(Vector(base)); base = np.array(_l[:]) + np.array(_n[:]) * 0.00008   # кромка века, не белок
                d1 = (fw * 0.8 + rad * 0.5 + outw * 0.2 * tt); d1 /= np.linalg.norm(d1)
                pts = [base, base + d1 * Lh * 0.4, base + d1 * Lh * 0.75 - np.array([0, 0, 1.0]) * Lh * 0.12, base + d1 * Lh * 0.9 - np.array([0, 0, 1.0]) * Lh * 0.35]
                curves.append(np.array(pts)); radii.append([E("LLR", 0.00002), E("LLR", 0.00002) * 0.8, E("LLR", 0.00002) * 0.55, 0.000004]); nLo += 1
print("ресницы: верхних %d, нижних %d" % (nUp, nLo))
# ---------- проверка: точки (кроме корня) не внутри головы/глаз — луч вдоль нормали ближайшей грани
bad = 0; fixed = 0
for c_ in curves:
    for j in range(1, len(c_)):
        loc, nrm, _, d = bvh.find_nearest(Vector(c_[j]))
        if loc is not None and (Vector(c_[j]) - loc).dot(nrm) < 0.00012:
            c_[j] = np.array((loc + nrm * 0.00015)[:]); fixed += 1
for c_ in curves:
    for j in range(1, len(c_)):
        loc, nrm, _, d = bvh.find_nearest(Vector(c_[j]))
        if loc is not None and (Vector(c_[j]) - loc).dot(nrm) < 0.0001: bad += 1
print("проверка волосков: выведено из кожи/глаза %d точек, осталось внутри %d" % (fixed, bad))
# ---------- объект кривых
def make(name, cl, rl, col, rough):
    hc = bpy.data.hair_curves.new(name); hc.add_curves([len(c) for c in cl])
    P = np.concatenate(cl).astype(np.float32); hc.attributes["position"].data.foreach_set("vector", P.ravel())
    if "radius" not in hc.attributes: hc.attributes.new("radius", 'FLOAT', 'POINT')
    hc.attributes["radius"].data.foreach_set("value", np.concatenate(rl).astype(np.float32))
    o = bpy.data.objects.new(name, hc); sc.collection.objects.link(o)
    m = bpy.data.materials.new(name + "_mat"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    hc.materials.append(m); return o
bc = phA[y0:y1, x0:x1][dark > 0.6].mean(0) if (dark > 0.6).any() else np.array([0.3, 0.24, 0.2]); bcl = np.where(bc <= 0.04045, bc / 12.92, ((bc + 0.055) / 1.055) ** 2.4) * E("BCK", 0.6)
make("brows3d", curves[:nBrow], radii[:nBrow], tuple(bcl), 0.5)
make("lashes3d", curves[nBrow:], radii[nBrow:], (0.012, 0.009, 0.008), 0.45)
print("цвет бровей (лин.) %s" % np.round(bcl, 3))
try: sc.cycles_curves.shape = 'THICK'
except Exception: pass
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
