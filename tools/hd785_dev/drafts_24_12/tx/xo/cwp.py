import bpy, os, collections
R=os.environ["R"]
with bpy.data.libraries.load(R+"/tx/fx/cwp.blend") as (a,b): n=list(a.objects); print("П",len(n),collections.Counter(x.split("@")[2].split(".")[0] if x.count("@")>1 else x for x in n), list(a.collections))
