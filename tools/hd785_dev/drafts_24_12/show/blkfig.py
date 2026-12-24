import bpy,sys,collections,re
with bpy.data.libraries.load(sys.argv[1],link=True) as (s,d): N=list(s.objects); C=list(s.collections); 
print(C)
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(sys.argv[1],link=True) as (s,d): d.collections=['blk','chassis','exhaust','cooling','power_shafts','power_tx']
for c in d.collections:
    k=collections.Counter(re.sub(r'\.\d+$','',o.name).split('@')[-1] for o in c.objects); print(c.name,len(c.objects)); print('  ',dict(k.most_common(90)))
