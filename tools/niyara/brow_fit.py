"""Брови попиксельно по фото ИИ 1 (её правая бровь видна целиком; левая — зеркально).
1) Карта брови T на фото: насколько пиксель темнее окружающей кожи (0 — кожа, 1 — цвет волоса).
2) Поле направлений волосков: по рисунку брови на фото (структурный тензор), знак — от начала брови к хвосту / вверх у начала.
3) Волоски растут по полю направлений в плоскости фото (длина BL мм), каждая точка — лучом камеры на кожу + подъём над кожей.
4) Покрытие волосками в проекции фото (растр 4×, ширина волоска по радиусу) сравнивается с T; плотность корней правится по
   отношению T/M, проходы до сходимости. Печатает расхождение (сред. |T−M|) и совпадение силуэта брови по проходам.
python brow_fit.py -- in.blend out.blend   env: IT, BL (мм), BR (радиус, м), K (волосков на ед. площади T)"""
import bpy, sys, os, json, math, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw
from matplotlib.path import Path
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d)); rng = np.random.default_rng(11)
ph = Image.open(S + "nw/photo.jpg"); PW, PH = ph.size; phA = np.asarray(ph.convert("RGB")).astype(np.float32) / 255
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
r_ = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(ph.convert("RGB"))))); Lp = np.array([[q.x * PW, q.y * PH] for q in r_.face_landmarks[0]])
A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"])
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); sc = bpy.context.scene
bo = bpy.data.objects["body_hunter"]; dg = bpy.context.evaluated_depsgraph_get(); em = bpy.data.meshes.new_from_object(bo.evaluated_get(dg))
V = np.array([v.co[:] for v in em.vertices]); bvh = BVHTree.FromPolygons(V.tolist(), [p.vertices[:] for p in em.polygons])
C = np.array([v.co[:] for v in bo.data.vertices]); Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
def ray(u, v):
    o = Xc + (u - PW / 2) / s * rgt + (v - PH / 2) / s * dn - fwd * 0.5; h = bvh.ray_cast(Vector(o), Vector(fwd)); return h
# ---- карта брови
SIDE = os.environ.get("SIDE", "R")
UP_R, LO_R = ([70, 63, 105, 66, 107], [46, 53, 52, 65, 55]) if SIDE == "R" else ([300, 293, 334, 296, 336], [276, 283, 282, 295, 285])
poly = np.r_[Lp[UP_R], Lp[LO_R][::-1]]; cen = poly.mean(0); polyE = cen + (poly - cen) * E("BEXP", 1.35)
x0, y0 = (polyE.min(0) - 6).astype(int); x1, y1 = (polyE.max(0) + 6).astype(int); Wd, Hd = x1 - x0, y1 - y0
yy, xx = np.mgrid[y0:y1, x0:x1]; inE = Path(polyE).contains_points(np.c_[xx.ravel() + 0.5, yy.ravel() + 0.5]).reshape(xx.shape)
L = phA[y0:y1, x0:x1].mean(2); skin = np.percentile(L[inE], 92); hairL = np.percentile(L[inE], 2)
Lsk = ndi.gaussian_filter(np.where(inE, np.minimum(L, skin), skin), 8)        # тон кожи под бровью (плавный)
T = E("TSC", 1.0) * np.clip((np.maximum(Lsk, skin * 0.97) - L) / (skin - hairL), 0, 1) * inE; T = np.where(T < E("TMIN", 0.08), 0, T)
print("бровь: окно %dx%d px, кожа %.3f, волос %.3f, площадь T %.0f px" % (Wd, Hd, skin, hairL, T.sum()))
# ---- поле направлений
gx = ndi.sobel(ndi.gaussian_filter(L, 1.0), 1); gy = ndi.sobel(ndi.gaussian_filter(L, 1.0), 0)
sg = E("OSIG", 4.0); Jxx = ndi.gaussian_filter(gx * gx, sg); Jxy = ndi.gaussian_filter(gx * gy, sg); Jyy = ndi.gaussian_filter(gy * gy, sg)
ang = 0.5 * np.arctan2(2 * Jxy, Jxx - Jyy) + math.pi / 2; DX, DY = np.cos(ang), np.sin(ang)
coh = np.sqrt((Jxx - Jyy) ** 2 + 4 * Jxy ** 2) / (Jxx + Jyy + 1e-9)
head = (Lp[55] + Lp[107]) / 2 if SIDE == "R" else (Lp[285] + Lp[336]) / 2; tail = (Lp[46] + Lp[70]) / 2 if SIDE == "R" else (Lp[276] + Lp[300]) / 2; axis = (tail - head) / np.linalg.norm(tail - head); blen = np.linalg.norm(tail - head)
def prior(u, v):
    t = np.clip(((np.array([u, v]) - head) @ axis) / blen, 0, 1); d = axis * min(1, 0.25 + 1.2 * t) + np.array([0, -1.0]) * max(0, 0.9 - 1.6 * t) + np.array([0, 1.0]) * max(0, t - 0.75) * 0.6
    return d / np.linalg.norm(d)
def field(u, v):
    i = int(np.clip(v - y0, 0, Hd - 1)); j = int(np.clip(u - x0, 0, Wd - 1)); d = np.array([DX[i, j], DY[i, j]]); pr = prior(u, v)
    if d @ pr < 0: d = -d
    w = np.clip(coh[i, j] * 1.5, 0, 1) * E("FW", 0.8); d = w * d + (1 - w) * pr; return d / np.linalg.norm(d)
Lpx = E("BL", 6.0) * 1e-3 * s; print("длина волоска %.1f px на фото, ширина %.2f px" % (Lpx, 2 * E("BR", 0.000028) * s))
MASKC = ndi.binary_erosion(T / E("TSC", 1.0) > E("MTH", 0.22), iterations=int(E("MER", 1)))      # контур брови на фото: волосок целиком внутри
def grow(root, Lh):
    pts = [np.array(root, float)]; n = 6
    for k in range(n):
        p = pts[-1]; d = field(*p); q = p + d * Lh / n
        i = int(np.clip(q[1] - y0, 0, Hd - 1)); j = int(np.clip(q[0] - x0, 0, Wd - 1))
        if not MASKC[i, j]: break
        pts.append(q)
    if len(pts) < 3: return None
    P = np.array(pts); t = np.linspace(0, 1, n + 1); tp = np.linspace(0, 1, len(P))
    return np.c_[np.interp(t, tp, P[:, 0]), np.interp(t, tp, P[:, 1])]          # 7 точек на волосок
def cover(hairs2):
    K4 = 4; im = Image.new("F", (Wd * K4, Hd * K4), 0.0); dr = ImageDraw.Draw(im); wpx = max(1, int(round(2 * E("BR", 0.000028) * s * K4)))
    acc = np.zeros((Hd * K4, Wd * K4), np.float32)
    for h in hairs2:
        im2 = Image.new("L", (Wd * K4, Hd * K4), 0); d2 = ImageDraw.Draw(im2)
        P = [((x - x0) * K4, (y - y0) * K4) for x, y in h]; d2.line(P, fill=255, width=wpx)
        acc += np.asarray(im2, np.float32) / 255
    alpha = 2 * E("BR", 0.000028) * s * K4 / wpx                       # доля пикселя, закрытая волоском тоньше пикселя
    cov = 1 - np.exp(-acc * min(1, alpha) * E("OPA", 1.0)); return cov.reshape(Hd, K4, Wd, K4).mean((1, 3))
D = T.copy() + 1e-6; best = None
for it in range(int(E("IT", 5))):
    n = int(E("K", 0.55) * T.sum() / (Lpx * 2 * E("BR", 0.000028) * s) * (1 if it == 0 else ratio_n))
    D = D * MASKC + 1e-12; p = (D / D.sum()).ravel(); pick = rng.choice(len(p), n, p=p)
    roots = np.c_[xx.ravel()[pick] + rng.random(n), yy.ravel()[pick] + rng.random(n)]
    hairs = [h for h in (grow(r, Lpx * (0.6 + 0.6 * rng.random()) * (0.7 if ((r - head) @ axis) / blen < 0.15 else 1.0)) for r in roots) if h is not None]
    M = cover(hairs); err = np.abs(T - M)[inE].mean(); iou = ((T > 0.3) & (M > 0.3)).sum() / max(1, ((T > 0.3) | (M > 0.3)).sum())
    print("проход %d: волосков %d, расхождение |T−M| %.3f, совпадение формы брови %.3f" % (it, n, err, iou), flush=True)
    if best is None or err < best[0]: best = (err, hairs, M.copy())
    ratio_n = (T.sum() / max(M.sum(), 1e-6)) * (ratio_n if it else 1.0)
    D = D * ndi.gaussian_filter(((T + 0.04) / (M + 0.04)) ** 0.8, 1.5); D *= inE; D += 1e-7
err, hairs, M = best
Image.fromarray(np.clip(np.c_[1 - T, np.ones((Hd, 4)), 1 - M] * 255, 0, 255).astype(np.uint8)).resize(((2 * Wd + 4) * 3, Hd * 3)).save(S + "reom/_browfit_%s.png" % SIDE)
# ---- в 3D: точки лучом на кожу + подъём
curves = []
for h in hairs:
    pts = []
    for k, (u, v) in enumerate(h):
        hh = ray(u, v)
        if hh[0] is None: break
        P0 = np.array(hh[0][:]); n3 = np.array(hh[1][:]); f = k / (len(h) - 1); pts.append(P0 + n3 * (-0.00015 if k == 0 else E("LIFT", 0.00008) + E("ARCH", 0.00010) * math.sin(math.pi * f)))
    if len(pts) == len(h): curves.append(np.array(pts))
nR = len(curves)
if os.environ.get("MIRROR", "0") == "1":
    for c_ in curves[:nR]:
        m = c_.copy(); m[:, 0] *= -1; loc, nrm, _, _ = bvh.find_nearest(Vector(m[0])); m = m + (np.array(loc[:]) - m[0]); curves.append(m)
bad = 0
for c_ in curves:
    for j in range(1, len(c_)):
        loc, nrm, _, d = bvh.find_nearest(Vector(c_[j]))
        if loc is not None and (Vector(c_[j]) - loc).dot(nrm) < 0.0001: c_[j] = np.array((loc + nrm * 0.00012)[:]); bad += 1
print("брови в 3D: волосков %d (по %d), поднято из кожи точек %d" % (len(curves), nR, bad))
ONAME = "brows3d_" + SIDE
for nm in (ONAME, "brows", "brows3d"):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
hc = bpy.data.hair_curves.new(ONAME); hc.add_curves([len(c) for c in curves])
hc.attributes["position"].data.foreach_set("vector", np.concatenate(curves).astype(np.float32).ravel())
if "radius" not in hc.attributes: hc.attributes.new("radius", 'FLOAT', 'POINT')
rr = np.concatenate([np.linspace(1.0, 0.25, len(c)) * E("BR", 0.000028) for c in curves]); hc.attributes["radius"].data.foreach_set("value", rr.astype(np.float32))
o = bpy.data.objects.new(ONAME, hc); sc.collection.objects.link(o)
col = phA[y0:y1, x0:x1][T > 0.8].mean(0) if (T > 0.8).any() else np.array([0.3, 0.24, 0.2]); col_l = np.where(col <= 0.04045, col / 12.92, ((col + 0.055) / 1.055) ** 2.4) * E("BCK", 0.85)
m = bpy.data.materials.new(ONAME + "_mat"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col_l, 1); b.inputs["Roughness"].default_value = 0.5
b.inputs["Emission Color"].default_value = (*col_l, 1); b.inputs["Emission Strength"].default_value = E("HEM", 0.7)   # как у кожи: свой цвет + свет
hc.materials.append(m); print("цвет волоска бровей (лин.) %s" % np.round(col_l, 3))
try: sc.cycles_curves.shape = 'THICK'
except Exception: pass
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
