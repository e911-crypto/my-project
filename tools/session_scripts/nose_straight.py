import mediapipe as mp, numpy as np, cv2
from PIL import Image
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
src = np.asarray(Image.open(S + "head_a_nose_test2.png").convert("RGB"))
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=S + "face_landmarker.task"), num_faces=1))
r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=src))
L = np.array([[p.x * src.shape[1], p.y * src.shape[0]] for p in r.face_landmarks[0]], np.float32)
eyeMid = (L[33] + L[263]) / 2
mid_x = (L[33][0] + L[263][0]) / 2
tip = L[1]; nl = L[98]; nr = L[327]; al_l = L[129]; al_r = L[358]
print("eye midline x", round(mid_x,1), "tip x", round(tip[0],1), "offset px", round(tip[0]-mid_x,1))
print("nostril L/R dist from mid", round(mid_x-nl[0],1), round(nr[0]-mid_x,1), "alar L/R", round(mid_x-al_l[0],1), round(al_r[0]-mid_x,1))
# целевые точки: симметрия относительно средней линии глаз
half_nost = ((nl[0] - tip[0]) * -1 + (nr[0] - tip[0])) / 2  # средняя полуширина ноздрей
ctrl_src = [L[1], L[98], L[327], L[129], L[358], L[2], L[6], L[168]]
ctrl_dst = []
def tgt(p, dx): return np.array([mid_x + dx, p[1]], np.float32)
hw_n = (nr[0] - nl[0]) / 2
hw_a = (al_r[0] - al_l[0]) / 2
ctrl_dst = [tgt(L[1], 0), tgt(L[98], -hw_n), tgt(L[327], hw_n), tgt(L[129], -hw_a), tgt(L[358], hw_a), tgt(L[2], 0), tgt(L[6], 0), tgt(L[168], 0)]
src_pts = np.array(ctrl_src, np.float32)[None]
dst_pts = np.array(ctrl_dst, np.float32)[None]
# оставить края неподвижными
anchors = [L[33], L[263], L[133], L[362], L[61], L[291], L[152], L[10]]
src_pts = np.concatenate([src_pts[0], np.array(anchors, np.float32)])[None]
dst_pts = np.concatenate([dst_pts[0], np.array(anchors, np.float32)])[None]
tps = cv2.createThinPlateSplineShapeTransformer()
matches = [cv2.DMatch(i, i, 0) for i in range(len(src_pts[0]))]
tps.estimateTransformation(dst_pts, src_pts, matches)
out = tps.warpImage(src)
Image.fromarray(out).save(S + "head_a_nose_straight.png")
# проверка
r2 = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=out))
if r2.face_landmarks:
    L2 = np.array([[p.x * out.shape[1], p.y * out.shape[0]] for p in r2.face_landmarks[0]], np.float32)
    m2 = (L2[33][0] + L2[263][0]) / 2
    print("after: tip offset px", round(L2[1][0] - m2, 1), "nostrils", round(m2 - L2[98][0], 1), round(L2[327][0] - m2, 1))
cmp_ = np.concatenate([src, out], axis=1)
Image.fromarray(cmp_).resize((cmp_.shape[1]*2, cmp_.shape[0]*2), Image.LANCZOS).save(S + "nose_straight_compare.png")
print("saved")
