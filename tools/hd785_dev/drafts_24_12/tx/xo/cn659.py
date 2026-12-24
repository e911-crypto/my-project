import bpy, os, json, collections
R=os.environ["R"]; S=os.environ["S"]
with bpy.data.libraries.load(R+"/tx/fx/"+os.environ["BL"]+"") as (a,b): N=list(a.objects)
c=collections.Counter(n.split("@")[1] for n in N if os.environ["FG"] in n)
d=json.load(open(S+"/cat/zdata.json")); q=collections.Counter()
for f in d["figs"]:
    if f.get("no")==os.environ["FG"] or os.environ["FG"] in str(f.get("t")):
        for r in f["r"]:
            try: q[r[2]]+=int(r[4])
            except Exception: q[r[2]]+=0
        break
for k in sorted(set(c)|set(q)): print("К",k,"каталог",q.get(k,0),"модель",c.get(k,0),"" if q.get(k,0)==c.get(k,0) else "<<<")
