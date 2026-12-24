import bpy, time, bmesh
import numpy as np
print(bpy.app.version_string)
s=bpy.data.scenes.new("tmp"); a=bpy.data.objects.new("a",None) if 0 else None
def box(lo,hi):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); me=bpy.data.meshes.new("b")
    for v in bm.verts: v.co=[l+(h-l)*(c+.5) for l,h,c in zip(lo,hi,v.co)]
    bm.to_mesh(me); bm.free(); return me
A=bpy.data.objects.new("A",box((0,0,0),(100,100,100))); B=bpy.data.objects.new("B",box((50,50,50),(150,150,100)))
s.collection.objects.link(A); s.collection.objects.link(B); m=A.modifiers.new("b","BOOLEAN"); print([i.identifier for i in m.bl_rna.properties["solver"].enum_items]); m.solver="MANIFOLD"; m.object=B; m.operation="UNION"
vl=s.view_layers[0]
t=time.time()
for i in range(20):
    vl.update(); dg=vl.depsgraph; n=bpy.data.meshes.new_from_object(A.evaluated_get(dg),depsgraph=dg)
print(time.time()-t, len(n.vertices),len(n.polygons),[len(p.vertices) for p in n.polygons])
