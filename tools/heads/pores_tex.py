"""Плиточная карта нормалей микрорельефа кожи (поры, мелкая неровность) — для шейдера лица face_skin.gdshader.
Процедурная (своя, CC0): поры — небольшие углубления в случайных точках, поверх — мелкий шум. 512×512, бесшовная."""
import numpy as np
from PIL import Image
N = 512; rng = np.random.default_rng(7)
h = np.zeros((N, N), np.float32)
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
for _ in range(1400):                                   # поры: углубления r 1,5–3 px
    cx, cy = rng.uniform(0, N, 2); r = rng.uniform(1.5, 3.0); dep = rng.uniform(0.5, 1.0)
    dx = (xx - cx + N / 2) % N - N / 2; dy = (yy - cy + N / 2) % N - N / 2
    h -= dep * np.exp(-(dx * dx + dy * dy) / (2 * r * r))
def octave(k, amp):                                     # бесшовный шум: случайная сетка k×k, бикубически
    g = rng.normal(0, 1, (k, k)).astype(np.float32)
    big = np.asarray(Image.fromarray(np.tile(g, (3, 3))).resize((N * 3, N * 3), Image.BICUBIC))[N:2 * N, N:2 * N]
    return big * amp
h += octave(64, 0.35) + octave(128, 0.25) + octave(16, 0.3)
gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
s = 1.6
n = np.dstack([-gx * s, gy * s, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
img = ((n * 0.5 + 0.5) * 255).clip(0, 255).astype(np.uint8)
Image.fromarray(img, "RGB").save("game/assets/textures/skin_pores_n.png")
print("записано game/assets/textures/skin_pores_n.png")
