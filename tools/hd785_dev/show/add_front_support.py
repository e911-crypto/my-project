"""Передние опоры J3220 — прямо в сцену собранного самосвала (без отдельного стенда).
  python3 add_front_support.py <show.blend>
1) сварная рама (frame_weldment): отверстия под болты опор в полках и блоках голов стоек площадки (каждая оболочка отдельно) и
   верхние плиты стоек (hd785_front_support.patch_frame) — один раз, отметка fr["front_support"];
2) коллекция front_support: опоры L.H. / R.H. с фарами, крышками, жгутами, болтами к раме и две передние вязкие опоры кабины
   (прежняя коллекция, если была, удаляется целиком);
3) сцена сохраняется; части assets_src/hd785_scene: рама (part_18 / 19) и part_29_front_support."""
import bpy, sys, os, bmesh
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "..", "blender")); sys.path.insert(0, os.path.join(here, "..", "engine"))
src = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.preferences.filepaths.save_version = 0
from mlib import std_mats
import hd785_front_support as FS
C = bpy.data.collections["chassis"]
fr = [o for o in C.objects if o.name.startswith("frame_weldment")][0]
if not fr.get("front_support"):
    v0, v1, nd = FS.patch_frame(fr)
    print("FRAME volume %.4f -> %.4f, оболочек просверлено %d" % (v0, v1, nd))
    assert 0.0 < v1 - v0 < 0.012, "объём рамы изменился не так, как ожидалось (плиты стоек ≈ +0,009 м³, отверстия −0,0003)"
    fr["front_support"] = 1
    fr["front_support_v2"] = 1                       # новая рама из части сразу с верхом стоек 3,02 (hd785_frame.POST_TOP)
if not fr.get("front_support_v2"):
    v0, v1, nc, nd, nb = FS.patch_frame_v2(fr)
    print("FRAME v2 (верх стоек 3,02): объём %.4f -> %.4f, обрезано оболочек %d, удалено плит %d, незамкнутых рёбер %d" % (v0, v1, nc, nd, nb))
    assert nc == 6 and nd == 2 and nb == 0, "обрезка стоек прошла не так, как ожидалось"
    fr["front_support_v2"] = 1
old = bpy.data.collections.get("front_support")
if old:
    for o in list(old.objects):
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
    bpy.data.collections.remove(old)
FC = bpy.data.collections.new("front_support"); bpy.context.scene.collection.children.link(FC)
M = std_mats()
objs = FS.build_front_supports(FC, M)
for o in objs:
    o["coll"] = "front_support"; o["hide"] = False
print("ADD", len(objs))
bpy.ops.wm.save_as_mainfile(filepath=src); print("SAVED", src)
outdir = os.path.join(here, "..", "..", "..", "assets_src", "hd785_scene")
L = sorted([o for o in C.objects if o.type == 'MESH' and not o.name.startswith(("fueltank", "hydtank"))], key=lambda o: o.name)
h = len(L) // 2
for k, part in ((18, L[:h]), (19, L[h:])):
    p = os.path.join(outdir, "part_%d_chassis.blend" % k); bpy.data.libraries.write(p, set(part), compress=True); print("PART", k, len(part))
p = os.path.join(outdir, "part_29_front_support.blend"); bpy.data.libraries.write(p, set(objs), compress=True); print("PART 29", len(objs))
print("DONE")
