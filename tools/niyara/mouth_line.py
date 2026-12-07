"""Линия смыкания губ на фото ИИ 1 — по середине тёмной щели между губами, от уголка до уголка, гладкая.
1) Опора — точки MediaPipe (середина между внутренними контурами верхней и нижней губы, до уголков рта 61/291).
2) В каждой из N точек опоры — профиль яркости поперёк (±R px, шаг 0.1 px, σ=SIG): щель — самый тёмный участок; центр — по минимуму
   сглаженного профиля с параболическим уточнением. Соседние точки связаны динамическим программированием (штраф за скачок).
3) Концы — где щель перестаёт быть темнее губ по обе стороны (контраст < CT).
4) Гладкая кривая (сглаживающий сплайн по длине дуги) через найденные центры с устойчивыми весами.
Пишет reom/mouth_line.json {line: [[x,y]..]} и крупные картинки проверки reom/_mline_*.png. python mouth_line.py"""
import os, json, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.interpolate import CubicSpline, UnivariateSpline
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d))
ph = Image.open(S + "nw/photo.jpg").convert("RGB"); A = np.asarray(ph).astype(np.float32) / 255; PH, PW = A.shape[:2]
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(ph)))); Lp = np.array([[q.x * PW, q.y * PH] for q in r.face_landmarks[0]])
UPI = [78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308]; LOI = [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308]
G = np.r_[Lp[[61]], (Lp[UPI] + Lp[LOI]) / 2, Lp[[291]]]; G = G[np.argsort(G[:, 0])]
L = ndi.gaussian_filter(A.mean(2), E("SIG", 0.7))
def samp(img, P): return ndi.map_coordinates(img, [P[..., 1] - .5, P[..., 0] - .5], order=3, mode="nearest")
t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=1))]; cs = CubicSpline(t, G, bc_type="natural")
# продлить опору за уголки на EXT px (концы найдём по контрасту)
EXT = E("EXT", 6.0); N = int(E("N", 400)); tt = np.linspace(-EXT, t[-1] + EXT, N)
def ev(tq, d=0):
    q = np.clip(tq, 0, t[-1]); P = cs(q, d) if d else cs(q)
    if d == 0:
        P = P + (np.minimum(tq, 0)[:, None] * cs(0, 1)[None] / np.linalg.norm(cs(0, 1))) + (np.maximum(tq - t[-1], 0)[:, None] * cs(t[-1], 1)[None] / np.linalg.norm(cs(t[-1], 1)))
    return P
Q = ev(tt); T = cs(np.clip(tt, 0, t[-1]), 1); T /= np.linalg.norm(T, axis=1, keepdims=True); Nn = np.c_[-T[:, 1], T[:, 0]]
R = E("R", 6.0); offs = np.arange(-R, R + 1e-6, 0.1)
prof = samp(L, Q[:, None, :] + offs[None, :, None] * Nn[:, None, :])                     # (N, M)
# стоимость: яркость (темнее — лучше) + слабая тяга к опоре; ДП по смещениям
cost = prof + E("PRI", 0.002) * (offs[None, :] / R) ** 2
lam = E("LAM", 0.02); n, m = cost.shape; acc = cost.copy(); back = np.zeros((n, m), int); oi = np.arange(m)
for i in range(1, n):
    tr = acc[i - 1][None, :] + lam * (oi[:, None] - oi[None, :]) ** 2 * 0.01; back[i] = tr.argmin(1); acc[i] += tr.min(1)
path = np.zeros(n, int); path[-1] = acc[-1].argmin()
for i in range(n - 1, 0, -1): path[i - 1] = back[i, path[i]]
# параболическое уточнение минимума около пути
oc = np.zeros(n)
for i in range(n):
    j = path[i]; w0 = max(1, j - 8); w1 = min(m - 2, j + 8); jj = w0 + np.argmin(prof[i, w0:w1 + 1])
    y0, y1, y2 = prof[i, jj - 1], prof[i, jj], prof[i, jj + 1]; den = y0 - 2 * y1 + y2; dx = 0.5 * (y0 - y2) / den if abs(den) > 1e-9 else 0
    oc[i] = offs[jj] + np.clip(dx, -1, 1) * 0.1
# контраст щели: темнее губ по обе стороны (на 2..4 px от центра)
C = Q + Nn * oc[:, None]; side = lambda d: samp(L, C + Nn * d).ravel()
ctr = np.minimum(np.mean([side(d) for d in (2.0, 3.0, 4.0)], 0), np.mean([side(-d) for d in (2.0, 3.0, 4.0)], 0)) - samp(L, C).ravel()
ctr_s = ndi.uniform_filter1d(ctr, 9); good = ctr_s > E("CT", 0.03)
i0 = np.argmax(good); i1 = n - 1 - np.argmax(good[::-1])
print("концы щели: от %s до %s; контраст в середине %.3f, у концов %.3f / %.3f" % (np.round(C[i0], 1), np.round(C[i1], 1), np.median(ctr[i0:i1]), ctr[i0], ctr[i1]))
# гладкая кривая: сглаживание центров вдоль линии (гаусс, σ=SMG точек; у концов — без загиба), равномерная выборка
sel = np.arange(i0, i1 + 1); Cc = C[sel]; Cs = np.c_[ndi.gaussian_filter1d(Cc[:, 0], E("SMG", 5), mode="nearest"), ndi.gaussian_filter1d(Cc[:, 1], E("SMG", 5), mode="nearest")]
k_ = int(E("SMG", 5)) * 2; wv = np.clip(np.minimum(np.arange(len(Cs)), np.arange(len(Cs))[::-1]) / max(k_, 1), 0, 1)[:, None]
Cs = Cc * (1 - wv) * 0.0 + Cs * (1 - (1 - wv) * 0.0)                                # у концов гаусс с «nearest» уже держит конец
s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Cs, axis=0), axis=1))]; ss = np.linspace(0, s_[-1], 300); Lf = np.c_[np.interp(ss, s_, Cs[:, 0]), np.interp(ss, s_, Cs[:, 1])]
res = np.linalg.norm(Cs - Cc, axis=1); print("гладкость: отклонение центров от линии сред %.2f px, 95%% %.2f px, макс %.2f px" % (res.mean(), np.percentile(res, 95), res.max()))
json.dump({"line": Lf.tolist(), "centers": C[sel].tolist()}, open(S + "reom/mouth_line.json", "w"))
# проверка: крупно уголки и середина — линия 1 px поверх фото, точки центров
for nm, c0 in (("R", Lf[0]), ("M", Lf[len(Lf) // 2]), ("L", Lf[-1])):
    Z = 24; hw, hh = 22, 14; x0, y0 = int(c0[0] - hw + (12 if nm == "R" else -12 if nm == "L" else 0)), int(c0[1] - hh)
    im = ph.crop((x0, y0, x0 + 2 * hw, y0 + 2 * hh)).resize((2 * hw * Z, 2 * hh * Z), Image.LANCZOS); im2 = im.copy(); d = ImageDraw.Draw(im2)
    d.line([((x - x0) * Z, (y - y0) * Z) for x, y in Lf], fill=(255, 230, 0), width=2)
    for x, y in C[sel][::4]: d.ellipse(((x - x0) * Z - 2, (y - y0) * Z - 2, (x - x0) * Z + 2, (y - y0) * Z + 2), fill=(0, 255, 0))
    o = Image.new("RGB", (im.width * 2 + 8, im.height), (255, 255, 255)); o.paste(im, (0, 0)); o.paste(im2, (im.width + 8, 0)); o.save(S + "reom/_mline_%s.png" % nm)
