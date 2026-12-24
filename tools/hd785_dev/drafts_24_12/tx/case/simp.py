import os,sys,time,numpy as np, bpy, hd785_sdf as SD, hd785_tx_case as C
from skimage.measure import marching_cubes
R=os.environ["R"]; f=R+"/tx/case/raw2.npz"; s=time.time()
if not os.path.exists(f):
    b=C.CASE_BOX; lo=(np.array([380.,-352,150])-.0371)/1e3; hi=np.array([560.,-180,430])/1e3
    G=SD.Grid((0,0,0),np.eye(3),lo,hi,2.5e-3); vol=G.eval_fn(C.case_field,1e3).reshape(tuple(G.n)); vol[0]=vol[-1]=1; vol[:,0]=vol[:,-1]=1; vol[:,:,0]=vol[:,:,-1]=1; X,F,N,_=marching_cubes(vol,0.0,spacing=(G.step,)*3); X=X+G.lo; np.savez(f,X=X.astype(np.float32),F=F[:,[0,2,1]].astype(np.uint32),N=N.astype(np.float32)); print("сырая %.0f с"%(time.time()-s))
q=np.load(f); X,F,N=q["X"],q["F"],q["N"]; T=np.array([[1,1,1],[1,-1,-1],[-1,1,-1],[-1,-1,1]],float)
def grad(P):
    g=np.zeros((len(P),3))
    for t in T: g+=C.case_field(P*1e3+t*.05)[:,None]*t
    return g/np.linalg.norm(g,axis=1)[:,None]
g=grad(X.astype(float)); print("граней",len(F),"знак mc·поле",np.median((g*N).sum(1)).round(3),"расхождение mc/поле, ° p50 p95",np.percentile(np.degrees(np.arccos(np.clip(np.abs((g*N).sum(1)),0,1))),(50,95)).round(2))
import meshoptimizer as MO
def run(err,dn,nor):
    H=SD.slim_np(X,F,err*1e-3,nor=nor,dn=dn) if dn else SD.slim_np(X,F,err*1e-3)
    P=X[H].astype(float); c=P.mean(1); ar=np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1)/2; ni=g[H].mean(1); ni/=np.linalg.norm(ni,axis=1)[:,None]
    a=np.degrees(np.arccos(np.clip((ni*grad(c)).sum(1),-1,1))); w=lambda t:100*ar[a>t].sum()/ar.sum(); print("err %.3f dn %s nor %s: граней %d, площадь с ошибкой нормали >1° %.1f%% >2° %.1f%% >5° %.1f%%"%(err,dn,"поле" if nor is g else "mc",len(H),w(1),w(2),w(5)),flush=True)
run(.05,0,None); run(.05,.03,N); run(.05,.03,g.astype(np.float32)); run(.05,.01,g.astype(np.float32)); run(.05,.004,g.astype(np.float32)); run(.02,0,None); run(1e-6,0,None)
