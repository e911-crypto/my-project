"""Разрез глаза на фото ИИ 1 по пикселям: верх — нижний край тёмной линии ресниц (в каждом столбце — самый тёмный пиксель
возле контура верхнего века + полпикселя вниз), низ — край нижнего века (переход белок/радужка → кожа века: наибольший рост
яркости-насыщенности возле контура нижнего века), уголки — точки лица. Пишет reom/eye_contour.json {сторона: {up: [[u,v]..], lo: ...}}
и картинку проверки reom/_eyecont.png. python eye_contour_photo.py"""
import os, json, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d))
ph = Image.open(S + os.environ.get("PH", "nw/photo_clean.jpg")); PW, PH = ph.size; A = np.asarray(ph.convert("RGB")).astype(np.float32) / 255
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(ph.convert("RGB"))))); Lp = np.array([[q.x * PW, q.y * PH] for q in r.face_landmarks[0]])
EYES = {-1: ([33, 246, 161, 160, 159, 158, 157, 173, 133], [33, 7, 163, 144, 145, 153, 154, 155, 133]),
        1: ([263, 466, 388, 387, 386, 385, 384, 398, 362], [263, 249, 390, 373, 374, 380, 381, 382, 362])}
K = 4                                                                        # субпиксельная работа на увеличенном кадре
Lf = ndi.gaussian_filter(A.mean(2), 0.7); Sf = ndi.gaussian_filter(A.max(2) - A.min(2), 0.7); RG = ndi.gaussian_filter(A[..., 0] - A[..., 1], 0.8)
def samp(img, x, y): return ndi.map_coordinates(img, [[y], [x]], order=1)[0]
out = {}
for sg, (up, lo) in EYES.items():
    U = Lp[up]; U = U[np.argsort(U[:, 0])]; Lw = Lp[lo]; Lw = Lw[np.argsort(Lw[:, 0])]
    xa, xb = U[0, 0], U[-1, 0]; xs = np.linspace(xa, xb, int((xb - xa) * 2) + 1)
    upc = []; loc = []
    for x in xs:
        yu = np.interp(x, U[:, 0], U[:, 1]); yl = np.interp(x, Lw[:, 0], Lw[:, 1]); t = (x - xa) / (xb - xa); edge = min(t, 1 - t)
        if edge < 0.06: upc.append((x, yu)); loc.append((x, yl)); continue     # уголки — по точкам
        ys = np.arange(yu - E("UR0", 5), yu + E("UR1", 4), 1.0 / K); lv = np.array([samp(Lf, x, y) for y in ys])
        yd = ys[np.argmin(lv)]                                               # самый тёмный — линия ресниц
        ys2 = np.arange(yd, yd + 5, 1.0 / K); lv2 = np.array([samp(Lf, x, y) for y in ys2]); g = np.gradient(lv2)
        ye = ys2[np.argmax(g)] if g.max() > 0.004 else yd + E("UOFF", 1.0)   # переход линия ресниц → глаз
        upc.append((x, ye))
        ys3 = np.arange(yl - E("LR0", 4), yl + E("LR1", 4), 1.0 / K); s3 = np.array([samp(RG, x, y) for y in ys3]); g3 = np.gradient(s3)
        loc.append((x, ys3[np.argmax(g3)] if g3.max() > 0.002 else yl))
    upc = np.array(upc); loc = np.array(loc)
    upc[:, 1] = ndi.gaussian_filter1d(upc[:, 1], 3, mode="nearest"); loc[:, 1] = ndi.gaussian_filter1d(loc[:, 1], 3, mode="nearest")
    out[str(sg)] = {"up": upc.tolist(), "lo": loc.tolist()}
    print("глаз %s: верх разреза выше точек лица на %.1f px (сред), низ ниже на %.1f px" % ("её правый" if sg < 0 else "её левый",
          np.mean([np.interp(x, U[:, 0], U[:, 1]) - y for x, y in upc]), np.mean([y - np.interp(x, Lw[:, 0], Lw[:, 1]) for x, y in loc])))
json.dump(out, open(S + "reom/eye_contour.json", "w"))
x0 = int(min(np.array(v["up"])[:, 0].min() for v in out.values())) - 25; x1 = int(max(np.array(v["up"])[:, 0].max() for v in out.values())) + 25
y0 = int(min(np.array(v["up"])[:, 1].min() for v in out.values())) - 25; y1 = int(max(np.array(v["lo"])[:, 1].max() for v in out.values())) + 25
Z = 5; im = ph.convert("RGB").crop((x0, y0, x1, y1)).resize(((x1 - x0) * Z, (y1 - y0) * Z), Image.LANCZOS); d = ImageDraw.Draw(im)
for v in out.values():
    for key, col in (("up", (255, 40, 40)), ("lo", (40, 120, 255))):
        P = [((x - x0) * Z, (y - y0) * Z) for x, y in v[key]]; d.line(P, fill=col, width=1)
for i in sum([u + l for u, l in EYES.values()], []):
    x, y = Lp[i]; d.ellipse(((x - x0) * Z - 2, (y - y0) * Z - 2, (x - x0) * Z + 2, (y - y0) * Z + 2), fill=(255, 255, 0))
im.save(S + "reom/_eyecont.png")
