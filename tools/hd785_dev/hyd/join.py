import bpy,sys,re,bmesh
# join.py neigh.blend unit.blend COLL out.blend [skip neigh regex] : узел + соседи + лонжерон рамы v3 (по hd785_frame_dims) в одном файле
a=sys.argv; bpy.ops.wm.open_mainfile(filepath=a[1]); sk=re.compile(a[5]) if len(a)>5 else None
S=bpy.context.scene.collection; N=bpy.data.collections.new('NB'); S.children.link(N)
for o in list(bpy.data.objects):
    if sk and sk.search(o.name): bpy.data.objects.remove(o); continue
    for c in list(o.users_collection): c.objects.unlink(o)
    N.objects.link(o)
with bpy.data.libraries.load(a[2]) as (s,d): d.collections=[a[3]]
S.children.link(d.collections[0])
import hd785_frame_dims as D
bm=bmesh.new(); R=[]
for z in (-1.4,-0.75,0,0.5,1.0,1.5,1.79):
    R.append([bm.verts.new((x,-z,y)) for x,y in ((D.RAIL_R_XI,D.rail_bot(z)),(D.RAIL_R_XO,D.rail_bot(z)),(D.RAIL_R_XO,D.rail_top(z)),(D.RAIL_R_XI,D.rail_top(z)))])
for p,q in zip(R[:-1],R[1:]):
    for i in range(4): bm.faces.new((p[i],p[(i+1)%4],q[(i+1)%4],q[i]))
bm.faces.new(R[0][::-1]); bm.faces.new(R[-1]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
me=bpy.data.meshes.new('rail_v3_L'); bm.to_mesh(me); o=bpy.data.objects.new('rail_v3_L',me); N.objects.link(o)
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=a[4],compress=False); print('NB',len(N.objects),'U',len(d.collections[0].objects))
