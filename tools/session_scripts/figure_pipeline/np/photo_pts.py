import mediapipe as mp, numpy as np, json
from PIL import Image
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
SRC = "/root/.claude/uploads/83ff0ee6-57b6-59a3-9e42-da0c7213531e/a76fae24-image.jpg"
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=S + "face_landmarker.task"), num_faces=1))
im = np.asarray(Image.open(SRC).convert("RGB")); h, w = im.shape[:2]
r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=im))
lm = np.array([[p.x * w, p.y * h] for p in r.face_landmarks[0]], np.float64)
iL, iR = lm[468], lm[473]           # радужки: левая на снимке слева
mid = (iL + iR) / 2; ipd = float(np.linalg.norm(iR - iL)); roll = float(np.arctan2(iR[1] - iL[1], iR[0] - iL[0]))
out = {"w": w, "h": h, "mid": mid.tolist(), "ipd": ipd, "roll": roll, "tip": lm[1].tolist(), "alaL": lm[129].tolist(), "alaR": lm[358].tolist()}
json.dump(out, open(S + "np/photo_pts.json", "w"))
print("size", w, h, "ipd %.1f roll %.2f deg" % (ipd, np.degrees(roll)))
# проверка: положение кончика в выровненной системе (u вправо, v вниз), в долях IPD
c, s = np.cos(-roll), np.sin(-roll)
def derolled(p):
    d = np.array(p) - mid; return (d[0] * c - d[1] * s) / ipd, (d[0] * s + d[1] * c) / ipd
for n, p in (("tip", lm[1]), ("alaL", lm[129]), ("alaR", lm[358]), ("nostrilL", lm[98]), ("nostrilR", lm[327])):
    print(n, "u %.3f v %.3f" % derolled(p))
