"""Коррекция фото анфас под новую голову: поле сдвигов из пар (точка фото → где она у новой головы в кадре анфас): черты лица, контур
щёк, линия челюсти; вдали от лица (фон, волосы дальше ANCH px от кожи) — без сдвига. Сглаженный сплайн, затем каждое изображение
в кадре фото (фото, глаза, маски, глубины) пересэмплируется: новое(p) = старое(p + d(p)).
python photo_warp.py pairs.npz suffix   (пишет рядом: имя<suffix>.ext) env: SMOOTH, ANCH"""
import bpy, sys, os, numpy as np
from scipy.interpolate import RBFInterpolator
from scipy import ndimage as ndi
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)); a = sys.argv[sys.argv.index("--") + 1:]
Z = np.load(S + a[0]); pn, po, kind = Z["pnew"], Z["pold"], Z["kind"]; suf = a[1]; PW, PH = 565, 768
# только черты лица и линия челюсти (края у ушей и шея у плеч — не из фото анфас); выбросы > DMX мм — не берём
dmm = np.linalg.norm(po - pn, axis=1) / 2.751; keep = ((kind == 0) | (kind == 2)) & (dmm < E("DMX", 8.0)); pn, po, kind = pn[keep], po[keep], kind[keep]
print("пары: черты %d, челюсть %d" % ((kind == 0).sum(), (kind == 2).sum()))
zf = np.load(S + "reom/seg_front.npz"); have = np.zeros((PH, PW), bool); q_ = np.clip(np.round(pn).astype(int), 0, [PW - 1, PH - 1]); have[q_[:, 1], q_[:, 0]] = True
far = ndi.distance_transform_edt(~have) > E("ANCH", 45)                                                    # вдали от пар — без сдвига
gy, gx = np.mgrid[8:PH:16, 8:PW:16]; an = far[gy, gx]; A = np.c_[gx[an], gy[an]].astype(float)
X = np.r_[pn, A]; Dv = np.r_[po - pn, np.zeros((len(A), 2))]
rbf = RBFInterpolator(X, Dv, kernel="thin_plate_spline", smoothing=E("SMOOTH", 3.0), neighbors=200)
cy, cx = np.mgrid[0:PH + 4:4, 0:PW + 4:4]; Dc = rbf(np.c_[cx.ravel(), cy.ravel()].astype(float)).reshape(cx.shape + (2,))
def field(H, W):
    k = H / PH; yy, xx = np.mgrid[0:H, 0:W]; py, px = (yy + 0.5) / k - 0.5, (xx + 0.5) / k - 0.5
    dx = ndi.map_coordinates(Dc[..., 0], [py / 4, px / 4], order=1, mode="nearest"); dy = ndi.map_coordinates(Dc[..., 1], [py / 4, px / 4], order=1, mode="nearest"); return yy + dy * k, xx + dx * k
res = np.linalg.norm(rbf(pn) - (po - pn), axis=1); print("поле: пар %d, опор %d; невязка поля медиана %.2f px, 90%% %.2f px; сдвиг макс %.1f px (%.1f мм)" % (len(pn), len(A), np.median(res), np.percentile(res, 90), np.abs(Dc).max(), np.abs(Dc).max() / 2.751))
def warp_arr(Arr):
    H, W = Arr.shape[:2]; sy, sx = field(H, W); out = np.empty_like(Arr)
    for c in range(Arr.shape[2]): out[..., c] = ndi.map_coordinates(Arr[..., c], [sy, sx], order=1, mode="nearest")
    return out
for f in ("nw/photo_clean_x3.png", "nw/photo_eye_nocl.png", "nw/upper_mask.png", "nw/photo.jpg"):
    im = Image.open(S + f); mode = im.mode; Arr = np.asarray(im).astype(np.float32)
    if Arr.ndim == 2: Arr = Arr[..., None]
    out = warp_arr(Arr); out = np.clip(out, 0, 255).astype(np.uint8); out = out[..., 0] if out.shape[2] == 1 else out
    b, e = os.path.splitext(f); Image.fromarray(out, mode=mode).save(S + b + suf + e, quality=97) if e == ".jpg" else Image.fromarray(out, mode=mode).save(S + b + suf + e); print("→", b + suf + e, im.size)
for f in ("nw/jaw_depth.exr", "nw/nostril_depth.exr"):
    img = bpy.data.images.load(S + f); W, H = img.size; ch = img.channels; px = np.array(img.pixels[:], np.float32).reshape(H, W, ch)[::-1]
    out = warp_arr(px)[::-1]; b, e = os.path.splitext(f); ni = bpy.data.images.new("w" + os.path.basename(b), W, H, alpha=(ch == 4), float_buffer=True); ni.pixels[:] = out.ravel()
    ni.filepath_raw = S + b + suf + e; ni.file_format = "OPEN_EXR"; ni.save(); print("→", b + suf + e, (W, H))
np.savez(S + "reom/warp%s.npz" % suf, Dc=Dc)
