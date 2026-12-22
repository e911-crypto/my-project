"""Запросы к геометрии двигателя (оси двигателя x, y, z; м) и быстрый рендер линиями. Рабочий инструмент, не для репозитория."""
import bpy,json,math,os,numpy as np
S='/tmp/claude-0/s/704453742176/scratchpad/eng3/'
I=json.load(open(S+'index.json')); _V=np.memmap(S+'V.f32',np.float32,'r').reshape(-1,3); _T=np.memmap(S+'T.i32',np.int32,'r').reshape(-1,3)
LO=np.array([d['lo'] for d in I]); HI=np.array([d['hi'] for d in I]); N=[d['name'] for d in I]; BY={d['name']:i for i,d in enumerate(I)}
def vt(i):
    d=I[i]; a=d['off']; M=np.array(d['M']); p=_V[a[0]:a[0]+a[1]]@M[:3,:3].T+M[:3,3]; return np.stack([p[:,0],p[:,2],-p[:,1]],1), np.array(_T[a[2]:a[2]+a[3]])
def box(lo,hi,skip=()):
    lo=np.array(lo,float);hi=np.array(hi,float); m=((HI>=lo)&(LO<=hi)).all(1); return [i for i in np.where(m)[0] if not any(s in N[i] for s in skip)]
def find(*pat): return [i for i,n in enumerate(N) if all(p in n for p in pat)]
_BV={};_BT=[0]
import atexit,resource
atexit.register(lambda: print('ПИК ПАМЯТИ %.2f ГБ'%(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1048576.0)))
def bvh(i):
    if i not in _BV:
        from mathutils.bvhtree import BVHTree
        v,t=vt(i); _BT[0]+=len(t)
        if _BT[0]>4000000: _BV.clear(); _BT[0]=len(t)                      # не держать больше 4 млн треугольников деревьев (≈ 0,5 ГБ)
        _BV[i]=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True) if len(t) else None
    return _BV[i]
def short(n): 
    p=n.split('@'); return p[0]+'@'+p[1] if len(p)>1 else n
def ray(p,d,L=1.0,skip=(),k=4):
    p=np.array(p,float);d=np.array(d,float);d/=np.linalg.norm(d);q=p+d*L; lo=np.minimum(p,q)-1e-4;hi=np.maximum(p,q)+1e-4;out=[]
    for i in box(lo,hi,skip):
        b=bvh(i); 
        if b is None: continue
        o=p.copy();s=0
        for _ in range(6):
            h=b.ray_cast(o.tolist(),d.tolist(),L-s)
            if h[0] is None: break
            s+=h[3]; out.append((round(s*1000,1),short(N[i]),'in' if np.dot(h[1],d)<0 else 'out')); s+=2e-5;o=p+d*s
    out.sort(); return out[:k]
def near(p,R=0.05,skip=(),k=5):
    p=np.array(p,float);out=[]
    for i in box(p-R,p+R,skip):
        b=bvh(i); 
        if b is None: continue
        h=b.find_nearest(p.tolist(),R)
        if h[0] is not None:
            s=np.dot(p-np.array(h[0]),np.array(h[1])); out.append((round(math.copysign(h[3],s)*1000,1),short(N[i])))
    out.sort(key=lambda a:abs(a[0])); return out[:k]
def clear(pts,r,R=0.03,skip=(),k=8):
    """Зазор ломаной (точки оси, радиус r) до соседей: минимум по каждому, мм."""
    P=[];pts=[np.array(p,float) for p in pts]
    for a,b in zip(pts[:-1],pts[1:]):
        n=max(1,int(np.linalg.norm(b-a)/0.004)); P+=[a+(b-a)*j/n for j in range(n)]
    P.append(pts[-1]);best={}
    lo=np.min(P,0)-R-r;hi=np.max(P,0)+R+r
    for i in box(lo,hi,skip):
        b=bvh(i)
        if b is None: continue
        m=None
        for p in P:
            if (p<LO[i]-R-r).any() or (p>HI[i]+R+r).any(): continue
            h=b.find_nearest(p.tolist(),R+r)
            if h[0] is None: continue
            s=np.dot(p-np.array(h[0]),np.array(h[1])); g=(h[3] if s>=0 else -h[3])-r
            if m is None or g<m[0]: m=(g,p)
        if m: best[i]=m
    L=sorted(((round(g*1000,1),short(N[i]),tuple(np.round(p,3).tolist())) for i,(g,p) in best.items())); return L[:k]
def load_blend(path,pref=None):
    """[(имя, v, t)] объектов файла в осях двигателя."""
    import bpy
    with bpy.data.libraries.load(path) as (a,b): b.objects=list(a.objects)
    out=[]
    bpy.context.view_layer.update()
    for o in b.objects:
        if o is None or o.type!='MESH': continue
        out.append(bl_vt(o))
    return out
def bl_vt(o):
    me=o.data;n=len(me.vertices);co=np.empty(n*3,np.float32);me.vertices.foreach_get('co',co);me.calc_loop_triangles();m=len(me.loop_triangles);t=np.empty(m*3,np.int32);me.loop_triangles.foreach_get('vertices',t)
    M=np.array(o.matrix_basis);p=co.reshape(-1,3)@M[:3,:3].T+M[:3,3];return (o.name,np.stack([p[:,0],p[:,2],-p[:,1]],1),t.reshape(-1,3))
def save_npz(path,L):
    np.savez_compressed(path,names=np.array([a[0] for a in L]),**{'v%d'%i:a[1].astype(np.float32) for i,a in enumerate(L)},**{'t%d'%i:a[2].astype(np.int32) for i,a in enumerate(L)})
def load_npz(path):
    z=np.load(path); return [(str(n),z['v%d'%i],z['t%d'%i]) for i,n in enumerate(z['names'])]
PAL=[(0.55,0.62,0.72),(0.78,0.66,0.45),(0.55,0.72,0.55),(0.75,0.55,0.55),(0.62,0.55,0.75),(0.45,0.70,0.72),(0.80,0.78,0.50),(0.70,0.70,0.70)]
def render(items,view,up,out,center,size,W=1100,H=1100,clip=None,ss=1,edge=0.003):
    """items: [(v,t,col)]; view — направление взгляда (от камеры); size — высота кадра, м; clip — не показывать ближе этой глубины от center."""
    W0,H0=W,H;W*=ss;H*=ss
    w=np.array(view,float);w/=np.linalg.norm(w);x=np.cross(w,np.array(up,float));x/=np.linalg.norm(x);y=np.cross(x,w);c=np.array(center,float);k=H/size
    B=np.full(H*W,np.iinfo(np.uint64).max,np.uint64);NRM=[];OID=[];base=0;ZR=6.0
    for idn,(v,t,col) in enumerate(items):
        if len(t)==0: continue
        q=v-c;P=np.stack([(q@x)*k+W/2,H/2-(q@y)*k,q@w],1).astype(np.float32)
        a,b,d=P[t[:,0]],P[t[:,1]],P[t[:,2]]
        ar=(b[:,0]-a[:,0])*(d[:,1]-a[:,1])-(b[:,1]-a[:,1])*(d[:,0]-a[:,0])
        lo=np.minimum(np.minimum(a,b),d);hi=np.maximum(np.maximum(a,b),d);m=(hi[:,0]>=0)&(lo[:,0]<W)&(hi[:,1]>=0)&(lo[:,1]<H)
        if clip is None: m&=ar<0
        else: m&=hi[:,2]>clip
        if not m.any(): continue
        a,b,d=a[m],b[m],d[m];n=np.cross(b-a,d-a);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-20;n[n[:,2]>0]*=-1;NRM.append(n);OID.append(np.full(len(n),idn,np.int32))
        e=np.maximum(np.maximum(np.abs(a-b)[:,:2].max(1),np.abs(b-d)[:,:2].max(1)),np.abs(d-a)[:,:2].max(1))
        nn=np.clip(np.ceil(e*1.15),1,100000).astype(int);order=np.argsort(nn);nn=nn[order];st=0
        big=np.searchsorted(nn,90,side='right')
        for o in order[big:]:                                              # крупные треугольники — построчно в рамке кадра
            A,Bb,D=a[o],b[o],d[o];x0=max(0,int(min(A[0],Bb[0],D[0])));x1=min(W-1,int(max(A[0],Bb[0],D[0])));y0=max(0,int(min(A[1],Bb[1],D[1])));y1=min(H-1,int(max(A[1],Bb[1],D[1])))
            if x1<x0 or y1<y0: continue
            den=(Bb[0]-A[0])*(D[1]-A[1])-(Bb[1]-A[1])*(D[0]-A[0])
            if abs(den)<1e-9: continue
            X,Y=np.meshgrid(np.arange(x0,x1+1)+0.5,np.arange(y0,y1+1)+0.5);u1=((X-A[0])*(D[1]-A[1])-(Y-A[1])*(D[0]-A[0]))/den;u2=((Bb[0]-A[0])*(Y-A[1])-(Bb[1]-A[1])*(X-A[0]))/den
            g=(u1>=-1e-6)&(u2>=-1e-6)&(u1+u2<=1+1e-6);Zz=A[2]+(Bb[2]-A[2])*u1+(D[2]-A[2])*u2
            if clip is not None: g&=Zz>clip
            if not g.any(): continue
            key=(Y[g].astype(np.int64))*W+X[g].astype(np.int64);val=(((Zz[g]+ZR/2)/ZR*4294967295.0).astype(np.uint64)<<np.uint64(32))|np.uint64(o+base)
            B[key]=np.minimum(B[key],val)
        nn=nn[:big]
        while st<len(nn):
            s=nn[st];s2=int(max(s,min(s*1.3,s+40)));en=np.searchsorted(nn,s2,side='right');s=nn[en-1]
            ii,jj=np.meshgrid(np.arange(s+1),np.arange(s+1),indexing='ij');mk=ii+jj<=s;bi=(ii[mk]/s).astype(np.float32)[None,:];bj=(jj[mk]/s).astype(np.float32)[None,:];step=max(1,int(4e6//bi.size))
            for q0 in range(st,en,step):
                o=order[q0:min(en,q0+step)];A,Bb,D=a[o],b[o],d[o]
                X=A[:,0:1]+(Bb[:,0:1]-A[:,0:1])*bi+(D[:,0:1]-A[:,0:1])*bj;Y=A[:,1:2]+(Bb[:,1:2]-A[:,1:2])*bi+(D[:,1:2]-A[:,1:2])*bj;Zz=A[:,2:3]+(Bb[:,2:3]-A[:,2:3])*bi+(D[:,2:3]-A[:,2:3])*bj
                g=(X>=0)&(X<W)&(Y>=0)&(Y<H)
                if clip is not None: g&=Zz>clip
                key=Y[g].astype(np.int64)*W+X[g].astype(np.int64)
                val=(((Zz[g]+ZR/2)/ZR*4294967295.0).astype(np.uint64)<<np.uint64(32))|np.broadcast_to((o+base)[:,None],X.shape)[g].astype(np.uint64)
                np.minimum.at(B,key,val)
            st=en
        base+=len(n)
    if not NRM: return None
    NRM=np.concatenate(NRM);OID=np.concatenate(OID);hit=B!=np.iinfo(np.uint64).max;ti=(B&np.uint64(0xffffffff)).astype(np.int64);Z=np.where(hit,(B>>np.uint64(32)).astype(np.float64)/4294967295.0*ZR-ZR/2,1e3)
    ti[~hit]=0;N3=NRM[ti].astype(np.float32);N3[~hit]=0;ID=np.where(hit,OID[ti],-1)
    L=np.array([-0.35,-0.6,-0.72]);L/=np.linalg.norm(L)
    cols=np.array([it[2] if it[2] is not None else (0.82,0.82,0.82) for it in items],np.float32)
    sh=np.clip(N3@L,0,1)*0.6+0.4;img=np.ones((H*W,3),np.float32);img[hit]=cols[ID[hit]]*sh[hit,None]
    img=img.reshape(H,W,3);Zi=Z.reshape(H,W);Ii=ID.reshape(H,W);Ni=N3.reshape(H,W,3);ed=np.zeros((H,W),bool)
    for ax in (0,1):
        e=(np.abs(np.diff(Zi,axis=ax))>edge)|(np.diff(Ii,axis=ax)!=0)|(np.linalg.norm(np.diff(Ni,axis=ax),axis=2)>0.5)
        if ax==0: ed[1:]|=e
        else: ed[:,1:]|=e
    img[ed]*=0.15
    from PIL import Image
    im=Image.fromarray((np.clip(img,0,1)*255).astype(np.uint8))
    if ss>1: im=im.resize((W0,H0),Image.LANCZOS)
    if out: im.save(out)
    return im
def eng_items(idx,col=(0.86,0.86,0.84)): return [(*vt(i),col) for i in idx]
