"""Сегментация изображения: волосы / кожа лица / кожа тела / одежда / фон (MediaPipe selfie multiclass), граница волос уточняется
по яркости в исходном разрешении. python seg.py image out_prefix [масштаб]"""
import sys, numpy as np, mediapipe as mp
from mediapipe.tasks import python as mpp
from mediapipe.tasks.python import vision
from PIL import Image, ImageFilter
S = "/tmp/claude-0/s/704453742176/scratchpad/"
src, out = sys.argv[1], sys.argv[2]; K = int(sys.argv[3]) if len(sys.argv) > 3 else 4
im = Image.open(src).convert("RGB"); W, H = im.size
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(base_options=mpp.BaseOptions(model_asset_path=S + "dl/selfie_mc.tflite"), output_confidence_masks=True, output_category_mask=False))
# сеть работает на 256×256: кадр режется на перекрывающиеся квадраты, чтобы не терять разрешение
big = im.resize((W * K, H * K), Image.LANCZOS); BW, BH = big.size; acc = np.zeros((6, BH, BW), np.float32); cnt = np.zeros((BH, BW), np.float32)
T = min(BW, BH); step = T // 2
for y0 in sorted(set(list(range(0, max(1, BH - T + 1), step)) + [BH - T])):
    for x0 in sorted(set(list(range(0, max(1, BW - T + 1), step)) + [BW - T])):
        tile = np.ascontiguousarray(np.asarray(big.crop((x0, y0, x0 + T, y0 + T))))
        r = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=tile))
        for c in range(6):
            m = np.squeeze(np.array(r.confidence_masks[c].numpy_view())); m = np.asarray(Image.fromarray(m).resize((T, T), Image.BILINEAR)); acc[c, y0:y0 + T, x0:x0 + T] += m
        cnt[y0:y0 + T, x0:x0 + T] += 1
acc /= np.maximum(cnt, 1)[None]
hair, skin = acc[1], acc[3] + acc[2]
# уточнение границы волосы/кожа по яркости: в полосе неуверенности решает порог между местной яркостью волос и кожи
a = np.asarray(big).astype(np.float32) / 255; lum = a @ np.array([0.3, 0.59, 0.11])
lh = np.median(lum[hair > 0.8]); ls = np.median(lum[skin > 0.8]); thr = lh + 0.42 * (ls - lh)
unsure = (hair > 0.15) & (hair < 0.85) & ((hair + skin) > 0.7)
hairm = np.where(unsure, lum < thr, hair > 0.5)
hairm = np.asarray(Image.fromarray((hairm * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))) > 127
skinm = (skin > 0.5) & ~hairm
np.save(out + "_hair.npy", hairm); np.save(out + "_skin.npy", skinm); np.save(out + "_prob.npy", acc.astype(np.float16))
vis = a.copy(); vis[hairm] = vis[hairm] * 0.4 + np.array([1, 0, 1]) * 0.6; vis[skinm] = vis[skinm] * 0.6 + np.array([0, 1, 0]) * 0.4
Image.fromarray((vis * 255).astype(np.uint8)).resize((W * 2, H * 2)).save(out + "_vis.png")
print("сегментация %s: волосы %.1f %% кадра, кожа %.1f %%; яркость волос %.2f, кожи %.2f, порог %.2f" % (src.split("/")[-1], hairm.mean() * 100, skinm.mean() * 100, lh, ls, thr))
