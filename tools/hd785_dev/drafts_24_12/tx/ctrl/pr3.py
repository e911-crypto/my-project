import bpy, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
with bpy.data.libraries.load('../case/unit.blend') as (a,b): b.objects=[n for n in a.objects if n.startswith(('tx_case@','tx_rear_case@'))]
T={}
for o in b.objects:
    me=o.data; v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); m=np.array(o.matrix_basis); v=v@m[:3,:3].T+m[:3,3]; X=np.c_[v[:,0],v[:,2],-v[:,1]]*1e3; me.calc_loop_triangles(); F=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',F); T[o.name.split('@')[0]]=BVHTree.FromPolygons(X.tolist(),F.reshape(-1,3).tolist())
c,r=T['tx_case'],T['tx_rear_case']
def ray(t,o,d):
    h=t.ray_cast(Vector(o),Vector(d)); return None if h[0] is None else [round(q,1) for q in h[0]]
def allr(t,o,d):
    R=[];p=Vector(o);d=Vector(d)
    while len(R)<30:
        h=t.ray_cast(p,d)
        if h[0] is None: break
        R.append([round(q,1) for q in h[0]]); p=h[0]+d*1e-2
    return R

print('зад: u лица при v (строки), w (столбцы -80..80)')
W=(-80,-60,-40,-20,0,20,40,61,80,110)
for v in (300,280,270,260,246,230,220,210,200,190,180,170,160,150,140): print(v,[(ray(r,(1300,v,w),(-1,0,0)) or [None])[0] for w in W])
print('верх заднего корпуса: v при u,w'); 
for u in (880,900,920,940,950,960,970,980,1000,1020): print(u,[(ray(r,(u,700,w),(0,-1,0)) or [0,None])[1] for w in W])
print('LH лицо: v строки, u столбцы')
U=(80,93,105,112,125,200,205,215,340,355,371,378,385,392,400,415)
print(U)
for v in (30,12.6,0,-5,-15,-27,-40,-60,-90,-106,-120,-133): print(v,[(ray(c,(u,v,700),(0,0,-1)) or [0,0,0])[2] for u in U])
