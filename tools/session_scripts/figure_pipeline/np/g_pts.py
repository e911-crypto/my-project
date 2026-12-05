import mediapipe as mp, numpy as np, json
from PIL import Image
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=S + "face_landmarker.task"), num_faces=1))
im = np.asarray(Image.open(S + "head_a_photo_before_nose.jpg").convert("RGB")); h, w = im.shape[:2]
r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=im))
lm = np.array([[p.x * w, p.y * h] for p in r.face_landmarks[0]], np.float64)
json.dump({"w": w, "h": h, "lm": lm.tolist()}, open(S + "np/g_pts.json", "w")); print("g ok", w, h)
