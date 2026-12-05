import bpy, numpy as np
from mathutils import Vector
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + "figure_head_fix.blend")
face = bpy.data.objects["face"]; me = face.data; mw = face.matrix_world; mi = mw.inverted()
def sm(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
C = np.array([-0.0031, -0.1153, -0.033])       # центр кончика (измерено)
RX, RY, RZ = 0.0085, 0.0120, 0.0105              # полуоси зоны правки: только кончик
SHIFT = 0.0031                                   # кончик -> ось x=0 (середина между глазами)
NARROW = 0.10                                    # сужение кончика
moved = 0; maxd = 0.0; far = 0.0
for v in me.vertices:
    p = np.array((mw @ v.co)[:])
    d = np.sqrt(((p[0] - C[0]) / RX) ** 2 + ((p[1] - C[1]) / RY) ** 2 + ((p[2] - C[2]) / RZ) ** 2)
    w = 1.0 - sm(d)
    if w <= 0: continue
    q = p.copy()
    q[0] += SHIFT * w
    q[0] = q[0] * (1.0 - NARROW * w)
    v.co = mi @ Vector(q); moved += 1
    maxd = max(maxd, float(np.linalg.norm(q - p)))
me.update()
print("moved", moved, "max displacement mm", round(maxd * 1000, 2))
bpy.ops.wm.save_as_mainfile(filepath=S + "figure_head_tip.blend")
