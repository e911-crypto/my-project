import bpy,bmesh,sys
from collections import Counter
for f in sys.argv[1:]:
    bpy.ops.wm.open_mainfile(filepath=f)
    for o in bpy.data.objects:
        if o.type=='MESH' and (o.name.startswith(('body_struct','tail_pad'))):
            bm=bmesh.new(); bm.from_mesh(o.data); c=Counter(len(e.link_faces) for e in bm.edges); print('ОЕ',f[-20:],o.name[:20],dict(c)); 
            B=[e for e in bm.edges if len(e.link_faces)!=2][:6]
            for e in B: print('ОЕ   ',len(e.link_faces),[tuple(round(v,3) for v in (o.matrix_world@q.co)) for q in e.verts])
