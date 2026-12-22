"""export_wip.py <сборка.blend> <куда.blend> — копия только с сетками рамы (без сцены по умолчанию и лишних данных), сжатая"""
import bpy, os, sys
src, dst = map(os.path.abspath, sys.argv[1:3]); bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(src) as (a, b): b.objects = [n for n in a.objects]
c = bpy.data.collections.new("frame"); bpy.context.scene.collection.children.link(c)
for o in b.objects:
    if o is not None and o.type == "MESH": c.objects.link(o)
bpy.context.view_layer.update(); os.makedirs(os.path.dirname(dst), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True)
n = len(c.objects); w = [o for o in c.objects if "@" not in o.name]
print("деталей %d, рама: %s, вершин %d; файл %.1f МБ" % (n, [o.name for o in w], sum(len(o.data.vertices) for o in w), os.path.getsize(dst) / 1e6))
