import bpy,os,re,json,numpy as np
R=os.environ["R"]
with bpy.data.libraries.load(R+"/sim/st/eng_aa.blend") as (s,d): d.objects=[n for n in s.objects if re.match(r"(hs|hm|hi)_bolt@01010-(81055|81020|81025|81035|81016|80825)",n)]
for o in d.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
q=[x for x in json.load(open(R+"/n11/harness.req.json"))]
for o in sorted(d.objects,key=lambda o:o.name):
    v=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get("co",v); m=np.array(o.matrix_world); v=(v.reshape(-1,3)@m[:3,:3].T+m[:3,3])*1000; c=(v.min(0)+v.max(0))/2
    best=min(q,key=lambda x:np.linalg.norm(np.array([x["p"][0],-x["p"][2],x["p"][1]])-c)); p=best["p"]
    print(o.name[:34],c.round(0),"заявка",best["host"][:22],"r",best["r"],"гл",best["depth"],"расст %.0f"%np.linalg.norm(np.array([p[0],-p[2],p[1]])-c))
