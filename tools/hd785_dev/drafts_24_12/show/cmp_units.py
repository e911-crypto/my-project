# cmp_units.py <сцена> <узел.blend> … — по каждой группе и рисунку узла: сколько деталей в сцене и в узле, какие имена лишние, на сколько сдвинулись одинаковые (мм, по центру вершин)
import bpy,sys,re,collections,numpy as np
base=lambda n:re.sub(r"\.\d{3}$","",n); fig=lambda n:(base(n).split("@")+["",""])[2]
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); inscene={o.name:[c.name for c in o.users_collection] for o in bpy.data.objects}
def cen(o):
    M=np.array(o.matrix_world); me=o.data; v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); return M[:3,:3]@np.array((v.min(0)+v.max(0))/2)+M[:3,3], len(v)
sc=collections.defaultdict(list)
for o in bpy.data.objects:
    if o.type=='MESH': sc[o.users_collection[0].name].append(o)
for f in sys.argv[2:]:
    with bpy.data.libraries.load(f,link=False) as (s,d): d.objects=list(s.objects)
    L=[o for o in d.objects if o is not None and o.type=='MESH']
    c=bpy.data.collections.new('tmp'); bpy.context.scene.collection.children.link(c)
    for o in L: c.objects.link(o)
    bpy.context.view_layer.update()
    by=collections.defaultdict(list)
    for o in L: by[o.get('coll','chassis')].append(o)
    for g,N in by.items():
        F={fig(o.name) for o in N}
        for k in sorted(F):
            a=[o for o in sc[g] if fig(o.name)==k]; b=[o for o in N if fig(o.name)==k]; A=collections.Counter(base(o.name) for o in a); B=collections.Counter(base(o.name) for o in b)
            D=[]; ca={}; 
            for o in a: ca.setdefault(base(o.name),[]).append(cen(o))
            for o in b:
                q,n=cen(o)
                if base(o.name) in ca: D.append(min(np.linalg.norm(q-p)*1000 for p,m in ca[base(o.name)]))
            D=np.array(D) if D else np.array([-1.0])
            print('%s | %s | %s: в сцене %d, в узле %d; сдвиг мм медиана %.1f макс %.1f; нет в узле %s; новые %s'%(f.split('/')[-1],g,k or 'без рисунка',len(a),len(b),np.median(D),D.max(),dict(list((A-B).items())[:6]),dict(list((B-A).items())[:6])),flush=True)
