import bpy,collections,sys,re
fig=lambda n:(re.sub(r"\.\d{3}$","",n).split("@")+["",""])[2]
def load(f):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(f) as (a,b): b.objects=list(a.objects)
    return [o for o in b.objects if o and o.type=='MESH']
U={}
for f in sys.argv[2:]:
    c=collections.Counter(); figs=collections.defaultdict(set)
    for o in load(f): k=o.get('coll') or '-'; c[k]+=1; figs[k].add(fig(o.name))
    print(f.split('/')[-1],dict(c)); U[f]={k:sorted(v) for k,v in figs.items()}
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); where=collections.defaultdict(collections.Counter)
for o in bpy.data.objects:
    if o.type=='MESH':
        for c in o.users_collection: where[fig(o.name)][c.name]+=1
for f,d in U.items():
    t=collections.defaultdict(lambda:collections.Counter())
    for k,F in d.items():
        for x in F: 
            for c,n in where.get(x,{'НЕТ В СЦЕНЕ':1}).items(): t[k][c]+=n
    print(f.split('/')[-1],{k:dict(v) for k,v in t.items()})
print({c.name:len(c.objects) for c in bpy.data.collections})
