"""Каре 1 в 1 по фото ИИ 1 (nw/photo.jpg): камера фото восстанавливается по 478 точкам лица (MediaPipe на фото и на фронтальном
рендере нашей головы → лучами на сетку → аффинная проекция); видимая маска нашей причёски этой камерой подгоняется к маске волос фото:
контурные вершины волос сдвигаются в плоскости кадра к контуру фото, поле сдвигов сглаживается по сетке волос. python hair_fit_photo.py -- in.blend out.blend"""
import bpy, sys, os, math, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from PIL import Image
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d)); K = int(E("DS", 4))
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
def lms(im):
    r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(im.convert("RGB"))))); return np.array([[q.x * im.width, q.y * im.height] for q in r.face_landmarks[0]])
ph = Image.open(S + "nw/photo.jpg"); PW, PH = ph.size; Lp = lms(ph)
bpy.ops.wm.open_mainfile(filepath=S + a[0]); sc = bpy.context.scene; bo = bpy.data.objects["body_hunter"]; hr = bpy.data.objects["hair_bob"]
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'OBJECT'; sc.render.film_transparent = False
w = bpy.data.worlds.new("w"); sc.world = w; w.color = (0, 0, 0)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
dg = bpy.context.evaluated_depsgraph_get(); em = bo.evaluated_get(dg).to_mesh(); bvh = BVHTree.FromPolygons([v.co[:] for v in em.vertices], [p.vertices[:] for p in em.polygons])
P = np.array([v.co[:] for v in em.vertices]); Hh = P[P[:, 2] > 1.55]; hc = Vector((0.5 * (Hh[:, 0].max() + Hh[:, 0].min()), Hh[:, 1].min() - 0.5, 0.5 * (Hh[:, 2].max() + 1.55)))
# 1) фронтальный рендер головы без волос → точки лица → 3D
hr.hide_render = True; bo.color = (0.8, 0.65, 0.55, 1); sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
R0 = 900; sc.render.resolution_x = sc.render.resolution_y = R0; os0 = 0.34; cam.data.ortho_scale = os0; cam.location = hc; cam.rotation_euler = (math.radians(90), 0, 0); bpy.context.view_layer.update()
sc.render.filepath = S + "reom/_hf_front.png"; bpy.ops.render.render(write_still=True); L0 = lms(Image.open(sc.render.filepath))
Q = np.full((478, 3), np.nan); px = os0 / R0
for i, (u, v) in enumerate(L0):
    o = hc + Vector(((u - R0 / 2) * px, 0, -(v - R0 / 2) * px)); h = bvh.ray_cast(o, Vector((0, 1, 0)))
    if h[0] is not None: Q[i] = h[0][:]
ok = ~np.isnan(Q[:, 0]) & (np.arange(478) < 468); A_, *_ = np.linalg.lstsq(np.c_[Q[ok], np.ones(ok.sum())], Lp[ok], rcond=None)
res = np.linalg.norm(np.c_[Q[ok], np.ones(ok.sum())] @ A_ - Lp[ok], axis=1); print("камера фото по точкам лица: точек %d, ошибка %.1f px (фото %dx%d)" % (ok.sum(), res.mean(), PW, PH))
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 / np.linalg.norm(a2); up = -dn; fwd = np.cross(up, rgt); fwd /= np.linalg.norm(fwd)
# камера фото: центр кадра — точка, проектирующаяся в центр фото
X0 = np.array(Q[ok].mean(0)); u0, v0 = np.r_[X0, 1] @ A_; Xc = X0 + ((PW / 2 - u0) / s) * rgt + ((PH / 2 - v0) / s) * dn
Mr = Matrix((rgt.tolist(), up.tolist(), (-fwd).tolist())).transposed(); cam.matrix_world = Matrix.Translation(Vector(Xc - fwd * 2.0)) @ Mr.to_4x4()
cam.data.ortho_scale = PW / s; sc.render.resolution_x, sc.render.resolution_y = PW // K, PH // K; sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'OBJECT'
hm = np.load(S + "nw/seg_photo_hair.npy"); T = np.asarray(Image.fromarray(hm.astype(np.uint8) * 255).resize((PW // K, PH // K), Image.BILINEAR)) > 127
Dt = ndi.distance_transform_edt(~T) - ndi.distance_transform_edt(T)
roi = np.zeros_like(T); roi[: int(PH / K * E("ROIY", 0.60))] = True; xs_ = np.nonzero(T.any(0))[0]
me = hr.data; nv = len(me.vertices); ed = np.array([e.vertices[:] for e in me.edges]); Ad = coo_matrix((np.ones(2 * len(ed)), (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), (nv, nv)).tocsr(); dgg = np.maximum(np.asarray(Ad.sum(1)).ravel(), 1)
def render_mask():
    bo.color = (0, 0, 0, 1); hr.color = (1, 1, 1, 1); hr.hide_render = False; sc.render.filepath = S + "reom/_hf_mask.png"; bpy.ops.render.render(write_still=True)
    return np.asarray(Image.open(sc.render.filepath).convert("L")) > 127
for o in bpy.data.objects:
    if o.type in ('MESH', 'CURVES') and o not in (bo, hr): o.hide_render = True
M = render_mask(); print("до: совпадение маски волос %.3f" % ((M & T & roi).sum() / ((M | T) & roi).sum()))
ys_, xs_t = np.nonzero(T & roi); ys2, xs_m = np.nonzero(M & roi); dxp = np.clip(xs_t.mean() - xs_m.mean(), -E("GSH", 40), E("GSH", 40))      # сдвиг массы волос по горизонтали к фото
C = np.array([v.co[:] for v in me.vertices]); Wm = np.array(hr.matrix_world); Cw = C @ Wm[:3, :3].T + Wm[:3, 3]
zsk = Cw[:, 2].max(); wsh = np.clip((zsk - Cw[:, 2]) / 0.06, 0, 1)                    # макушка остаётся на голове, ниже — сдвиг
Cw = Cw + (dxp * K / s) * wsh[:, None] * rgt; C = (Cw - Wm[:3, 3]) @ np.linalg.inv(Wm[:3, :3]).T; me.vertices.foreach_set("co", C.astype(np.float32).ravel()); me.update()
M = render_mask(); print("сдвиг массы волос %.0f px → совпадение %.3f" % (dxp * K, (M & T & roi).sum() / ((M | T) & roi).sum()))
for it in range(int(E("IT", 6))):
    C = np.array([v.co[:] for v in me.vertices]); Wm = np.array(hr.matrix_world); Cw = C @ Wm[:3, :3].T + Wm[:3, 3]
    uv = (np.c_[Cw, np.ones(nv)] @ A_) / K; Dm = ndi.distance_transform_edt(~M) - ndi.distance_transform_edt(M)
    gy, gx = np.gradient(ndi.gaussian_filter(Dm, 1.0))
    ui = np.clip(uv[:, 0], 0, Dm.shape[1] - 1.01); vi = np.clip(uv[:, 1], 0, Dm.shape[0] - 1.01)
    dm_ = ndi.map_coordinates(Dm, [vi, ui], order=1); dt_ = ndi.map_coordinates(Dt, [vi, ui], order=1); nx_ = ndi.map_coordinates(gx, [vi, ui], order=1); ny_ = ndi.map_coordinates(gy, [vi, ui], order=1)
    inroi = ndi.map_coordinates(roi.astype(float), [vi, ui], order=0) > 0.5
    cont = (np.abs(dm_) < E("CW", 5.0)) & inroi; nn = np.hypot(nx_, ny_) + 1e-6
    step = -np.clip(dt_, -E("DMAX", 6), E("DMAX", 6)) * K / s                       # метры в плоскости кадра (плюс — наружу из маски)
    d3 = np.zeros((nv, 3)); d3[cont] = (step[cont] * nx_[cont] / nn[cont])[:, None] * rgt + (step[cont] * ny_[cont] / nn[cont])[:, None] * dn
    src = cont.astype(float); fld = d3.copy()
    for _ in range(int(E("SMI", 20))): fld = (Ad @ fld) / dgg[:, None]; fld[cont] = 0.5 * fld[cont] + 0.5 * d3[cont]
    Cw = Cw + E("STEP", 0.7) * fld; C = (Cw - Wm[:3, 3]) @ np.linalg.inv(Wm[:3, :3]).T; me.vertices.foreach_set("co", C.astype(np.float32).ravel()); me.update()
    M = render_mask(); print("итерация %d: совпадение маски волос %.3f (контурных вершин %d)" % (it, (M & T & roi).sum() / ((M | T) & roi).sum(), cont.sum()), flush=True)
# выталкивание из-под кожи
C = np.array([v.co[:] for v in me.vertices]); Wm = np.array(hr.matrix_world); Cw = C @ Wm[:3, :3].T + Wm[:3, 3]; mv = 0
for i in range(nv):
    r = bvh.find_nearest(Vector(Cw[i]), 0.03)
    if r[0] is None: continue
    if (Cw[i] - np.array(r[0])) @ np.array(r[1]) < 0.004: Cw[i] = np.array(r[0]) + np.array(r[1]) * 0.004; mv += 1
C = (Cw - Wm[:3, 3]) @ np.linalg.inv(Wm[:3, :3]).T; me.vertices.foreach_set("co", C.astype(np.float32).ravel()); me.update(); print("вытолкнуто из-под кожи: %d" % mv)
ov = np.zeros(M.shape + (3,), np.uint8) + 40; ov[M & T] = (170, 170, 170); ov[M & ~T] = (230, 40, 40); ov[T & ~M] = (40, 110, 240); Image.fromarray(ov).save(S + "reom/hair_fit_diff.png")
for o in bpy.data.objects:
    if o.type in ('MESH', 'CURVES'): o.hide_render = False
bpy.data.objects.remove(cam); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
