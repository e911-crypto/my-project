"""Брови на фото ИИ 1 — отдельные волоски (штрихи). Область брови: темнее окружающей кожи (фон — медиана FB px) в окрестности точек
брови MediaPipe, без волос головы (nw/seg_photo_hair.npy). Отклик «тёмная линия» (гессиан σ=SIG), направление — по гессиану σ=SIGO.
Затравки — сильные точки отклика; от каждой штрих прослеживается в обе стороны вдоль направления (шаг 0.5 px, поворот ≤ TURN° за шаг),
пока отклик выше TE и не занят уже найденным штрихом. Корень — конец у начала брови/снизу (волос растёт к хвосту, у головки — вверх).
Ширина и тёмность штриха — по фото. Пишет reom/brow_strands.json {R/L: [{pts, w, dark}]} и картинку reom/_browdet.png. python brow_detect.py"""
import os, json, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from matplotlib.path import Path
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d))
ph = Image.open(S + "nw/photo_clean.jpg").convert("RGB"); A = np.asarray(ph).astype(np.float32) / 255; L = A.mean(2); PH, PW = L.shape
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(ph)))); Lp = np.array([[q.x * PW, q.y * PH] for q in r.face_landmarks[0]])
BR = {"R": [46, 53, 52, 65, 55, 107, 66, 105, 63, 70], "L": [276, 283, 282, 295, 285, 336, 296, 334, 293, 300]}
hair = np.load(S + "nw/seg_photo_hair.npy") if os.path.exists(S + "nw/seg_photo_hair.npy") else np.zeros_like(L, bool)
if hair.shape != L.shape: hair = np.asarray(Image.fromarray(hair.astype(np.uint8) * 255).resize((PW, PH))) > 127
def hess(sig):
    gxx = ndi.gaussian_filter(L, sig, order=(0, 2)); gyy = ndi.gaussian_filter(L, sig, order=(2, 0)); gxy = ndi.gaussian_filter(L, sig, order=(1, 1))
    tr = gxx + gyy; disc = np.sqrt(np.clip((gxx - gyy) ** 2 / 4 + gxy ** 2, 0, None)); l1 = tr / 2 + disc
    vx, vy = gxy, l1 - gxx; nn = np.hypot(vx, vy) + 1e-12; return np.clip(l1, 0, None) * sig * sig, vx / nn, vy / nn   # поперёк линии
R, _, _ = hess(E("SIG", 0.7)); _, cx, cy = hess(E("SIGO", 1.1)); tx, ty = -cy, cx                                         # вдоль линии
bg = ndi.median_filter(L, size=int(E("FB", 31))); T = bg - L
def samp(img, P): return ndi.map_coordinates(img, [P[..., 1] - .5, P[..., 0] - .5], order=1, mode="nearest")
out = {}; Z = 6; tiles = []
for side, ids in BR.items():
    P = Lp[ids]; c = P.mean(0); ext = np.r_[P, c + (P - c) * 1.0 + [0, -E("UPX", 14)], c + (P - c) * 1.0 + [0, E("DNX", 8)]]
    x0, y0 = np.floor(ext.min(0) - 12).astype(int); x1, y1 = np.ceil(ext.max(0) + 12).astype(int)
    yy, xx = np.mgrid[y0:y1, x0:x1]; Tw = ndi.gaussian_filter(T[y0:y1, x0:x1], 1.5)
    box = Path(np.r_[P[:5] + [0, E("DNX", 8)], P[5:] - [0, E("UPX", 14)]][[0, 1, 2, 3, 4, 9, 8, 7, 6, 5]]) if False else None
    mask = (Tw > E("TB", 0.05)) & ~hair[y0:y1, x0:x1]
    lab, nl = ndi.label(mask); cen_l = Path(np.r_[P, P[::-1] + [0, -10]]).contains_points(np.c_[xx.ravel(), yy.ravel()]).reshape(mask.shape)
    keep = np.unique(lab[cen_l & mask]); mask = np.isin(lab, keep[keep > 0]); mask = ndi.binary_closing(mask, iterations=2) & ~hair[y0:y1, x0:x1]
    M = np.zeros_like(L, bool); M[y0:y1, x0:x1] = mask; Md = ndi.binary_dilation(M, iterations=2)
    Rn = R / (np.percentile(R[M], 90) + 1e-9)
    occ = np.zeros((PH * 2, PW * 2), bool)
    def occupied(q): return occ[int(np.clip(q[1] * 2, 0, PH * 2 - 1)), int(np.clip(q[0] * 2, 0, PW * 2 - 1))]
    def trace(p0, d0):
        pts = [p0.copy()]; d = d0
        for _ in range(int(E("MAXS", 70))):
            q = pts[-1]; t = np.array([samp(tx, q[None])[0], samp(ty, q[None])[0]]); t /= np.linalg.norm(t) + 1e-9
            if t @ d < 0: t = -t
            if t @ d < np.cos(np.radians(E("TURN", 20))): t = d
            nq = q + t * 0.5; crs = np.array([-t[1], t[0]]); offs = np.linspace(-0.5, 0.5, 5); v_ = samp(Rn, nq[None] + offs[:, None] * crs[None]); nq = nq + crs * offs[np.argmax(v_)] * 0.6
            if samp(Rn, nq[None])[0] < E("TE", 0.3) or not Md[int(nq[1]), int(nq[0])] or (len(pts) > 2 and occupied(nq)): break
            pts.append(nq); d = t
        return np.array(pts)
    ys_, xs_ = np.nonzero(M & (Rn > E("TS", 0.6))); order = np.argsort(-Rn[ys_, xs_]); strokes = []
    for k in order:
        p0 = np.array([xs_[k] + .5, ys_[k] + .5])
        if occupied(p0): continue
        t0 = np.array([tx[ys_[k], xs_[k]], ty[ys_[k], xs_[k]]])
        a_ = trace(p0, t0); b_ = trace(p0, -t0); st = np.r_[b_[::-1], a_[1:]]
        ln = np.sum(np.linalg.norm(np.diff(st, axis=0), axis=1)) if len(st) > 1 else 0
        if ln < E("LMIN", 4.0):
            occ[int(p0[1] * 2), int(p0[0] * 2)] = True; continue
        for q in st:                                                            # занять полосу вокруг штриха
            for oy in (-1, 0, 1):
                for ox in (-1, 0, 1): occ[int(np.clip(q[1] * 2 + oy, 0, PH * 2 - 1)), int(np.clip(q[0] * 2 + ox, 0, PW * 2 - 1))] = True
        strokes.append(st)
    # корень/кончик: ось брови от головки (у носа) к хвосту; у головки волос растёт вверх
    head = P[np.argmin(np.abs(P[:, 0] - PW / 2))]; tail = P[np.argmax(np.abs(P[:, 0] - PW / 2))]; ax = (tail - head) / np.linalg.norm(tail - head)
    res = []
    for st in strokes:
        f = ((st.mean(0) - head) @ ax) / np.linalg.norm(tail - head); g = ax + np.array([0, -1.0]) * E("UPH", 1.5) * np.clip(1 - f / 0.3, 0, 1); g /= np.linalg.norm(g)
        if (st[-1] - st[0]) @ g < 0: st = st[::-1]
        if len(st) > 4:                                                        # плавная линия (как волос на фото): сглаживание вдоль штриха
            sm = np.c_[ndi.gaussian_filter1d(st[:, 0], E("SMS", 2.0), mode="nearest"), ndi.gaussian_filter1d(st[:, 1], E("SMS", 2.0), mode="nearest")]
            w_ = np.clip(np.minimum(np.arange(len(st)), np.arange(len(st))[::-1]) / 3.0, 0, 1)[:, None]; st = st * (1 - w_) + sm * w_
        tv = np.gradient(st, axis=0); tv /= np.linalg.norm(tv, axis=1, keepdims=True) + 1e-9; pv = np.c_[-tv[:, 1], tv[:, 0]]
        offs = np.linspace(-2.0, 2.0, 33); prof = samp(ndi.gaussian_filter(L, 0.35), st[:, None, :] + offs[None, :, None] * pv[:, None, :])
        bgp = 0.5 * (prof[:, :4].mean(1) + prof[:, -4:].mean(1)); dep = np.clip(bgp - prof[:, 12:21].min(1), 0, None)
        res.append({"pts": st.tolist(), "dark": float(np.median(dep))})
    out[side] = res
    np.savez_compressed(S + "reom/brow_mask_%s.npz" % side, mask=mask, x0=x0, y0=y0, T=Tw, head=head, tail=tail)
    lens = [np.sum(np.linalg.norm(np.diff(np.array(s["pts"]), axis=0), axis=1)) for s in res]
    print("бровь %s: штрихов %d, длина сред %.1f px (%.1f…%.1f), площадь брови %d px" % ("её правая" if side == "R" else "её левая", len(res), np.mean(lens), min(lens), max(lens), M.sum()))
    im = ph.crop((x0, y0, x1, y1)).resize(((x1 - x0) * Z, (y1 - y0) * Z), Image.LANCZOS); im2 = im.copy(); ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for s_ in res:
        q = np.array(s_["pts"]); d.line([((x - x0) * Z, (y - y0) * Z) for x, y in q], fill=(0, 255, 0, 170), width=2); d.ellipse(((q[0, 0] - x0) * Z - 2, (q[0, 1] - y0) * Z - 2, (q[0, 0] - x0) * Z + 2, (q[0, 1] - y0) * Z + 2), fill=(255, 255, 0, 220))
    edge = mask ^ ndi.binary_erosion(mask); ey, ex = np.nonzero(edge)
    for a_, b_ in zip(ex, ey): d.rectangle((a_ * Z, b_ * Z, a_ * Z + Z - 1, b_ * Z + Z - 1), outline=(255, 0, 255, 120))
    im2 = Image.alpha_composite(im2.convert("RGBA"), ov).convert("RGB"); t_ = Image.new("RGB", (im.width, im.height * 2 + 4), (255, 255, 255)); t_.paste(im, (0, 0)); t_.paste(im2, (0, im.height + 4)); tiles.append(t_)
json.dump(out, open(S + "reom/brow_strands.json", "w"))
W = max(t.width for t in tiles); o = Image.new("RGB", (W, sum(t.height for t in tiles) + 8), (255, 255, 255)); y = 0
for t in tiles: o.paste(t, (0, y)); y += t.height + 8
o.save(S + "reom/_browdet.png"); print("картинка", o.size)
