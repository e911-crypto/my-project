src=open("hil_front.py").read().split("\n"); i=[k for k,l in enumerate(src) if l.startswith("BP = ")][0]
exec("\n".join(src[:i]))
from body_lib import inside, far
out=shrink(O_,G); L=[out,INT,FG,FG2]; st=.0065; lo,hi=out.min(0),out.max(0)
g=np.stack(np.meshgrid(np.arange(lo[0]+st*.5,hi[0],st),np.arange(lo[1]+st*.5,hi[1],st)),-1).reshape(-1,2)
def z(q): return ((q>[.79,.36])&(q<[.87,.50])).all(1)
print("сетка",z(g).sum()); g=g[inside(g,out)]; print("внутри",z(g).sum())
for h in L[1:]: g=g[~inside(g,h)]; print("дыра",z(g).sum(), np.round(h.min(0),3),np.round(h.max(0),3))
print("близко",far(g[z(g)],L,st*.42).sum())
k=(abs(out[:,0]-.82)<.06)&(out[:,1]<.55); print(np.where(k)[0].tolist(), np.round(out[k],3).tolist())
from body_lib import delaunay_2d_cdt, Vector
for h in ([INT,FG,FG2],):
    g2=np.concatenate([g[i:i+4000][far(g[i:i+4000],L,st*.42)] for i in range(0,len(g),4000)])
    P=np.concatenate(L+[g2]); E=[]; b=0
    for l in L: E+=[(b+i,b+(i+1)%len(l)) for i in range(len(l))]; b+=len(l)
    for eps in (1e-7,1e-6,1e-5):
        v,_,f,*_=delaunay_2d_cdt([Vector(q) for q in P],E,[],0,eps); v=np.array([tuple(q) for q in v]); n3=[len(q) for q in f]; f=np.array([q for q in f if len(q)==3]); c=v[f].mean(1); w=z(c); p_=v[f[:,1]]-v[f[:,0]]; r_=v[f[:,2]]-v[f[:,0]]; a=.5*(p_[:,0]*r_[:,1]-p_[:,1]*r_[:,0])
        k=inside(c,out); print(eps,len(P),len(v),set(n3),"в клине",w.sum(),"внутри",(w&k).sum(),"площадь %.5f"%np.abs(a[w&k]).sum(),"всего %.5f"%np.abs(a[k]).sum())
ar=lambda q:abs(np.sum(q[:,0]*np.roll(q[:,1],-1)-np.roll(q[:,0],-1)*q[:,1]))/2
print("площадь контура",ar(out),"дыры",[ar(q) for q in (INT,FG,FG2)]); d=np.linalg.norm(out-np.roll(out,1,0),axis=1); print("шаг мин",d.min())
