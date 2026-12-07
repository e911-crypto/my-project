"""Текстура закрытого верхнего века для моргания (по фото ИИ 1): для каждого глаза из полосы кожи века над кончиками нарисованных ресниц
(y_u−B2 … y_u−B1 px над верхним контуром) собирается прямоугольник W×H: полоса повторяется с отражением по высоте (без растяжения —
без полос), к низу плавно темнее (тень у края века), внизу — тёмная кромка с ресничной линией фото (y_u−1.5 … y_u). Кладётся в
пустой фон фото (левый верхний угол) в копию текстуры ×3. Пишет nw/photo_clean_x3_lid.png и reom/lid_tex.json. python lid_tex.py"""
import os, json, numpy as np
from PIL import Image
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)); K = 3
IN = os.environ.get("IN", "nw/photo_clean_x3.png"); OUTP = os.environ.get("OUT", "nw/photo_clean_x3_lid.png")
big = np.asarray(Image.open(S + IN).convert("RGB")).astype(np.float32); CJ = json.load(open(S + "reom/eye_contour.json"))
out = big.copy(); meta = {}; B1, B2, H, MARG = E("B1", 9), E("B2", 19), int(E("H", 40)), E("MARG", 8)
def samp(x1, y1):                                                         # x1, y1 — в px фото ×1
    return np.stack([ndi.map_coordinates(big[..., c], [y1 * K - .5, x1 * K - .5], order=1, mode="nearest") for c in range(3)], -1)
ry = 6
for key in ("-1", "1"):
    U = np.array(CJ[key]["up"]); x0 = U[0, 0] - MARG; x1 = U[-1, 0] + MARG; W = int(np.ceil(x1 - x0))
    xs = x0 + (np.arange(W * K) + .5) / K; yu = np.interp(xs, U[:, 0], U[:, 1])
    nb = int((B2 - B1) * K); band = np.stack([samp(xs, yu - B2 + (j + .5) / K) for j in range(nb)], 0)     # (nb, W*K, 3)
    lum = band.mean(-1); med = np.median(band, axis=0); mlum = med.mean(-1)                       # тёмные пятна (кончики ресниц) — заменить кожей
    dark = lum < (mlum[None] - E("DTH", 10)); band = np.where(dark[..., None], med[None], band)
    band = ndi.uniform_filter1d(band, size=int(E("SMX", 3)), axis=1)
    rows = []; j = 0; d = 1
    for r in range(H * K):                                                 # отражённое повторение полосы по высоте
        rows.append(band[j]); j += d
        if j >= nb: j = nb - 2; d = -1
        if j < 0: j = 1; d = 1
    T = np.stack(rows, 0); mean = band.mean((0, 1))
    T = 0.75 * T + 0.25 * mean                                             # чуть ровнее, чтобы повтор не читался
    f = (np.arange(H * K)[:, None] + .5) / (H * K); shade = 1 - E("SH", 0.12) * np.clip((f - 0.6) / 0.4, 0, 1) ** 1.5; T = T * shade[..., None]
    nm = int(E("MR", 2.0) * K); lash = np.stack([samp(xs, yu - E("LT0", 2.6) + (E("LT0", 2.6) - E("LT1", 0.6)) * (j + .5) / nm) for j in range(nm)], 0)
    T[-nm:] = ndi.uniform_filter1d(lash, size=int(E("SMXL", 9)), axis=1)                                                      # ресничная линия — строго над контуром
    rx = 6; out[ry * K: ry * K + H * K, rx * K: rx * K + W * K] = np.clip(T, 0, 255)
    meta[key] = dict(x0=float(x0), W=W, rx=rx, ry=ry, H=H); ry += H + 6
Image.fromarray(out.astype(np.uint8)).save(S + OUTP); json.dump(meta, open(S + "reom/lid_tex.json", "w"))
crop = Image.fromarray(out[0:ry * K, 0:140 * K].astype(np.uint8)); crop.save(S + "reom/_lidtex.png"); print("текстура века:", meta)
