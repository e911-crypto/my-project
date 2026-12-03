"""Маска кожи лица: брови — целиком кожа лица (с фото). Автомаска кожи (skin_mask.py) считает тёмные волоски брови
«волосами причёски» и местами заливает их тоном кожи — от брови оставалась половина. Брови по ориентирам лица
(с запасом) добавляются в маску. Запуск: python3 brow_mask_fix.py <id> <landmarks.json>"""
import sys, json, numpy as np
from PIL import Image, ImageDraw, ImageFilter
hid, lmp = sys.argv[1], sys.argv[2]
H = __file__.rsplit("/tools/", 1)[0] + "/game/assets/heads/"
d = json.load(open(lmp))[hid]; lm = np.array(d["lm"])
x0, x1 = lm[:468, 0].min(), lm[:468, 0].max(); y0, y1 = lm[:468, 1].min(), lm[:468, 1].max(); mx, my = (x1 - x0) * 0.2, (y1 - y0) * 0.2
bx0, bx1 = max(0, x0 - mx), min(1, x1 + mx); by0, by1 = max(0, y0 - my), min(1, y1 + my)
mk = Image.open(H + hid + "_mask.png").convert("L"); W, Hh = mk.size
L = np.stack([(lm[:, 0] - bx0) / (bx1 - bx0) * W, (lm[:, 1] - by0) / (by1 - by0) * Hh], 1)
add = Image.new("L", (W, Hh), 0); dr = ImageDraw.Draw(add)
for up, lo in (([70, 63, 105, 66, 107], [46, 53, 52, 65, 55]), ([300, 293, 334, 296, 336], [276, 283, 282, 295, 285])):
    eu = L[up[0]] + (L[up[0]] - L[up[1]]) * 0.6; el = L[lo[0]] + (L[lo[0]] - L[lo[1]]) * 0.5
    dr.polygon([tuple(eu)] + [tuple(L[i]) for i in up] + [tuple(L[i]) for i in lo[::-1]] + [tuple(el)], fill=255)
add = add.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3))
out = np.maximum(np.asarray(mk), np.asarray(add))
Image.fromarray(out.astype(np.uint8)).save(H + hid + "_mask.png"); print("маска обновлена")
