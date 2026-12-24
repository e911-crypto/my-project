# где касается body_struct: точки деталей внутри корпуса (глубина, рамка точек в осях машины)
import bpy, sys, re, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R='/tmp/claude-0/s/980377828174/scratchpad/w520/show/'
P=[('f_body.blend',r'89490|01571-01016|81430@T3120|81645@T3120-002001$|81645@T3120-002001.028'),(sys.argv[1] if len(sys.argv)>1 else 'show_v9b.blend',r'^cylinder_no1@707-18-21020|^tail_pad@|^weld@561-74-80100')]
objs=[]; body=None
for f,rx in P:
    with bpy.data.libraries.load(R+f) as (s,d): d.objects=[n for n in s.objects if re.search(rx,n) or (f=='f_body.blend' and n.startswith('body_struct@'))]
    for o in d.objects:
        bpy.context.scene.collection.objects.link(o)
        if o.name.startswith('body_struct'): body=o
        else: objs.append(o)
bpy.context.view_layer.update()
def tri(o):
    me=o.data; me.calc_loop_triangles(); v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); M=np.array(o.matrix_world); v=v@M[:3,:3].T+M[:3,3]
    t=np.empty(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('vertices',t); return v,t.reshape(-1,3)
bv,bt=tri(body); B=BVHTree.FromPolygons(bv.tolist(),bt.tolist())
for o in objs:
    v,t=tri(o); T=BVHTree.FromPolygons(v.tolist(),t.tolist()); ov=B.overlap(T)
    if not ov: print(o.name,'—'); continue
    p=v[np.unique(t[np.array([b for a,b in ov])])]; q=bv[np.unique(bt[np.array([a for a,b in ov])])]
    f=lambda a:'x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f'%(a[:,0].min(),a[:,0].max(),a[:,2].min(),a[:,2].max(),(-a[:,1]).min(),(-a[:,1]).max())
    print(o.name,len(ov),'| деталь',f(p),'| габарит',f(v))
    c=[(Vector(((bv[bt[a]]).mean(0)))) for a,b in ov[:400]]; c=np.array(c); 
    k=c[:,[0,2]].copy(); u=np.unique(np.round(np.c_[c[:,0],c[:,2],-c[:,1]],2),axis=0); print('    места:',u[:8].tolist(),len(u))
