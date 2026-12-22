"""Салон для подбора позы: готовый cab_interior.blend + оболочка cab_shell.blend в одном файле (коллекции cab_int и cab).
python cabin_prep.py <cab_interior.blend> <cab_shell.blend> <выход.blend> [reseat]
reseat — кресло пересобрать из модуля tools/blender/hd785_cabin_seats.py (если в готовом салоне ещё прежнее кресло).
Файлы салона не изменяются."""
import bpy, sys

src, shell, out = sys.argv[1:4]
bpy.ops.wm.open_mainfile(filepath=src)
if 'reseat' in sys.argv[4:]:
    import hd785_cabin_base as B, hd785_cabin_seats as SEA
    bpy.data.batch_remove([o for o in bpy.data.objects if o.get('cab_part') == 'seats'])
    C = bpy.data.collections['cab_int']; M = {}; B.mats(M); n = 0
    for o in SEA.build(C, M):
        o['cab_part'] = 'seats'; n += 1
    print('кресло пересобрано, деталей', n)
with bpy.data.libraries.load(shell, link=False) as (a, b):
    b.collections = ['cab']
bpy.context.scene.collection.children.link(b.collections[0]); bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('объектов', len(bpy.data.objects), out)
