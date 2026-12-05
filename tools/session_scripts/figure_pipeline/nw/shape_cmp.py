"""Сравнение формы лица: фото vs рендер анфас. Ориентиры MediaPipe, поворот головы снят, совмещение подобием."""
import mediapipe as mp, numpy as np, json, cv2, sys
from PIL import Image
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=S + "face_landmarker.task"), num_faces=1, output_facial_transformation_matrixes=True))
def lms(path):
    im = np.asarray(Image.open(path).convert("RGB")); h, w = im.shape[:2]
    r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(im)))
    lm = np.array([[p.x * w, p.y * h, p.z * w] for p in r.face_landmarks[0]]); M = np.array(r.facial_transformation_matrixes[0])
    R = M[:3, :3]; R = R / np.cbrt(np.linalg.det(R))
    c = lm.mean(0); q = (lm - c) * [1, -1, -1]                    # в систему камеры MediaPipe (y вверх, z к камере)
    return im, lm, q @ R                                           # R^T * q: канонический анфас
imP, lmP, cP = lms(S + "nw/photo.jpg"); imR, lmR, cR = lms(S + (sys.argv[1] if len(sys.argv) > 1 else "nw/r_hh_front.png"))
def D(c, a, b): return np.linalg.norm(c[a, :2] - c[b, :2])
def meas(c):
    W = D(c, 234, 454); m = {}
    m["высота лица (брови–подбородок) / ширина"] = D(c, 9, 152) / W
    m["высота лба–подбородок (10–152) / ширина"] = D(c, 10, 152) / W
    m["ширина челюсти (172–397) / ширина скул"] = D(c, 172, 397) / W
    m["ширина у подбородка (150–379) / ширина скул"] = D(c, 150, 379) / W
    m["расстояние между зрачками / ширина"] = D(c, 468, 473) / W
    m["ширина глаза / ширина"] = 0.5 * (D(c, 33, 133) + D(c, 263, 362)) / W
    m["ширина носа / ширина"] = D(c, 129, 358) / W
    m["длина носа (168–2) / ширина"] = D(c, 168, 2) / W
    m["ширина рта / ширина"] = D(c, 61, 291) / W
    m["нос–рот (2–13) / ширина"] = D(c, 2, 13) / W
    m["рот–подбородок (14–152) / ширина"] = D(c, 14, 152) / W
    m["брови–глаза (105–159) / ширина"] = D(c, 105, 159) / W
    return m
a, b = meas(cP), meas(cR)
print("%-48s %7s %7s %7s" % ("пропорция", "фото", "модель", "разн.%"))
for k in a: print("%-48s %7.3f %7.3f %+6.1f" % (k, a[k], b[k], 100 * (b[k] / a[k] - 1)))
# совмещение подобием (2D, анфас) и отклонения по контуру
X = cP[:, :2] - cP[:, :2].mean(0); Y = cR[:, :2] - cR[:, :2].mean(0)
U, s_, Vt = np.linalg.svd(Y.T @ X); Rr = U @ Vt; sc = s_.sum() / (Y ** 2).sum(); Ya = sc * Y @ Rr
W = D(cP, 234, 454); err = np.linalg.norm(Ya - X, axis=1) / W * 100
OV = [10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
print("отклонение точек, %% ширины лица: все — среднее %.1f, макс %.1f; контур лица — среднее %.1f, макс %.1f" % (err.mean(), err.max(), err[OV].mean(), err[OV].max()))
JAW = [172,136,150,149,176,148,152,377,400,378,379,365,397]; print("челюсть/подбородок: среднее %.1f, макс %.1f" % (err[JAW].mean(), err[JAW].max()))
# картинка: контуры фото (зелёный) поверх рендера (в координатах рендера)
Xr = cR[:, :2]; A = (X @ Rr.T) / sc + Xr.mean(0)                  # фото-ориентиры в канонич. системе рендера
# обратно в пиксели рендера: приближённо — аффинное совмещение канонических точек рендера с его пикселями
G = np.hstack([Xr, np.ones((len(Xr), 1))]); T, *_ = np.linalg.lstsq(G, lmR[:, :2], rcond=None)
pr = np.hstack([A, np.ones((len(A), 1))]) @ T; pm = G @ T
out = imR[..., ::-1].copy()
def draw(pts, idx, col, closed=True): cv2.polylines(out, [np.round(pts[idx]).astype(np.int32)], closed, col, 2, cv2.LINE_AA)
LIP = [61,146,91,181,84,17,314,405,321,375,291,409,270,269,267,0,37,39,40,185]; EL = [33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246]; ER = [263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466]
NOSE = [129,98,97,2,326,327,358]; BL = [70,63,105,66,107]; BR = [300,293,334,296,336]
for pts, col in ((pm, (0, 0, 255)), (pr, (0, 220, 0))):
    draw(pts, OV, col); draw(pts, LIP, col); draw(pts, EL, col); draw(pts, ER, col); draw(pts, NOSE, col, False); draw(pts, BL, col, False); draw(pts, BR, col, False)
cv2.imwrite(S + "nw/shape_cmp.jpg", out, [cv2.IMWRITE_JPEG_QUALITY, 92])
