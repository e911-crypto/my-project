import bpy,os,re,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=os.environ["R"]
for f in ("eng_z","eng_aa"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(R+"/sim/st/%s.blend"%f) as (s,d): d.objects=[n for n in s.objects if re.match(r"rear_support_bracket|fwh_housing|rear_support_dowel|bolt@01010-61640@A6210",n)]
    for o in d.objects: bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); O={o.name:o for o in d.objects}; print(f,sorted(O))
    def P(o): v=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get("co",v); m=np.array(o.matrix_world); return v.reshape(-1,3)@m[:3,:3].T+m[:3,3]
    H0=[o for n,o in O.items() if n.startswith("fwh")][0]; V0=P(H0)
    for n,o in [q for q in O.items() if q[0].startswith("rear_support")]:
        bv=BVHTree.FromObject(o,dg); mi=o.matrix_world.inverted(); q0=P(o); V=V0[((V0>q0.min(0)-1e-4)&(V0<q0.max(0)+1e-4)).all(1)]
        L=[]
        for p in V:
            q=bv.find_nearest(mi@Vector(p),0.03)
            if q[0] is not None and (mi@Vector(p)-q[0]).dot(q[1])<-0.001: L.append((*(p*1000),1000*(mi@Vector(p)-q[0]).length))
        if L: L=np.array(L); print("  ",n[:46],len(L),L.min(0).round(1),L.max(0).round(1))
