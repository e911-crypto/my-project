import bpy,sys,re,collections,json
def names(f):
    with bpy.data.libraries.load(f,link=False) as (s,d): return list(s.objects),list(s.collections)
def figs(L): return collections.Counter((re.sub(r"\.\d{3}$","",n).split("@")+["",""])[2] or "~"+re.sub(r"\.\d{3}$","",n).split("@")[0][:22] for n in L)
for f in sys.argv[1:]:
    o,c=names(f); k=figs(o); print("==",f.split('/')[-1],len(o),c[:60]); print("  "," ".join("%s:%d"%q for q in sorted(k.items())))
