"""Поле верхних ресниц на фото ИИ 1 (для 3D-ресниц без нарисованных): для каждого глаза в полосе над верхним контуром заказчика
(по нормали 0 … HMAX px) — тёмность d = (кожа − яркость) / кожа, где кожа — светлый процентиль полосы кожи века выше ресниц
(по нормали B1 … B2 px), сглаженный вдоль века. Маска ресниц: местный контраст поперёк волосков > TC или тёмность > TA (тень у уголков — плавная, в маску не идёт). По дуге века (u: 0 — внутренний уголок, 1 — наружный):
огибающая h(u) — до какой высоты над контуром идут ресницы; масса m(u) — сумма тёмности поперёк полосы. Пишет reom/lash_field.npz
и картинку проверки reom/_lash_field_{key}.png (маска поверх фото, огибающая). python lash_field.py"""
import os, json, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)); K = 3
big = np.asarray(Image.open(S + "nw/photo_clean_x3.png").convert("RGB")).astype(np.float32); lum = big.mean(-1); CJ = json.load(open(S + "reom/eye_contour.json"))
HMAX, B1, B2, T = E("HMAX", 24), E("B1", 14), E("B2", 24), E("T", 0.10)
def samp(img, x1, y1): return ndi.map_coordinates(img, [np.asarray(y1) * K - .5, np.asarray(x1) * K - .5], order=1, mode="nearest")
res = {}
for key in ("-1", "1"):
    U = np.array(CJ[key]["up"]); inner_first = key == "1"                    # её левый (1): U[0] — внутренний уголок; её правый (−1): U[0] — наружный
    Ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(U, axis=0), axis=1))]; Ltot = Ls[-1]; cen = np.r_[U, np.array(CJ[key]["lo"])].mean(0)
    ns = int(Ltot * K); sv = np.linspace(0, Ltot, ns); P = np.c_[np.interp(sv, Ls, U[:, 0]), np.interp(sv, Ls, U[:, 1])]
    tg = np.gradient(P, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; nr = np.c_[-tg[:, 1], tg[:, 0]]; nr *= np.sign(((P - cen) * nr).sum(1))[:, None]
    nr = ndi.gaussian_filter1d(nr, 6, axis=0, mode="nearest"); nr /= np.linalg.norm(nr, axis=1)[:, None]
    hs = (np.arange(int(HMAX * K)) + .5) / K                                 # высота над контуром по нормали, px фото
    X = P[:, None, 0] + nr[:, None, 0] * hs[None]; Y = P[:, None, 1] + nr[:, None, 1] * hs[None]
    Lm = samp(lum, X, Y)                                                    # (ns, nh): вдоль века × вверх
    sk = (hs >= B1) & (hs <= B2); ref = np.percentile(Lm[:, sk], 70, axis=1); ref = ndi.gaussian_filter1d(ref, 3 * K, mode="nearest")
    d = np.clip((ref[:, None] - Lm) / ref[:, None], 0, 1)
    Ln = 1 - d; bg = ndi.grey_closing(Ln, size=(int(E("CW", 5) * K), 1)); con = (bg - Ln) / np.maximum(bg, 1e-3)     # местный контраст поперёк волосков
    msk = (con > E("TC", 0.10)) | (d > E("TA", 0.45)); msk = ndi.binary_opening(msk, np.ones((2, 2))); lab, nl = ndi.label(msk)
    base = set(np.unique(lab[:, :int(1.5 * K)])) - {0}; msk = np.isin(lab, list(base))      # только связанное с кромкой века
    h = np.array([hs[np.where(m)[0].max()] if m.any() else 0.0 for m in msk]); h = ndi.maximum_filter1d(h, int(2 * K)); h = ndi.gaussian_filter1d(h, 1.5 * K, mode="nearest")
    mass = (d * msk).sum(1) / K; u = sv / Ltot; u = u if inner_first else 1 - u
    res[key] = dict(u=u, sv=sv, P=P, nr=nr, hs=hs, d=d, msk=msk, h=h, mass=mass, ref=ref, con=con)
    # картинка проверки
    x0, x1, y0, y1 = int(U[:, 0].min() - 15), int(U[:, 0].max() + 15), int(U[:, 1].min() - HMAX - 6), int(U[:, 1].max() + 6); Z = 3
    im = Image.fromarray(big[y0 * K:y1 * K, x0 * K:x1 * K].astype(np.uint8)).resize(((x1 - x0) * K * Z, (y1 - y0) * K * Z), Image.LANCZOS); dr = ImageDraw.Draw(im, "RGBA")
    ii, jj = np.where(msk)
    for i_, j_ in zip(ii[::2], jj[::2]): dr.point(((X[i_, j_] - x0) * K * Z, (Y[i_, j_] - y0) * K * Z), fill=(255, 0, 255, 160))
    env = [((P[i, 0] + nr[i, 0] * h[i] - x0) * K * Z, (P[i, 1] + nr[i, 1] * h[i] - y0) * K * Z) for i in range(0, ns, 2)]
    dr.line(env, fill=(0, 255, 255, 255), width=2); dr.line([((p[0] - x0) * K * Z, (p[1] - y0) * K * Z) for p in P[::2]], fill=(255, 255, 0, 255), width=1)
    im.save(S + "reom/_lash_field_%s.png" % key)
    q = np.quantile(u, [0, .1, .25, .5, .75, .9, 1]); hi = lambda uu: h[np.argmin(np.abs(u - uu))]; mi = lambda uu: mass[np.argmin(np.abs(u - uu))]
    print("глаз %s: длина века %.1f px; огибающая h (px) у u=0.05/0.25/0.5/0.75/0.95: %s; масса: %s" % (key, Ltot, " ".join("%.1f" % hi(t) for t in (.05, .25, .5, .75, .95)), " ".join("%.1f" % mi(t) for t in (.05, .25, .5, .75, .95))))
np.savez(S + "reom/lash_field.npz", **{"%s_%s" % (k, n): v for k, r in res.items() for n, v in r.items()})
