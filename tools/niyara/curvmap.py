"""Карта кривизны ткани топа на груди (вид спереди): наименьший радиус кривизны выпуклой поверхности и где он.
python curvmap.py -- file.blend"""
import bpy, sys, numpy as np, scipy.ndimage as ndi
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); dg = bpy.context.evaluated_depsgraph_get()
def ev(ob):
    m = ob.evaluated_get(dg).to_mesh(); m.calc_loop_triangles(); return BVHTree.FromPolygons([v.co[:] for v in m.vertices], [t.vertices[:] for t in m.loop_triangles])
bt = ev(bpy.data.objects["top"]); g = 0.002
for sgn in (-1, 1):
    xs = np.arange(0.02, 0.17, g) * sgn; zs = np.arange(1.24, 1.40, g); T = np.full((len(xs), len(zs)), np.nan)
    for i, x in enumerate(xs):
        for k, z in enumerate(zs):
            r = bt.ray_cast(Vector((x, -1.0, z)), Vector((0, 1, 0)))
            if r[0] is not None: T[i, k] = -r[0].y
    v = ~np.isnan(T); Ts = ndi.gaussian_filter(np.where(v, T, 0), 1.5) / np.maximum(ndi.gaussian_filter(v.astype(float), 1.5), 1e-6)
    fx, fz = np.gradient(Ts, g); fxx = np.gradient(fx, g, axis=0); fzz = np.gradient(fz, g, axis=1); fxz = np.gradient(fx, g, axis=1)
    W = 1 + fx ** 2 + fz ** 2; H = -((1 + fz ** 2) * fxx - 2 * fx * fz * fxz + (1 + fx ** 2) * fzz) / (2 * W ** 1.5); K = (fxx * fzz - fxz ** 2) / W ** 2
    k1 = H + np.sqrt(np.maximum(H ** 2 - K, 0)); slope = np.sqrt(fx ** 2 + fz ** 2)
    ok = v & (slope < 1.0) & ndi.binary_erosion(v, iterations=4)
    kk = np.where(ok, k1, -1); i0, k0 = np.unravel_index(np.argmax(kk), kk.shape)
    print("грудь %s: наименьший радиус выпуклости ткани %.0f мм при x=%.3f z=%.3f (наклон к зрителю %.2f)" % ("справа" if sgn < 0 else "слева", 1 / kk[i0, k0] * 1e3, xs[i0], zs[k0], slope[i0, k0]))
    for R in (30, 40, 45, 60):
        m_ = ok & (k1 > 1 / (R * 1e-3)); print("   площадь с радиусом < %d мм: %d клеток по 2×2 мм" % (R, int(m_.sum())), ("; центр x=%.3f z=%.3f" % (xs[np.nonzero(m_)[0]].mean(), zs[np.nonzero(m_)[1]].mean())) if m_.any() else "")
