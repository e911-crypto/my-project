"""Постобработка кадра «как с камеры»: свечение ярких окон, виньетка, хроматическая аберрация по краям, зерно.
python3 post.py in.png out.png"""
import sys
import numpy as np
from PIL import Image, ImageFilter
im = Image.open(sys.argv[1]).convert('RGB')
a = np.asarray(im).astype(np.float32) / 255.0
h, w, _ = a.shape
lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
hi = np.clip((lum - 0.88) / 0.12, 0, 1)[..., None] * a
bl = np.asarray(Image.fromarray((hi * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=max(4, w // 90)))).astype(np.float32) / 255.0
a = a + bl * 0.35
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
cx, cy = (w - 1) / 2, (h - 1) / 2
r2 = ((xx - cx) / cx) ** 2 * 0.75 + ((yy - cy) / cy) ** 2 * 0.75
a = a * (1 - 0.22 * np.clip(r2, 0, 1.6) ** 1.3)[..., None]
def shift(ch, k):
    sx = cx + (xx - cx) * (1 + k); sy = cy + (yy - cy) * (1 + k)
    xi = np.clip(sx.round().astype(int), 0, w - 1); yi = np.clip(sy.round().astype(int), 0, h - 1)
    return ch[yi, xi]
a[..., 0] = shift(a[..., 0], 0.0007)
a[..., 2] = shift(a[..., 2], -0.0007)
rng = np.random.default_rng(7)
g = rng.normal(0, 1, (h, w)).astype(np.float32)
g = np.asarray(Image.fromarray(((g * 0.15 + 0.5) * 255).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))).astype(np.float32) / 255.0 - 0.5
a = a + (g * 0.045 * (0.4 + 0.6 * (1 - lum)))[..., None]
Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(sys.argv[2])
