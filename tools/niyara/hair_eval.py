"""Сверка каре с фото ИИ 1 (nw/photo.jpg) камерой фото (по 478 точкам лица, ортографическая аффинная): совпадение силуэта
волос (IoU), длина прядей слева/справа, ширина на уровне глаз/рта/низа, верх головы; картинка наложения.
python hair_eval.py -- in.blend out_prefix   (камера кэшируется в reom/photo_cam.json; CAMRESET=1 — пересчитать)"""
import bpy, sys, os, math, json, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d)); K = int(E("DS", 4))
PHOTO = os.environ.get("PHOTO", "nw/photo.jpg"); SEG = os.environ.get("SEG", "nw/seg_photo_hair.npy"); ph = Image.open(S + PHOTO); PW, PH = ph.size
bpy.ops.wm.open_mainfile(filepath=a[0]); sc = bpy.context.scene; bo = bpy.data.objects["body_hunter"]; hr = bpy.data.objects["hair_bob"]
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.film_transparent = False; w = bpy.data.worlds.new("w"); sc.world = w; w.color = (0, 0, 0)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
CJ = S + "reom/cam_" + os.path.basename(PHOTO).split(".")[0] + ".json"
if os.path.exists(CJ) and not os.environ.get("CAMRESET"):
    A_ = np.array(json.load(open(CJ))["A"])
else:
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
    def lms(im):
        r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(im.convert("RGB"))))); return np.array([[q.x * im.width, q.y * im.height] for q in r.face_landmarks[0]])
    Lp = lms(ph); dg = bpy.context.evaluated_depsgraph_get(); em = bo.evaluated_get(dg).to_mesh(); bvh = BVHTree.FromPolygons([v.co[:] for v in em.vertices], [p.vertices[:] for p in em.polygons])
    P = np.array([v.co[:] for v in em.vertices]); Hh = P[P[:, 2] > 1.55]; hc = Vector((0.5 * (Hh[:, 0].max() + Hh[:, 0].min()), Hh[:, 1].min() - 0.5, 0.5 * (Hh[:, 2].max() + 1.55)))
    hr.hide_render = True; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
    R0 = 900; sc.render.resolution_x = sc.render.resolution_y = R0; os0 = 0.34; cam.data.ortho_scale = os0; cam.location = hc; cam.rotation_euler = (math.radians(90), 0, 0); bpy.context.view_layer.update()
    sc.render.filepath = S + "reom/_he_front.png"; bpy.ops.render.render(write_still=True); L0 = lms(Image.open(sc.render.filepath))
    Q = np.full((478, 3), np.nan); px = os0 / R0
    for i, (u, v) in enumerate(L0):
        o = hc + Vector(((u - R0 / 2) * px, 0, -(v - R0 / 2) * px)); h = bvh.ray_cast(o, Vector((0, 1, 0)))
        if h[0] is not None: Q[i] = h[0][:]
    ok = ~np.isnan(Q[:, 0]) & (np.arange(478) < 468); A_, *_ = np.linalg.lstsq(np.c_[Q[ok], np.ones(ok.sum())], Lp[ok], rcond=None)
    res = np.linalg.norm(np.c_[Q[ok], np.ones(ok.sum())] @ A_ - Lp[ok], axis=1); print("камера фото: точек %d, ошибка %.1f px" % (ok.sum(), res.mean()))
    json.dump({"A": A_.tolist()}, open(CJ, "w")); hr.hide_render = False
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); up = -dn; fwd = np.cross(up, rgt); fwd /= np.linalg.norm(fwd)
Hh = np.array([bo.matrix_world @ v.co for v in bo.data.vertices if v.co.z > 1.55]); UV = np.c_[Hh, np.ones(len(Hh))] @ A_
X0 = Hh.mean(0); Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UV[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UV[:, 1].mean() - PH / 2) / s) * dn      # ортокамера, наилучшая по точкам головы
Mr = Matrix((rgt.tolist(), up.tolist(), (-fwd).tolist())).transposed(); cam.matrix_world = Matrix.Translation(Vector(Xc - fwd * 2.0)) @ Mr.to_4x4()
cam.data.ortho_scale = PW / s; sc.render.resolution_x, sc.render.resolution_y = PW // K, PH // K; sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'OBJECT'
for o in bpy.data.objects:
    if o.type in ('MESH', 'CURVES') and o not in (bo, hr): o.hide_render = True
bo.color = (0, 0, 0, 1); hr.color = (1, 1, 1, 1); sc.render.filepath = S + "reom/_he_mask.png"; bpy.ops.render.render(write_still=True)
M = np.asarray(Image.open(sc.render.filepath).convert("L")) > 127
hm = np.load(S + SEG); T = np.asarray(Image.fromarray(hm.astype(np.uint8) * 255).resize((PW // K, PH // K), Image.BILINEAR)) > 127
h_, w_ = T.shape; roi = np.zeros_like(T); roi[: int(h_ * E("ROIY", 0.75))] = True
iou = (M & T & roi).sum() / max(1, ((M | T) & roi).sum())
def prof(m):
    ys, xs = np.nonzero(m & roi)
    if len(ys) == 0: return None
    cx = w_ / 2; top = ys.min(); L_ = m[:, : int(cx)]; R_ = m[:, int(cx):]
    botL = np.nonzero(L_.any(1))[0].max(); botR = np.nonzero(R_.any(1))[0].max()
    def wid(y): r = np.nonzero(m[y])[0]; return (r.min(), r.max()) if len(r) else (np.nan, np.nan)
    return top, botL, botR, wid
pT, pM = prof(T), prof(M); mm = 1e3 / s * K
print("совпадение силуэта волос %.3f" % iou)
if pT and pM:
    print("верх головы: модель−фото %+.0f мм; низ прядей слева %+.0f мм, справа %+.0f мм (плюс — модель длиннее)" % ((pM[0] - pT[0]) * -mm, (pM[1] - pT[1]) * mm, (pM[2] - pT[2]) * mm))
    for fr, nm in ((0.30, "лоб"), (0.42, "глаза"), (0.55, "рот"), (0.62, "подбородок")):
        y = int(pT[0] + fr * (max(pT[1], pT[2]) - pT[0]) / 0.70); lt, rt = pT[3](y); lm_, rm_ = pM[3](y)
        print("  %-10s ширина: слева %+.0f мм, справа %+.0f мм (плюс — модель шире)" % (nm, (lt - lm_) * mm, (rm_ - rt) * mm))
ov = np.asarray(ph.resize((w_, h_))).astype(np.float32) * 0.45; ov[M & ~T] = (230, 40, 40); ov[T & ~M] = (40, 90, 240); ov[M & T] = ov[M & T] * 0.5 + np.array([120, 120, 120]) * 0.5
Image.fromarray(ov.astype(np.uint8)).save(a[1] + "_ov.png"); json.dump({"iou": float(iou)}, open(a[1] + ".json", "w"))
