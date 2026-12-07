"""Рот крупно: фото и модель (портретный свет) той же камерой фото; поверх — контур губ по точкам лица на фото (MediaPipe: внешний и линия
смыкания), только как ориентир. python mouth_view.py model.blend out.png"""
import sys, os, json, subprocess, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from PIL import Image, ImageDraw
S = "/tmp/claude-0/s/704453742176/scratchpad/"
ph = Image.open(S + "nw/photo_clean.jpg"); PW, PH = ph.size
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(ph.convert("RGB"))))); Lp = np.array([[q.x * PW, q.y * PH] for q in r.face_landmarks[0]])
OUT = [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291, 375, 321, 405, 314, 17, 84, 181, 91, 146, 61]
INN = [78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308, 324, 318, 402, 317, 14, 87, 178, 88, 95, 78]
P = Lp[OUT]; x0, y0 = P.min(0) - [40, 30]; x1, y1 = P.max(0) + [40, 30]
json.dump({"out": Lp[OUT].tolist(), "inn": Lp[INN].tolist()}, open(S + "reom/mouth_mp.json", "w"))
env = dict(os.environ, PYTHONPATH="bpy_site:mp_site", PX0=str(x0), PX1=str(x1), PY0=str(y0), PY1=str(y1), RES="1600", EXP="0.04", BGV="0.5", KEY="18", FILL="18", TOP="8", AMB="0.55", SPP=os.environ.get("SPP", "48"))
subprocess.run(["python3", "work/portrait_photo.py", "--", S + sys.argv[1], S + "reom/_mv.png"], env=env, cwd=S, capture_output=True)
im = Image.open(S + "reom/_mv.png"); w = im.width // 2; H = im.height; k = w / (x1 - x0)
rows = []
for half in (im.crop((0, 0, w, H)), im.crop((w, 0, 2 * w, H))):
    if os.environ.get("LINES", "1") == "1":
        d = ImageDraw.Draw(half)
        for ids, col in ((OUT, (0, 255, 255)), (INN, (255, 255, 0))): d.line([((x - x0) * k, (y - y0) * k) for x, y in Lp[ids]], fill=col, width=1)
    rows.append(half)
out = Image.new("RGB", (w, 2 * H + 8), (255, 255, 255)); out.paste(rows[0], (0, 0)); out.paste(rows[1], (0, H + 8)); out.save(S + sys.argv[2]); print("готово", out.size, "окно", np.round([x0, y0, x1, y1], 1).tolist())
