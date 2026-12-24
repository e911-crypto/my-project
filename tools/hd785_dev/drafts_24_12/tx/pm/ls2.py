import bpy, os, re, collections
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/show/show_v11.blend"); fig=lambda n: (re.sub(r"\.\d{3}$","",n).split("@")+["",""])[2]
for c in bpy.data.collections:
    f=collections.Counter(fig(o.name) for o in c.objects); q={k:v for k,v in f.items() if re.search(r"B0100|B0000|F3|C0110-019|C0120-009|J3100",k)}
    if q and c.name!="blk": print(c.name,q)
    elif c.name=="blk": print("blk",{k:v for k,v in q.items() if "B0" in k or "F3" in k})
print([o.name for o in bpy.data.objects if "tx_bracket" in o.name or "tx_mount" in o.name][:20])
print([ (o.name, o.users_collection[0].name) for o in bpy.data.objects if not "@" in o.name and o.users_collection and o.users_collection[0].name in ("chassis","power_tx","power_shafts")][:40])
