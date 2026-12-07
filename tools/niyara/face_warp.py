"""Черты лица точно по фото ИИ 1: модель снимается камерой фото, на рендере и на фото — 478 точек лица (MediaPipe);
точки рендера лучом ложатся на сетку, сетка головы сдвигается в плоскости кадра так, чтобы они попали в точки фото
(плавное поле, радиус SIG); глазные яблоки сдвигаются целиком вместе с разрезом глаз. Несколько проходов.
python face_warp.py -- in.blend out.blend   env: IT (проходы), SIG (м), K (доля шага)"""
import bpy, sys, os, json, subprocess, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
def lms(im):
    r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(im.convert("RGB"))))); return np.array([[q.x * im.width, q.y * im.height] for q in r.face_landmarks[0]])
ph = Image.open(S + "nw/photo.jpg"); PW, PH = ph.size; Lp = lms(ph)
A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"])
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
# окно кадра портрета (как portrait_photo.py по умолчанию, PY1=1050)
_c = Lp[:468].mean(0); _h = 0.78 * max(np.ptp(Lp[:468, 0]), np.ptp(Lp[:468, 1]))
X0p, X1p, Y0p, Y1p = [int(E(k, d)) for k, d in (("PX0", _c[0] - _h), ("PX1", _c[0] + _h), ("PY0", max(0, _c[1] - _h * 1.05)), ("PY1", min(PH, _c[1] + _h * 0.95)))]; RES = 900
cur = S + "reom/_fw_cur.blend"; bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bpy.ops.wm.save_as_mainfile(filepath=cur)
def render():
    env = dict(os.environ, PYTHONPATH="bpy_site:mp_site", KEY="50", FILL="20", TOP="24", AMB="0.17", SPP="8", RES=str(RES), PX0=str(X0p), PX1=str(X1p), PY0=str(Y0p), PY1=str(Y1p))
    subprocess.run(["python3", "work/portrait_photo.py", "--", cur, S + "reom/_fw.png"], env=env, cwd=S, capture_output=True)
    im = Image.open(S + "reom/_fw.png"); w = im.width // 2; ren = im.crop((w, 0, 2 * w, im.height)); sc_ = (X1p - X0p) / w
    L = lms(ren) * sc_ + np.array([X0p + ((X1p - X0p) - w * sc_) / 2, Y0p + ((Y1p - Y0p) - ren.height * sc_) / 2]); return L
for it in range(int(E("IT", 4))):
    bpy.ops.wm.open_mainfile(filepath=cur, load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
    C = np.array([v.co[:] for v in me.vertices]); Hh = C[C[:, 2] > 1.55]; UV = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
    Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UV[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UV[:, 1].mean() - PH / 2) / s) * dn
    Lr = render(); R = Lp[:468] - Lr[:468]; err = np.linalg.norm(R, axis=1)
    print("проход %d: расхождение точек лица сред %.1f px фото (%.2f мм), макс %.1f px" % (it, err.mean(), err.mean() / s * 1e3, err.max()), flush=True)
    if it == int(E("IT", 4)) - 1: break
    dg = bpy.context.evaluated_depsgraph_get(); em = bo.evaluated_get(dg).to_mesh(); bvh = BVHTree.FromPolygons([v.co[:] for v in em.vertices], [p.vertices[:] for p in em.polygons])
    Q = np.full((468, 3), np.nan)
    for i in range(468):
        u, v = Lr[i]; o = Xc + (u - PW / 2) / s * rgt + (v - PH / 2) / s * dn - fwd * 0.5; h = bvh.ray_cast(Vector(o), Vector(fwd))
        if h[0] is not None: Q[i] = h[0][:]
    ok = ~np.isnan(Q[:, 0]); Qo = Q[ok]; D = (R[ok, 0:1] * rgt + R[ok, 1:2] * dn) / s * E("K", 0.9)       # метры в плоскости кадра
    sg = E("SIG", 0.009)
    mi = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil")}
    eye = np.zeros(len(C), bool)
    for p in me.polygons:
        if p.material_index in mi: eye[list(p.vertices)] = True
    head = C[:, 2] > 1.45; idx = np.where(head)[0]; P = C[idx]
    # лицевые вершины (спереди): поле сдвигов по ближайшим точкам
    disp = np.zeros_like(P)
    for st in range(0, len(P), 3000):
        d2 = ((P[st:st + 3000, None, :] - Qo[None]) ** 2).sum(-1); W = np.exp(-d2 / (2 * sg * sg)); disp[st:st + 3000] = (W @ D) / (W.sum(1, keepdims=True) + E("REG", 0.15))
    front = np.clip(((Xc - P) @ (-fwd) * 0 + (P - X0) @ (-fwd) + 0.02) / 0.03, 0, 1)       # затылок не трогаем
    disp *= front[:, None]
    # глазные яблоки — целиком: сдвиг центра каждого
    for sgn in (1, -1):
        m_ = eye[idx] & (sgn * P[:, 0] > 0)
        if m_.any(): disp[m_] = disp[m_].mean(0)
    C[idx] += disp; me.vertices.foreach_set("co", C.astype(np.float32).ravel()); me.update()
    if "lashes" in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects["lashes"])          # ресницы перестраиваются после
    bpy.ops.wm.save_as_mainfile(filepath=cur)
    print("   сдвиг сетки: сред %.2f мм, макс %.2f мм" % (np.linalg.norm(disp, axis=1).mean() * 1e3, np.linalg.norm(disp, axis=1).max() * 1e3), flush=True)
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
