"""Поставить топливный бак и гидробак (tools/blender/hd785_tanks.py) в собранную сцену показа.

  python3 add_tanks.py <show.blend>

Правка сцены без пересборки шасси: старые объекты баков удаляются, новые строятся в коллекцию chassis, в стенках лонжеронов
сверлятся отверстия под сквозные болты кронштейнов (HTK.FRAME_HOLES), сцена сохраняется; в assets_src/hd785_scene/ пишется
part_28_tanks.blend и заново сохраняется та часть, где лежит рама (frame_weldment) — с отверстиями.
"""
import bpy, sys, os, glob
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "..", "blender")); sys.path.insert(0, os.path.join(here, "..", "engine"))
src = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src)
bpy.context.preferences.filepaths.save_version = 0
from mlib import std_mats
import hd785_tanks as HTK
import hd785_frame as HF
C = bpy.data.collections["chassis"]
old = [o for o in bpy.data.objects if o.name.startswith(("fueltank", "hydtank"))]
for o in old: bpy.data.objects.remove(o, do_unlink=True)
before = set(o.name for o in C.objects)
HTK.build_tanks(C, std_mats())
new = [o for o in C.objects if o.name not in before]
for o in new: o["coll"] = "chassis"; o["hide"] = False
print("TANKS removed %d, built %d, frame holes %d" % (len(old), len(new), len(HTK.FRAME_HOLES)))
fr = [o for o in C.objects if o.name.startswith("frame_weldment")]
assert len(fr) == 1, [o.name for o in fr]
if not fr[0].get("tank_holes"):
    v0 = len(fr[0].data.vertices); HF._drill(fr[0], HTK.FRAME_HOLES); fr[0]["tank_holes"] = len(HTK.FRAME_HOLES)
    print("FRAME drilled: vertices %d -> %d" % (v0, len(fr[0].data.vertices)))
bpy.ops.wm.save_as_mainfile(filepath=src); print("SAVED", src)
outdir = os.path.join(here, "..", "..", "..", "assets_src", "hd785_scene")
bpy.data.libraries.write(os.path.join(outdir, "part_28_tanks.blend"), set(new), compress=True)
for p in sorted(glob.glob(os.path.join(outdir, "part_*chassis.blend"))):
    with bpy.data.libraries.load(p, link=False) as (s_, d_):
        names = list(s_.objects)
    if fr[0].name in names:
        objs = set(bpy.data.objects[n] for n in names if n in bpy.data.objects)
        bpy.data.libraries.write(p, objs, compress=True); print("PART rewritten", os.path.basename(p), len(objs), "of", len(names))
print("DONE")
