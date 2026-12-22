"""Свести отдельно собранные узлы электрики в один файл: pack_wip.py <папка со стендами *.blend> → assets_src/hd785_scene/wip/electric.blend (сжатый, коллекция на узел)."""
import os
import sys

import bpy

R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")); S = sys.argv[1]
U = (("bb", "el_battery_box"), ("am", "el_alternator"), ("st", "el_starters"), ("dc", "el_disconnect"), ("ec", "el_ecu"), ("eh", "el_engine_harness"), ("hh", "el_machine_harness"))
bpy.ops.wm.read_factory_settings(use_empty=True)
for f, c in U:
    with bpy.data.libraries.load(os.path.join(S, f + ".blend")) as (a, b):
        b.objects = list(a.objects)
    C = bpy.data.collections.new(c); bpy.context.scene.collection.children.link(C); n = v = 0; m = 0.0
    for o in b.objects:
        if o and o.type == "MESH":
            C.objects.link(o); n += 1; v += len(o.data.vertices); m += o.get("mass", 0)
    print(c, "деталей", n, "вершин", v, "масса %.1f кг" % m)
bpy.ops.outliner.orphans_purge(do_recursive=True)
os.makedirs(os.path.join(R, "assets_src/hd785_scene/wip"), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(R, "assets_src/hd785_scene/wip/electric.blend"), compress=True)
