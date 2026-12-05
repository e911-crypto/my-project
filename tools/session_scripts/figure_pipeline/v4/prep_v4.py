import mediapipe as mp, numpy as np, json, cv2
from PIL import Image
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
SRC = "/root/.claude/uploads/83ff0ee6-57b6-59a3-9e42-da0c7213531e/74cf237f-image.jpg"
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=S + "face_landmarker.task"), num_faces=1))
im = np.asarray(Image.open(SRC).convert("RGB")); h, w = im.shape[:2]
r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=im))
lm = np.array([[p.x * w, p.y * h, p.z * w] for p in r.face_landmarks[0]], np.float32)
eL, eR = lm[33], lm[263]
roll = np.degrees(np.arctan2(eR[1] - eL[1], eR[0] - eL[0]))
io = np.linalg.norm(eR[:2] - eL[:2]); tip = (lm[1][0] - (eL[0] + eR[0]) / 2) / io
print("size", w, h, "roll %.1f" % roll, "tip_off %.3f" % tip, "io_px %.1f" % io)
rec = {"file": "74cf237f-image.jpg", "w": w, "h": h, "lm": [[float(x / w), float(y / h), float(-z / w)] for x, y, z in lm], "M": np.eye(4).tolist()}
json.dump({"head_a4": rec}, open(S + "v4/landmarks_v4.json", "w"))
print("saved record")
