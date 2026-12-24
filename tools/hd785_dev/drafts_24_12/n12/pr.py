import bpy,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=os.environ["R"]; bpy.ops.wm.read_factory_settings(use_empty=True); O=[]
for f,k in (("housing","fwh_housing"),("fsupport","rear_support_bracket")):
    with bpy.data.libraries.load(R+"/n12/%s.blend"%f) as (s,d): d.objects=[n for n in s.objects if n.startswith(k)]
    O+=list(d.objects)
for o in O: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
def P(o): v=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get("co",v); m=np.array(o.matrix_world); return v.reshape(-1,3)@m[:3,:3].T+m[:3,3]
for a in O:
    for b in O:
        if a is b or a.name[:4]==b.name[:4]: continue
        bv=BVHTree.FromObject(b,dg); mi=b.matrix_world.inverted(); L=[]
        for p in P(a):
            q=bv.find_nearest(mi@Vector(p),0.03)
            if q[0] is not None and (mi@Vector(p)-q[0]).dot(q[1])<-2e-4: L.append((*(p*1000),1000*(mi@Vector(p)-q[0]).length))
        print(a.name[:24],"в",b.name[-26:],len(L),np.array(L).min(0).round(1) if L else "",np.array(L).max(0).round(1) if L else "")
