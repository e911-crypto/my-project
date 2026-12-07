"""Снять запечённые тени с текстуры лица (носогубные складки, тени скул, пятна на лбу): затенение = размытая яркость
(тёмные черты — брови, ресницы, ноздри, губы — сперва срезаются, чтобы не считались тенью), текстура делится на него
и умножается на плавный общий тон. python tex_delight.py in.png out.png   env: SIG (px), K (сила 0..1), CLIP"""
import sys, os, numpy as np
from PIL import Image
from scipy import ndimage as ndi
Image.MAX_IMAGE_PIXELS = None; E = lambda k, d: float(os.environ.get(k, d))
im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float32) / 255; N = im.shape[0]; f = N / 4096
L = im.mean(2); base = ndi.gaussian_filter(L, 60 * f)
Lc = np.clip(L, base * E("CLIP", 0.88), base * 1.08)                        # тёмные черты и блики не участвуют в оценке тени
r, g, b = im[..., 0], im[..., 1], im[..., 2]; lip = (r - g) > E("LIPRG", 0.16)
Lc = np.where(lip, base, Lc)
S = ndi.gaussian_filter(Lc, E("SIG", 22) * f); T = ndi.gaussian_filter(Lc, E("SIG2", 160) * f)
gain = np.clip((T / np.maximum(S, 1e-3)) ** E("K", 0.85), 0.75, 1.35)
dark = np.clip((E("KEEP", 0.86) - L / np.maximum(base, 1e-3)) / 0.08, 0, 1)            # брови, ресницы, ноздри — без изменений
gain = gain * (1 - dark) + dark
out = np.clip(im * gain[..., None], 0, 1)
Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(sys.argv[2]); print("готово: усиление %.2f..%.2f" % (gain.min(), gain.max()))
