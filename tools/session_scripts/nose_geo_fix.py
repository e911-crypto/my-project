import bpy, numpy as np, math
from mathutils import Vector
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + "figure_head_fix.blend")
face = bpy.data.objects["face"]; me = face.data
mw = face.matrix_world
def sm(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
SHIFT = 0.0032          # ось носа -> середина между глазами
TIP_C = np.array([0.0, -0.1153, -0.033])   # центр кончика (x после сдвига ~0)
NARROW = 0.20           # сужение кончика по ширине
SHARP = 0.0022          # кончик чуть вперёд и вверх (убирает «картошку»)
n = 0
for v in me.vertices:
    p = np.array((mw @ v.co)[:])
    # зона носа: по x ±0.030, по z от -0.064 до -0.004, только передняя часть лица
    wx = 1.0 - sm((abs(p[0] + 0.0) - 0.014) / 0.016)               # полный вес в |x|<0.014, затухание до 0.030
    wz = sm((p[2] + 0.064) / 0.016) * (1.0 - sm((p[2] + 0.012) / 0.012))
    wy = sm((p[1] + 0.088) / -0.012) if False else sm((-0.086 - p[1]) / 0.010)   # только выступающая часть (y < -0.086)
    w = wx * wz * wy
    if w <= 0: continue
    q = p.copy()
    q[0] += SHIFT * w                                              # центрирование
    # кончик: локальное сужение и «заострение»
    d = np.linalg.norm((p - TIP_C) * np.array([1.0, 0.7, 1.0]))
    wt = 1.0 - sm(d / 0.016)
    if wt > 0:
        q[0] = (q[0] - 0.0) * (1.0 - NARROW * wt)                  # сужение к оси x=0
        q[1] -= SHARP * wt                                         # чуть вперёд
        q[2] += 0.0012 * wt                                        # чуть вверх
    v.co = mw.inverted() @ Vector(q)
    n += 1
me.update()
print("moved", n)
bpy.ops.wm.save_as_mainfile(filepath=S + "figure_head_nose.blend")
