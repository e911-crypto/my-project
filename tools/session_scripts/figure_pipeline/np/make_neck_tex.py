import numpy as np
from PIL import Image
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
W, H = 256, 512
base = np.array([212, 166, 146], np.float32) / 255     # тон кожи шеи — по подбородку/щекам фото
u = np.linspace(0, 1, W)[None, :]; v = np.linspace(0, 1, H)[:, None]   # v: 0 — низ, 1 — верх шеи
th = u * 2 * np.pi                                               # угол вокруг; 0 — прямо вперёд
front = np.cos(th)                                                      # 1 спереди, -1 сзади
shade = 0.88 + 0.12 * np.clip(front, -1, 1)                      # круглая форма: бока темнее
shade = np.clip(shade, 0.8, 1.0)
chin = 1 - 0.20 * np.exp(-((1 - v) / 0.18) ** 2)                         # тень под подбородком
base_dn = 1 - 0.0 * v
# ключицы и мягкое углубление у основания шеи (светлее по центру, тёплая тень по бокам)
side = np.exp(-(np.sin(th) / 0.55) ** 2)
img = base[None, None, :] * (shade * chin)[..., None]
img = img * (1 + 0.04 * side[..., None] * (v[..., None] * 0 + 1) * 0)
# лёгкий тёплый румянец к бокам
warm = np.array([1.02, 0.99, 0.97], np.float32)
img = img * (1 - 0.5 * (1 - shade)[..., None]) + img * warm * (0.5 * (1 - shade)[..., None])
Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)[::-1]).save(S + "np/neck_tex.png")
print("neck tex ok")
