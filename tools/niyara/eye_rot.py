"""Взгляд как на фото: глазные яблоки (склера, радужка, зрачок) поворачиваются вокруг своих центров на заданные углы.
python eye_rot.py -- in.blend out.blend   env: RUP, RIN (её правый: вверх, к внешнему уголку — градусы), LUP, LIN (её левый)"""
import bpy, sys, os, math, numpy as np
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False); o = bpy.data.objects.get("body_hunter") or bpy.data.objects["cm_reom"]; me = o.data
mi = {i for i, m in enumerate(me.materials) if m and m.name.split(".")[0] in ("ny_sclera", "ny_iris", "ny_pupil")}
vs = set()
for p in me.polygons:
    if p.material_index in mi: vs |= set(p.vertices)
vs = np.array(sorted(vs)); C = np.array([me.vertices[i].co[:] for i in vs])
for sd, sg, up_, out_ in (("правый", -1, E("RUP", 0), E("RIN", 0)), ("левый", 1, E("LUP", 0), E("LIN", 0))):
    m = sg * C[:, 0] > 0; P = C[m]
    A = np.c_[2 * P, np.ones(len(P))]; b = (P ** 2).sum(1); x, *_ = np.linalg.lstsq(A, b, rcond=None); c = x[:3]; r = math.sqrt(x[3] + c @ c)
    # вверх: поворот вокруг оси X (передняя точка −Y идёт к +Z): угол отрицательный; к внешнему уголку: вокруг Z
    R = Matrix.Rotation(math.radians(-up_), 3, 'X') @ Matrix.Rotation(math.radians(sg * out_), 3, 'Z')
    Rn = np.array(R); P2 = (P - c) @ Rn.T + c; C[m] = P2
    print("глаз %s: центр %s, радиус %.1f мм, поворот вверх %.1f°, наружу %.1f°" % (sd, np.round(c, 4), r * 1e3, up_, out_))
for k, i in enumerate(vs): me.vertices[int(i)].co = C[k]
me.update(); bpy.ops.wm.save_as_mainfile(filepath=a[1])
