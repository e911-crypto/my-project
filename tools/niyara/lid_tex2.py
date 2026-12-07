"""Текстура закрытого верхнего века для моргания (по фото ИИ 1, без нарисованных ресниц — nw/photo_clean_x3_nl.png): для каждого глаза
прямоугольник W×H px фото. Цвет — плавный цвет кожи века из полосы над кромкой (y_u−B2 … y_u−B1, но не выше низа брови − BM),
сглаженный вдоль века (σ SGX px); к низу чуть темнее (тень у края века, SH). Мелкая фактура кожи — из той же полосы (высокие частоты),
— равномерное зерно той же амплитуды, что на фото (без повторов, зеркал и столбцов). Внизу MR px — тёмная кромка века с фото (y_u−HK … y_u),
сглаженная вдоль века. Кладётся в пустой фон фото (левый верхний угол) копии текстуры ×3. IN → OUT, reom/lid_tex.json.
python lid_tex2.py"""
import os, json, numpy as np
from PIL import Image
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)); K = 3; rng = np.random.default_rng(11)
IN = os.environ.get("IN", "nw/photo_clean_x3_nl.png"); OUTP = os.environ.get("OUT", "nw/photo_clean_x3_nl_lid.png")
big = np.asarray(Image.open(S + IN).convert("RGB")).astype(np.float32); CJ = json.load(open(S + "reom/eye_contour.json"))
out = big.copy(); meta = {}; B1, B2, H, MARG, BM = E("B1", 3), E("B2", 19), int(E("H", 40)), E("MARG", 8), E("BM", 3)
def samp(x1, y1): return np.stack([ndi.map_coordinates(big[..., c], [y1 * K - .5, x1 * K - .5], order=1, mode="nearest") for c in range(3)], -1)
ry = 6
for key in ("-1", "1"):
    U = np.array(CJ[key]["up"]); x0 = U[0, 0] - MARG; x1 = U[-1, 0] + MARG; W = int(np.ceil(x1 - x0)); WK = W * K
    xs = x0 + (np.arange(WK) + .5) / K; yu = np.interp(xs, U[:, 0], U[:, 1])
    bz = np.load(S + "reom/brow_mask_%s.npz" % ("R" if key == "-1" else "L")); bm_ = bz["mask"]; bx0, by0 = float(bz["x0"]), float(bz["y0"])
    ybl = np.array([by0 + np.where(bm_[:, c])[0].max() if bm_[:, c].any() else -1e9 for c in range(bm_.shape[1])])
    top = np.maximum(yu - B2, np.interp(xs, bx0 + np.arange(bm_.shape[1]), ybl, left=-1e9, right=-1e9) + BM); top = np.minimum(top, yu - B1 - 4)
    nb = int(E("NB", 24)); tt = (np.arange(nb) + .5) / nb
    band = np.stack([samp(xs, top + (yu - B1 - top) * t) for t in tt], 0)                   # (nb, WK, 3) — кожа века над кромкой
    lum = band.mean(-1); med = np.median(band, axis=0); dark = lum < med.mean(-1)[None] - E("DTH", 12); band = np.where(dark[..., None], med[None], band)
    LF = ndi.gaussian_filter1d(np.median(band, axis=0), E("SGX", 4) * K, axis=0, mode="nearest")   # (WK, 3) плавный цвет вдоль века
    HFb = band.mean(-1) - ndi.gaussian_filter(band.mean(-1), (1.0, 1.5 * K)); sd = HFb.std()           # амплитуда мелкой фактуры кожи на фото
    HK_ = H * K; nz = ndi.gaussian_filter(rng.normal(0, 1, (HK_, WK)), E("NS", 0.6) * K); nz *= sd / nz.std()   # равномерное «зерно» кожи без повторов
    HF = nz[..., None] * (LF / LF.mean(-1, keepdims=True))[None]
    f = (np.arange(HK_)[:, None] + .5) / HK_; shade = 1 - E("SH", 0.10) * np.clip((f - 0.55) / 0.45, 0, 1) ** 1.5
    T = (LF[None] + E("HFK", 0.8) * HF) * shade[..., None]
    nm = int(E("MR", 2.0) * K); hk = E("HK", 1.6)
    lash = np.stack([samp(xs, yu - hk + hk * (j + .5) / nm) for j in range(nm)], 0); lash = ndi.gaussian_filter1d(lash, E("SMXL", 2.0) * K, axis=1, mode="nearest")
    tw = (np.arange(nm)[:, None, None] + 1) / nm; T[-nm:] = T[-nm:] * (1 - tw) + lash * tw   # к краю — тёмная кромка, переход плавный
    rx = 6; out[ry * K: ry * K + HK_, rx * K: rx * K + WK] = np.clip(T, 0, 255)
    meta[key] = dict(x0=float(x0), W=W, rx=rx, ry=ry, H=H); ry += H + 6
Image.fromarray(out.astype(np.uint8)).save(S + OUTP); json.dump(meta, open(S + "reom/lid_tex.json", "w"))
Image.fromarray(out[0:ry * K, 0:140 * K].astype(np.uint8)).resize((140 * 6, ry * 6), Image.LANCZOS).save(S + "reom/_lidtex2.png"); print("текстура века:", meta)
