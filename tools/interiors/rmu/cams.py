"""Виды для съёмки: глаз и цель (от центра здания) → x,y,z,yaw,pitch,dist,угол для --states; проверка, что глаз свободен и цель видна: cams.py <часть> <geo.pkl>"""
import sys, math, pickle, numpy as np
try: import bpy          # даёт mathutils
except ImportError: pass
O = dict(rmu_off=(140, 98), rmu_shop=(140, 98), store_in=(178, 100))
V = dict(rmu_off=[("rmu_starmeh", (5.1, 1.65, 7.35), (11.4, 0.95, 4.9), 76), ("rmu_starmeh2", (12.5, 1.65, 4.3), (6.2, 0.95, 7.0), 76), ("rmu_inzhener", (7.25, 1.65, -0.75), (11.9, 1.0, 2.5), 76), ("rmu_kladovaya", (12.5, 1.65, -1.65), (8.2, 1.05, -3.3), 78), ("rmu_eda", (10.25, 1.65, -4.65), (8.2, 0.95, -7.9), 78), ("rmu_umyv", (12.5, 1.6, -4.6), (11.1, 1.0, -6.1), 82), ("rmu_wc", (11.05, 1.6, -6.8), (12.4, 0.8, -8.0), 82)],
    rmu_shop=[("ceh1", (-3.0, 1.8, -8.2), (-7.5, 1.6, 6.0), 78), ("ceh2", (2.6, 1.8, 6.6), (-9.5, 1.5, -3.0), 78), ("ceh3", (-11.6, 1.8, -1.0), (5.0, 1.9, -2.0), 76), ("ceh4", (-3.5, 1.7, 3.2), (1.2, 1.3, 8.0), 74)],
    store_in=[("sklad1", (4.9, 1.75, -7.2), (-6, 1.7, 3), 80), ("sklad2", (2.7, 1.7, 3.7), (-10, 1.5, 3.3), 72), ("sklad3", (3.2, 1.9, 6.7), (13, 1.0, -3), 80), ("sklad4", (-2.6, 1.9, -4.1), (-13, 0.8, -6.6), 78), ("sklad5", (15.4, 1.65, -4.95), (10, 1.0, -7.0), 82)])
n = sys.argv[1]; ox, oz = O[n]; bv = None
if len(sys.argv) > 2:
    import rm_mats, rm_tools, rm_shop_parts, rm_store_parts; from mathutils.bvhtree import BVHTree; from mathutils import Vector
    R = pickle.load(open(sys.argv[2], "rb"))["R"]; P, F, k = [], [], 0; gl = np.array([a.startswith("glass") for a in R.mats])
    for c in R.items: f = c["F"][~gl[c["M"].astype(int)]].astype(int); P.append(np.asarray(c["P"], "f4")); F.append(f + k); k += len(c["P"])
    bv = BVHTree.FromPolygons(np.concatenate(P).tolist(), np.concatenate(F).tolist())
for nm, e, t, fov in V[n]:
    d = [a - b for a, b in zip(e, t)]; L = math.sqrt(sum(a * a for a in d)); s = "%s:6:20:11:clear:0:0:0:0:%.2f,%.2f,%.2f,%.1f,%.1f,%.2f,%d" % (nm, ox + t[0], -1000 + t[1], oz + t[2], math.degrees(math.atan2(d[0], d[2])) % 360, math.degrees(math.asin(d[1] / L)), L, fov); q = ""
    if bv: a = bv.find_nearest(Vector(e)); h = bv.ray_cast(Vector(e), Vector([-x / L for x in d]), L); q = "   # до ближайшего предмета %.2f м, взгляд свободен на %.1f м" % (a[3], h[3] if h[0] else L)
    print(s + q)
