"""python3 chk.py <имя> модуль:функция[,…] — сборка узла, проверки против кэша двигателя, npz для рендера. Опции среды: SKIP=…, NOENG=1"""
import sys as _s;_s.path.insert(0,'/tmp/claude-0/s/704453742176/scratchpad/eng3/');import _guard;_guard.need_queue('chk.py')
import sys,os,json,time,re,collections;sys.path.insert(0,'/home/user/my-project/tools/blender');sys.path.insert(0,'/tmp/claude-0/s/704453742176/scratchpad/eng3')
import bpy,importlib,mlib,numpy as np
from mathutils.bvhtree import BVHTree
M=mlib.std_mats()
for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
C=bpy.data.collections.new('t');bpy.context.scene.collection.children.link(C);t0=time.time()
for spec in sys.argv[2].split(','):
    m,f=spec.split(':'); getattr(importlib.import_module(m),f)(C,M)
    import hd785_eng_lib as _L; _L.purge()
import hd785_eng_lib as L
import eq; from eq import *
name=sys.argv[1]
print('сборка %.0f c, деталей %d'%(time.time()-t0,len(C.objects)))
A=[]
import bmesh
for o in C.objects:
    b=bmesh.new();b.from_mesh(o.data);nm=sum(not e.is_manifold for e in b.edges);b.free();n=o.name
    if nm: print('OPEN',n,nm)
    if o['mass']<=0: print('MASS0',n)
    _,v,t=bl_vt(o);A.append((n,v.astype(float),t))
save_npz(S+'out_%s.npz'%name,A); json.dump(L.REQ,open(S+'req_%s.json'%name,'w'),ensure_ascii=False)
# --- счёт по каталогу
R={f['no']:f for f in json.load(open('/home/user/my-project/data/hd785_registry.json'))['figs']}
cnt=collections.Counter()
for n,_,_ in A:
    p=re.sub(r'\.\d+$','',n).split('@'); cnt[(p[2],p[1])]+=1
for fig in sorted({k[0] for k in cnt}):
    if fig not in R: print('НЕТ РИСУНКА В РЕЕСТРЕ',fig);continue
    need=collections.Counter()
    for q in R[fig]['pos']: need[q[1]]+=q[3]
    have={k[1]:c for k,c in cnt.items() if k[0]==fig}
    bad=[(p,need.get(p,0),have.get(p,0)) for p in sorted(set(need)|set(have)) if need.get(p,0)!=have.get(p,0)]
    print('СЧЁТ',fig,'позиций',sum(1 for p in need if have.get(p,0)>=need[p]),'из',len(need),'| расхождения (номер, надо, есть):',bad)
# --- пересечения
SK=tuple(q for q in os.environ.get('SKIP','').split(',') if q)
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
class Shells:
    '''Набор замкнутых оболочек детали: «внутри» — внутри хотя бы одной (общие плоскости соседних оболочек чётность не портят).'''
    def __init__(s,v,t):
        n=len(v);g=coo_matrix((np.ones(len(t)*2),(np.r_[t[:,0],t[:,1]],np.r_[t[:,1],t[:,2]])),shape=(n,n));k,l=connected_components(g,directed=False);c=l[t[:,0]]
        s.all=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
        ks=np.unique(c);s.sh=[s.all] if len(ks)==1 or len(ks)>60 else [BVHTree.FromPolygons(v.tolist(),t[c==q].tolist(),all_triangles=True) for q in ks]
    def overlap(s,o): return s.all.overlap(o.all if isinstance(o,Shells) else o)
    def find_nearest(s,*a): return s.all.find_nearest(*a)
T=[Shells(v,t) for _,v,t in A]
lo=np.array([v.min(0) for _,v,_ in A]);hi=np.array([v.max(0) for _,v,_ in A])
D=[np.array([0.3713,0.5521,0.7466]),np.array([-0.61,0.34,0.71]),np.array([0.45,-0.82,0.35])]
def inside(b,p):
    if isinstance(b,Shells): return any(inside(q,p) for q in b.sh)
    c=0
    for d in D:
        q=p.copy();k=0
        for _ in range(200):
            h=b.ray_cast(q.tolist(),d.tolist())
            if h[0] is None: break
            k+=1;q=np.array(h[0])+d*2e-6
        c+=k%2
    return c>=2
def samp(v,t,n=1500):
    c=v[t].mean(1);e=(v[t[:,0]]+v[t[:,1]])/2;p=np.concatenate([v,c,e]); 
    return p if len(p)<=n else p[np.linspace(0,len(p)-1,n).astype(int)]
P=[samp(v,t) for _,v,t in A]
def pen(ta,pa,tb,pb,lb,hb,la,ha):
    if not ta.overlap(tb):
        if len(pa) and ((pa[0]>=lb)&(pa[0]<=hb)).all() and inside(tb,pa[0]): return 99.0,pa[0]
        if len(pb) and ((pb[0]>=la)&(pb[0]<=ha)).all() and inside(ta,pb[0]): return 98.0,pb[0]
        return None
    best=(0.0,None)
    for pp,tr,l,h in ((pa,tb,lb,hb),(pb,ta,la,ha)):
        q=pp[((pp>l)&(pp<h)).all(1)]
        if len(q)>500: q=q[np.linspace(0,len(q)-1,500).astype(int)]
        for x in q:
            n=tr.find_nearest(x.tolist())
            if n[3]*1000>max(best[0],0.05) and inside(tr,x): best=(n[3]*1000,x)
    return best
def inreq(x):
    for q in L.REQ:
        p=np.array(q['p'])/1e3;a=np.array(q['a']);s=(x-p)@a;r=np.linalg.norm(x-p-a*s)
        if -0.002<s<q['depth']/1e3+0.001 and r<q['r']/0.85/1e3+0.0006: return True
    return False
OKP=set()
bad=[]
for i in range(len(A)):
    for j in range(i+1,len(A)):
        if (lo[i]<=hi[j]).all() and (hi[i]>=lo[j]).all():
            r=pen(T[i],P[i],T[j],P[j],lo[j],hi[j],lo[i],hi[i])
            if r and r[0]>0.12: bad.append((round(r[0],2),short(A[i][0]),short(A[j][0]),np.round(np.array(r[1])*1e3,1).tolist()))
bad.sort(key=lambda b:-b[0]); print('СВОИ × СВОИ пересечений > 0,12 мм:',len(bad))
for b in bad[:int(os.environ.get('NB','40'))]: print('  ',*b)
bad=[];gap=np.full(len(A),9.0);nr=['']*len(A);reqok=0
if not os.environ.get('NOENG'):
    for i in range(len(A)):
        for e in box(lo[i]-0.0004,hi[i]+0.0004,SK):
            be=bvh(e)
            if be is None: continue
            ve,te=vt(e);m=((ve>=lo[i]-0.001)&(ve<=hi[i]+0.001)).all(1);pb=ve[m]
            r=pen(T[i],P[i],be,pb,LO[e],HI[e],lo[i],hi[i])
            if r is None: continue
            if r[0]>0.25:
                if inreq(np.array(r[1])): reqok+=1;continue
                bad.append((round(r[0],2),short(A[i][0]),short(N[e]),np.round(np.array(r[1])*1e3,1).tolist()))
    bad.sort(key=lambda b:-b[0]); print('НОВЫЕ × ДВИГАТЕЛЬ пересечений > 0,25 мм:',len(bad),'(резьба по заявкам: %d)'%reqok)
    for b in bad[:int(os.environ.get('NB','40'))]: print('  ',*b)
# --- опора: минимальный зазор каждой детали до другой
fl=[]
for i in range(len(A)):
    g=9.0;w=''
    q=P[i] if len(P[i])<=400 else P[i][np.linspace(0,len(P[i])-1,400).astype(int)]
    for j in range(len(A)):
        if j!=i and (lo[i]-0.001<=hi[j]).all() and (hi[i]+0.001>=lo[j]).all():
            if T[i].overlap(T[j]): g=0;w=A[j][0];break
            for x in q:
                h=T[j].find_nearest(x.tolist(),0.001)
                if h[0] is not None and h[3]<g: g=h[3];w=A[j][0]
            for x in P[j][::3]:
                h=T[i].find_nearest(x.tolist(),0.001)
                if h[0] is not None and h[3]<g: g=h[3];w=A[j][0]
            if g<1e-4: break
    if g>1.5e-4 and not os.environ.get('NOENG'):
        for e in box(lo[i]-0.001,hi[i]+0.001,SK):
            b=bvh(e)
            if b is None: continue
            if T[i].overlap(b): g=0;break
            for x in q:
                h=b.find_nearest(x.tolist(),0.001)
                if h[0] is not None and h[3]<g: g=h[3];w=N[e]
            if g<1e-4: break
    if g>1.5e-4: fl.append((round(g*1000,2) if g<1 else None,short(A[i][0])))
print('БЕЗ КАСАНИЯ (> 0,15 мм):',len(fl),fl[:30])
# --- металл вокруг резьбы заявок
for q in L.REQ:
    ids=[i for i,n in enumerate(N) if q['host'] in n]; p=np.array(q['p'])/1e3;a=np.array(q['a']);u=L.perp(a);w=np.cross(a,u);ins=tot=0;r=q['r']/0.85+1.5
    ids=[i for i in ids if ((p>=LO[i]-0.03)&(p<=HI[i]+0.03)).all()]
    trees=[bvh(i) for i in ids]
    own=[k for k,(n,_,_) in enumerate(A) if q['host'] in n]; trees+=[T[k] for k in own if ((p>=lo[k]-0.03)&(p<=hi[k]+0.03)).all()]
    for s in np.linspace(1.0,max(2.0,q['depth']-3.5),6):
        for k in range(8):
            x=p+a*s/1e3+(u*np.cos(k*np.pi/4)+w*np.sin(k*np.pi/4))*r/1e3; tot+=1; ins+=any(inside(b,x) for b in trees)
    st='ОК' if ins>=0.9*tot else 'МАЛО МЕТАЛЛА'
    if st!='ОК' or os.environ.get('VREQ'): print('ЗАЯВКА',st,'%d/%d'%(ins,tot),q['fig'],q['host'],q['p'],q['a'],q['depth'],q['note'])
print('заявок на отверстия',len(L.REQ),'время %.0f c'%(time.time()-t0))
