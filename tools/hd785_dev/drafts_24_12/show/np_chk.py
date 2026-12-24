import bpy, sys, numpy as np, bmesh
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update()
for o in bpy.data.objects:
    if '09602' in o.name or '04418-13060' in o.name:
        V=np.array([o.matrix_world@v.co for v in o.data.vertices]); a,b=V.min(0),V.max(0); bm=bmesh.new(); bm.from_mesh(o.data); op=sum(len(e.link_faces)==1 for e in bm.edges); bm.free()
        # машинные оси x, y=Z, z=-Y
        print(o.name,len(V),'x %.4f..%.4f y %.4f..%.4f z %.4f..%.4f'%(a[0],b[0],a[2],b[2],-b[1],-a[1]),'открытых рёбер',op,'г %.2f'%(1000*o.get('mass',0)), o.data.materials[0].name)
