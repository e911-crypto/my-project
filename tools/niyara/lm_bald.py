"""Разметка лица (MediaPipe, 478 точек) на изображениях ИИ без волос; панели листов режутся на отдельные кадры. Результат: ref3/landmarks.json, ref3/<имя>.png"""
import json, numpy as np, mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"
cuts = {"b3panel": 3, "b4panelA": 4, "b4panelB": 4}
items = []
for n in ("b3panel", "bbelow1", "b34L", "bbelow2", "bprofR", "bprofL", "b4panelA", "b4panelB"):
    im = Image.open(S + "ref3/%s.png" % n).convert("RGB")
    if n in cuts:
        k = cuts[n]; h = im.height / k
        for i in range(k): c = im.crop((0, int(round(i * h)), im.width, int(round((i + 1) * h)))); c.save(S + "ref3/%s_%d.png" % (n, i)); items.append(("%s_%d" % (n, i), c))
    else: items.append((n, im))
opt = vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), output_facial_transformation_matrixes=True, num_faces=1)
det = vision.FaceLandmarker.create_from_options(opt); out = {}
for n, im in items:
    r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.asarray(im)))
    if not r.face_landmarks: print(n, im.size, "лицо не найдено"); continue
    lm = [[p.x, p.y, p.z] for p in r.face_landmarks[0]]; M = np.array(r.facial_transformation_matrixes[0])
    yaw = np.degrees(np.arctan2(M[0, 2], M[2, 2])); pitch = np.degrees(np.arcsin(-M[1, 2])); out[n + ".png"] = {"w": im.width, "h": im.height, "lm": lm, "M": M.tolist()}
    print(n, im.size, "точек %d, поворот головы (оценка MediaPipe): рыскание %+.0f°, тангаж %+.0f°" % (len(lm), yaw, pitch))
json.dump(out, open(S + "ref3/landmarks.json", "w"))
