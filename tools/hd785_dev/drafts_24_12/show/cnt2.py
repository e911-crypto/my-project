import bpy,sys,collections,re
fig=lambda n:(re.sub(r"\.\d{3}$","",n).split("@")+["",""])[2]
C={}
for f in sys.argv[1:]:
    f,_,cn=f.partition(':')
    with bpy.data.libraries.load(f) as (s,d): d.objects=[n for n in s.objects] if 'show_v' not in f else []; d.collections=[c for c in s.collections if c in ('stairway','guards','cowl','exterior','cab','cooling','deck','deck_rails','front_support','body')] if 'show_v' in f else list(s.collections)
    for c in d.collections:
        if c and c.name.split('.')[0] in ('stairway','guards','cowl','exterior','cab','cooling','deck','deck_rails','front_support','body'):
            C.setdefault(c.name.split('.')[0],[]).append((f.split('/')[-1],collections.Counter(fig(o.name) for o in c.objects if o.type=='MESH')))
for k,L in C.items():
    print('==',k,[(n,sum(c.values())) for n,c in L])
    a=L[0][1]; b=L[1][1] if len(L)>1 else {}
    for g in sorted(set(a)|set(b)):
        if a.get(g,0)!=b.get(g,0): print('   ',g or 'без рисунка',a.get(g,0),'->',b.get(g,0))
