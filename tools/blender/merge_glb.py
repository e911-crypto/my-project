"""Перевод уже собранных glb в быстрый формат: одна сетка по материалам + <имя>.glb.parts.json.
   python tools/blender/merge_glb.py -- file1.glb file2.glb ..."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *
files = sys.argv[sys.argv.index('--') + 1:]
for f in files:
    if os.path.exists(f + ".parts.json"): print("skip", f); continue
    reset()
    bpy.ops.import_scene.gltf(filepath=f)
    coll = bpy.data.collections.new("imp"); bpy.context.scene.collection.children.link(coll)
    for o in list(bpy.context.scene.objects):
        if o.type == 'MESH':
            for c in o.users_collection: c.objects.unlink(o)
            coll.objects.link(o)
    export_glb(coll, f)
    print("OK", f, len(coll.objects))
