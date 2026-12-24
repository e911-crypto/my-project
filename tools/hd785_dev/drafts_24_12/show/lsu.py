import bpy,sys,collections
for f in sys.argv[1:]:
    with bpy.data.libraries.load(f) as (s,d): d.objects=list(s.objects); cs=list(s.collections)
    O=[o for o in d.objects if o and o.type=='MESH']; print(f.split('/')[-1],len(O),'деталей; группы файла',cs[:6],'coll',dict(collections.Counter(o.get('coll') for o in O)),'масса %.0f'%sum(o.get('mass',0) for o in O)); bpy.data.batch_remove([o for o in d.objects if o])
