import mediapipe as mp, numpy as np, json, cv2
from PIL import Image
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
GAME = "/home/user/my-project/game/assets/heads/head_a_head_a_photo.jpg"
SRC = "/root/.claude/uploads/83ff0ee6-57b6-59a3-9e42-da0c7213531e/f59b06be-image.png"
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=S + "face_landmarker.task"), num_faces=1))
def lms(path):
    im = np.asarray(Image.open(path).convert("RGB"))
    r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=im))
    return im, np.array([[p.x * im.shape[1], p.y * im.shape[0]] for p in r.face_landmarks[0]], np.float32)
gim, G = lms(GAME); sim, F = lms(SRC)
ids = [1, 2, 98, 327, 129, 358, 6, 168]
# целевая средняя линия: середина между внутренними уголками глаз на исходной текстуре (то же, на что натянута сетка)
mid_x = (G[133][0] + G[362][0]) / 2
tgt_tip = np.array([mid_x, G[1][1]], np.float32)
# масштаб по ширине крыльев, без поворота
s = (G[358][0] - G[129][0]) / (F[358][0] - F[129][0])
src_c = F[[1, 2]].mean(0)
# центр носа в исходнике — по крыльям, перенос в цель
Fc = (F[129] + F[358]) / 2; Gc = np.array([mid_x, (G[129][1] + G[358][1]) / 2], np.float32)
M = np.array([[s, 0, Gc[0] - s * Fc[0]], [0, s, Gc[1] - s * Fc[1]]], np.float32)
print("scale", round(float(s), 3), "mid_x", round(float(mid_x), 1), "tip target", tgt_tip.round(1))
warp = cv2.warpAffine(sim, M, (gim.shape[1], gim.shape[0]), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
nose_ids = [168, 6, 197, 195, 5, 4, 1, 19, 94, 2, 98, 97, 326, 327, 129, 358]
hull = cv2.convexHull(G[nose_ids].astype(np.int32))
mask = np.zeros(gim.shape[:2], np.float32); cv2.fillConvexPoly(mask, hull, 1.0)
mask = cv2.GaussianBlur(cv2.dilate(mask, np.ones((7, 7), np.uint8)), (0, 0), 3.0)[..., None]
lab_g = cv2.cvtColor(gim, cv2.COLOR_RGB2LAB).astype(np.float32)
lab_w = cv2.cvtColor(warp, cv2.COLOR_RGB2LAB).astype(np.float32)
core = (mask[..., 0] > 0.5).astype(np.uint8)
ring = cv2.dilate(core, np.ones((31, 31), np.uint8)) - core
mg = lab_g[ring > 0].mean(0); sg = lab_g[ring > 0].std(0) + 1e-3
mw = lab_w[ring > 0].mean(0); sw = lab_w[ring > 0].std(0) + 1e-3
lab_adj = np.clip((lab_w - mw) * (sg / sw) * 0.5 + (lab_w - mw) * 0.5 + mg, 0, 255)
patch = cv2.cvtColor(lab_adj.astype(np.uint8), cv2.COLOR_LAB2RGB).astype(np.float32)
out = np.clip(gim.astype(np.float32) * (1 - mask) + patch * mask, 0, 255).astype(np.uint8)
Image.fromarray(out).save(S + "head_a_nose_v3.png")
cmp_ = np.concatenate([gim, out], axis=1)
Image.fromarray(cmp_).resize((cmp_.shape[1] * 2, cmp_.shape[0] * 2), Image.LANCZOS).save(S + "nose_v3_compare.png")
print("saved")
