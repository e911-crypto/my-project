"""Насос автосмазки L3100-086009…011 (Lincoln FlowMaster 24 В) — прямо в сцену собранного самосвала, одной пересборкой.
  python3 add_greasepump.py <show.blend>
1) коллекция deck пересобирается (hd785_deck.build_deck): приварные гайки М10 под верхним листом платформ под болты бака,
   проставки хомутов и кронштейн 12 жгута (hd785_greasepump.platform_nuts);
2) коллекция greasepump: бак, крышка, насос 561-95-8A530, клапаны, шланги, кронштейн реле и манометра, жгут, крепёж,
   проставки и хомуты на платформе (hd785_greasepump.build_greasepump);
3) сцена сохраняется; части assets_src/hd785_scene: part_30_deck, part_31_greasepump."""
import bpy, sys, os
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "..", "blender")); sys.path.insert(0, os.path.join(here, "..", "engine"))
src = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.preferences.filepaths.save_version = 0
from mlib import std_mats
import hd785_deck as DK
import hd785_greasepump as GP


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
dk_objs = rebuild("deck", DK.build_deck)
gp_objs = rebuild("greasepump", GP.build_greasepump)
assert len(gp_objs) == 259, "насос: деталей %d, по каталогу 259" % len(gp_objs)
bpy.ops.wm.save_as_mainfile(filepath=src); print("SAVED", src)
outdir = os.path.join(here, "..", "..", "..", "assets_src", "hd785_scene")
for k, nm, objs in ((30, "deck", dk_objs), (31, "greasepump", gp_objs)):
    p = os.path.join(outdir, "part_%d_%s.blend" % (k, nm)); bpy.data.libraries.write(p, set(objs), compress=True); print("PART", k, len(objs))
print("DONE")
