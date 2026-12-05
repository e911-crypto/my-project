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
img = np.asarray(Image.open(S + "head_a_nose_v5.png").convert("RGB"))
H, W = img.shape[:2]
DX = 8.0
# кончик: нижняя часть носа (ниже переносицы), растушёванная маска
nose_ids = [168, 6, 197, 195, 5, 4, 1, 19, 94, 2, 98, 97, 326, 327, 129, 358]
hull = cv2.convexHull(G[nose_ids].astype(np.int32))
full = np.zeros((H, W), np.float32); cv2.fillConvexPoly(full, hull, 1.0)
y_split = G[6][1] + 0.35 * (G[2][1] - G[6][1])
yy = np.arange(H, dtype=np.float32)[:, None].repeat(W, 1)
tipw = np.clip((yy - (y_split - 6)) / 14.0, 0, 1)
region = cv2.GaussianBlur(full * tipw, (0, 0), 4.0)
M = np.float32([[1, 0, DX], [0, 1, 0]])
shifted = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
a = region[..., None]
out = (img.astype(np.float32) * (1 - a) + shifted.astype(np.float32) * a).clip(0, 255).astype(np.uint8)
Image.fromarray(out).save(S + "head_a_nose_v6.png")
print("saved v6, y_split", round(float(y_split), 1))
