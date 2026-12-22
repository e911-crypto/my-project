import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
import sys; P=sys.argv[1]   # eng.blend
with bpy.data.libraries.load(P,link=False) as (a,b):
    b.objects=[n for n in a.objects if 'B0000-015002' in n]
    print(len(b.objects), a.collections[:10])
c=bpy.data.collections.new('blk'); bpy.context.scene.collection.children.link(c)
for o in b.objects: c.objects.link(o)
bpy.ops.wm.save_as_mainfile(filepath='test_eng.blend')
