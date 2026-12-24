import bpy,os,re,collections
R=os.environ["R"]; f=lambda n:(re.sub(r"\.\d{3}$","",n).split("@")+["",""])[2]
for u in ("frame_b15/frame_v3b","tx/pm/bush","tx/fx/gd","tx/fx/rs","tx/fx/st","tx/fx/cw"):
    with bpy.data.libraries.load(R+"/"+u+".blend") as (a,b): n=list(a.objects); c=list(a.collections)
    k=collections.Counter(f(x) for x in n); print("ИТОГ",u,len(n),c,dict(k.most_common(14)))
