"""Маска кожи лица по фототекстуре головы: где на фото кожа (а где волосы, фон, рука у подбородка).
В игре за пределами маски лицо плавно переходит в средний тон кожи — нет тёмной «рамки» из прядей
по краям лица, уши/шея/затылок того же тона. Выход (рядом с фото, в game/assets/heads/ — в git не попадает):
<id>_mask.png — мягкая маска 0..255, <id>_skin.json — {"tone": [r, g, b]} в линейном sRGB 0..1.
Запуск: python3 tools/heads/skin_mask.py game/assets/heads/<id>.glb [...]"""
import sys, os, json, glob
import numpy as np
from PIL import Image, ImageFilter

def skin_prob(rgb):
    r, g, b = [rgb[..., i].astype(np.float32) for i in range(3)]
    y = 0.299 * r + 0.587 * g + 0.114 * b
    cr = (r - y) * 0.713 + 128; cb = (b - y) * 0.564 + 128
    # классический диапазон кожи в YCrCb, с мягкими краями
    p = np.clip(1 - np.abs(cr - 152) / 24, 0, 1) * np.clip(1 - np.abs(cb - 110) / 26, 0, 1)
    p *= np.clip((y - 55) / 40, 0, 1)                     # слишком тёмное — волосы, тени
    return p

def flood_largest(mask, seed):
    from collections import deque
    h, w = mask.shape; out = np.zeros_like(mask, dtype=bool)
    sy, sx = seed
    if not mask[sy, sx]:                                   # центр не кожа (нос в тени) — ближайшая кожа к центру
        ys, xs = np.nonzero(mask)
        if len(ys) == 0: return out
        k = np.argmin((ys - sy) ** 2 + (xs - sx) ** 2); sy, sx = ys[k], xs[k]
    q = deque([(sy, sx)]); out[sy, sx] = True
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not out[ny, nx]:
                out[ny, nx] = True; q.append((ny, nx))
    return out

def fill_holes(m):
    from collections import deque
    h, w = m.shape; outside = np.zeros_like(m, dtype=bool); q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if not m[y, x] and not outside[y, x]: outside[y, x] = True; q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if not m[y, x] and not outside[y, x]: outside[y, x] = True; q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not m[ny, nx] and not outside[ny, nx]:
                outside[ny, nx] = True; q.append((ny, nx))
    return ~outside

def process(glb):
    d = os.path.dirname(glb); hid = os.path.splitext(os.path.basename(glb))[0]
    photos = glob.glob(os.path.join(d, hid + "_*photo*.jpg")) + glob.glob(os.path.join(d, hid + "_*photo*.png"))
    if not photos: print("нет фото для", hid); return
    im = Image.open(photos[0]).convert("RGB"); W, H = im.size
    sc = 256.0 / max(W, H); small = im.resize((max(8, int(W * sc)), max(8, int(H * sc))), Image.BILINEAR)
    a = np.asarray(small)
    p = skin_prob(a)
    m = p > 0.35
    m = flood_largest(m, (int(a.shape[0] * 0.55), int(a.shape[1] * 0.5)))   # кожа, связанная с центром лица
    m = fill_holes(m)
    # глаза, брови, губы — внутри лица: выпуклая оболочка области кожи (тёмные брови у висков сливаются с волосами,
    # и обычная заливка дыр их не закрывает)
    from scipy.spatial import ConvexHull
    from PIL import ImageDraw
    ys, xs = np.nonzero(m)
    if len(xs) > 10:
        hull = ConvexHull(np.c_[xs, ys]); poly = [(float(xs[i]), float(ys[i])) for i in hull.vertices]
        hm = Image.new("L", (m.shape[1], m.shape[0]), 0); ImageDraw.Draw(hm).polygon(poly, fill=255)
        k = int(m.shape[1] * 0.12) | 1                                     # оболочка, ужатая на ~12 % ширины: глаза и брови
        inner = np.asarray(hm.filter(ImageFilter.MinFilter(k))) > 128     # внутри, а пряди у края лица — снаружи
        m = m | inner
    mi = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(7))   # край чуть внутрь (без прядей на границе)
    mi = mi.filter(ImageFilter.GaussianBlur(radius=max(2, a.shape[1] * 0.025)))
    mi = mi.resize((W, H), Image.BILINEAR)
    mask = np.asarray(mi).astype(np.float32) / 255.0
    # средний тон кожи: щёки и лоб (уверенная кожа), в линейном sRGB
    core = (np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(15)).resize((W, H))) > 128) & (skin_prob(np.asarray(im)) > 0.6)
    px = np.asarray(im).astype(np.float32)[core] / 255.0
    if len(px) < 100: px = np.asarray(im).astype(np.float32)[mask > 0.8] / 255.0
    med = np.median(px, axis=0)
    lin = np.where(med <= 0.04045, med / 12.92, ((med + 0.055) / 1.055) ** 2.4)
    mi.save(os.path.join(d, hid + "_mask.png"))
    jp = os.path.join(d, hid + "_skin.json")
    info = json.load(open(jp)) if os.path.exists(jp) else {}             # прежние сведения (цвет радужки) сохраняются
    info.update({"tone": [float(v) for v in lin], "tone_srgb": [float(v) for v in med], "skin_share": float(mask.mean())})
    json.dump(info, open(jp, "w"))
    print(hid, "маска кожи %.0f%% фото, тон sRGB %s" % (mask.mean() * 100, np.round(med * 255).astype(int).tolist()))

if __name__ == "__main__":
    for g in sys.argv[1:]: process(g)
