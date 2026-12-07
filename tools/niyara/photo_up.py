"""Фото ИИ 1 ×2: основа — фото 1 (Ланцош ×2: цвет, форма, глаза — только с него); мелкая фактура кожи, бровей и губ — с улучшенной
версии (ref5/photo1_up.webp), выровненной по 478 точкам лица кусочно-аффинно (треугольники точек) под геометрию фото 1. Переносится только
высокочастотная часть (разница с её же размытием), в зоне лица; глаза (белок, радужка) — без переноса. Затем мягкая резкость.
Проверка: точки лица результата против фото 1 ×2. python photo_up.py out.png"""
import sys, os, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from PIL import Image
from matplotlib.path import Path
from scipy import ndimage as ndi
from scipy.spatial import Delaunay
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)); K = int(E("K", 2))
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
def lm(im):
    r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(im.convert("RGB"))))); return np.array([[q.x * im.width, q.y * im.height] for q in r.face_landmarks[0]])
a = Image.open(S + "nw/photo_clean.jpg").convert("RGB"); b = Image.open(S + "ref5/photo1_up.webp").convert("RGB")
La, Lb = lm(a), lm(b); W, H = a.size; W2, H2 = W * K, H * K
U = np.asarray(a.resize((W2, H2), Image.LANCZOS)).astype(np.float32) / 255
B = np.asarray(b).astype(np.float32) / 255
# кусочно-аффинное отображение: точка фото 1 (×K) → точка новой версии
P1 = La[:468] * K; P2 = Lb[:468]
tri = Delaunay(P1); yy, xx = np.mgrid[0:H2, 0:W2]; Q = np.c_[xx.ravel() + .5, yy.ravel() + .5]
x0, y0 = P1.min(0).astype(int) - 2; x1, y1 = P1.max(0).astype(int) + 2
box = (Q[:, 0] > x0) & (Q[:, 0] < x1) & (Q[:, 1] > y0) & (Q[:, 1] < y1); idx = np.where(box)[0]
simp = tri.find_simplex(Q[idx]); ok = simp >= 0; idx = idx[ok]; simp = simp[ok]
T = tri.transform[simp]; bc2 = np.einsum('ijk,ik->ij', T[:, :2], Q[idx] - T[:, 2]); bc = np.c_[bc2, 1 - bc2.sum(1)]
V = tri.simplices[simp]; M2 = (bc[:, :, None] * P2[V]).sum(1)
Wb = np.zeros((H2, W2, 3), np.float32); inside = np.zeros(H2 * W2, bool); inside[idx] = True; inside = inside.reshape(H2, W2)
for c in range(3): Wb[..., c].ravel()[idx] = ndi.map_coordinates(B[..., c], [M2[:, 1] - .5, M2[:, 0] - .5], order=3, mode="nearest")
# высокие частоты новой версии, приведённые к масштабу фото 1 ×K
sg = E("SIG", 1.6) * K / 2
hp = Wb - np.stack([ndi.gaussian_filter(Wb[..., c], sg) for c in range(3)], -1)
hpU = U - np.stack([ndi.gaussian_filter(U[..., c], sg) for c in range(3)], -1)
# маска: лицо без глаз (белок, радужка), мягкий край
EYE = {-1: [33, 246, 161, 160, 159, 158, 157, 173, 133, 155, 154, 153, 145, 144, 163, 7], 1: [263, 466, 388, 387, 386, 385, 384, 398, 362, 382, 381, 380, 374, 373, 390, 249]}
eye = np.zeros((H2, W2), bool)
for ring in EYE.values():
    pts = La[ring] * K; c = pts.mean(0); pts = c + (pts - c) * E("EYEX", 1.15); eye |= Path(pts).contains_points(np.c_[xx.ravel() + .5, yy.ravel() + .5]).reshape(H2, W2)
m = inside & ~ndi.binary_dilation(eye, iterations=int(2 * K))
m = ndi.gaussian_filter(ndi.binary_erosion(m, iterations=int(6 * K)).astype(np.float32), 3 * K)
w = E("DET", 0.85) * m
out = U - hpU * w[..., None] + hp * w[..., None]                       # своя высокая частота заменяется более чёткой
# мягкая резкость всего кадра
bl = np.stack([ndi.gaussian_filter(out[..., c], 1.2 * K / 2) for c in range(3)], -1); out = out + E("SHARP", 0.35) * (out - bl)
out = np.clip(out, 0, 1); Image.fromarray((out * 255 + .5).astype(np.uint8)).save(S + sys.argv[1])
Lo = lm(Image.fromarray((out * 255 + .5).astype(np.uint8))); d = np.linalg.norm(Lo[:468] - La[:468] * K, axis=1); iod = np.linalg.norm(La[33] - La[263]) * K
print("фото ×%d: %dx%d; точки лица против фото 1: сред %.2f px (%.2f %% межглазного), макс %.1f px" % (K, W2, H2, d.mean(), 100 * d.mean() / iod, d.max()))
