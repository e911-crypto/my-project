"""Подбородок: не острый, а округлый — плавное расширение нижней части лица (только сетка face)."""
import bpy, sys, numpy as np
from mathutils import Vector
from scipy.interpolate import PchipInterpolator
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
src, out = sys.argv[sys.argv.index("--")+1:][:2]
bpy.ops.wm.open_mainfile(filepath=S + src)
face = bpy.data.objects["face"]; me = face.data; mw = face.matrix_world; mi = mw.inverted()
# прибавка ширины по высоте (z): 0 у уровня губ, максимум у низа подбородка
zs = np.array([-0.110, -0.1045, -0.100, -0.090, -0.080, -0.070, -0.062, 0.2])
sv = np.array([0.42, 0.42, 0.42, 0.28, 0.14, 0.05, 0.0, 0.0])
f = PchipInterpolator(zs, sv)
AX = -0.002                                            # ось лица в зоне рта/подбородка
n = 0
for v in me.vertices:
    p = mw @ v.co
    s = float(f(p.z))
    if s <= 1e-5: continue
    p.x = AX + (p.x - AX) * (1 + s)
    # низ подбородка — округлой дугой: центр опускается, к краям — нет
    dn = 0.007 * min(1.0, max(0.0, (-0.080 - p.z) / 0.022)) * max(0.0, np.cos(min(abs(p.x - AX) / 0.050, 1.0) * np.pi / 2))
    p.z -= dn
    v.co = mi @ p; n += 1
me.update(); print("chin verts moved:", n)
bpy.ops.wm.save_as_mainfile(filepath=S + out)
