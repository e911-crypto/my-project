"""Разрез глаз по фото ИИ 1: край век в сетке (граница выреза глаза) в камере фото подгоняется к контуру глаза с фото
(16 точек MediaPipe на глаз: верхнее и нижнее веко, уголки); сдвиг — в плоскости кадра, с плавным затуханием по коже век.
Проверка: маска видимого глазного яблока в камере фото против контура фото (совпадение площади, IoU).
python lid_fit.py -- in.blend out.blend   env: IT, RAD (м)"""
import bpy, bmesh, sys, os, json, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from PIL import Image
from matplotlib.path import Path
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
ph = Image.open(S + "nw/photo.jpg"); PW, PH = ph.size
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(ph.convert("RGB"))))); Lp = np.array([[q.x * PW, q.y * PH] for q in r.face_landmarks[0]])
A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"])
a1, a2 = A_[:3, 0], A_[:3, 1]; s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn)
EYES = {  # её правый — слева на снимке (x модели < 0), её левый — справа
    -1: ([33, 246, 161, 160, 159, 158, 157, 173, 133], [33, 7, 163, 144, 145, 153, 154, 155, 133]),
    1: ([263, 466, 388, 387, 386, 385, 384, 398, 362], [263, 249, 390, 373, 374, 380, 381, 382, 362])}
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
C = np.array([v.co[:] for v in me.vertices]); N = len(C)
Hh = C[C[:, 2] > 1.55]; UVh = np.c_[Hh, np.ones(len(Hh))] @ A_; X0 = Hh.mean(0)
Xc = X0 + (((Hh @ rgt).mean() - X0 @ rgt) - (UVh[:, 0].mean() - PW / 2) / s) * rgt + (((Hh @ dn).mean() - X0 @ dn) - (UVh[:, 1].mean() - PH / 2) / s) * dn
def proj(P): return np.c_[PW / 2 + ((P - Xc) @ rgt) * s, PH / 2 + ((P - Xc) @ dn) * s]
eyem = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil")}
eye = np.zeros(N, bool)
for p in me.polygons:
    if p.material_index in eyem: eye[list(p.vertices)] = True
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
rim = {}
for e in bm.edges:
    if e.is_boundary and not any(f.material_index in eyem for f in e.link_faces) and all(abs(v.co.x) > 0.008 and 1.66 < v.co.z < 1.75 and v.co.y < 0.0 for v in e.verts):
        for v in e.verts: rim.setdefault(1 if v.co.x > 0 else -1, set()).add(v.index)
adj = [[] for _ in range(N)]
for e in me.edges: i, j = e.vertices; adj[i].append(j); adj[j].append(i)
def curve(ids):
    P = Lp[ids]; o = np.argsort(P[:, 0]); return P[o]
for it in range(int(E("IT", 3))):
    D = np.zeros_like(C); err = []
    for sg, (up_ids, lo_ids) in EYES.items():
        ids = sorted(rim.get(sg, []));
        if not ids: continue
        U = curve(up_ids); Lw = curve(lo_ids)
        if os.environ.get("CONTOUR"):
            cj = json.load(open(S + "reom/eye_contour.json"))[str(sg)]; U = np.array(cj["up"]); Lw = np.array(cj["lo"])
        if os.environ.get("EVAL"):                                            # по сглаженной сетке (как в кадре): первые N вершин — предельные положения исходных
            me.vertices.foreach_set("co", C.astype(np.float32).ravel()); me.update(); sub_ = bo.modifiers.get("sub")
            if sub_: _lv = sub_.levels; sub_.levels = sub_.render_levels
            dg_ = bpy.context.evaluated_depsgraph_get(); dg_.update(); ev_ = bo.evaluated_get(dg_).to_mesh(); Ce = np.array([ev_.vertices[i].co[:] for i in ids]); bo.evaluated_get(dg_).to_mesh_clear()
            if sub_: sub_.levels = _lv
            uv = proj(Ce)
        else: uv = proj(C[ids])
        cl, cr = U[0], U[-1]
        for k, i in enumerate(ids):
            u, v = uv[k]; vc = np.interp(u, [cl[0], cr[0]], [cl[1], cr[1]])
            if u < cl[0] or u > cr[0]:
                t = cl if abs(u - cl[0]) < abs(u - cr[0]) else cr; du, dv = t[0] - u, t[1] - v
            else:
                tv = np.interp(u, U[:, 0], U[:, 1]) + E("UPOFF", 0) if v <= vc else np.interp(u, Lw[:, 0], Lw[:, 1]) - E("LOOFF", 0); du, dv = 0.0, tv - v
            D[i] = (du * rgt + dv * dn) / s; err.append(np.hypot(du, dv))
    print("проход %d: край век от контура фото — сред %.1f px (%.2f мм), макс %.1f px" % (it, np.mean(err), np.mean(err) / s * 1e3, np.max(err)), flush=True)
    # растекание на кожу век (без глазного яблока)
    src = np.where(np.linalg.norm(D, axis=1) > 0)[0]; Pd = C[src]; Dd = D[src]; rad = E("RAD", 0.004)
    near = np.where((~eye) & (C[:, 2] > 1.6))[0]; Pn = C[near]
    d2 = ((Pn[:, None, :] - Pd[None]) ** 2).sum(-1); W = np.exp(-d2 / (2 * rad * rad)); Dn = (W @ Dd) / (W.sum(1, keepdims=True) + 1e-9) * np.clip(W.max(1, keepdims=True) * 1.0, 0, 1)
    C[near] += Dn * E("K", 0.9)
print("итог: край век подогнан"); me.vertices.foreach_set("co", C.astype(np.float32).ravel()); me.update()
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
