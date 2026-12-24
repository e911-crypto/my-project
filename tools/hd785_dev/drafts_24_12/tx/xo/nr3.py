import bpy,os,re,bmesh
R=os.environ["R"]
bpy.ops.wm.open_mainfile(filepath=R+"/tx/xo/xo3.blend")
with bpy.data.libraries.load(R+"/tx/xo/xn.blend") as (a,b): b.collections=["near"]
near=b.collections[0]; old=[o for o in near.objects if re.search(r"@H3410-03600[13]",o.name)]
for o in old:
    if "steer_cyl@" in o.name:
        q=bmesh.new(); q.from_mesh(o.data); print("БЫЛО",o.name[:50],"незамкнутых",sum(not e.is_manifold for e in q.edges))
print("убрано старых",len(old)); bpy.data.batch_remove(old); bpy.context.scene.collection.children.link(near); print("соседей",len(near.objects))
for o in bpy.data.objects:
    if "steer_cyl@" in o.name:
        q=bmesh.new(); q.from_mesh(o.data); M=o.matrix_world.inverted()
        P=[ (e.verts[0].co+e.verts[1].co)/2 for e in q.edges if not e.is_manifold]
        import collections
        print("МЕСТА",o.name[:46],collections.Counter((round(p.x,2),round(p.y,2),round(p.z,2)) for p in P).most_common(8))
bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/xo/xn3.blend",compress=True)
