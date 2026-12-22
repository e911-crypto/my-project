"""Задняя группа под раму v3 (22.12.2026): кузов, цилиндры подъёма, цилиндры задней подвески, картер моста с вилками и нижними штангами.
python3 rear_v3.py <out.blend> [body,hoist,susp,axle] — собирает узлы в отдельный файл (места машинные, метка coll как в сцене)."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender")); os.environ.setdefault("BODY_NOAO", "1")
import bpy
from mathutils import Matrix
import mlib
from mlib import B
out = sys.argv[1]; what = (sys.argv[2] if len(sys.argv) > 2 else "body,hoist,susp,axle").split(","); t = time.time()
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
M = mlib.std_mats()


def coll(n):
    c = bpy.data.collections.get(n) or bpy.data.collections.new(n)
    if n not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    return c


def done(n, c, lab):
    bpy.context.view_layer.update(); k = [o for o in c.objects if o.type == "MESH"]
    for o in k: o["coll"] = lab
    print("%s: %d деталей, %.0f кг, %.0f с" % (n, len(k), sum(float(o.get("mass", 0.0)) for o in k), time.time() - t), flush=True)


if "body" in what:
    import hd785_body_build as BB
    c = coll("body"); BB.build_body(c, M); done("кузов", c, "body")
    import hd785_body_mounts as BM
    c = coll("body_mounts"); BM.build_front(c, M); done("передние опоры кузова (на раме)", c, "chassis")
if "hoist" in what:
    import hd785_hoist as HH
    c = coll("hoist"); HH.build_hoist(c, M); done("цилиндры подъёма", c, "chassis")
if "susp" in what:
    import hd785_susp_rear as SR
    c = coll("susp_rear"); SR.build_rear(c, M); done("цилиндры задней подвески", c, "chassis")
if "axle" in what:
    import hd785_rear_axle as RA
    c = coll("rear_axle"); RA.build_rear_axle(c, M)
    for o in list(c.objects):
        if o.type == "MESH": o.matrix_world = Matrix.Translation(B(0, 1.345, -2.10)) @ o.matrix_world
    done("задний мост", c, "chassis")
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out)); print("SAVED", out)
