"""Текстура лица высокой чёткости: 2x увеличение + восстановление резкости + микрорельеф кожи (поры). photo_fix.jpg -> photo_fix_hd.jpg"""
import cv2, numpy as np, os
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/nw/"
K = 2
im = cv2.imread(S + "photo_fix.jpg").astype(np.float32)
H, W = im.shape[:2]
# 1) подавить JPEG-шум до увеличения, не трогая контуры
den = cv2.bilateralFilter(im, 5, 9, 2.0)
im1 = 0.6 * den + 0.4 * im
up = cv2.resize(im1, (W * K, H * K), interpolation=cv2.INTER_LANCZOS4)
m_app = cv2.resize(cv2.imread(S + "mask_app.png", 0).astype(np.float32) / 255, (W * K, H * K), interpolation=cv2.INTER_LINEAR)
keep = cv2.resize(cv2.imread(S + "mask_keep.png", 0).astype(np.float32) / 255, (W * K, H * K), interpolation=cv2.INTER_LINEAR)
# 2) резкость: по яркости, несколько масштабов, с ограничением ореолов
ycc = cv2.cvtColor(np.clip(up, 0, 255).astype(np.uint8), cv2.COLOR_BGR2YCrCb).astype(np.float32)
Y = ycc[..., 0]
A1, A2, A3 = float(os.environ.get("A1", 1.3)), float(os.environ.get("A2", 0.5)), float(os.environ.get("A3", 0.10))
d = A1 * (Y - cv2.GaussianBlur(Y, (0, 0), 1.6)) + A2 * (Y - cv2.GaussianBlur(Y, (0, 0), 4.0)) + A3 * (Y - cv2.GaussianBlur(Y, (0, 0), 10.0))
lo = cv2.erode(Y, np.ones((7, 7), np.uint8)); hi = cv2.dilate(Y, np.ones((7, 7), np.uint8))
Ys = np.clip(Y + d, lo - 6, hi + 6)
# 3) микрорельеф кожи: полосовой шум (поры) только на коже, без глаз/бровей/губ
rng = np.random.default_rng(7)
n = rng.standard_normal((H * K, W * K)).astype(np.float32)
pore = cv2.GaussianBlur(n, (0, 0), 0.9) - cv2.GaussianBlur(n, (0, 0), 2.2); pore /= pore.std()
n2 = rng.standard_normal((H * K, W * K)).astype(np.float32)
mott = cv2.GaussianBlur(n2, (0, 0), 3.5) - cv2.GaussianBlur(n2, (0, 0), 8.0); mott /= mott.std()
PA = float(os.environ.get("PA", 1.7)); MA = float(os.environ.get("MA", 0.3))
skin_w = np.clip(m_app, 0, 1) * (1 - np.clip(keep, 0, 1))
Ys = Ys + skin_w * (PA * np.minimum(pore, 1.5) + MA * mott) * (Ys / 200.0)
ycc[..., 0] = np.clip(Ys, 0, 255)
out = cv2.cvtColor(ycc.astype(np.uint8), cv2.COLOR_YCrCb2BGR)
cv2.imwrite(S + "photo_fix_hd.jpg", out, [cv2.IMWRITE_JPEG_QUALITY, 96])
# сравнение: фрагмент глаз/нос, до и после (оба в 2x)
x0, y0, x1, y1 = 300, 380, 700, 780
a = cv2.resize(im[y0:y1, x0:x1], None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC).astype(np.uint8)
cv2.imwrite(S + "hd_cmp.jpg", np.hstack([a, out[y0 * K:y1 * K, x0 * K:x1 * K]]), [cv2.IMWRITE_JPEG_QUALITY, 93])
print("hd", out.shape)
