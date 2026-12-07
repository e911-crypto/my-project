"""Сравнение черт лица: 478 точек MediaPipe на снимке и на рендере той же камерой. python lm_cmp.py photo.png render.png out.png"""
import sys, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from PIL import Image, ImageDraw
S = "/tmp/claude-0/s/704453742176/scratchpad/"
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
def lm(p):
    im = Image.open(p).convert("RGB"); r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.asarray(im)))
    return np.array([[q.x * im.width, q.y * im.height] for q in r.face_landmarks[0]]), im
A, ia = lm(sys.argv[1]); B, ib = lm(sys.argv[2]); d = B - A
G = {"брови": [70,63,105,66,107,336,296,334,293,300], "глаза": [33,133,159,145,362,263,386,374], "нос": [1,4,5,98,327,168,6,197,195,48,278],
     "рот": [61,291,0,17,13,14,40,270], "подбородок": [152,148,377,176,400], "овал щёк/челюсти": [234,454,93,323,132,361,58,288,172,397,136,365,150,379],
     "лоб": [10,109,338,67,297,103,332]}
iod = np.linalg.norm(A[33] - A[263]); print("межглазное (снимок) %.0f px; расхождения в %% межглазного:" % iod)
for k, ix in G.items(): print("  %-18s сред %.1f %%  сдвиг x %+.1f y %+.1f" % (k, 100 * np.linalg.norm(d[ix], axis=1).mean() / iod, 100 * d[ix, 0].mean() / iod, 100 * d[ix, 1].mean() / iod))
w = lambda P, i, j: np.linalg.norm(P[i] - P[j])
for nm, (i, j) in {"ширина скул 234-454": (234, 454), "ширина челюсти 172-397": (172, 397), "ширина рта 61-291": (61, 291), "ширина носа 98-327": (98, 327), "высота лица 10-152": (10, 152), "нос-подбородок 1-152": (1, 152), "глаз L 33-133": (33, 133)}.items():
    print("  %-24s модель/снимок = %.3f" % (nm, w(B, i, j) / w(A, i, j)))
o = Image.blend(ia, ib, 0.5); dr = ImageDraw.Draw(o)
for p, q in zip(A, B): dr.line([tuple(p), tuple(q)], fill=(255, 0, 0)); dr.point(tuple(p), fill=(0, 255, 0))
o.save(sys.argv[3])
