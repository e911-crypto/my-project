"""Правая палуба L3100-086001…008 и задние опоры J3210-009001 — прямо в сцену собранного самосвала, одной пересборкой
вместе с передними опорами J3220 (у опоры R.H. добавлены площадки под болты палубы).
  python3 add_deck.py <show.blend>
1) рама (frame_weldment): патчи передних опор v1 / v2 (если ещё не стоят) и v3 — резьба М24 / М18 во фланцах верхней поперечины
   под болты задних опор (hd785_deck.patch_frame_v3), отметка fr["deck_v3"];
2) коллекция front_support пересобирается (hd785_front_support.build_front_supports);
3) коллекция deck: задние опоры с вязкими опорами кабины, платформы, воздухоочистители, поручни, бортики, брызговик, крышки, крепёж;
4) сцена сохраняется; части assets_src/hd785_scene: рама (part_18 / 19), part_29_front_support, part_30_deck."""
import bpy, sys, os
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "..", "blender")); sys.path.insert(0, os.path.join(here, "..", "engine"))
src = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.preferences.filepaths.save_version = 0
from mlib import std_mats
import hd785_front_support as FS
import hd785_deck as DK
C = bpy.data.collections["chassis"]
fr = [o for o in C.objects if o.name.startswith("frame_weldment")][0]
if not fr.get("front_support"):
    v0, v1, nd = FS.patch_frame(fr)
    print("FRAME v1: объём %.4f -> %.4f, оболочек просверлено %d" % (v0, v1, nd))
    assert 0.0 < v1 - v0 < 0.012
    fr["front_support"] = 1; fr["front_support_v2"] = 1
if not fr.get("front_support_v2"):
    v0, v1, nc, nd, nb = FS.patch_frame_v2(fr)
    print("FRAME v2 (верх стоек 3,02): объём %.4f -> %.4f, обрезано %d, удалено плит %d, незамкнутых рёбер %d" % (v0, v1, nc, nd, nb))
    assert nc == 6 and nd == 2 and nb == 0, "обрезка стоек прошла не так, как ожидалось"
    fr["front_support_v2"] = 1
if not fr.get("deck_v3"):
    v0, v1, nr, nb = DK.patch_frame_v3(fr)
    print("FRAME v3 (резьба во фланцах поперечины): объём %.4f -> %.4f, заменено фланцев %d, незамкнутых рёбер %d" % (v0, v1, nr, nb))
    assert nr == 2 and nb == 0 and 0.0 < v1 - v0 < 0.001, "замена фланцев прошла не так, как ожидалось"
    fr["deck_v3"] = 1


def rebuild(name, fn):
    old = bpy.data.collections.get(name)
    if old:
        for o in list(old.objects):
            me = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if me and me.users == 0: bpy.data.meshes.remove(me)
        bpy.data.collections.remove(old)
    K = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(K)
    objs = fn(K, M)
    for o in objs:
        o["coll"] = name; o["hide"] = False
    print("ADD", name, len(objs))
    return objs


M = std_mats()
fs_objs = rebuild("front_support", FS.build_front_supports)
dk_objs = rebuild("deck", DK.build_deck)
bpy.ops.wm.save_as_mainfile(filepath=src); print("SAVED", src)
outdir = os.path.join(here, "..", "..", "..", "assets_src", "hd785_scene")
L = sorted([o for o in C.objects if o.type == 'MESH' and not o.name.startswith(("fueltank", "hydtank"))], key=lambda o: o.name)
h = len(L) // 2
for k, part in ((18, L[:h]), (19, L[h:])):
    p = os.path.join(outdir, "part_%d_chassis.blend" % k); bpy.data.libraries.write(p, set(part), compress=True); print("PART", k, len(part))
for k, nm, objs in ((29, "front_support", fs_objs), (30, "deck", dk_objs)):
    p = os.path.join(outdir, "part_%d_%s.blend" % (k, nm)); bpy.data.libraries.write(p, set(objs), compress=True); print("PART", k, len(objs))
print("DONE")
