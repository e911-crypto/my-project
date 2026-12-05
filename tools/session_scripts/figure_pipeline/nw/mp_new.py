import mediapipe as mp, numpy as np, json
from PIL import Image
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=mpt.BaseOptions(model_asset_path=S + "face_landmarker.task"), num_faces=1,
    output_facial_transformation_matrixes=True, output_face_blendshapes=True))
im = np.asarray(Image.open(S + "nw/photo.jpg").convert("RGB")); h, w = im.shape[:2]
r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=im))
lm = np.array([[p.x, p.y, p.z] for p in r.face_landmarks[0]], np.float64)
M = np.array(r.facial_transformation_matrixes[0]).tolist()
bs = {b.category_name: round(b.score, 3) for b in r.face_blendshapes[0]}
json.dump({"w": w, "h": h, "lm": lm.tolist(), "M": M, "bs": bs}, open(S + "nw/lm.json", "w"))
print("ok", w, h, len(lm)); print(np.array(M).round(3))
print({k: v for k, v in bs.items() if v > 0.15})
