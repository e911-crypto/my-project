"""Замеры для V30: радиус ткани у вершины груди (спереди по x и z, сбоку — профиль), провал по строкам в нижних 6 см
переда (первое попадание: любая ткань), лучи из камеры спереди/сзади на высоте таза по центру низа трусов.
python under3_diag3.py -- file.blend"""
import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); dg = bpy.context.evaluated_depsgraph_get()
def ev(ob):
    m = ob.evaluated_get(dg).to_mesh(); m.calc_loop_triangles(); return BVHTree.FromPolygons([v.co[:] for v in m.vertices], [t.vertices[:] for t in m.loop_triangles])
bb = ev(bpy.data.objects["cm_reom"]); fab = {o.name: ev(o) for o in bpy.data.objects if o.type == 'MESH' and (o.name.startswith("leggings") or o.name == "top")}
def first(o, d, rng=10.0):
    best = None
    for nm, b in list(fab.items()) + [("кожа", bb)]:
        r = b.ray_cast(Vector(o), Vector(d), rng)
        if r[0] is not None and (best is None or r[3] < best[1]): best = (nm, r[3], np.array(r[0]))
    return best
zc = 0.800
# --- грудь: радиус кривизны ткани у вершины (спереди, по x и по z) и профиль сбоку
for sgn in (-1, 1):
    g = 0.001; xs = np.arange(0.05, 0.15, g) * sgn; zs = np.arange(1.27, 1.40, g); D = np.full((len(xs), len(zs)), np.nan)
    for i, x in enumerate(xs):
        for k, z in enumerate(zs):
            h = first((x, -1.0, z), (0, 1, 0))
            if h and h[0] == "top": D[i, k] = h[2][1]
    i0, k0 = np.unravel_index(np.nanargmin(D), D.shape)
    def rad(vals, step, c):
        s = slice(max(0, c - 15), c + 16); v = vals[s]; t = (np.arange(len(vals))[s] - c) * step; ok = ~np.isnan(v); a2 = np.polyfit(t[ok], v[ok], 2)[0]; return 1 / (2 * a2) if a2 > 0 else np.inf
    sil = np.nanmin(D, axis=0); ks = np.nanargmin(sil)
    print("грудь %s: вершина ткани x=%.3f z=%.3f; радиус ткани у вершины ±15 мм: по ширине %.0f мм, по высоте %.0f мм; профиль сбоку (контур) %.0f мм" % ("справа" if sgn < 0 else "слева", xs[i0], zs[k0], rad(D[:, k0], g, i0) * 1e3, rad(D[i0], g, k0) * 1e3, rad(sil, g, ks) * 1e3))
# --- провал по строкам в нижних 6 см переда (первое попадание — любая ткань; между точками касания на бёдрах)
def lenv(xv, yv):
    o = np.argsort(xv); xs_, ys_ = xv[o], yv[o]; H = []
    for p_ in zip(xs_, ys_):
        while len(H) >= 2 and (H[-1][0] - H[-2][0]) * (p_[1] - H[-2][1]) - (H[-1][1] - H[-2][1]) * (p_[0] - H[-2][0]) <= 0: H.pop()
        H.append(p_)
    H = np.array(H); return np.interp(xv, H[:, 0], H[:, 1])
for side, y0, dy in (("спереди", -1.0, 1.0), ("сзади", 1.0, -1.0)):
    print("провал ткани %s за прямой между точками касания (по строкам), мм:" % side)
    out = []
    for dz in range(-2, 71, 4):
        z = zc + dz * 1e-3; X, Y = [], []
        for x in np.arange(-0.10, 0.1001, 0.001):
            h = first((x, y0, z), (0, dy, 0))
            if h and h[0] != "кожа": X.append(x); Y.append(h[2][1] * dy)
        if len(X) < 5: out.append("%+d: —" % dz); continue
        X, Y = np.array(X), np.array(Y); e = lenv(X, Y); dip = Y - e; kc = np.abs(X) < 0.03; km = np.argmax(dip); out.append("%+d: %.1f при x=%+.0f, по центру %.1f" % (dz, dip.max() * 1e3, X[km] * 1e3, dip[kc].max() * 1e3 if kc.any() else -1))
    print("   " + "; ".join(out))
# --- лучи из камеры на высоте таза (как в кадре: цель (0, 0.05, 0.95), расстояние 4.3 м) по центру низа трусов
for side, cam in (("спереди", (0.0, 0.05 - 4.3, 0.95)), ("сзади", (0.0, 0.05 + 4.3, 0.95))):
    res = []
    for dz in np.arange(-0.030, 0.0601, 0.002):
        for x in (-0.002, 0.0, 0.002):
            tgt = np.array([x, 0.05, zc + dz]); d = tgt - np.array(cam); d /= np.linalg.norm(d); h = first(cam, d, 9.0)
            res.append((dz, x, h[0] if h else "фон"))
    zs_ = sorted(set(r[0] for r in res)); line = []
    for z_ in zs_:
        hs = [r[2] for r in res if r[0] == z_]; line.append("%+.0f:%s" % (z_ * 1e3, "".join("Т" if h_.startswith("legg") or h_ == "top" else ("к" if h_ == "кожа" else "·") for h_ in hs)))
    print("лучи из камеры %s по центру (x = −2, 0, +2 мм), высота над пахом, мм — Т ткань, к кожа, · насквозь:" % side); print("   " + " ".join(line))
