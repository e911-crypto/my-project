"""Выравнивание панелей образца с нашими кадрами (подобие: масштаб+сдвиг) по неизменным частям — голове и ступням/голеням."""
from PIL import Image; import numpy as np, json
from scipy import ndimage as ndi
MAP = {"p00": 0, "p01": 45, "p02": 90, "p03": 135, "p11": 225, "p12": 270, "p13": 180}
res = {}
for p, a in MAP.items():
    R = np.asarray(Image.open("ref_body/%s.png" % p).convert("L")) > 90; M = np.asarray(Image.open("reom/_gray_%d.png" % a).convert("L")) > 90
    reg = np.zeros_like(M); reg[:95] = True; reg[600:] = True
    best = (-1, None)
    for s in np.arange(0.96, 1.07, 0.01):
        for tx in range(-24, 25, 2):
            for ty in range(-16, 17, 2):
                # R'(y,x) = R((y - ty - 350)/s + 350, (x - tx - 300)/s + 300)
                Rt = ndi.affine_transform(R.astype(np.float32), [1 / s, 1 / s], offset=[350 - (350 + ty) / s, 300 - (300 + tx) / s], order=0) > 0.5
                i = ((Rt & M) & reg).sum() / max(((Rt | M) & reg).sum(), 1)
                if i > best[0]: best = (i, (s, tx, ty))
    res[p] = {"ang": a, "s": best[1][0], "tx": best[1][1], "ty": best[1][2], "iou_ref": best[0]}; print(p, a, "масштаб %.2f сдвиг %d,%d IoU(голова+ступни) %.3f" % (best[1][0], best[1][1], best[1][2], best[0]))
json.dump(res, open("ref_body/align.json", "w"))
