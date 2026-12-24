import bpy,os,bmesh
R=os.environ["R"]
for f in (R+"/tx/fx/dk.blend",R+"/tx/fx/cw.blend"):
    with bpy.data.libraries.load(f) as (a,b): b.objects=[n for n in a.objects if n.startswith("guard@561-84-8B320")]
    for o in b.objects:
        m=bmesh.new(); m.from_mesh(o.data); print("ИТОГ",os.path.basename(f),"не-многообразных",sum(not e.is_manifold for e in m.edges),"граничных",sum(e.is_boundary for e in m.edges),"граней",len(m.faces))
