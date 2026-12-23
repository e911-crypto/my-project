"""Перенос двигателя в сцене на новую позу (hd785_engine_pose): python3 move_engine.py <вход.blend> <выход.blend> [Y0 Z0 прежние]
Вся коллекция blk сдвигается одной матрицей T_new · T_old⁻¹ (наклон тот же, меняются только Y0, Z0). Выход — новый файл, вход не меняется.
Проверка: сдвиг вершин у каждой детали одинаков; повторный запуск на уже сдвинутой сцене отклоняется по метке сцены engine_pose."""
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
import hd785_engine_pose as EP  # noqa: E402

t0 = time.time(); src, out = sys.argv[1:3]; y0, z0 = (float(q) for q in sys.argv[3:5]) if len(sys.argv) > 4 else (1.829, 3.104)
assert os.path.abspath(src) != os.path.abspath(out), "выход должен быть новым файлом"
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.preferences.filepaths.save_version = 0; sc = bpy.context.scene
assert tuple(round(q, 4) for q in sc.get("engine_pose", (y0, z0))) == (y0, z0), "двигатель уже на позе %s" % (tuple(sc["engine_pose"]),)
old = Matrix.Translation((0.0, -z0, y0)) @ Matrix.Rotation(-EP.ALPHA, 4, "X") @ Matrix.Rotation(math.pi / 2, 4, "Z"); D = EP.matrix() @ old.inverted()
C = bpy.data.collections["blk"]; O = [o for o in C.objects]; S = set(O); bpy.context.view_layer.update()
w = lambda o: o.matrix_world @ (o.data.vertices[0].co if o.type == "MESH" and len(o.data.vertices) else Vector())
a = {o.name: w(o) for o in O}; top = [o for o in O if o.parent not in S]
for o in top: o.matrix_world = D @ o.matrix_world
bpy.context.view_layer.update(); d = [(w(o) - a[o.name]) - D.to_translation() for o in O]; bad = [o.name for o, q in zip(O, d) if q.length > 2e-4]
sc["engine_pose"] = (EP.Y0, EP.Z0); t = D.to_translation()
print("деталей %d (верхних %d); сдвиг x %.4f y %.4f z %.4f м; отклонились %d %s" % (len(O), len(top), t.x, t.z, -t.y, len(bad), bad[:5]))
assert not bad
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out)); print("SAVED %.0f с" % (time.time() - t0))
