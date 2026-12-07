"""Разрез глаза на фото попиксельно, плотно (N точек на веко): опорная линия — точки век MediaPipe (сплайн по длине дуги); в каждой точке —
профиль поперёк края (по нормали наружу от глаза, ±R px, шаг 0,1 px, бикубика). Верх: граница «светлый глаз → тёмная линия ресниц»
(наибольшее падение яркости наружу). Низ: граница «белок/радужка → розоватая кромка века» (наибольший рост R−G наружу, с учётом яркости).
Соседние точки связываются динамическим программированием (сила края − штраф за скачок) — линия гладкая без зубцов, но по краю.
Уголки — точки лица. Пишет reom/eye_contour.json и крупную картинку проверки reom/_eyecont2.png. python eye_contour2.py"""
import os, json, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.interpolate import CubicSpline
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)); N = int(E("N", 200)); R = E("R", 5.0); ST = 0.1
ph = Image.open(S + os.environ.get("PH", "nw/photo_clean.jpg")); PW, PH = ph.size; A = np.asarray(ph.convert("RGB")).astype(np.float32) / 255
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(ph.convert("RGB"))))); Lp = np.array([[q.x * PW, q.y * PH] for q in r.face_landmarks[0]])
EYES = {-1: ([33, 246, 161, 160, 159, 158, 157, 173, 133], [33, 7, 163, 144, 145, 153, 154, 155, 133]),
        1: ([263, 466, 388, 387, 386, 385, 384, 398, 362], [263, 249, 390, 373, 374, 380, 381, 382, 362])}
L = ndi.gaussian_filter(A.mean(2), E("SIG", 0.6)); RG = ndi.gaussian_filter(A[..., 0] - A[..., 1], E("SIG", 0.6) + 0.2)
def samp(img, P): return ndi.map_coordinates(img, [P[:, 1] - .5, P[:, 0] - .5], order=3, mode="nearest")
def resample(P, n):
    o = np.argsort(P[:, 0]); P = P[o]; t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; cs = CubicSpline(t, P, bc_type="natural")
    tt = np.linspace(0, t[-1], n); Q = cs(tt); T = cs(tt, 1); T /= np.linalg.norm(T, axis=1, keepdims=True); return Q, T
def dp(cost, lam):                                                        # путь минимальной стоимости по смещениям, штраф за скачок
    n, m = cost.shape; acc = cost.copy(); back = np.zeros((n, m), int); offs = np.arange(m)
    for i in range(1, n):
        tr = acc[i - 1][None, :] + lam * (offs[:, None] - offs[None, :]) ** 2; back[i] = tr.argmin(1); acc[i] += tr.min(1)
    path = np.zeros(n, int); path[-1] = acc[-1].argmin()
    for i in range(n - 1, 0, -1): path[i - 1] = back[i, path[i]]
    return path
out = {}; RAW = {}; offs = np.arange(-R, R + 1e-6, ST)
for sg, (up, lo) in EYES.items():
    ctr = Lp[up + lo].mean(0); res = {}
    for key, ids in (("up", up), ("lo", lo)):
        Q, T = resample(Lp[ids], N); Nn = np.c_[-T[:, 1], T[:, 0]]; Nn *= np.sign(((Q - ctr) * Nn).sum(1))[:, None]   # нормаль наружу от глаза
        prof = np.stack([samp(L if key == "up" else RG, Q + Nn * o) for o in offs], 1)           # (N, M)
        if key == "lo": prof = prof - E("LW", 0.35) * np.stack([samp(L, Q + Nn * o) for o in offs], 1)
        g = np.gradient(prof, ST, axis=1)
        edge = -g if key == "up" else g                                                      # верх: яркость падает наружу; низ: R−G растёт наружу
        edge = np.clip(edge, 0, None)
        if key == "up":                                                                       # за границей (наружу на 1 px) — тёмная линия ресниц
            Lout = np.stack([samp(L, Q + Nn * (o + E("DOUT", 1.0))) for o in offs], 1); Lin = np.stack([samp(L, Q + Nn * (o - 1.5)) for o in offs], 1)
            edge = edge * np.clip((E("DTH", 0.30) - Lout) / 0.10, 0, 1) * np.clip((Lin - Lout - 0.05) / 0.10, 0, 1)
        edge /= (edge.max(1, keepdims=True) + 1e-6)
        if os.environ.get("SMOOTHFIT", "1") == "1":                                           # гладкая кривая: точки края → устойчивая подгонка
            raw = edge.copy(); bi = raw.argmax(1); ws = raw.max(1); Pe = Q + Nn * offs[bi][:, None]
            if key == "lo":                                                                   # низ: первый переход «глаз → розовая кромка» от глаза наружу
                oo = np.arange(-E("RIN", 14), E("ROUT", 4) + 1e-6, ST)
                F = np.stack([samp(RG, Q + Nn * o) for o in oo], 1); Lu = np.stack([samp(L, Q + Nn * o) for o in oo], 1)
                pe = np.zeros(N); ws = np.zeros(N)
                for i in range(N):
                    f = F[i]; l = Lu[i]; j0 = np.argmin(f[: int(len(oo) * 0.7)])              # глубже всего «в глазу» по цвету
                    hi = f[j0:].max(); mid = 0.5 * (f[j0] + hi); jj = np.nonzero(f[j0:] >= mid)[0]
                    if hi - f[j0] < E("MINSTEP", 0.05) or len(jj) == 0: continue
                    k = j0 + jj[0]; t_ = (mid - f[k - 1]) / (f[k] - f[k - 1] + 1e-9) if k > 0 else 0; oc = oo[k - 1] + t_ * ST if k > 0 else oo[k]
                    if l[j0] < E("IRISL", 0.42):                                           # над кромкой радужка: край — по скачку яркости вверх
                        lm_ = 0.5 * (l[j0] + l[j0:].max()); kk = np.nonzero(l[j0:] >= lm_)[0]
                        if len(kk): k2 = j0 + kk[0]; t2 = (lm_ - l[k2 - 1]) / (l[k2] - l[k2 - 1] + 1e-9); oc = min(oc, oo[k2 - 1] + t2 * ST)
                    pe[i] = oc; ws[i] = min(1.0, (hi - f[j0]) / 0.12)
                Pe = Q + Nn * pe[:, None]
            tt_ = np.linspace(0, 1, N); keep = (tt_ > 0.07) & (tt_ < 0.93) & (ws > 0.05)
            c0, c1 = Lp[ids[0]], Lp[ids[-1]]; c0, c1 = (c0, c1) if c0[0] < c1[0] else (c1, c0)
            from scipy.interpolate import BSpline
            X = Pe[keep, 0]; Y = Pe[keep, 1]; w0 = ws[keep] / (ws[keep].max() + 1e-6)
            nk = int(E("NK", 14)); kd = 3; tk = np.r_[[c0[0]] * kd, np.linspace(c0[0], c1[0], nk), [c1[0]] * kd]; nb = len(tk) - kd - 1
            def Bm(x): return BSpline.design_matrix(np.clip(x, c0[0], c1[0]), tk, kd).toarray()
            Bx = Bm(X); Bc = Bm(np.array([c0[0], c1[0]])); D = np.diff(np.eye(nb), 2, axis=0); lam = E("LAMS", 30.0)
            # начальное приближение — линия точек лица (устойчиво к выбросам на первом шаге)
            Pm = Lp[ids]; Pm = Pm[np.argsort(Pm[:, 0])]; ym = np.interp(X, Pm[:, 0], Pm[:, 1]); rr = Y - ym
            cc = E("TUK", 2.5); W = w0 * (1 - np.clip(np.abs(rr - np.median(rr)) / (cc * 2), 0, 1) ** 2) ** 2
            for _ in range(10):
                Am = Bx.T @ (Bx * W[:, None]) + lam * D.T @ D + 1e4 * Bc.T @ Bc; bv = Bx.T @ (W * Y) + 1e4 * Bc.T @ np.array([c0[1], c1[1]])
                coef = np.linalg.solve(Am, bv); rr = Y - Bx @ coef; u = np.clip(rr / cc, -1, 1); W = w0 * (1 - u ** 2) ** 2
            xf = np.linspace(c0[0], c1[0], N); yf = Bm(xf) @ coef; res[key] = np.c_[xf, yf].tolist()
            d2 = np.gradient(np.gradient(yf, xf), xf); sgn = np.sign(d2[np.abs(d2) > np.abs(d2).max() * 0.05]); infl = int((np.diff(sgn) != 0).sum())
            RAW.setdefault(str(sg), {})[key] = (Pe[keep], W > 0.05)
            okp = W > 0.05; print("  %s: точек края %d, принято %d; отклонение принятых от линии: сред %.2f px, 90%% %.2f px; смен изгиба %d" % (key, keep.sum(), okp.sum(), np.abs(rr[okp]).mean(), np.percentile(np.abs(rr[okp]), 90), infl))
            continue
        prior = (offs[None, :] / R) ** 2 * E("PRI", 0.15)                                    # слабая тяга к опорной линии
        path = dp(-edge + prior, E("LAMU", 0.05) if key == "up" else E("LAM", 0.004)); o = offs[path]
        w = np.minimum(np.arange(N), np.arange(N)[::-1]) / (N * E("CORN", 0.06)); w = np.clip(w, 0, 1)   # у уголков — к точкам лица
        o = ndi.gaussian_filter1d(o * w, E("SM", 1.5), mode="nearest"); res[key] = (Q + Nn * o[:, None]).tolist()
    out[str(sg)] = res
    U = np.array(res["up"]); Lw = np.array(res["lo"]); print("глаз %s: точек верх %d, низ %d; ширина разреза %.1f px, наибольшая высота %.1f px" % ("её правый" if sg < 0 else "её левый", len(U), len(Lw), np.ptp(U[:, 0]), (np.interp(np.linspace(U[0, 0], U[-1, 0], 200), Lw[:, 0][np.argsort(Lw[:, 0])], Lw[:, 1][np.argsort(Lw[:, 0])]) - np.interp(np.linspace(U[0, 0], U[-1, 0], 200), U[:, 0], U[:, 1])).max()))
json.dump(out, open(S + "reom/eye_contour.json", "w"))
for key_eye, v in out.items():
    P = np.array(v["up"] + v["lo"]); x0, y0 = (P.min(0) - 14).astype(int); x1, y1 = (P.max(0) + 14).astype(int); Z = 8
    im = ph.convert("RGB").crop((x0, y0, x1, y1)).resize(((x1 - x0) * Z, (y1 - y0) * Z), Image.LANCZOS); d = ImageDraw.Draw(im)
    for key, col in (("up", (255, 30, 30)), ("lo", (30, 110, 255))):
        Pt = [((x - x0) * Z, (y - y0) * Z) for x, y in v[key]]; d.line(Pt, fill=col, width=2)
        if key_eye in RAW and key in RAW[key_eye]:
            Pr, ok_ = RAW[key_eye][key]
            for (x, y), k_ in zip(Pr, ok_): xx_, yy_ = (x - x0) * Z, (y - y0) * Z; d.ellipse((xx_ - 3, yy_ - 3, xx_ + 3, yy_ + 3), outline=(0, 255, 0) if k_ else (255, 0, 255))
    im.save(S + "reom/_eyecont2_%s.png" % ("R" if key_eye == "-1" else "L"))
