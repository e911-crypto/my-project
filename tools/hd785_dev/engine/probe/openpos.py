import bpy,sys,re,bmesh
f,rx=sys.argv[1:3]
with bpy.data.libraries.load(f,link=False) as (a,b): b.objects=[n for n in a.objects if re.search(rx,n)]
for o in b.objects:
    bm=bmesh.new(); bm.from_mesh(o.data); E=[e for e in bm.edges if len(e.link_faces)!=2]
    for e in E[:12]: print(o.name[:30],len(e.link_faces),[tuple(round(c*1e3,2) for c in (o.matrix_world@v.co)) for v in e.verts])
