import bpy, sys, numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
b=bpy.data.objects["mh_body"]; me=b.data
print([ (a.name,a.domain,a.data_type) for a in me.attributes])
a=me.attributes["em"]; n=len(a.data)
v=np.array([d.value if hasattr(d,"value") else d.color[0] for d in a.data])
P=np.array([x.co[:] for x in me.vertices])
if a.domain=="POINT":
    for z0,z1 in ((1.7,1.9),(1.6,1.7),(1.5,1.6),(1.4,1.5),(1.2,1.4),(0.75,1.0)):
        m=(P[:,2]>=z0)&(P[:,2]<z1); print(z0,z1,"em mean %.2f min %.2f max %.2f"%(v[m].mean(),v[m].min(),v[m].max()), m.sum())
    W=np.zeros(n); gi=b.vertex_groups["hand.L"].index
    for x in me.vertices:
        for g in x.groups:
            if g.group==gi: W[x.index]=g.weight
    print("hand em",v[W>0.5].mean())
