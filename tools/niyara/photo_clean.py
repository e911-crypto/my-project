"""Фото ИИ 1 без цветного брака сжатия: пиксели, чей цвет (без яркости) резко отличается от соседства (сиреневые/зелёные точки),
заменяются медианой соседства; яркость не трогается. python photo_clean.py in.jpg out.jpg"""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"
A = np.asarray(Image.open(S + sys.argv[1]).convert("RGB")).astype(np.float32) / 255
L = A.mean(2, keepdims=True); ch = A - L
med = np.stack([ndi.median_filter(ch[..., c], 9) for c in range(3)], -1)
dev = np.linalg.norm(ch - med, axis=2); bad = dev > 0.03
bad = ndi.binary_dilation(bad, iterations=1)
out = np.where(bad[..., None], L + med, A)
Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).save(S + sys.argv[2], quality=97); print("цветной брак: исправлено %d px" % bad.sum())
