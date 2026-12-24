import bpy,os,bmesh
from collections import Counter
from mathutils import Vector
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/fx/cw.blend"); g=[o for o in bpy.data.objects if o.name.startswith("guard@561-84-8B320")][0]
b=bmesh.new(); b.from_mesh(g.data); E=[e for e in b.edges if not e.is_manifold]
print(Counter(len(e.link_faces) for e in E)); 
for e in E[::9]: p=(e.verts[0].co+e.verts[1].co)/2; print("ребро %.4f %.4f %.4f"%(p.x,p.z,-p.y),len(e.link_faces),round(e.calc_length()*1e3,2))
with bpy.data.libraries.load(R+"/show/show_v16.blend") as (a,d): d.collections=["cowl"]
bpy.context.scene.collection.children.link(d.collections[0]); bpy.context.view_layer.update()
for o in d.collections[0].all_objects:
    if o.name.startswith(("bolt@01010-81230","bolt@01010-81025","nut_snap","washer@01602-20720")):
        P=[o.matrix_world@v.co for v in o.data.vertices]; r=[(min(p[i] for p in P),max(p[i] for p in P)) for i in range(3)]
        print(o.name[:44],"x %.3f…%.3f y %.3f…%.3f z %.4f…%.4f"%(*r[0],*r[2],-r[1][1],-r[1][0]))
