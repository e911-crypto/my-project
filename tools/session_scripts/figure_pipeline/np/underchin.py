"""Мягкий объём под подбородком: поверхность от нижнего края лица (линия челюсти) вниз к передней стороне шеи."""
import bpy, bmesh, sys, math, numpy as np
from mathutils import Vector
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
src, out = sys.argv[sys.argv.index("--")+1:][:2]
ZT = float(sys.argv[sys.argv.index("--")+3]) if len(sys.argv) > sys.argv.index("--")+3 else -0.138
bpy.ops.wm.open_mainfile(filepath=S + src)
face = bpy.data.objects["face"]; neck = bpy.data.objects["neck"]
mw = face.matrix_world
FP = np.array([(mw @ v.co)[:] for v in face.data.vertices])
FP = FP[(FP[:, 2] < -0.055) & (FP[:, 1] < 0.02)]
xs = np.linspace(FP[:, 0].min() + 0.002, FP[:, 0].max() - 0.002, 49)
By = np.zeros(49); Bz = np.zeros(49)
for i, x in enumerate(xs):                         # нижний край оболочки лица: самые низкие точки в полосе по x
    s_ = FP[np.abs(FP[:, 0] - x) < 0.003]
    lo = s_[s_[:, 2] <= np.percentile(s_[:, 2], 4)]
    By[i] = lo[:, 1].mean(); Bz[i] = lo[:, 2].mean()
from scipy.ndimage import gaussian_filter1d
By = gaussian_filter1d(By, 1.2, mode="nearest"); Bz = gaussian_filter1d(Bz, 1.2, mode="nearest")
rim = FP
B = np.stack([xs, By + 0.0008, Bz + 0.0008], 1)          # чуть внутрь оболочки лица, чтобы не было щели
# форма шеи на уровне ZT — по самой сетке шеи
NP = np.array([(neck.matrix_world @ v.co)[:] for v in neck.data.vertices])
ring = NP[np.abs(NP[:, 2] - ZT) < 0.004]
a = np.abs(ring[:, 0]).max(); yf = ring[:, 1].min(); yb = ring[:, 1].max(); y0 = (yf + yb) / 2; b = (yb - yf) / 2
xmax = np.abs(xs).max()
NR = 12; verts = []; uvs = []
ztop, zbot = NP[:, 2].max(), NP[:, 2].min()
for i in range(len(xs)):
    th = math.radians(82) * xs[i] / xmax
    T = np.array([a * 1.01 * math.sin(th), y0 - b * 1.01 * math.cos(th), ZT])
    for r in range(NR):
        t = r / (NR - 1)
        p = B[i] * (1 - t) + T * t
        bulge = math.sin(math.pi * t ** 0.6) ** 0.9 * 0.008 * math.cos(th) ** 0.5       # мягкая выпуклость: вниз и вперёд
        p = p + np.array([0.0, -0.45, -1.0]) * bulge
        verts.append(tuple(p))
        vz = 1 - (p[2] - ztop) / (zbot - ztop)
        uvs.append((th / (2 * math.pi), min(0.86, vz)))
faces = [(i * NR + r, (i + 1) * NR + r, (i + 1) * NR + r + 1, i * NR + r + 1) for i in range(len(xs) - 1) for r in range(NR - 1)]
me = bpy.data.meshes.new("underchin"); me.from_pydata(verts, [], faces); me.update()
uvl = me.uv_layers.new(name="UVMap")
for p in me.polygons:
    p.use_smooth = True
    for li, vi in zip(p.loop_indices, p.vertices): uvl.data[li].uv = uvs[vi]
me.materials.append(neck.data.materials[0])
ob = bpy.data.objects.new("underchin", me); bpy.context.scene.collection.objects.link(ob)
bpy.ops.wm.save_as_mainfile(filepath=S + out); print("underchin ok", len(rim), "rim pts; neck a %.3f front y %.3f" % (a, yf))
