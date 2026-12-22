"""Собрать в один файл: comb.py <out> файл[:коллекция,коллекция][/regex] …"""
import bpy,sys,re
bpy.ops.wm.read_factory_settings(use_empty=True)
for a in sys.argv[2:]:
    a,_,rx=a.partition('/%'); f,_,c=a.partition(':'); c=set(c.split(',')) if c else None
    with bpy.data.libraries.load(f) as (src,dst): dst.collections=[k for k in src.collections if not c or k in c]
    n=0
    for k in dst.collections:
        bpy.context.scene.collection.children.link(k)
        for o in list(k.objects):
            if rx and not re.search(rx,o.name): bpy.data.objects.remove(o,do_unlink=True)
            else: n+=1
    bpy.context.view_layer.update(); print(f.split('/')[-1],[k.name for k in dst.collections],n,flush=True)
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[1])
