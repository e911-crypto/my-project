import bpy,os,re,json,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=os.environ["R"]
with bpy.data.libraries.load(R+"/sim/st/eng_aa.blend") as (s,d): d.objects=[n for n in s.objects if re.match(r"((hs|hm|hi)_bolt@01010-(81055|81020|81025|81035|81016|80825)|hi_connector@)",n) or n.startswith("head_body@") and n[-3:] in ("005","011")]
for o in d.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
q=[x for x in json.load(open(R+"/n11/harness.req.json")) if x["host"].startswith("head_body")]
P=[np.array([x["p"][0],-x["p"][2],x["p"][1]]) for x in q]; A=[np.array([x["a"][0],-x["a"][2],x["a"][1]]) for x in q]
H=[(o,BVHTree.FromObject(o,dg),o.matrix_world.inverted()) for o in d.objects if o.name.startswith("head_body")]
for o in sorted(d.objects,key=lambda o:o.name):
    if o.name.startswith("head_body"): continue
    v=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get("co",v); m=np.array(o.matrix_world); v=v.reshape(-1,3)@m[:3,:3].T+m[:3,3]
    for h,bv,mi in H:
        B=[]
        for p in v:
            c=bv.find_nearest(mi@Vector(p),0.02)
            if c[0] is not None and (mi@Vector(p)-c[0]).dot(c[1])<-9e-4: B.append((*(p*1000),(mi@Vector(p)-c[0]).length*1000))
        if not B: continue
        B=np.array(B); c=B[:,:3]; i=min(range(len(q)),key=lambda i:np.linalg.norm(np.cross(c.mean(0)-P[i],A[i]))+0.2*np.linalg.norm(c.mean(0)-P[i])); t=(c-P[i])@A[i]; r=np.linalg.norm(c-P[i]-t[:,None]*A[i],axis=1); T=(v*1000-P[i])@A[i]
        print(o.name[:24],o.name[-4:],h.name[-3:],"n",len(B),"до %.1f мм"%B[:,3].max(),"вдоль оси %.1f…%.1f"%(t.min(),t.max()),"r %.1f…%.1f"%(r.min(),r.max()),"| болт %.1f…%.1f"%(T.min(),T.max()),"заявка r",q[i]["r"],"гл",q[i]["depth"],q[i]["note"][:50])
