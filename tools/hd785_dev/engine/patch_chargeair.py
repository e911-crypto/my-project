"""Правка готовой сборки двигателя без пересборки (22.12.2026): трубы наддува A1310-002002 и выход патрубков 6219-11-6410 Ø103.

  python3 patch_chargeair.py <eng.blend>        — файл перезаписывается

1) детали впуска A1310-002001 и детали A1310-002002, которые строит hd785_intake (кроме of_ — их строит фильтр масла), удаляются и
   строятся заново hd785_intake.build_intake (выход патрубка Ø103, ось +12 мм);
2) трубы 1 / 2 (6215-11-9350 / 9360) с соединителями 4, кольцами 5 и пробками 3 строятся hd785_chargeair.build_engine_side в осях
   машины, сверлятся и переводятся в оси двигателя матрицей T⁻¹ (T — как в replace_engine.py);
3) печатаются торцы выходов патрубков в осях машины (для сверки с hd785_chargeair.O_INT) и масса блока.
"""
import math
import os
import re
import sys

os.environ["NORENDER"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix  # noqa: E402

eng = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=eng); bpy.context.preferences.filepaths.save_version = 0
import mlib  # noqa: E402
for m in bpy.data.materials:
    mlib._MATS[m.name] = m
M = mlib.std_mats()
c = bpy.data.collections["blk"]
fig = lambda o: re.sub(r"\.\d{3}$", "", o.name).split("@")[2] if o.name.count("@") >= 2 else ""
old = [o for o in c.objects if fig(o) == "A1310-002001" or (fig(o) == "A1310-002002" and not o.name.startswith("of_"))]
print("REMOVE", len(old))
for o in old:
    bpy.data.objects.remove(o, do_unlink=True)
import hd785_intake as HI  # noqa: E402
import hd785_radiator as R  # noqa: E402
import hd785_chargeair as CA  # noqa: E402
n0 = len(c.objects)
HI.build_intake(c, M)
print("INTAKE built", len(c.objects) - n0)
R.HOLES.clear()
objs = CA.build_engine_side(c, M)
R.drill_all(objs)
import hd785_engine_pose as EP  # noqa: E402
T = EP.matrix(); Ti = T.inverted()                                    # 22.12.2026: место двигателя — hd785_engine_pose
for o in objs:
    o.data.transform(Ti); o.matrix_world = Matrix.Identity(4)
print("CHARGE AIR engine side", len(objs), "кг %.1f" % sum(o.get("mass", 0.0) for o in objs))
for o in c.objects:
    if o.name.startswith("intake_connector"):
        V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
        W = V @ np.array(T)[:3, :3].T + np.array(T)[:3, 3]
        mx, my, mz = W[:, 0], W[:, 2], -W[:, 1]
        e = mz.max(); sel = mz > e - 0.002
        print("ТОРЕЦ", o.name, "x %.4f y %.4f z %.4f r %.4f" % (mx[sel].mean(), 0.5 * (my[sel].min() + my[sel].max()), e, 0.5 * (my[sel].max() - my[sel].min())))
blk = next(o for o in c.objects if o.name.startswith("cylinder_block"))
print("BLOCK mass", round(blk["mass"], 1), "PARTS", len(c.objects))
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)
bpy.ops.wm.save_as_mainfile(filepath=eng); print("SAVED", eng)
