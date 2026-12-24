import bpy,os,bmesh,numpy as np
R=os.environ["R"]
with bpy.data.libraries.load(R+"/tx/fx/gd.blend") as (a,b): b.objects=[n for n in a.objects if n.startswith("hood_stay@561-46-81681")]
o=b.objects[0]
for x in (1.0765,1.080):
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_basis)
    r=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(x,0,0),plane_no=(1,0,0))
    P=np.array([(v.co.z,-v.co.y) for v in r["geom_cut"] if isinstance(v,bmesh.types.BMVert)]); P=P[np.argsort(-P[:,1])]
    print("x",x,"y %.3f…%.3f"%(P[:,0].min(),P[:,0].max()),"перед z:",[(round(a,3),round(c,3)) for a,c in P[:10]])
