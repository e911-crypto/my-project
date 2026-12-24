"""Какие оболочки видны в кадре pcam 1619: front_ray.py <blend> u,v … (пкс фото)"""
import bpy, sys, numpy as np, cam3
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); o=[q for q in bpy.data.objects if q.name.startswith('body_struct')][0]; me=o.data
V=[o.matrix_world@v.co for v in me.vertices]; P=[tuple(p.vertices) for p in me.polygons]; T=BVHTree.FromPolygons(V,P); n=len(V)
E=np.array([tuple(e.vertices) for e in me.edges]); L=connected_components(coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),(n,n)),False)[1]; A=np.array(V)
for a in sys.argv[2:]:
    C,d=cam3.c19.ray(tuple(map(float,a.split(',')))); h=T.ray_cast(Vector((C[0],-C[2],C[1])),Vector((d[0],-d[2],d[1])))
    if h[0] is None: print(a,'мимо'); continue
    q=A[L==L[P[h[2]][0]]]; lo,hi=q.min(0),q.max(0); N=h[1]
    print(a,'точка x %.3f y %.3f z %.3f'%(h[0].x,h[0].z,-h[0].y),'нормаль (x %.2f y %.2f z %.2f)'%(N.x,N.z,-N.y),'оболочка %d верш.: x %.2f…%.2f y %.2f…%.2f z %.2f…%.2f'%(len(q),lo[0],hi[0],lo[2],hi[2],-hi[1],-lo[1]))
