"""Край пряди на дальней стороне лица по двум кадрам: внутренний край волос (волосы поверх щеки) берётся на кадре 0 и на кадре 3
и сводится в трёхмерную кривую (триангуляция по высоте). Результат: reom/hair_edgeR.npy — точки (x, y, z) края пряди.
python edge_tri.py"""
import json, numpy as np
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"
Qc = np.load(S + "reom/Qc.npy"); qi = list(np.load(S + "reom/Qidx.npy")); P478 = np.load(S + "reom/P478.npy"); LM = json.load(open(S + "ref/landmarks.json"))
def cam(vi):
    D = LM["face%d.png" % vi]; lm = np.array(D["lm"])[:, :2] * [D["w"] * 4, D["h"] * 4]; pp = lm[qi]; w = np.ones(len(qi))
    if vi == 3:
        left = P478[qi, 0] < P478[1, 0]; wl = np.abs(pp[left, 0] - lm[1, 0]).mean(); wr = np.abs(pp[~left, 0] - lm[1, 0]).mean(); w = (left if wl > wr else ~left).astype(float)
    A, *_ = np.linalg.lstsq(np.c_[Qc, np.ones(len(Qc))] * w[:, None], pp * w[:, None], rcond=None)
    hm = np.load(S + "ref/seg%d_hair.npy" % vi); hm = ndi.binary_opening(hm, iterations=2); lab, n = ndi.label(hm); hm = lab == (1 + np.argmax(ndi.sum(hm, lab, range(1, n + 1))))
    sk = np.load(S + "ref/seg%d_skin.npy" % vi); return A, hm, sk, lm
A0, h0, s0, lm0 = cam(0); A3, h3, s3, lm3 = cam(3)
def edge_right(hm, sk, ustart):
    """По строкам: от столбца ustart (на коже) вправо до первого пикселя волос; NaN, если старт не на коже или волос нет."""
    H, W = hm.shape; out = np.full(H, np.nan)
    for v in range(H):
        u0 = int(ustart)
        if not sk[v, u0]: continue
        run = np.nonzero(hm[v, u0:])[0]
        if len(run) == 0: continue
        u = u0 + run[0]
        if sk[v, u0:u].mean() > 0.85: out[v] = u                    # между стартом и краем — кожа (без фона и одежды)
    return out
# дальняя сторона — та, что на изображении справа (модель: +x). Старт: центр ближнего к камере глаза кадра 3 / переносица кадра 0
eye_near3 = lm3[[33, 133]].mean(0) if abs(lm3[[33, 133]].mean(0)[0] - lm3[1, 0]) > abs(lm3[[263, 362]].mean(0)[0] - lm3[1, 0]) else lm3[[263, 362]].mean(0)
e0 = edge_right(h0, s0, lm0[168, 0]); e3 = edge_right(h3, s3, eye_near3[0])
e0s = ndi.generic_filter(e0, np.nanmedian, 25, mode="nearest"); e3s = ndi.generic_filter(e3, np.nanmedian, 25, mode="nearest")
zs = np.arange(Qc[:, 2].max() + 0.01, Qc[:, 2].min() - 0.03, -0.002); out = []; xy = np.array([0.06, -0.05])
M = np.array([[A0[0, 0], A0[1, 0]], [A3[0, 0], A3[1, 0]]])
for z in zs:
    ok = True
    for _ in range(6):
        P = np.array([xy[0], xy[1], z, 1.0]); v0 = int(round(P @ A0[:, 1])); v3 = int(round(P @ A3[:, 1]))
        if not (0 <= v0 < len(e0s) and 0 <= v3 < len(e3s)) or np.isnan(e0s[v0]) or np.isnan(e3s[v3]) or np.isnan(e0[v0]) or np.isnan(e3[v3]): ok = False; break
        xy = np.linalg.solve(M, np.array([e0s[v0] - A0[2, 0] * z - A0[3, 0], e3s[v3] - A3[2, 0] * z - A3[3, 0]]))
    if ok: out.append([xy[0], xy[1], z])
    else: xy = np.array([0.06, -0.05])
out = np.array(out); np.save(S + "reom/hair_edgeR.npy", out)
ze = float(Qc[[qi.index(33), qi.index(263)], 2].mean()); print("край пряди дальней стороны: точек %d, высоты от %+.0f до %+.0f мм от линии глаз" % (len(out), (out[:, 2].max() - ze) * 1e3, (out[:, 2].min() - ze) * 1e3))
for k in range(0, len(out), max(1, len(out) // 12)): print("  z %+4.0f мм: x %+5.1f мм, y %+6.1f мм (вперёд — минус)" % ((out[k, 2] - ze) * 1e3, out[k, 0] * 1e3, out[k, 1] * 1e3))
