import bpy,os,json,collections,numpy as np
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/n8/new/eng_n.blend"); bpy.context.view_layer.update(); T={}; seen=collections.defaultdict(list)
for o in bpy.data.objects:
    if o.type!="MESH" or not len(o.data.vertices): continue
    V=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get("co",V); V=V.reshape(-1,3).astype(float); M=np.array(o.matrix_world); V=V@M[:3,:3].T+M[:3,3]
    c=V.mean(0); T[o.name]=dict(c=c.round(5).tolist(),lo=V.min(0).round(5).tolist(),hi=V.max(0).round(5).tolist(),nv=len(V),nf=len(o.data.polygons),coll=o.users_collection[0].name,mat=o.data.materials[0].name if len(o.data.materials) and o.data.materials[0] else "")
    seen[(o.name.split(".")[0],tuple(np.round(c/0.0005).astype(int)))].append(o.name)
json.dump(T,open(R+"/sim/parts.json","w"),ensure_ascii=False)
for k,v in seen.items():
    if len(v)>1: print(">>",v,[T[x]["nv"] for x in v],T[v[0]]["c"],T[v[0]]["coll"])
print(">>",len(T))
