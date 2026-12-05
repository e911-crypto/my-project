import numpy as np, sys
from PIL import Image
from scipy.interpolate import LinearNDInterpolator
from scipy import ndimage as ndi
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
B = np.load(S + "np/face_buf.npz"); X, Z = B["X"], B["Z"]; cov = ~np.isnan(X)
tex = np.asarray(Image.open(S + "np/tex_nosesymR5.png").convert("RGB")).astype(np.float32)
H, W = X.shape
def sm(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def mirror(mask_w, A, src_sel, name):
    """mask_w: вес (H,W) на целевых пикселях; зеркало относительно X=A из пикселей src_sel."""
    yy, xx = np.nonzero(src_sel & cov)
    f = [LinearNDInterpolator(np.stack([X[yy, xx], Z[yy, xx]], 1), v.astype(float)) for v in (xx, yy)]
    ty, tx = np.nonzero((mask_w > 0) & cov)
    sx = f[0](2 * A - X[ty, tx], Z[ty, tx]); sy = f[1](2 * A - X[ty, tx], Z[ty, tx])
    ok = np.isfinite(sx) & np.isfinite(sy)
    col = np.stack([ndi.map_coordinates(tex[..., c], [sy[ok], sx[ok]], order=1, mode="nearest") for c in range(3)], 1)
    w = mask_w[ty[ok], tx[ok]][:, None]
    print(name, "px", int(ok.sum()))
    return ty[ok], tx[ok], col, w
out = tex.copy()
# ---- 1. губы/нижняя левая часть лица: правая половина -> левая (ось рта)
A = -0.0020
P = np.array([[A, -0.047], [A - 0.036, -0.067], [A, -0.092]])        # треугольник с рисунка (x, z)
def edge_d(p0, p1, x, z):                                              # расстояние внутрь от ребра p0->p1 (треугольник по часовой)
    ex, ez = p1[0] - p0[0], p1[1] - p0[1]; n = np.hypot(ex, ez)
    return ((x - p0[0]) * ez - (z - p0[1]) * ex) / n
ds = []
for i in (1, 2):                                                        # ребра, не лежащие на оси
    d = edge_d(P[i - 1], P[i], X, Z) if i == 1 else edge_d(P[1], P[2], X, Z)
    ds.append(d)
d = np.minimum(*ds); d_in = np.where(np.isnan(d), -1, d)
for s in (1, -1):                                                       # выбрать знак «внутрь»
    pass
cen = np.array([(A - 0.012), -0.068])
sgn = np.sign(edge_d(P[0], P[1], cen[0], cen[1]))
d1 = sgn * edge_d(P[0], P[1], X, Z); d2 = np.sign(edge_d(P[1], P[2], cen[0], cen[1])) * edge_d(P[1], P[2], X, Z)
d = np.minimum(d1, d2); w_lip = sm(d / 0.005) * (X < A + 0.001)
w_lip = np.nan_to_num(w_lip)
ty, tx, col, w = mirror(w_lip, A, (X > A + 0.0005), "lips")
out[ty, tx] = out[ty, tx] * (1 - w) + col * w
# ---- 2. чёрная полоса по левому краю: заливка цветом кожи (нормированная свёртка по светлым пикселям кожи)
lum = out.mean(2)
dark = (lum < 110) & cov & (X < -0.045) & (Z < 0.032) & (Z > -0.108)
brow_zone = (Z > -0.012) & (X > -0.060)
dark &= ~(brow_zone & (lum >= 70))                                   # бровь и ресницы не трогаем
dark_b = cov & (Z < -0.07) & (Z > -0.108) & (X < -0.028) & (lum < 146)  # тёмное пятно на нижней части щеки
dark = ndi.binary_closing(dark | dark_b, iterations=2)
dark = ndi.binary_dilation(dark, iterations=3)
inner = ndi.binary_erosion(cov, iterations=11)
rim = cov & ~inner & (X < -0.040) & (Z < 0.035) & (Z > -0.110)
mask = ((dark | rim) & cov & (X < -0.026))
mask = ndi.binary_dilation(mask, iterations=2)
print("strip px", int(mask.sum()))
valid = cov & ~mask & (lum > 150) & (X > -0.062)
vm = valid.astype(np.float32)
def nc(sg):
    n = np.stack([ndi.gaussian_filter(out[..., c] * vm, sg) for c in range(3)], -1); d = ndi.gaussian_filter(vm, sg)[..., None]
    return n / np.maximum(d, 1e-6), d
f1, d1 = nc(5.0); f2, d2 = nc(18.0)
a = np.clip((d1 - 0.02) / 0.10, 0, 1)
fill = f1 * a + f2 * (1 - a)
w = ndi.gaussian_filter(mask.astype(np.float32), 1.3)[..., None]
out = out * (1 - w) + fill * w
# ---- 3. зона брови/внешнего угла глаза: зеркальные детали с правой стороны (ось лица X=0)
eye_m = mask & (Z > -0.020) & (X < -0.036)
we = ndi.gaussian_filter(eye_m.astype(np.float32), 1.0) * (ndi.binary_dilation(eye_m, iterations=2))
we = np.clip(we * 1.3, 0, 1)
ty, tx, col, wv = mirror(we, 0.0, (X > 0.0), "eye zone")
ring = ndi.binary_dilation(eye_m, iterations=6) & ~ndi.binary_dilation(eye_m, iterations=2) & cov & (lum > 140)
sm_src = np.stack([ndi.gaussian_filter(tex[..., c], 4) for c in range(3)], -1)
# тон: разница низкочастотного цвета в кольце слева и у зеркальных источников справа
M = np.zeros_like(out); mm = np.zeros(out.shape[:2], np.float32)
M[ty, tx] = col; mm[ty, tx] = 1
def lp(img, m, sg):
    n = np.stack([ndi.gaussian_filter(img[..., c] * m, sg) for c in range(3)], -1); d = ndi.gaussian_filter(m, sg)[..., None]
    return n / np.maximum(d, 1e-6)
sg = 3.0
# высокие частоты зеркального источника + низкие частоты (тон) кожи слева вокруг зоны
ctx = (cov & ~ndi.binary_dilation(eye_m, iterations=0) & (lum > 140)).astype(np.float32)
d6 = ndi.gaussian_filter(ctx, 6.0)[..., None]
a6 = np.clip((d6 - 0.02) / 0.10, 0, 1)
low_tgt = lp(out, ctx, 6.0) * a6 + lp(out, ctx, 20.0) * (1 - a6)
col2 = M - lp(M, mm, sg) + low_tgt
col = np.clip(col2[ty, tx], 0, 255)
out[ty, tx] = out[ty, tx] * (1 - wv) + col * wv
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(S + "np/tex_face_v13.png")
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize((800, 962), Image.LANCZOS).save(S + "np/tex_face_v13_prev.png")
