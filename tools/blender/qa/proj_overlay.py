"""Проекция узла на плоскость вида и наложение контура на ортогональный вид мануала (шаг 5 «ПОРЯДКА МОДЕЛИРОВАНИЯ»).
Узел строится модулем в пустой сцене (без загрузки сцены самосвала), проецируется вдоль оси вида, силуэт и видимые рёбра
рисуются поверх картинки.

  MODS=hd785_tanks:build_hyd_tank,hd785_hyd_demand:build VIEW=side IMG=<вид.png> H0=132 HV=-1.2 V0=13 VV=2.4 PX=476 \\
  OUT=<png> python3 proj_overlay.py

VIEW: side — по горизонтали Y сцены (назад +), по вертикали Z; front — X (влево +) и Z; top — Y и X (вниз +).
H0 / V0 — пиксель картинки, где горизонтальная / вертикальная мировая координата равна HV / VV (м); PX — пикселей на метр.
Ось вниз на картинке: для side / front — Z убывает, для top — X растёт. PREFIX — оставить только объекты с этими префиксами.
"""
import importlib
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "hd785_dev", "engine"))
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.collections import PolyCollection  # noqa: E402
from mlib import std_mats  # noqa: E402

M_ = std_mats()
coll = bpy.data.collections.new("proj"); bpy.context.scene.collection.children.link(coll)
for spec in os.environ["MODS"].split(","):
    mod, fn = spec.split(":")
    getattr(importlib.import_module(mod), fn)(coll, M_)
pref = tuple(p for p in os.environ.get("PREFIX", "").split(",") if p)
view = os.environ.get("VIEW", "side")
H0, HV, V0, VV, PX = (float(os.environ[k]) for k in ("H0", "HV", "V0", "VV", "PX"))
ih, iv, sv = {"side": (1, 2, -1), "front": (0, 2, -1), "top": (1, 0, 1)}[view]
sh = -1 if view == "front" else 1                          # вид спереди: X машины (влево +) — вправо на картинке, если смотреть назад
if os.environ.get("FLIPH"):
    sh = -sh
polys = []
n_obj = 0
for o in coll.all_objects:
    if o.type != "MESH" or (pref and not o.name.startswith(pref)):
        continue
    n_obj += 1
    me = o.data
    V = np.array([o.matrix_world @ v.co for v in me.vertices])
    me.calc_loop_triangles()
    T = np.array([t.vertices[:] for t in me.loop_triangles])
    if not len(T):
        continue
    px = H0 + sh * (V[:, ih] - HV) * PX
    py = V0 + sv * (V[:, iv] - VV) * PX
    P2 = np.stack([px, py], 1)[T]
    polys.append(P2)
polys = np.concatenate(polys)
img = plt.imread(os.environ["IMG"])
h, w = img.shape[:2]
fig = plt.figure(figsize=(w / 100.0, h / 100.0), dpi=100)
ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(img, cmap="gray" if img.ndim == 2 else None); ax.set_xlim(0, w); ax.set_ylim(h, 0); ax.axis("off")
ax.add_collection(PolyCollection(polys, facecolors=(0.1, 0.45, 1.0, 0.10), edgecolors="none"))
# контур силуэта: маска в пикселях и её граница
from matplotlib.path import Path  # noqa: E402
mask = np.zeros((h, w), bool)
yy, xx = np.mgrid[0:h, 0:w]
for tri in polys:
    x0, x1 = int(max(0, np.floor(tri[:, 0].min()))), int(min(w - 1, np.ceil(tri[:, 0].max())))
    y0, y1 = int(max(0, np.floor(tri[:, 1].min()))), int(min(h - 1, np.ceil(tri[:, 1].max())))
    if x1 < x0 or y1 < y0:
        continue
    if x1 - x0 < 1 and y1 - y0 < 1:
        mask[y0, x0] = True; continue
    pts = np.stack([xx[y0:y1 + 1, x0:x1 + 1].ravel() + 0.5, yy[y0:y1 + 1, x0:x1 + 1].ravel() + 0.5], 1)
    mask[y0:y1 + 1, x0:x1 + 1] |= Path(tri).contains_points(pts).reshape(y1 - y0 + 1, x1 - x0 + 1)
edge = mask & ~(np.roll(mask, 1, 0) & np.roll(mask, -1, 0) & np.roll(mask, 1, 1) & np.roll(mask, -1, 1))
ey, ex = np.nonzero(edge)
ax.scatter(ex, ey, s=0.6, c="#0050ff", marker="s", linewidths=0)
fig.savefig(os.environ["OUT"], dpi=100)
print("OVERLAY %s: объектов %d, треугольников %d, силуэт %d пкс -> %s" % (view, n_obj, len(polys), int(mask.sum()), os.environ["OUT"]))
