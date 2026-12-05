"""Точные маски «волосы / кожа» кадров изображения ИИ: маска сегментации (ошибка у границ 2–3 мм) уточняется по самим пикселям
(GrabCut: цвет + границы яркости). Результат в том же формате (×4): ref/seg{vi}_hair.npy, ref/seg{vi}_skin.npy; исходные — *_mp.npy.
python masks_refine.py [кадры…]"""
import sys, os, json, numpy as np, cv2
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
S = "/tmp/claude-0/s/704453742176/scratchpad/"; D = json.load(open(S + "ref/landmarks.json")); K = 4; F = 2
def disk(r): y, x = np.ogrid[-r:r + 1, -r:r + 1]; return (x * x + y * y <= r * r)
for vi in [int(x) for x in sys.argv[1:]] or [0, 3]:
    for nm in ("hair", "skin"):
        if not os.path.exists(S + "ref/seg%d_%s_mp.npy" % (vi, nm)): np.save(S + "ref/seg%d_%s_mp.npy" % (vi, nm), np.load(S + "ref/seg%d_%s.npy" % (vi, nm)))
    d = D["face%d.png" % vi]; w, h = d["w"], d["h"]; lm = np.array(d["lm"])[:, :2] * [w * F, h * F]
    im0 = Image.open(S + "ref/face%d.png" % vi).convert("RGB"); img = np.asarray(im0.resize((w * F, h * F), Image.LANCZOS)); H_, W_ = img.shape[:2]
    pr = np.load(S + "ref/seg%d_prob.npy" % vi).astype(np.float32)[:, ::K // F, ::K // F]; cls = pr.argmax(0)
    hm = np.load(S + "ref/seg%d_hair_mp.npy" % vi)[::K // F, ::K // F]; sk = np.load(S + "ref/seg%d_skin_mp.npy" % vi)[::K // F, ::K // F]
    lab, n = ndi.label(hm); hm = lab == (1 + np.argmax(ndi.sum(hm, lab, range(1, n + 1)))); lab, n = ndi.label(sk); nose = lm[1].astype(int); sk = lab == lab[nose[1], nose[0]]
    cloth = ndi.binary_dilation(cls >= 4, iterations=3)
    # одежда (чёрно-белые полосы) заменяется серым фоном, чтобы её чёрные полосы не попали в модель цвета «не волосы»
    bgc = np.median(img[(cls == 0) & ~ndi.binary_dilation(hm | sk | cloth, iterations=10)], 0).astype(np.uint8); work = img.copy(); work[cloth & ~hm] = bgc
    lum = (img @ np.array([0.3, 0.59, 0.11])) / 255.0
    def refine(m0, r_in, r_out, extra_bg=None, extra_fg=None):
        g = np.full((H_, W_), cv2.GC_BGD, np.uint8); g[ndi.binary_dilation(m0, structure=disk(r_out))] = cv2.GC_PR_BGD; g[m0] = cv2.GC_PR_FGD; g[ndi.binary_erosion(m0, structure=disk(r_in))] = cv2.GC_FGD
        if extra_bg is not None: g[extra_bg] = cv2.GC_BGD
        if extra_fg is not None: g[extra_fg] = cv2.GC_FGD
        bm, fm = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64); cv2.grabCut(cv2.cvtColor(work, cv2.COLOR_RGB2BGR), g, None, bm, fm, 6, cv2.GC_INIT_WITH_MASK)
        return (g == cv2.GC_FGD) | (g == cv2.GC_PR_FGD)
    r1 = int(round(5 * F)); r2 = int(round(7 * F))
    # волосы: заведомо не волосы — яркая кожа далеко от границы, глаза/брови (внутри лица) и одежда
    face_in = ndi.binary_erosion(sk, structure=disk(r2 + 2))
    hr = refine(hm, r1, r2, extra_bg=(cloth & ~hm) | face_in)
    hr = ndi.binary_opening(hr, structure=disk(1)); lab, n = ndi.label(hr); hr = lab == (1 + np.argmax(ndi.sum(hr, lab, range(1, n + 1)))); hr = ndi.binary_fill_holes(hr) & ~face_in
    sr = refine(sk, r1, r2, extra_bg=(cloth & ~sk) | ndi.binary_erosion(hr, structure=disk(3)))
    sr &= ~hr; sr = ndi.binary_opening(sr, structure=disk(1)); lab, n = ndi.label(sr); sr = lab == lab[nose[1], nose[0]]; sr = ndi.binary_fill_holes(sr) & ~hr
    def bd(a, b):
        ea = a ^ ndi.binary_erosion(a); eb = b ^ ndi.binary_erosion(b); dt = ndi.distance_transform_edt(~eb); x = dt[ea & ~ndi.binary_dilation(cloth, iterations=6)]; return x.mean() / F, np.percentile(x, 95) / F
    mmpx = 0.0; print("кадр %d: волосы — граница уточнённой маски от исходной: средн. %.1f, p95 %.1f пикс. исходного кадра; кожа — %.1f, %.1f; зазор «ни волосы, ни кожа» у линии роста: было %d, стало %d пикс." % (
        vi, *bd(hr, hm), *bd(sr, sk), int((ndi.binary_dilation(hm, structure=disk(8)) & ndi.binary_dilation(sk, structure=disk(8)) & ~hm & ~sk).sum() / F / F), int((ndi.binary_dilation(hr, structure=disk(8)) & ndi.binary_dilation(sr, structure=disk(8)) & ~hr & ~sr).sum() / F / F)))
    up = lambda m: np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((w * K, h * K), Image.BILINEAR)) > 127
    np.save(S + "ref/seg%d_hair.npy" % vi, up(hr)); np.save(S + "ref/seg%d_skin.npy" % vi, up(sr))
    # проверочный лист: контуры на кадре (жёлтый — исходная маска, зелёный — уточнённые волосы, голубой — уточнённая кожа)
    big = np.asarray(im0.resize((w * 3, h * 3), Image.LANCZOS)).copy()
    def edge(m, col):
        mb = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((w * 3, h * 3), Image.BILINEAR)) > 127; e = mb ^ ndi.binary_erosion(mb); big[e] = col
    edge(hm, (255, 220, 0)); edge(sk, (255, 220, 0)); edge(hr, (0, 255, 60)); edge(sr, (0, 200, 255)); Image.fromarray(big).save(S + "ref/seg%d_refined.png" % vi)
