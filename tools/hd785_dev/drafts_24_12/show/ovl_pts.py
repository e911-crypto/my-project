import bpy,sys,functools,numpy as np
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); dg=bpy.context.evaluated_depsgraph_get()
@functools.lru_cache(None)
def T(n):
    o=bpy.data.objects[n]; me=o.data; me.calc_loop_triangles(); V=[o.matrix_world@v.co for v in me.vertices]; F=[tuple(t.vertices) for t in me.loop_triangles]; return V,F,BVHTree.FromPolygons(V,F)
for p in sys.argv[2:]:
    a,b=p.split('*'); a=a if a in bpy.data.objects else [o.name for o in bpy.data.objects if o.name.startswith(a)][0]; b=b if b in bpy.data.objects else [o.name for o in bpy.data.objects if o.name.startswith(b)][0]
    A,B=T(a),T(b); L=A[2].overlap(B[2]); P=np.array([np.mean([A[0][k] for k in A[1][i]],axis=0) for i,_ in L] or [[0,0,0]]); print(a[:40],'x',b[:40],len(L),'x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f'%(P[:,0].min(),P[:,0].max(),P[:,2].min(),P[:,2].max(),(-P[:,1]).min(),(-P[:,1]).max()))
