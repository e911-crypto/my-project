import bpy, bmesh, os, numpy as np
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/case/all.blend"); bpy.context.view_layer.update()
def sec(n,u):
    o=next(o for o in bpy.data.objects if n in o.name); bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    g=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(u/1e3,0,0),plane_no=(1,0,0)); P=np.array([v.co[:] for v in g["geom_cut"] if isinstance(v,bmesh.types.BMVert)])*1e3; bm.free()
    return np.degrees(np.arctan2(P[:,2],P[:,1]))%360, np.hypot(P[:,1],P[:,2])
for u,ns in ((770,("71040-C1","tx_out_shaft@")),(900,("71050-C1","tx_out_shaft@"))):
    for n in ns:
        a,r=sec(n,u); k=(r>44)&(r<58); a,r=a[k],r[k]; i=np.argsort(a); a,r=a[i],r[i]
        if not len(r): print(u,n,"нет"); continue
        lo,hi=r.min(),r.max(); mid=(lo+hi)/2; tip=a[r>hi-0.05]; root=a[r<lo+0.05]
        F=[abs(np.exp(1j*np.radians(a[r>mid])*z).mean()) for z in range(10,90)]; z=10+int(np.argmax(F)); ph=np.degrees(np.angle(np.exp(1j*np.radians(tip)*z).mean()))/z
        print(u,n,"точек",len(r),"r %.2f…%.2f"%(lo,hi),"z",z,"фаза вершин по большому r %.2f° (шаг %.2f)"%(ph,360/z))
