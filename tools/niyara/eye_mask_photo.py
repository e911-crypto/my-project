"""Маска видимой части глаза (белок + радужка) на фото ИИ 1 по пикселям: в окрестности глаза (точки MediaPipe) — белок
(светлый, малонасыщенный) и круг радужки (точки 468–477), ограничено областью между веками; самая крупная связная часть.
Пишет reom/eyeopen_mask.npy и картинку проверки. python eye_mask_photo.py"""
import os, json, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from PIL import Image
from matplotlib.path import Path
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d))
ph = Image.open(S + os.environ.get("PH", "nw/photo_clean.jpg")); PW, PH = ph.size; A = np.asarray(ph.convert("RGB")).astype(np.float32) / 255
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(ph.convert("RGB"))))); Lp = np.array([[q.x * PW, q.y * PH] for q in r.face_landmarks[0]])
RING = {-1: [33, 246, 161, 160, 159, 158, 157, 173, 133, 155, 154, 153, 145, 144, 163, 7], 1: [263, 466, 388, 387, 386, 385, 384, 398, 362, 382, 381, 380, 374, 373, 390, 249]}
IRIS = {-1: (468, [469, 470, 471, 472]), 1: (473, [474, 475, 476, 477])}
M = np.zeros((PH, PW), bool); info = {}
for sg, ring in RING.items():
    P = Lp[ring]; c = P.mean(0); Pe = c + (P - c) * np.array([E("EX", 1.12), E("EY", 1.45)])
    x0, y0 = (Pe.min(0) - 3).astype(int); x1, y1 = (Pe.max(0) + 3).astype(int)
    yy, xx = np.mgrid[y0:y1, x0:x1]; inside = Path(Pe).contains_points(np.c_[xx.ravel() + .5, yy.ravel() + .5]).reshape(xx.shape)
    W = A[y0:y1, x0:x1]; L = W.mean(2); sat = W.max(2) - W.min(2)
    ic, ir = IRIS[sg]; cc = Lp[ic]; rad = np.mean(np.linalg.norm(Lp[ir] - cc, axis=1)) * E("IR", 1.0)
    iris = (xx + .5 - cc[0]) ** 2 + (yy + .5 - cc[1]) ** 2 < rad ** 2
    skinL = np.percentile(L[inside & ~iris], 80); skinS = np.percentile(sat[inside & ~iris], 60)
    scl = (sat < skinS * E("SS", 0.62)) & (L > skinL * E("SL", 0.72))
    dark_lid = L < skinL * E("DL", 0.55)                                   # линия ресниц и тень века — граница
    m = inside & ((scl) | (iris & ~dark_lid))
    m = ndi.binary_closing(m, iterations=2); m = ndi.binary_opening(m, iterations=1); m = ndi.binary_fill_holes(m)
    lab, n = ndi.label(m); k = lab[int(cc[1]) - y0, int(cc[0]) - x0] if lab[int(cc[1]) - y0, int(cc[0]) - x0] else (np.argmax(ndi.sum(m, lab, range(1, n + 1))) + 1)
    m = lab == k; M[y0:y1, x0:x1] |= m
    info[sg] = {"bbox": [int(x0), int(y0), int(x1), int(y1)], "area": int(m.sum())}
    print("глаз %s: видимая часть %d px, ширина %d px, высота %d px" % ("её правый" if sg < 0 else "её левый", m.sum(), np.ptp(np.nonzero(m.any(0))[0]) + 1, np.ptp(np.nonzero(m.any(1))[0]) + 1))
np.save(S + "reom/eyeopen_mask.npy", M); json.dump(info, open(S + "reom/eyeopen_info.json", "w"))
ov = (A * 255).astype(np.float32); edge = M ^ ndi.binary_erosion(M); ov[edge] = (255, 0, 0)
x0 = min(i["bbox"][0] for i in info.values()) - 20; x1 = max(i["bbox"][2] for i in info.values()) + 20; y0 = min(i["bbox"][1] for i in info.values()) - 20; y1 = max(i["bbox"][3] for i in info.values()) + 20
Image.fromarray(ov.astype(np.uint8)).crop((x0, y0, x1, y1)).resize(((x1 - x0) * 3, (y1 - y0) * 3), Image.NEAREST).save(S + "reom/_eyemask.png")
