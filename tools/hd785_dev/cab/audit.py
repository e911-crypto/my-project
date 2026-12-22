"""Сверка салона с каталогом: по каждой группе, чей номер стоит в именах деталей, — позиции, которых нет или меньше."""
import os as _os, sys as _sys
_H = _os.path.dirname(_os.path.abspath(__file__)); _R = _os.path.normpath(_os.path.join(_H, "..", "..", "..")); _sys.path[:0] = [_os.path.join(_R, "tools", "blender"), _H]      # корень проекта — от места файла
import json,re,sys,collections,bpy
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); H=collections.defaultdict(collections.Counter); seen=collections.defaultdict(set); ALL=collections.Counter()
for o in bpy.data.objects:
    if o.type!="MESH": continue
    p=re.sub(r"\.\d{3}$","",o.name).split("@")
    if len(p)<3: continue
    pn=p[1].split(" ")[0]; fig=p[2]
    key=(p[0],pn); H[fig][pn]=max(H[fig][pn],0); seen[(fig,pn)].add(p[0]); H[fig][key]+=1; ALL[pn]+=1
F={f["no"]:f for f in json.load(open(_os.path.join(_R, "game/data/catalog_hd785.json"),encoding="utf-8"))["figs"]}
tot=ok=0
for fig in sorted(H):
    f=F.get(fig)
    if not f: print("группы нет в каталоге:",fig,sum(v for k,v in H[fig].items() if isinstance(k,tuple))); continue
    need=collections.Counter(); nm={}
    for r in f["r"]:
        pn=r[1].strip()
        if pn and not pn.startswith("("):
            try: q=int(re.match(r"\d+",str(r[3])).group())
            except Exception: q=1
            need[pn]+=q; nm[pn]=r[0]+" "+r[2].replace("• ","")
    miss=[]
    for pn,q in need.items():
        n=max([H[fig][(t,pn)] for t in seen[(fig,pn)]] or [0]); tot+=1
        if n>=q: ok+=1
        else: miss.append("%s %s %d/%d%s"%(nm[pn],pn,n,q," (есть в др. группе)" if n==0 and ALL[pn] else ""))
    print("%s %s: %d из %d"%(fig,f["t"],len(need)-len(miss),len(need)),"" if not miss else "— НЕТ: "+"; ".join(miss))
print("ИТОГО позиций",tot,"полностью",ok)
