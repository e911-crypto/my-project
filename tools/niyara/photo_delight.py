"""Снять студийную светотень с фото ИИ 1 (только кожа лица и шеи): яркость делится на крупное размытие яркости кожи
(тёмные черты — брови, глаза, ноздри, губы — в оценку не идут), тон — к среднему. Свет даёт потом рендер.
python photo_delight.py out.jpg   env: SIG (px), K"""
import sys, os, numpy as np
from PIL import Image
from scipy import ndimage as ndi
E = lambda k, d: float(os.environ.get(k, d)); S = "/tmp/claude-0/s/704453742176/scratchpad/"
im = np.asarray(Image.open(S + "nw/photo.jpg").convert("RGB")).astype(np.float32) / 255
skin = np.load(S + "nw/seg_photo_skin.npy"); L = im.mean(2)
base = ndi.gaussian_filter(L * skin, 25) / (ndi.gaussian_filter(skin.astype(np.float32), 25) + 1e-4)
ok = skin & (L > base * 0.80) & (L < base * 1.15)
sig = E("SIG", 70); Sh = ndi.gaussian_filter(L * ok, sig) / (ndi.gaussian_filter(ok.astype(np.float32), sig) + 1e-4)
m = (L[ok]).mean(); gain = np.clip((m / np.maximum(Sh, 1e-3)) ** E("K", 0.8), 0.7, 1.5)
sk = ndi.gaussian_filter(skin.astype(np.float32), 8); gain = gain * sk + (1 - sk)
out = np.clip(im * gain[..., None], 0, 1); Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(S + sys.argv[1], quality=96)
print("фото без светотени: усиление %.2f..%.2f" % (gain[skin].min(), gain[skin].max()))
