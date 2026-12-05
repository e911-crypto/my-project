"""Маска лица в пространстве изображения: внутри овала лица с плавным краем; волосы у края и прорези глаз исключены."""
import json, numpy as np
from PIL import Image, ImageDraw, ImageFilter
S = "/tmp/claude-0/s/704453742176/scratchpad/"
D = json.load(open(S + "nw/lm.json")); lm = np.array(D["lm"]); W, H = D["w"], D["h"]
ov = json.load(open(S + "landmarks.json"))["_oval"]
nxt = {}
for a, b in ov: nxt.setdefault(a, []).append(b); nxt.setdefault(b, []).append(a)
ring = [ov[0][0]]; prev = None
while True:
    c = [n for n in nxt[ring[-1]] if n != prev]
    if not c or c[0] == ring[0]: break
    prev = ring[-1]; ring.append(c[0])
px = lambda i: (lm[i, 0] * W, lm[i, 1] * H)
P = np.array([px(i) for i in ring]); cen = P.mean(0); fw = float(P[:, 0].max() - P[:, 0].min())
im = np.asarray(Image.open(S + "nw/photo.jpg").convert("RGB")).astype(np.float32) / 255
def poly(pts, k=1.0, blur=0.0):
    pts = np.array(pts); c = pts.mean(0); m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).polygon([tuple(p) for p in (c + (pts - c) * k)], fill=255)
    if blur: m = m.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(m).astype(np.float32) / 255
inner = poly(P, 0.93, fw * 0.035)                        # овал, ужатый на 7 %, с пером ≈ 3,5 % ширины лица
core = poly(P, 0.74, fw * 0.03)                          # середина лица — без проверки на волосы
skin = np.median(np.concatenate([im[int(px(i)[1]) - 8:int(px(i)[1]) + 9, int(px(i)[0]) - 8:int(px(i)[0]) + 9].reshape(-1, 3) for i in (50, 280, 205, 425, 101, 330, 151, 9)]), 0)
lum = im @ np.array([0.3, 0.59, 0.11]); sl = float(skin @ np.array([0.3, 0.59, 0.11]))
chroma = np.abs(im / np.maximum(lum[..., None], 1e-3) - skin / sl).sum(-1)
bad = ((lum < 0.62 * sl) | (chroma > 0.5)).astype(np.float32)
BR = [[70, 63, 105, 66, 107, 55, 65, 52, 53, 46], [300, 293, 334, 296, 336, 285, 295, 282, 283, 276]]
prot = np.maximum.reduce([poly([px(i) for i in b], 1.5, 0) for b in BR])                # брови не считаются волосами
bad = bad * (1 - core) * (1 - prot)
bad = np.asarray(Image.fromarray((bad * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(int(fw * 0.03) | 1)).filter(ImageFilter.GaussianBlur(fw * 0.02))).astype(np.float32) / 255
# маска — открытая кожа лица по сегментации изображения (до линии волос), ниже подбородка не берётся
from scipy import ndimage as ndi
sk = np.load(S + "ref/seg0_skin.npy"); lab, nlab = ndi.label(sk); nose = px(1); sk = lab == lab[int(nose[1]), int(nose[0])]
Pe = P.copy(); c0 = P.mean(0); Pe = c0 + (Pe - c0) * [1.10, 1.0]; top = Pe[:, 1] < c0[1] - 0.15 * fw; Pe[top, 1] -= 0.45 * fw      # овал шире и продлён вверх до волос
lim = Image.new("L", (W, H), 0); ImageDraw.Draw(lim).polygon([tuple(p) for p in Pe], fill=255); lim = np.asarray(lim) > 0
sk = ndi.binary_erosion(sk & lim, iterations=int(fw * 0.012)); m = np.asarray(Image.fromarray((sk * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(fw * 0.016))).astype(np.float32) / 255
m = np.clip(m * 1.25 - 0.125, 0, 1)
chin_y = px(152)[1]; rampf = np.clip((chin_y + 0.02 * fw - np.arange(H)) / (0.07 * fw), 0, 1)[:, None]; m = m * rampf * rampf * (3 - 2 * rampf)      # под подбородком — плавный переход в кожу шеи
EY = [[33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246], [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466]]
for e in EY: m *= 1 - poly([px(i) for i in e], 0.72, fw * 0.008)                         # прорези глаз — глазные яблоки модели
Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).save(S + "reom/mask.png")
prev = (im * m[..., None] + 0.5 * (1 - m[..., None])); Image.fromarray((prev * 255).astype(np.uint8)).crop((int(cen[0] - fw), int(cen[1] - fw), int(cen[0] + fw), int(cen[1] + fw))).save(S + "reom/mask_prev.png")
print("кожа", (skin * 255).round(), "ширина лица px", round(fw))

# ---- маска глазной щели (для переноса глаз с изображения): по кольцам век, без пикселей волос
hairpx = np.load(S + "ref/seg0_hair.npy"); hairpx = ndi.binary_dilation(hairpx, iterations=4)
em = Image.new("L", (W, H), 0); dd = ImageDraw.Draw(em)
for e in EY:
    Pe_ = np.array([px(i) for i in e]); ce = Pe_.mean(0); Pe_ = ce + (Pe_ - ce) * 1.03; dd.polygon([tuple(p) for p in Pe_], fill=255)
em = np.asarray(em).astype(np.float32) / 255 * (~hairpx); em = Image.fromarray((em * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4)); em.save(S + "reom/eyemask.png")
