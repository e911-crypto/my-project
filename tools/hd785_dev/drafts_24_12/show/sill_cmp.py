import bpy, sys
from collections import Counter
for p in sys.argv[1:]:
    with bpy.data.libraries.load(p) as (a, b):
        nm = [n for n in a.objects if any(k in n for k in ('sill', 'lock_lug', 'body_rib', 'tail', 'nose'))]
        cl = list(a.collections); b.objects = list(nm)
    bpy.context.view_layer.update()
    print('==', p.split('/')[-1], 'объектов по имени', len(nm), Counter(n.split('@')[0].split('.')[0] for n in nm).most_common(12))
    for o in b.objects:
        if o is None or o.type != 'MESH' or 'sill' not in o.name: continue
        M = o.matrix_basis; c = [M @ v.co for v in o.data.vertices]
        if not c: continue
        print('  ', o.name[:46].ljust(46), len(c), 'x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f' % (min(q.x for q in c), max(q.x for q in c), min(q.z for q in c), max(q.z for q in c), min(-q.y for q in c), max(-q.y for q in c)))
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
