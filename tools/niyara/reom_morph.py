"""Морфы готовой модели поверх текущей формы: MORPHS='{"имя": вес}' python reom_morph.py -- src.blend dst.blend [zmax]
zmax — морф действует только ниже этой высоты (с плавным спадом 8 см): телосложение не трогает подогнанное лицо."""
import bpy, sys, os, json, numpy as np
R = "/home/user/ext/CharMorph-db/characters/reom/"
a = sys.argv[sys.argv.index("--") + 1:]; M = json.loads(os.environ["MORPHS"]); zmax = float(a[2]) if len(a) > 2 else None
bpy.ops.wm.open_mainfile(filepath=a[0])
o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); z0 = co[:, 2].copy()
def delta(name):
    for d in ("L2", "L3"):
        p = R + "morphs/%s/%s" % (d, name)
        if os.path.exists(p + ".npy"): return np.load(p + ".npy").astype(np.float64)
        if os.path.exists(p + ".npz"):
            z = np.load(p + ".npz"); x = np.zeros_like(co); x[z["idx"]] = z["delta"]; return x
    raise KeyError(name)
w = np.ones(len(co))
if zmax is not None: t = np.clip((zmax - z0) / 0.08, 0, 1); w = t * t * (3 - 2 * t)
for n, k in M.items(): co += delta(n) * k * w[:, None]
for v, c in zip(me.vertices, co): v.co = c
print("морфы", M, "bbox", co.min(0).round(3), co.max(0).round(3))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
