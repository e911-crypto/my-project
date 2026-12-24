import os,sys,time,numpy as np, bpy, hd785_sdf as SD, hd785_tx_case as C
from skimage.measure import marching_cubes
T=np.array([[1,1,1],[1,-1,-1],[-1,1,-1],[-1,-1,1]],float)
import inspect
src=inspect.getsource(C.case_field)
def variant(rr):
    if not rr: return C.case_field
    s=src.replace("o = SD.smin(o, np.maximum(rib, lay), 7.0)","o = SD.smin(o, SD.smax(rib, lay, %g), 7.0)"%rr); assert s!=src
    ns=dict(C.__dict__); exec(s,ns); return ns["case_field"]
def grad(f,P,h=.05):
    g=np.zeros((len(P),3))
    for t in T: g+=f(P+t*h)[:,None]*t
    return g/(4*h)
def raw(f):
    lo=(np.array([380.,-352,150])-.0371)/1e3; hi=np.array([560.,-180,430])/1e3
    G=SD.Grid((0,0,0),np.eye(3),lo,hi,2.5e-3); vol=G.eval_fn(f,1e3).reshape(tuple(G.n)); vol[0]=vol[-1]=1; vol[:,0]=vol[:,-1]=1; vol[:,:,0]=vol[:,:,-1]=1
    X,F,_,_=marching_cubes(vol,0.0,spacing=(G.step,)*3); X=X+G.lo; return X,F[:,[0,2,1]].astype(np.uint32),G
def run(name,f,proj):
    X,F,G=raw(f); P=X*1e3; b0=G.lo*1e3+4; b1=(G.lo+(G.n-1)*G.step)*1e3-4 if hasattr(G,"n") else P.max(0)-4
    ins=((P>b0)&(P<b1)).all(1); e0=np.abs(f(P)); 
    for _ in range(proj):
        v=f(P[ins]); g=grad(f,P[ins]); n2=np.maximum((g*g).sum(1),.09); d=-(v/n2)[:,None]*g; l=np.linalg.norm(d,axis=1); d*=np.minimum(1,.6/np.maximum(l,1e-9))[:,None]; P[ins]+=d
    e1=np.abs(f(P)); g=grad(f,P); g/=np.maximum(np.linalg.norm(g,axis=1),1e-9)[:,None]
    H=SD.slim_np((P/1e3).astype(np.float32),F,.05e-3,nor=g.astype(np.float32),dn=.005); Q=P[H]; c=Q.mean(1); k=((c>b0+3)&(c<b1-3)).all(1); H=H[k]; Q=Q[k]; c=c[k]
    ar=np.linalg.norm(np.cross(Q[:,1]-Q[:,0],Q[:,2]-Q[:,0]),axis=1)/2; ni=g[H].mean(1); ni/=np.linalg.norm(ni,axis=1)[:,None]; gc=grad(f,c); gc/=np.linalg.norm(gc,axis=1)[:,None]
    a=np.degrees(np.arccos(np.clip((ni*gc).sum(1),-1,1))); w=lambda t:100*ar[a>t].sum()/ar.sum()
    print("%-28s вершины от поля p95/max %.3f/%.2f → %.3f/%.2f | граней %d | площадь с ошибкой нормали >2° %.1f%% >5° %.1f%% >15° %.1f%%"%(name,np.percentile(e0[ins],95),e0[ins].max(),np.percentile(e1[ins],95),e1[ins].max(),len(H),w(2),w(5),w(15)),flush=True)
f0=C.case_field
run("как сейчас",f0,0); run("вершины на форме",f0,3); f3=variant(3.0); run("скругление 3",f3,0); run("скругление 3 + вершины",f3,3); f4=variant(4.0); run("скругление 4 + вершины",f4,3)
