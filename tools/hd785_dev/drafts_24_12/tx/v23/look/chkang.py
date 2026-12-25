import bpy,os
from mathutils.bvhtree import BVHTree
R=os.environ['R']; T={}
for f,rx in ((R+'/v23/cut.blend',('frame_weldment','harness_tray@')),(R+'/fig230/all.blend',('harness_angle','bolt'))):
    with bpy.data.libraries.load(f) as (s,d): d.objects=[n for n in s.objects if n.startswith(rx) and (f.endswith('all.blend') or 'bolt' not in n)]
    for o in d.objects: bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    for o in d.objects: M=o.matrix_world; T[o.name]=BVHTree.FromPolygons([M@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
a=[n for n in T if 'harness_angle' in n][0]
for n in T:
    if n!=a: k=len(T[a].overlap(T[n])); k and print(a,'×',n,k)
print('проверено',len(T))
