"""Разметка лиц MediaPipe FaceLandmarker: 478 точек и матрица поворота головы для каждого снимка в каталоге.
Запуск: PYTHONPATH=<mediapipe> python3 landmarks.py face_landmarker.task <каталог со снимками> <out.json>
Запись: {имя файла: {file (полный путь), w, h, lm [[x, y, z] × 478], M (4×4), yaw, pitch, hc (цвет волос над лбом, sRGB 0..1)}}"""
import sys, os, json, math
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python as mpp
from mediapipe.tasks.python import vision
from PIL import Image

model, src, out = sys.argv[1], sys.argv[2], sys.argv[3]
opt = vision.FaceLandmarkerOptions(base_options=mpp.BaseOptions(model_asset_path=model), output_facial_transformation_matrixes=True, num_faces=2)
det = vision.FaceLandmarker.create_from_options(opt)
res = json.load(open(out)) if os.path.exists(out) else {}
for fn in sorted(os.listdir(src)):
    if not fn.lower().endswith((".jpg", ".jpeg", ".png")) or fn in res: continue
    path = os.path.join(src, fn)
    try: im = Image.open(path).convert("RGB")
    except Exception: continue
    a = np.asarray(im); r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(a)))
    if len(r.face_landmarks) != 1: res[fn] = {"skip": "лиц на снимке: %d" % len(r.face_landmarks)}; continue
    lm = [[p.x, p.y, p.z] for p in r.face_landmarks[0]]; M = np.array(r.facial_transformation_matrixes[0])
    R = M[:3, :3]; yaw = math.degrees(math.atan2(R[0, 2], R[2, 2])); pitch = math.degrees(math.asin(max(-1.0, min(1.0, -R[1, 2]))))
    h, w = a.shape[:2]; top = lm[10]; chin = lm[152]; fh = chin[1] - top[1]
    px = int(top[0] * w); py = int(max(0.0, top[1] - 0.22 * fh) * h)
    hc = np.median(a[max(0, py - 10):py + 11, max(0, px - 14):px + 15].reshape(-1, 3), axis=0) / 255.0
    res[fn] = {"file": os.path.abspath(path), "w": w, "h": h, "lm": lm, "M": M.tolist(), "yaw": yaw, "pitch": pitch, "hc": [float(v) for v in hc]}
json.dump(res, open(out, "w"))
ok = [k for k, v in res.items() if "lm" in v]
print("размечено:", len(ok), "из", len(res))
