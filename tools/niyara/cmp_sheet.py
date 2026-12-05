"""Лист сверки: изображение и кадр модели из того же ракурса, приведённые к одному масштабу и положению по точкам разметки."""
import json, sys, numpy as np
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; d = sys.argv[1]; out = sys.argv[2]; views = [int(x) for x in sys.argv[3:]] or [0, 3]
D = json.load(open(S + "ref/landmarks.json")); tiles = []
for i in views:
    k = "face%d.png" % i; r = D[k]; ph = np.array(r["lm"])[:468, :2] * [r["w"], r["h"]]
    q = json.load(open("%s/v%d.json" % (d, i)))["front.png"]; mo = np.array(q["lm"])[:468, :2] * [q["w"], q["h"]]
    xm, ym = ph.mean(0), mo.mean(0); Xc, Yc = ph - xm, mo - ym; a = (Xc * Yc).sum(); b = (Xc[:, 0] * Yc[:, 1] - Xc[:, 1] * Yc[:, 0]).sum(); n = (Xc ** 2).sum()
    R = np.array([[a, -b], [b, a]]) / n; t = ym - R @ xm                       # изображение → кадр модели
    Ri = np.linalg.inv(R); im = Image.open(S + "ref/" + k).convert("RGB")
    warped = im.transform((1024, 1024), Image.AFFINE, (Ri[0, 0], Ri[0, 1], -(Ri @ t)[0], Ri[1, 0], Ri[1, 1], -(Ri @ t)[1]), Image.BICUBIC, fillcolor=(150, 150, 150))
    mod = Image.open("%s/v%d/front.png" % (d, i)).convert("RGB")
    box = (150, 60, 874, 900); tiles += [warped.crop(box), mod.crop(box)]
sh = Image.new("RGB", (sum(t.width for t in tiles), tiles[0].height)); x = 0
for t in tiles: sh.paste(t, (x, 0)); x += t.width
sh.save(out); print(sh.size)
