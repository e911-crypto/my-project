import bpy, sys, collections
from mathutils import Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
for f,c in (("show/show_v11.blend","exhaust"),("ex/p/exhaust_probe.blend",None),("sim/st/eng_z.blend",None)):
    p="/tmp/claude-0/s/980377828174/scratchpad/w520/"+f
    with bpy.data.libraries.load(p,link=True) as (a,b):
        ns=[n for n in a.objects if n.count("@")>=2]
        cs=list(a.collections); b.collections=[x for x in cs if x in ("exhaust","exh")] if c else []
    if c:
        ns=[o.name for x in b.collections if x for o in x.objects]
    k=collections.Counter(n.split("@")[2].split(".")[0] for n in ns)
    print("==",f,len(ns),{q:v for q,v in k.items() if q.startswith(("A1650","J3510","A1510"))}, "группы", cs[:12] if c is None else "")
    if c or "probe" in f: print("  ",sorted({n.split("@")[0]+"@"+n.split("@")[1] for n in ns if "A1650" in n}))
