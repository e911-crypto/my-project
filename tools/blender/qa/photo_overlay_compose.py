"""Сводный лист наложения (после photo_overlay_ortho.py): фото + полупрозрачный рендер, контуры фото (синий) и модели (красный),
рёбра рендера (зелёный); IoU силуэтов и отклонение контура (среднее/95 % расстояние от контура модели до контура фото, мм).
Запуск: python3 photo_overlay_compose.py <out_dir> <photo_prefix> <par.json> [виды] (нужны cv2, numpy, scipy)."""
import json
import sys

import cv2
import numpy as np
from scipy import ndimage as nd

out, prefix, parf = sys.argv[1:4]
views = sys.argv[4].split(",") if len(sys.argv) > 4 else ["05", "01", "09", "10", "03", "07"]
par = json.load(open(parf))["par"]


def photo_sil(im):
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); s = g < 232
    lab, k = nd.label(s); sz = nd.sum(s, lab, range(1, k + 1)); s = lab == (np.argmax(sz) + 1)
    return nd.binary_fill_holes(s)


tiles, rep = [], {}
for n in views:
    ph = cv2.imread("%s%s.jpg" % (prefix, n))
    rd = cv2.imread("%s/r_%s.png" % (out, n), cv2.IMREAD_UNCHANGED)
    rd = cv2.resize(rd, (2000, 2000), interpolation=cv2.INTER_LINEAR)
    ms = rd[:, :, 3] > 127; ps = photo_sil(ph)
    iou = (ms & ps).sum() / max((ms | ps).sum(), 1)
    dt = nd.distance_transform_edt(~(ps ^ nd.binary_erosion(ps)))
    edge_m = ms ^ nd.binary_erosion(ms)
    dd = dt[edge_m] * par[n][0]
    rep[n] = dict(iou=round(float(iou), 3), mean_mm=round(float(dd.mean()), 1), p95_mm=round(float(np.percentile(dd, 95)), 1))
    a = rd[:, :, 3:4].astype(float) / 255 * 0.45
    im = (ph * (1 - a) + rd[:, :, :3] * a).astype(np.uint8)
    ed = cv2.Canny(cv2.cvtColor(rd[:, :, :3], cv2.COLOR_BGR2GRAY), 40, 110) > 0
    im[ed & ms] = (0, 170, 0)
    cp, _ = cv2.findContours(ps.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cm, _ = cv2.findContours(ms.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(im, cp, -1, (255, 120, 0), 4); cv2.drawContours(im, cm, -1, (0, 0, 255), 3)
    t = cv2.resize(im[400:1600, 400:1600], (600, 600), interpolation=cv2.INTER_AREA)
    cv2.putText(t, "%s IoU %.3f  dev %.1f/%.1f mm" % (n, iou, rep[n]["mean_mm"], rep[n]["p95_mm"]), (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 0), 2)
    tiles.append(t)
while len(tiles) % 3:
    tiles.append(np.full_like(tiles[0], 255))
rows = [np.hstack(tiles[i:i + 3]) for i in range(0, len(tiles), 3)]
cv2.imwrite("%s/overlay.jpg" % out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])
print(json.dumps(rep))
