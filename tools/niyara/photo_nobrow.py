"""Фото без бровей (кожа под объёмными бровями): пиксели брови (многоугольник точек брови, темнее кожи) заменяются тоном
окружающей кожи (нормированное размытие снаружи маски) + мелкая фактура кожи соседства. python photo_nobrow.py out.jpg"""
import sys, os, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from PIL import Image
from matplotlib.path import Path
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d))
ph = Image.open(S + "nw/photo.jpg"); PW, PH = ph.size; A = np.asarray(ph.convert("RGB")).astype(np.float32) / 255
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(ph.convert("RGB"))))); Lp = np.array([[q.x * PW, q.y * PH] for q in r.face_landmarks[0]])
mask = np.zeros((PH, PW), bool)
for up, lo in (([70, 63, 105, 66, 107], [46, 53, 52, 65, 55]), ([300, 293, 334, 296, 336], [276, 283, 282, 295, 285])):
    poly = np.r_[Lp[up], Lp[lo][::-1]]; c = poly.mean(0); poly = c + (poly - c) * E("BEXP", 1.3)
    x0, y0 = poly.min(0).astype(int) - 2; x1, y1 = poly.max(0).astype(int) + 2
    yy, xx = np.mgrid[y0:y1, x0:x1]; ins = Path(poly).contains_points(np.c_[xx.ravel() + .5, yy.ravel() + .5]).reshape(xx.shape)
    mask[y0:y1, x0:x1] |= ins
    pb = c + (np.r_[Lp[up], Lp[lo][::-1]] - c) * np.array([E("BX", 1.15), E("BY", 1.9)])
    bx0, by0 = pb.min(0).astype(int) - 2; bx1, by1 = pb.max(0).astype(int) + 2
    yy, xx = np.mgrid[by0:by1, bx0:bx1]; insb = Path(pb).contains_points(np.c_[xx.ravel() + .5, yy.ravel() + .5]).reshape(xx.shape)
    Lw = A[by0:by1, bx0:bx1].mean(2); sk = np.percentile(Lw[insb], 85)
    mask[by0:by1, bx0:bx1] |= insb & (ndi.gaussian_filter(Lw, 1.0) < sk * E("DK", 0.93))
mask = ndi.binary_dilation(mask, iterations=int(E("DIL", 3))); keep = (~mask).astype(np.float32)
fill = A.copy(); As = np.stack([ndi.gaussian_filter(A[..., c], 1.5) for c in range(3)], -1)
ys, xs = np.nonzero(mask)
for x in np.unique(xs):
    col = np.nonzero(mask[:, x])[0]
    # отрезки маски в столбце
    br = np.split(col, np.nonzero(np.diff(col) > 1)[0] + 1)
    for seg in br:
        t0, t1 = seg[0], seg[-1]; top = As[max(0, t0 - 12):t0 - 3, x].mean(0); bot = As[t1 + 4:t1 + 14, x].mean(0)
        wb = E("WB", 0.35); f = np.linspace(0, 1, len(seg))[:, None]; fill[seg, x] = top + (bot - top) * wb * f
fill = np.where(mask[..., None], np.stack([ndi.gaussian_filter(fill[..., c], 3) for c in range(3)], -1), fill)
# фактура кожи: высокие частоты соседней кожи (сдвиг вниз на 30 px)
hf = A - np.stack([ndi.gaussian_filter(A[..., c], 2) for c in range(3)], -1); hf = np.roll(hf, 30, axis=0) * E("TEX", 0.8)
np.save(S + "reom/_nbmask.npy", mask)
w = np.clip(ndi.gaussian_filter(mask.astype(np.float32), 1.2) * 1.6, 0, 1)[..., None]
out = A * (1 - w) + np.clip(fill + hf, 0, 1) * w
Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)).save(S + sys.argv[1], quality=96); print("фото без бровей: заменено %d px" % mask.sum())
