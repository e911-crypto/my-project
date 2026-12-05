import mediapipe as mp, numpy as np, json, cv2
from PIL import Image
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
GAME = "/home/user/my-project/game/assets/heads/head_a_head_a_photo.jpg"
SRC = "/root/.claude/uploads/83ff0ee6-57b6-59a3-9e42-da0c7213531e/f59b06be-image.png"
opt = vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=S + "face_landmarker.task"), num_faces=1)
det = vision.FaceLandmarker.create_from_options(opt)
def lms(path):
    im = np.asarray(Image.open(path).convert("RGB"))
    r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=im))
    return im, np.array([[p.x * im.shape[1], p.y * im.shape[0]] for p in r.face_landmarks[0]], np.float32)
gim, G = lms(GAME)
sim, F = lms(SRC)
print("src lm", F.shape)
print("game", gim.shape, "src", sim.shape)
# опорные точки: глаза (внутр./внеш.), переносица, спинка носа, крылья, кончик, основание
ids = [33, 133, 263, 362, 6, 168, 195, 1, 2, 98, 327, 129, 358, 94]
# similarity (Umeyama) F -> G
a = F[ids]; b = G[ids]
ma, mb = a.mean(0), b.mean(0); A = a - ma; B = b - mb
U_, D, Vt = np.linalg.svd(B.T @ A / len(ids))
R = U_ @ Vt
if np.linalg.det(R) < 0: U_[:, 1] *= -1; R = U_ @ Vt
s = D.sum() / (A ** 2).sum() * len(ids)
M = np.hstack([s * R, (mb - s * R @ ma)[:, None]]).astype(np.float32)
res = np.linalg.norm((np.hstack([a, np.ones((len(ids), 1))]) @ M.T) - b, axis=1)
print("scale %.3f rot %.2f deg resid px mean %.2f max %.2f" % (s, np.degrees(np.arctan2(R[1, 0], R[0, 0])), res.mean(), res.max()))
warp = cv2.warpAffine(sim, M, (gim.shape[1], gim.shape[0]), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
# маска носа: выпуклая оболочка точек носа G, расширенная и растушёванная
nose_ids = [168, 6, 197, 195, 5, 4, 1, 19, 94, 2, 98, 97, 326, 327, 129, 358, 440, 220, 61, 291]
nose_ids = [i for i in nose_ids if i not in (61, 291)]
pts = G[nose_ids].astype(np.int32)
hull = cv2.convexHull(pts)
mask = np.zeros(gim.shape[:2], np.float32)
cv2.fillConvexPoly(mask, hull, 1.0)
mask = cv2.GaussianBlur(cv2.dilate(mask, np.ones((7, 7), np.uint8)), (0, 0), 3.0)[..., None]
# цветовое согласование: средние/разброс в Lab по кольцу вокруг носа
lab_g = cv2.cvtColor(gim, cv2.COLOR_RGB2LAB).astype(np.float32)
lab_w = cv2.cvtColor(warp, cv2.COLOR_RGB2LAB).astype(np.float32)
ring = cv2.dilate((mask[..., 0] > 0.5).astype(np.uint8), np.ones((31, 31), np.uint8)) - (mask[..., 0] > 0.5).astype(np.uint8)
mg = lab_g[ring > 0].mean(0); sg = lab_g[ring > 0].std(0) + 1e-3
mw = lab_w[ring > 0].mean(0); sw = lab_w[ring > 0].std(0) + 1e-3
lab_adj = (lab_w - mw) * (sg / sw) * 0.5 + (lab_w - mw) * 0.5 + mg
lab_adj = np.clip(lab_adj, 0, 255)
patch = cv2.cvtColor(lab_adj.astype(np.uint8), cv2.COLOR_LAB2RGB).astype(np.float32)
out = gim.astype(np.float32) * (1 - mask) + patch * mask
out = np.clip(out, 0, 255).astype(np.uint8)
Image.fromarray(out).save(S + "head_a_nose_test2.png")
cmp = np.concatenate([gim, out, warp], axis=1)
Image.fromarray(cmp).resize((cmp.shape[1] * 2, cmp.shape[0] * 2), Image.LANCZOS).save(S + "nose_compare2.png")
print("saved")
