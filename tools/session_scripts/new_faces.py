import mediapipe as mp, numpy as np, json
from PIL import Image
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
U = "/root/.claude/uploads/83ff0ee6-57b6-59a3-9e42-da0c7213531e/"
files = {"bunny":"6a3c0d4a-image.jpg","harbor":"0ccf1021-image.jpg","xmas":"f9e08209-image.png","antler":"452386b8-image.png","friend":"882eaf49-image.png","bouquet":"6fd182aa-image.png","blacktop":"f53ed168-image.png","redshirt":"d50fef24-image.png","fox_ai":"4fca825b-image.jpg","sunlit":"f59b06be-image.png"}
opt = vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path="face_landmarker.task"), num_faces=1)
det = vision.FaceLandmarker.create_from_options(opt)
out = {}
for k, f in files.items():
    try:
        im = np.asarray(Image.open(U + f).convert("RGB"))
    except Exception as e:
        print(k, "ERR", e); continue
    r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=im))
    if not r.face_landmarks: print(k, im.shape[:2], "no face"); continue
    lm = np.array([[p.x*im.shape[1], p.y*im.shape[0], p.z*im.shape[1]] for p in r.face_landmarks[0]])
    eL, eR = lm[33], lm[263]; mid = (eL+eR)/2; io = np.linalg.norm(eR-eL)
    roll = np.degrees(np.arctan2(eR[1]-eL[1], eR[0]-eL[0]))
    tip = (lm[1][0]-mid[0])/io
    nl = (lm[98][0]-lm[1][0])/io; nr = (lm[327][0]-lm[1][0])/io
    print(f"{k:9s} {im.shape[1]}x{im.shape[0]} roll {roll:6.1f} tip_off {tip:6.3f} nostrilL {nl:6.3f} nostrilR {nr:6.3f} io_px {io:6.1f}")
    out[k] = {"file": f, "w": im.shape[1], "h": im.shape[0], "lm": lm.tolist()}
json.dump(out, open("new_faces_lm.json", "w"))
