"""Сечение узла плоскостью и наложение на разрез мануала (шаг 5 «ПОРЯДКА МОДЕЛИРОВАНИЯ»).
Запуск (FLIPY=1 — вторая ось на рисунке вверх): BLEND=<сборка> PREFIX=hyd_dv_ MOD=hd785_hyd_demand PLANE=v:82 IMG=<разрез.png> PX=3.10 X0=497 Y0=45 AX=u,w OUT=<png> python3 section_overlay.py
Плоскость задаётся в осях модуля (MOD.O, MOD.EU / EV / EW, мм): PLANE=v:82 — плоскость v = 82. AX — оси картинки (вправо, вниз).
IMG, PX (пкс/мм), X0 / Y0 (пиксель начала осей модуля на разрезе) — разрез мануала; без IMG — только сечение."""
import importlib
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402

M = importlib.import_module(os.environ["MOD"])
bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"])
pref = tuple(os.environ["PREFIX"].split(","))
ax_n, ax_v = os.environ.get("PLANE", "v:82").split(":")
E = {"u": M.EU, "v": M.EV, "w": M.EW}
n, c = E[ax_n], float(ax_v)
a1, a2 = (E[k] for k in os.environ.get("AX", "u,w").split(","))
segs, cols = [], []
for o in bpy.data.objects:
    if o.type != "MESH" or not o.name.startswith(pref):
        continue
    me = o.data
    V = np.array([o.matrix_world @ v.co for v in me.vertices])
    L = (V - M.O) * 1000.0
    s = L @ n - c
    me.calc_loop_triangles()
    T = np.array([t.vertices[:] for t in me.loop_triangles])
    st = s[T]
    m = (st.min(1) < 0) & (st.max(1) > 0)
    for tri in T[m]:
        p = []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            si, sj = s[tri[i]], s[tri[j]]
            if (si < 0) != (sj < 0):
                t = si / (si - sj)
                q = L[tri[i]] + (L[tri[j]] - L[tri[i]]) * t
                p.append((q @ a1, q @ a2))
        if len(p) == 2:
            segs.append(p)
            cols.append("#1f4fd1" if "body1" in o.name else "#d1281f")
print("отрезков сечения:", len(segs))
fig, ax = plt.subplots(figsize=(14, 9), dpi=110)
if os.environ.get("IMG"):
    from PIL import Image
    im = np.asarray(Image.open(os.environ["IMG"]).convert("L"))
    px, x0, y0 = float(os.environ["PX"]), float(os.environ["X0"]), float(os.environ["Y0"])
    h, w = im.shape
    if os.environ.get("FLIPY"):                      # вторая ось на рисунке направлена вверх
        im = im[::-1]; y0 = h - y0
    ax.imshow(im, cmap="gray", extent=(-x0 / px, (w - x0) / px, (h - y0) / px, -y0 / px), alpha=0.55)
ax.add_collection(LineCollection(segs, colors=cols, linewidths=0.9))
S = np.array(segs).reshape(-1, 2)
ax.set_xlim(S[:, 0].min() - 25, S[:, 0].max() + 25)
ax.set_ylim(S[:, 1].max() + 25, S[:, 1].min() - 25)
if os.environ.get("FLIPY"):
    ax.set_ylim(S[:, 1].min() - 25, S[:, 1].max() + 25)
ax.set_aspect("equal")
ax.grid(True, lw=0.3)
ax.set_title(os.environ.get("TITLE", "Сечение %s = %s мм" % (ax_n, ax_v)), fontsize=12)
ax.set_xlabel("%s, мм" % os.environ.get("AX", "u,w").split(",")[0]); ax.set_ylabel("%s, мм" % os.environ.get("AX", "u,w").split(",")[1])
fig.tight_layout(); fig.savefig(os.environ["OUT"]); print("SAVED", os.environ["OUT"])
