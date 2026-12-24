"""Где пересекаются две детали: where.py <blend> <имя A> <имя B> … (пары подряд) — машинные координаты точек A внутри B и пересечений рёбер"""
import sys, bpy, numpy as np
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update()
def tree(o):
    me=o.data; me.calc_loop_triangles(); V=[o.matrix_world@v.co for v in me.vertices]; return BVHTree.FromPolygons(V,[t.vertices[:] for t in me.loop_triangles]),V,[t.vertices[:] for t in me.loop_triangles]
L=sys.argv[2:]
for a,b in zip(L[::2],L[1::2]):
    A,B=bpy.data.objects[a],bpy.data.objects[b]; ta,Va,Fa=tree(A); tb,Vb,Fb=tree(B)
    ov=ta.overlap(tb); P=np.array([sum((Va[i] for i in Fa[p]),Va[0]*0)/3 for p,_ in ov]) if ov else np.zeros((0,3))
    print(a.split('@')[0],'x',b.split('@')[0],'пар граней',len(ov))
    if len(P): Q=np.c_[P[:,0],P[:,2],-P[:,1]]; print('   x %.4f…%.4f  y %.4f…%.4f  z %.4f…%.4f'%(Q[:,0].min(),Q[:,0].max(),Q[:,1].min(),Q[:,1].max(),Q[:,2].min(),Q[:,2].max()))
