import bpy,re,collections,sys
def L(f):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(f) as (a,b): b.objects=list(a.objects)
    d=collections.defaultdict(collections.Counter)
    for o in b.objects:
        if o.type=='MESH': q=re.sub(r'\.\d{3}$','',o.name).split('@')+['','']; d[q[2]][q[1]]+=1
    return d
A,B=L(sys.argv[1]),L(sys.argv[2])
for f in sys.argv[3:]: print(f,'только в 1:',dict(A[f]-B[f]),'| только в 2:',dict(B[f]-A[f]),'| общих',sum((A[f]&B[f]).values()))
