"""Убрать полосы (растяжки) на бёдрах/ногах: из текстуры цвета и карты бугров ног удаляется средняя полоса частот (3–40 px), крупная форма и мелкие поры остаются.
python legs_nostripe.py -- in.blend out.blend   (env S1 — мелкий σ, S2 — крупный σ)"""
import bpy, sys, os, numpy as np
from PIL import Image
from scipy import ndimage as ndi
Image.MAX_IMAGE_PIXELS = None
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)); a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=S + a[0]); mat = bpy.data.materials["ny_legs"]; s1, s2 = E("S1", 3.0), E("S2", 40.0)
def bandcut(arr, mult):
    out = np.empty_like(arr)
    for k in range(arr.shape[2]):
        c = arr[..., k]; l1 = ndi.gaussian_filter(c, s1); l2 = ndi.gaussian_filter(c, s2)
        out[..., k] = (l2 * (c - l1 + 0 if not mult else c / np.maximum(l1, 1e-3))) if mult else (l2 + (c - l1))
    return out
for n in mat.node_tree.nodes:
    if n.type != 'TEX_IMAGE' or not n.image: continue
    p = n.image.filepath; src = np.asarray(Image.open(p).convert("RGB")).astype(np.float32) / 255
    if "ChannelPack" in p:
        ch = src.copy(); ch[..., 1:2] = bandcut(src[..., 1:2], False); ch[..., 0:1] = bandcut(src[..., 0:1], False); res = np.clip(ch, 0, 1)      # R — шероховатость, G — бугры
    else:
        res = np.clip(bandcut(src, True), 0, 1)       # цвет: крупный тон × мелкая зернистость пор
    q = S + "reom/" + os.path.basename(p).replace(".png", "_ns.png"); Image.fromarray((res * 255 + 0.5).astype(np.uint8)).save(q); n.image = bpy.data.images.load(q); print("текстура без полос:", q)
    if "ChannelPack" in p: n.image.colorspace_settings.name = "Non-Color"
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
