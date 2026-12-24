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
print('RH w лица при v')
for v in (60,30,0,-15,-30,-45,-60,-80): print(v,[(u,(ray(c,(u,v,-700),(0,0,1)) or [0,0,0])[2]) for u in range(120,440,20)])
print('перед-низ: лучи +u при v,w')
for v in (-350,-366,-372,-378,-384,-390,-400): print(v,[(w,[q[0] for q in allr(c,(-300,v,w),(1,0,0))][:4]) for w in (-350,-200,-40,100,280)])
print('лучи вверх снизу при u, w=100/-42/280'); 
for u in (5,15,25,30,35,40,45,60,400,725,735,745,752): print(u,[(ray(c,(u,-700,w),(0,1,0)) or [0,None])[1] for w in (-350,-200,-42,100,280,350)])
print('LH ',[((u,v),(ray(c,(u,v,700),(0,0,-1)) or [0,0,None])[2]) for u,v in [(93,11.5),(93,-133),(519,120),(290,187),(579,287),(205,12.6),(392,12.6),(179,-279),(374,-279),(378,-5),(354,-179),(312.8,-65),(205.3,-190.4),(315.8,-190.4),(293,-94)]])
print('RH ',[((u,v),(ray(c,(u,v,-700),(0,0,1)) or [0,0,None])[2]) for u,v in [(120,287),(313,287),(579,287),(401,176),(146.5,176),(185,-28),(345,-32),(155,100),(400,32),(73.9,78.7),(354,0),(154,0),(47,0),(309,64),(426,35)]])
