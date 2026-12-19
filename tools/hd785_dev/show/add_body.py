"""Поставить кузов в собранную сцену показа: python3 add_body.py <show.blend> <body.blend>
Объекты коллекции body в сцене заменяются объектами из body.blend (кузов строит tools/blender/hd785_body_build.py: build_body)."""
import bpy, sys
src, unit = sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.preferences.filepaths.save_version = 0
C = bpy.data.collections.get("body")
if C is None:
    C = bpy.data.collections.new("body"); bpy.context.scene.collection.children.link(C)
old = list(C.objects); print("REMOVE", len(old))
for o in old:
    me = o.data; bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0: bpy.data.meshes.remove(me)
with bpy.data.libraries.load(unit, link=False) as (s_, d_):
    d_.objects = list(s_.objects)
n = 0
for o in d_.objects:
    if o is None or o.type != 'MESH': continue
    C.objects.link(o); o["coll"] = "body"; o["hide"] = False; n += 1
print("ADD", n)
bpy.ops.wm.save_as_mainfile(filepath=src); print("SAVED", src)
