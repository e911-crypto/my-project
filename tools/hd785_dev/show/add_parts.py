"""Второй шаг после add_seen.py: взять детали по списку <копия>_add.txt из полной сцены, упростить тем же допуском, покрасить и дописать в игровую копию:
python3 add_parts.py <show_vNN.blend> <game_lt.blend> <выход.blend> [порог точек = 15]"""
import bpy, os, sys, time, collections
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lite_mesh as LM
from paint_lib import apply as paint, COLL
src, lt, dst = sys.argv[1:4]; th = int(sys.argv[4]) if len(sys.argv) > 4 else 15; t0 = time.time()
Q = {a: b for a, b, c in (l.split("\t") for l in open(os.path.splitext(lt)[0] + "_add.txt").read().split("\n")) if int(c) >= th and not b.startswith("wheel")}      # колёса в игре — отдельные части
bpy.ops.wm.open_mainfile(filepath=lt); bpy.context.preferences.filepaths.save_version = 0; C = bpy.data.collections.new("added")
with bpy.data.libraries.load(src) as (s, d): d.objects = [n for n in s.objects if n in Q]; S = list(d.objects)
print("загружено %d, %.0f с" % (len(S), time.time() - t0), flush=True); L = [o for o in d.objects if o is not None and not o.parent]; assert len(L) == len(Q), (len(L), len(Q))
for o in L: C.objects.link(o)
bpy.context.scene.collection.children.link(C); bpy.context.view_layer.update(); print("привязано %.0f с" % (time.time() - t0), flush=True)
for o in L:
    COLL[o.name] = "exterior"; g = Q[o.name]; c = sum((o.matrix_world @ Vector(k) for k in o.bound_box), Vector()) / 8
    if g[:-1] in ("hub_", "barrel_", "rod_", "st2_"): g = g[:-1] + ("L" if c.x > 0 else "R")                                # сторона — по месту детали, а не по номеру рисунка
    if g.startswith("hub_") and not 1.4 < -c.y < 4.3: g = "chassis"
    o["grp"] = g
paint(bpy, L); print("краска %.0f с" % (time.time() - t0), flush=True); a, b = LM.run(L, 0.0025, 0.02); print("добавлено %d деталей, треугольников %.2f → %.2f млн, %.0f с" % (len(L), a / 1e6, b / 1e6, time.time() - t0)); print(collections.Counter(o["grp"] for o in L))
bpy.data.batch_remove([m for m in bpy.data.meshes if not m.users]); bpy.ops.wm.save_as_mainfile(filepath=dst); print("SAVED %.0f с" % (time.time() - t0))
