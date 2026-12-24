import bpy, os, collections
R=os.environ["R"]
def N(p):
    with bpy.data.libraries.load(p) as (a,b): return list(a.objects)
sc=N(R+"/show/show_v16.blend"); open(R+"/show/names_v16.txt","w").write("\n".join(sc))
k=lambda n: tuple(n.split("@")[1:2]+[n.split("@")[2].split(".")[0]]) if n.count("@")>=2 else None
cs=collections.Counter(filter(None,map(k,sc)))
for f in ("tx/fx/rs","tx/fx/rad","tx/fx/cw","tx/fx/gd","tx/fx/pl"):
    nm=N(R+"/"+f+".blend"); c=collections.Counter(filter(None,map(k,nm))); figs={q[1] for q in c}
    print("Ф",f,len(nm),sorted(figs))
    if f.endswith("cw"): figs={"M3110-028001"}
    for q in sorted(set(c)|{x for x in cs if x[1] in figs}):
        if cs[q]!=c[q] and (f[-2:]!="rs" or q in c or q[1]=="L3200-002001"): print("   ",f[-3:],q[0],q[1],"сцена",cs[q],"новое",c[q])
