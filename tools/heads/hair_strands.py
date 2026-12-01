"""Детальная текстура прядей для причёсок MakeHuman (CC0) — вместо нарисованного «парика» с запечённой светотенью.

Исходный рисунок задаёт форму (прозрачность) и направление волосков; яркость строится заново:
  1) поле направлений — по структурному тензору исходного рисунка (волоски идут вдоль линий наименьшего изменения яркости);
  2) тонкие волоски — свёртка шума вдоль поля направлений (LIC, line integral convolution) в 4096 × 4096;
  3) мелкий рисунок прядей исходника сохраняется (высокие частоты), крупная запечённая светотень (тёмная макушка,
     светлое кольцо блика) убирается — блики и тени даёт освещение в игре;
  4) края (кончики, бока прядей) рассыпаются на отдельные волоски.
Яркость — серая, около 0,5: цвет волос сотрудницы задаётся в шейдере.
Запуск: python3 hair_strands.py <исходная.png> <результат.png> [размер=4096]"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

src, dst = sys.argv[1], sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 else 4096
rng = np.random.default_rng(7)

im = Image.open(src).convert("RGBA")
a0 = np.asarray(im).astype(np.float32) / 255.0
lum0 = (a0[..., :3] * np.array([0.299, 0.587, 0.114], np.float32)).sum(2)
alpha0 = a0[..., 3]
n0 = lum0.shape[0]

# 1) поле направлений волосков (на исходном разрешении), сглаженное
gx = ndi.sobel(lum0, axis=1); gy = ndi.sobel(lum0, axis=0)
s = 5.0
j11 = ndi.gaussian_filter(gx * gx, s); j22 = ndi.gaussian_filter(gy * gy, s); j12 = ndi.gaussian_filter(gx * gy, s)
tg = 0.5 * np.arctan2(2.0 * j12, j11 - j22)                 # направление градиента
dx = -np.sin(tg); dy = np.cos(tg)                           # волосок — поперёк градиента
lam = np.sqrt((j11 - j22) ** 2 + 4.0 * j12 ** 2); coh = lam / (j11 + j22 + 1e-6)
coh = np.clip(coh * 1.6, 0.0, 1.0)
dx = dx * coh; dy = dy * coh + (1.0 - coh)                  # слабая структура — волоски вертикально
flip = dy < 0.0; dx[flip] *= -1.0; dy[flip] *= -1.0         # направление «вниз по пряди»
ln = np.sqrt(dx * dx + dy * dy) + 1e-6; dx /= ln; dy /= ln
zoom = N / n0
DX = ndi.zoom(dx, zoom, order=1).astype(np.float32); DY = ndi.zoom(dy, zoom, order=1).astype(np.float32)
ln = np.sqrt(DX * DX + DY * DY) + 1e-6; DX /= ln; DY /= ln
print("поле направлений готово", DX.shape)

# 2) шум: тонкие волоски и пучки по 2–4 волоска
w = rng.standard_normal((N, N)).astype(np.float32)
noise = 0.65 * w + 0.35 * ndi.gaussian_filter(w, 1.3) / max(1e-6, float(ndi.gaussian_filter(w, 1.3).std()))
noise = (noise - noise.mean()) / noise.std()

def sample(f, x, y):
    x0 = np.floor(x).astype(np.int32); y0 = np.floor(y).astype(np.int32)
    fx = x - x0; fy = y - y0
    x0 = np.clip(x0, 0, N - 2); y0 = np.clip(y0, 0, N - 2)
    return (f[y0, x0] * (1 - fx) * (1 - fy) + f[y0, x0 + 1] * fx * (1 - fy) + f[y0 + 1, x0] * (1 - fx) * fy + f[y0 + 1, x0 + 1] * fx * fy)

# 3) свёртка вдоль направлений (вперёд и назад), окно Ханна; длина ≈ 2 × 36 пикселей
K = 36
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
acc = noise.copy(); wsum = np.ones_like(noise)
for sgn in (1.0, -1.0):
    px = xx.copy(); py = yy.copy()
    for k in range(1, K + 1):
        ix = np.clip(px.astype(np.int32), 0, N - 1); iy = np.clip(py.astype(np.int32), 0, N - 1)
        px += sgn * DX[iy, ix]; py += sgn * DY[iy, ix]
        wk = 0.5 + 0.5 * np.cos(np.pi * k / (K + 1))
        acc += wk * sample(noise, px, py); wsum += wk
    print("свёртка", "вперёд" if sgn > 0 else "назад", "готова")
lic = acc / wsum
lic = (lic - lic.mean()) / lic.std()

# мелкий рисунок прядей исходника (без крупной светотени)
L0 = ndi.zoom(lum0, zoom, order=3).astype(np.float32)
hp = L0 - ndi.gaussian_filter(L0, 20.0)
hp = hp / (hp.std() + 1e-6)
L = 0.5 + 0.17 * lic + 0.07 * hp
L = np.clip(L, 0.12, 0.88)

# 4) прозрачность: форма исходника, края — отдельными волосками
A = np.clip(ndi.zoom(alpha0, zoom, order=1), 0.0, 1.0).astype(np.float32)
edge = 4.0 * A * (1.0 - A)
A2 = np.clip(A + 0.35 * edge * lic, 0.0, 1.0)
A2[A < 0.02] = 0.0
op = A2 > 0.5
print("средняя яркость под волосами: %.3f" % float(L[op].mean()))
out = np.dstack([L, L, L, A2])
Image.fromarray((out * 255.0 + 0.5).astype(np.uint8), "RGBA").save(dst, optimize=True)
print("сохранено", dst, out.shape)
