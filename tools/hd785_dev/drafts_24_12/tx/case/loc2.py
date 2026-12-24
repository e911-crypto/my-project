import bpy,os,re,sys,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=os.environ["R"]; F=sys.argv[1]
with bpy.data.libraries.load(F) as (s,d): d.objects=[n for n in s.objects if re.match(r"tx_case@|selector_body|cover@561-15-78132|plate@561-15-71160",n)]
for o in d.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
def P(o):
    v=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get("co",v); m=np.array(o.matrix_world); return v.reshape(-1,3)@m[:3,:3].T+m[:3,3]
case=[o for o in d.objects if o.name.startswith("tx_case")][0]; Vc=P(case)
for o in d.objects:
    if o is case: continue
    q=P(o); lo,hi=q.min(0),q.max(0); c=Vc[((Vc>lo)&(Vc<hi)).all(1)]; bv=BVHTree.FromObject(o,dg); mi=o.matrix_world.inverted(); L=[]
    for p in c:
        n=bv.find_nearest(mi@Vector(p),0.02)
        if n[0] is None: continue
        e=(mi@Vector(p)-n[0]).dot(n[1])
        if e<-0.0003: L.append((*(p*1000),-e*1000))
    print(o.name[:40],"вершин корпуса внутри",len(L),"из",len(c))
    if L:
        a=np.array(L)[:,[0,2,1,3]]*[1,1,-1,1]; g=np.round(a[:,:3]/25); 
        for k in np.unique(g,axis=0)[:14]:
            t=a[(g==k).all(1)]; print("   u %.1f…%.1f v %.1f…%.1f w %.1f…%.1f глубина %.2f (%d)"%(*[x for i in range(3) for x in (t[:,i].min(),t[:,i].max())],t[:,3].max(),len(t)))
