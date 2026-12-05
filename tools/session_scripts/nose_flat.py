import mediapipe as mp, numpy as np, cv2
from PIL import Image
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
GAME = "/home/user/my-project/game/assets/heads/head_a_head_a_photo.jpg"
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=S + "face_landmarker.task"), num_faces=1))
gim = np.asarray(Image.open(GAME).convert("RGB"))
r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=gim))
G = np.array([[p.x * gim.shape[1], p.y * gim.shape[0]] for p in r.face_landmarks[0]], np.float32)
v4 = np.asarray(Image.open(S + "head_a_nose_v4.png").convert("RGB")).astype(np.float32)
nose_ids = [168, 6, 197, 195, 5, 4, 1, 19, 94, 2, 98, 97, 326, 327, 129, 358]
hull = cv2.convexHull(G[nose_ids].astype(np.int32))
mask = np.zeros(gim.shape[:2], np.float32); cv2.fillConvexPoly(mask, hull, 1.0)
xc = float((G[6][0] + G[2][0]) / 2)  # ось носа по переносице и основанию
lab = cv2.cvtColor(v4.astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
m = mask > 0.5
ys, xs = np.nonzero(m)
L = lab[..., 0]
A = np.stack([np.ones_like(xs, np.float32), (xs - xc).astype(np.float32)], 1)
coef, *_ = np.linalg.lstsq(A, L[ys, xs], rcond=None)
print("axis x", round(xc, 1), "luminance slope per px", round(float(coef[1]), 3), "mean L", round(float(coef[0]), 1))
xx = np.arange(lab.shape[1], dtype=np.float32)[None, :].repeat(lab.shape[0], 0)
corr = (coef[1] * (xx - xc))
lab2 = lab.copy()
lab2[..., 0] = np.where(mask > 0.02, np.clip(L - corr * mask, 0, 255), L)
out = cv2.cvtColor(np.clip(lab2, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)
Image.fromarray(out).save(S + "head_a_nose_v5.png")
print("saved v5")
