"""chk.py <файл.blend> — счёт позиций рис. 250–259 по перечню каталога, открытые края, род корпусов и крышек."""
import bpy, sys, re, collections
import hd785_tc_internals as I
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); C=collections.defaultdict(collections.Counter)
obs=[o for o in bpy.data.objects if o.type=="MESH"]
for o in obs:
    p=re.sub(r"\.\d{3}$","",o.name).split("@"); C[p[2] if len(p)>2 else "?"][p[1] if len(p)>1 else p[0]]+=1
if len(sys.argv)>2:
    for f in sorted(C): print(f, dict(C[f]))
cat=collections.OrderedDict(); fig=None
for l in open("../parts.txt",encoding="utf-8"):
    m=re.match(r"== (\S+) .*рис\. \[(\d+)\]",l)
    if m: fig=(m[1],int(m[2])); cat.setdefault(fig,[]); continue
    if fig is None or not 250<=fig[1]<=259 or not l.strip(): continue
    m=re.match(r"(\d+)\s+(A\d|C\d)?\s*([0-9A-Z]+-[0-9A-Z-]+)?\s*((?:• )*)\s*(.*?)\s(\d+)\s+(?:DB|\()",l)
    if m: cat[fig].append((int(m[1]),m[2],m[3],m[5],int(m[6])))
tot=[0,0]
for (code,n),rows in cat.items():
    if not 250<=n<=259: continue
    have=C.get(code,collections.Counter()); ok=0; bad=[]; need=collections.Counter()
    for pos,c,pn,nm,q in rows: need[pn or "C1"]+=q
    for pos,c,pn,nm,q in rows:
        key=pn or "C1"; h=have.get(key,0) if pn else sum(v for k,v in have.items() if k.startswith("C1"))
        if h==need[key]: ok+=1
        else: bad.append((pos,key,nm,"есть %d из %d"%(h,need[key])))
    ex=[k for k in have if k not in need and re.match(r"[0-9A-Z]+-[0-9A-Z]",k)]
    tot[0]+=ok; tot[1]+=len(rows); print("рис.%d %s позиций %d из %d"%(n,code,ok,len(rows)),"расхождения",bad,"лишние",ex)
print("ВСЕГО позиций %d из %d, деталей %d"%(*tot,len(obs)))
bad=[]
for o in obs:
    s,g,e=I.genus(o)
    if e: bad.append((o.name,e))
    if re.search("83111|71010|44351|44361|76611|16510|76950|44450",o.name): print("род",o.name,(s,g,e),"%.2f кг"%float(o.get("mass",o.get("mass_kg",0)) or 0))
print("ОТКРЫТЫЕ",len(bad),bad)
