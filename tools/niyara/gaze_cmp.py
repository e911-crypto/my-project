"""Взгляд: положение центра радужки в разрезе глаза (доля ширины от внутреннего уголка; по вертикали — от линии уголков,
в долях ширины глаза) на фото и на рендере. python gaze_cmp.py photo.png render.png [json]"""
import sys, json, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
def lm(p):
    im = Image.open(p).convert("RGB"); r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(im))))
    return np.array([[q.x * im.width, q.y * im.height] for q in r.face_landmarks[0]])
EYES = {"её правый (слева на снимке)": (133, 33, 468, 159, 145), "её левый (справа на снимке)": (362, 263, 473, 386, 374)}
def gaze(L):
    out = {}
    for nm, (inn, outc, ir, up, lo) in EYES.items():
        a, b, c = L[inn], L[outc], L[ir]; ax = b - a; w = np.linalg.norm(ax); ex = ax / w; ey = np.array([-ex[1], ex[0]])
        if ey[1] < 0: ey = -ey                                  # ey — вниз по кадру
        t = (c - a) @ ex / w; v = (c - (a + b) / 2) @ ey / w; op = (L[lo] - L[up]) @ ey / w
        out[nm] = (t, v, op, w)
    return out
A = gaze(lm(sys.argv[1])); B = gaze(lm(sys.argv[2])); res = {}
for nm in EYES:
    (t1, v1, o1, w1), (t2, v2, o2, w2) = A[nm], B[nm]
    print("%s: радужка по горизонтали фото %.3f модель %.3f (Δ %+.3f), по вертикали фото %+.3f модель %+.3f (Δ %+.3f); раскрытие %.3f/%.3f" % (nm, t1, t2, t2 - t1, v1, v2, v2 - v1, o1, o2))
    res[nm] = {"dt": t2 - t1, "dv": v2 - v1}
if len(sys.argv) > 3: json.dump(res, open(sys.argv[3], "w"))
