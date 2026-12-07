import sys, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
def lm(p):
    im = Image.open(p).convert("RGB"); r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.asarray(im))); return np.array([[q.x * im.width, q.y * im.height] for q in r.face_landmarks[0]]), np.asarray(im).astype(float)
A, ia = lm(sys.argv[1]); B, ib = lm(sys.argv[2])
for nm, (t, b_, l, r, iris) in {"глаз справа на снимке (её правый)": (159, 145, 33, 133, 468), "глаз слева на снимке (её левый)": (386, 374, 362, 263, 473)}.items():
    oa = np.linalg.norm(A[t] - A[b_]) / np.linalg.norm(A[l] - A[r]); ob = np.linalg.norm(B[t] - B[b_]) / np.linalg.norm(B[l] - B[r])
    def irl(P, im, i):
        x, y = P[i].astype(int); return im[y - 3:y + 4, x - 3:x + 4].mean((0, 1))
    print("%s: раскрытие снимок %.3f модель %.3f; верх века Δy %+.1f px, низ Δy %+.1f px; радужка снимок %s модель %s" % (nm, oa, ob, B[t, 1] - A[t, 1], B[b_, 1] - A[b_, 1], np.round(irl(A, ia, iris)), np.round(irl(B, ib, iris))))
smp = lambda P, im, pt: im[int(pt[1]) - 1:int(pt[1]) + 2, int(pt[0]) - 1:int(pt[0]) + 2].mean((0, 1))
for nm, (cin, cout, iris, low, up) in {"её правый": (133, 33, 468, 145, 159), "её левый": (362, 263, 473, 374, 386)}.items():
    for lab, f in (("белок у внешн. угла", lambda P: (P[cout] * 0.45 + P[iris] * 0.55)), ("белок у внутр. угла", lambda P: (P[cin] * 0.45 + P[iris] * 0.55)), ("нижнее веко", lambda P: P[low] + np.array([0, 2.5])), ("верхнее веко", lambda P: P[up] - np.array([0, 3]))):
        print("  %s %-20s снимок %s модель %s" % (nm, lab, np.round(smp(A, ia, f(A))), np.round(smp(B, ib, f(B)))))
