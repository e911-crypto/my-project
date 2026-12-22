"""Трассировщик жгутов по облаку сцены: A* по сетке 10 мм с зазором, прижатие к поверхностям, спрямление, скругление, места скоб. Оси машины, метры."""
import heapq, math
from envq import *
G=0.010; HW=1.7; MARG=0.45
BAD=re.compile(r"hose|tube|pipe|wire|harness|cable|belt|bolt|nut|washer|oring|gasket|sensor|clip|clamp|filter|cartridge|glass|seal|cap@|rubber|tire|wheel|rim|shaft|fan|hyd_|_oil|connector|coupling|plug|rail@|limiter|inject|element|heater|pcv|fuel_pump|fb_|of_plate|of_head|stud|штуцер|_inlet|bracket@",re.I)
class Field:
    def __init__(s,lo,hi,skip=None,extra=(),nmax=10):
        s.lo=np.floor(np.array(lo)/G)*G; s.n=np.ceil((np.array(hi)-s.lo)/G).astype(int)+1; occ=np.zeros(s.n,bool); s.skip=skip
        z=np.load(D+"p16.npy",mmap_mode="r") if os.path.exists(D+"p16.npy") else None
        if z is None: q=np.load(D+"env.npz"); np.save(D+"p16.npy",q["p"]); np.save(D+"i16.npy",q["i"]); z=np.load(D+"p16.npy",mmap_mode="r")
        J=np.load(D+"i16.npy",mmap_mode="r"); a,b=(s.lo/H-2),((s.lo+s.n*G)/H+2); m=np.ones(len(z),bool)
        for c in range(3): v=z[:,c]; m&=(v>a[c])&(v<b[c])
        P=z[m]*H; J=J[m]
        if skip: bad=np.array([bool(re.search(skip,n)) for n in NAMES]); P=P[~bad[J]]
        gs=np.array([not BAD.search(n) for n in NAMES]); Jn=J if not skip else J[~bad[J]]; PS=P[gs[Jn]]
        for e in extra: P=np.concatenate([P,np.load(e)])
        s.d=s.field(P,nmax); s.ds=s.field(PS,14)
    @staticmethod
    def cached(tag,*a,**k):
        """поле из кэша env/f_<tag>.npz (или посчитать и сохранить)"""
        f=D+'f_%s.npz'%tag
        if os.path.exists(f) and not os.environ.get('REF'):
            z=np.load(f); s=Field.__new__(Field); s.lo,s.n,s.d,s.ds,s.skip=z['lo'],z['n'],z['d'],z['ds'],str(z['skip']); return s
        s=Field(*a,**k); np.savez(f,lo=s.lo,n=s.n,d=s.d,ds=s.ds,skip=np.array(s.skip or '$^')); return s
    def field(s,P,nmax):
        occ=np.zeros(s.n,bool)
        for sx in (-.0035,.0035):                                          # точки раздвинуты на ±3,5 мм: стенка в сетке 10 мм без дыр
            for sy in (-.0035,.0035):
                for sz in (-.0035,.0035): k=np.round((P+(sx,sy,sz)-s.lo)/G).astype(int); k=k[((k>=0)&(k<s.n)).all(1)]; occ[k[:,0],k[:,1],k[:,2]]=True
        d=np.where(occ,0.0,99.0).astype(np.float32); sh=[(i,j,l) for i in (-1,0,1) for j in (-1,0,1) for l in (-1,0,1) if (i,j,l)!=(0,0,0)]
        for _ in range(nmax):
            e=d.copy()
            for t in sh:
                w=math.sqrt(sum(x*x for x in t)); A=tuple(slice(max(0,x),s.n[i]+min(0,x)) for i,x in enumerate(t)); B=tuple(slice(max(0,-x),s.n[i]+min(0,-x)) for i,x in enumerate(t)); np.minimum(e[A],d[B]+w,out=e[A])
            d=e
        return d*G
    def idx(s,p): return tuple(int(v) for v in np.round((np.array(p)-s.lo)/G))
    def at(s,p):
        k=s.idx(p); return float(s.d[k]) if all(0<=k[i]<s.n[i] for i in range(3)) else 0.0
    def path(s,a,b,R,gap=0.006,hug=0.35,free=(0.05,0.05)):
        """A*: зазор до поверхностей ≥ R + gap, кроме окрестностей концов (free)"""
        A,B=s.idx(a),s.idx(b); need=R+gap; n=s.n; sh=[(i,j,l,math.sqrt(i*i+j*j+l*l)) for i in (-1,0,1) for j in (-1,0,1) for l in (-1,0,1) if (i,j,l)!=(0,0,0)]
        lo_=np.minimum(A,B)-int(MARG/G); hi_=np.maximum(A,B)+int(MARG/G); l0,l1,l2=(int(max(0,v)) for v in lo_); n=tuple(int(min(n[i],hi_[i])) for i in range(3)); g={A:0.0}; pr={}; Q=[(0,A)]; done=set(); fa,fb=free[0]/G,free[1]/G; dd,ds=s.d,s.ds
        while Q:
            _,u=heapq.heappop(Q)
            if u in done: continue
            done.add(u)
            if u==B: break
            for i,j,l,w in sh:
                v=(u[0]+i,u[1]+j,u[2]+l)
                if v in done or not (l0<=v[0]<n[0] and l1<=v[1]<n[1] and l2<=v[2]<n[2]): continue
                d=dd[v]; near_=(math.dist(v,A)<fa) or (math.dist(v,B)<fb)
                if d<need and not near_: continue
                c=w*(1+hug*min(6.0,max(0.0,(float(ds[v])-need)/0.02))+(6.0*(need-d)/need if d<need else 0)); h=g[u]+c
                if h<g.get(v,1e18): g[v]=h; pr[v]=u; heapq.heappush(Q,(h+HW*math.dist(v,B),v))
        else: return None
        if B not in done: return None
        P=[B]
        while P[-1]!=A: P.append(pr[P[-1]])
        return [np.array(a,float)]+[s.lo+np.array(q)*G for q in P[::-1][1:-1]]+[np.array(b,float)]
    def clear(s,a,b,need):
        n=max(2,int(np.linalg.norm(b-a)/0.008)); return all(s.at(a+(b-a)*t)>=need for t in np.linspace(0,1,n))
    def off(s,a,b,need):
        n=max(3,int(np.linalg.norm(b-a)/.03)); e=lambda q:float(s.ds[s.idx(q)]); return max(e(a+(b-a)*t) for t in np.linspace(0,1,n))<=max(e(a),e(b),need+.012)+.012
    def pull(s,P,R,gap=0.004,keep=0.30):
        """спрямить: самые длинные отрезки с зазором, не длиннее keep (чтобы трасса не отрывалась от поверхности)"""
        out=[P[0]]; i=0
        while i<len(P)-1:
            j=len(P)-1
            while j>i+1 and not (np.linalg.norm(P[j]-P[i])<keep*3 and s.clear(P[i],P[j],R+gap) and s.off(P[i],P[j],R+gap) and True): j-=1
            out.append(P[j]); i=j
        return out
def rnd(P): return [[round(float(v),4) for v in p] for p in P]

# ------------------------------------------------------------------ скругление и скобы
def fil(P,R,n=6):
    P=[np.array(p,float) for p in P]; o=[P[0]]
    for i in range(1,len(P)-1):
        a,b=P[i-1]-P[i],P[i+1]-P[i]; la,lb=np.linalg.norm(a),np.linalg.norm(b); a,b=a/la,b/lb; c=float(np.clip(a@b,-1,1)); th=math.acos(c)
        if th>math.pi-.02: o.append(P[i]); continue
        t=min(R/math.tan(th/2),.45*la if i>1 else .8*la,.45*lb if i<len(P)-2 else .8*lb); q0,q1=P[i]+a*t,P[i]+b*t
        for k in range(n+1): u=k/n; o.append(q0*(1-u)**2+P[i]*2*u*(1-u)+q1*u*u)
    o.append(P[-1]); return o
def lens(P): return np.concatenate([[0],np.cumsum([np.linalg.norm(b-a) for a,b in zip(P,P[1:])])])
def at_s(P,S,s):
    i=min(max(int(np.searchsorted(S,s))-1,0),len(P)-2); u=(s-S[i])/max(1e-9,S[i+1]-S[i]); return P[i]+(P[i+1]-P[i])*u,(P[i+1]-P[i])/max(1e-9,S[i+1]-S[i])
def clips(F,P,r,step=.18,ends=(.08,.08),hmax=.055,skip=None,allow=None):
    """Места скоб: через step ищется ближайшая опорная поверхность (не трубка, не крепёж); центр скобы, касательная, нормаль, расстояние до опоры, деталь."""
    S=lens(P); L=S[-1]; n=int(max(0,round((L-ends[0]-ends[1])/step))); out=[]; sk=re.compile(skip) if skip else None; al=re.compile(allow) if allow else None
    for k in range(n+1) if L>ends[0]+ends[1]+.02 else []:
        s0=ends[0]+(L-ends[0]-ends[1])*(k/max(1,n)); best=None
        for ds in (0,.02,-.02,.04,-.04,.06,-.06):
            s=s0+ds
            if not .03<s<L-.03: continue
            c,t=at_s(P,S,s); q=np.round(c/H).astype(np.int64)+off(hmax); kk=key(q); a,b=np.searchsorted(K,kk,"left"),np.searchsorted(K,kk,"right"); m=np.nonzero(b>a)[0]
            if not len(m): continue
            v=q[m]*H-c; d=np.linalg.norm(v,axis=1); ok=np.abs(v@t)<.35*d; m,v,d=m[ok],v[ok],d[ok]
            for j in np.argsort(d)[:60]:
                nm=NAMES[I[a[m[j]]]]
                if BAD.search(nm) or (sk and sk.search(nm)) or (al and not al.search(nm)) or (F.skip and re.search(F.skip,nm)): continue
                nn=-v[j]/d[j]; nn=nn-t*(nn@t); nn/=np.linalg.norm(nn)
                for sd in (1,-1):
                    e=np.cross(nn,t)*sd; h0=c-e*(r+.0124); y=ray(h0,-nn,hmax+.012,keep=None) if F.at(h0+nn*.016)>=.009 else []; y=[z for z in y if not BAD.search(z[1])]
                    if y and y[0][0]>=r*.6:
                        sc=abs(y[0][0]-(r+.0012))+abs(ds)*.2+(0 if y[0][1]==nm else .02)
                        if best is None or sc<best[0]: best=(sc,dict(c=c,t=t,n=nn,sd=sd,h=y[0][0],on=y[0][1]))
                break
        if best: out.append(best[1])
        else: out.append(dict(c=at_s(P,S,s0)[0],t=at_s(P,S,s0)[1],n=None,on="НЕТ ОПОРЫ"))
    return out
def dump(x):
    if isinstance(x,dict): return {k:dump(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)): return [dump(v) for v in x]
    if isinstance(x,np.ndarray): return [round(float(v),4) for v in x]
    if isinstance(x,(np.floating,float)): return round(float(x),4)
    return x

def save(group,**kw):
    """Записать группу в data/el_routes.json репозитория"""
    f=(__import__("os").path.abspath(__file__+"/../../../../..")+"/tools/blender/data/el_routes.json"); d=json.load(open(f)) if os.path.exists(f) else {}; d[group]=dump(kw); json.dump(d,open(f,"w"),ensure_ascii=False,indent=None,separators=(",",":")); print("записано",group,len(kw["nets"]),"трасс, скоб",sum(len(n.get("clips",[])) for n in kw["nets"].values()),"м %.1f"%sum(n["L"] for n in kw["nets"].values()))
