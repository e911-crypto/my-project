import numpy as np
from scipy.optimize import least_squares
P={"круглая":((1.000,1.945,2.872),(152,372)),"лапа":((0.872,1.434,2.872),(97,688)),"верх1":((1.022,2.072,2.709),(250,343)),"верх2":((1.022,1.990,2.709),(246,425)),
   "тройка1":((0.815,1.655,2.229),(808,855)),"тройка2":((0.815,1.575,2.229),(806,931)),"тройка3":((0.815,1.494,2.229),(806,1007))}
N=list(P); X=np.array([P[n][0] for n in N]); U=np.array([P[n][1] for n in N],float)
def pr(p,X):
    k,th,ph,u0,v0=p; s,c=np.sin(th),np.cos(th); r=np.array([-s,0,-c]); d=np.array([-c*np.cos(ph),-np.sin(ph),s*np.cos(ph)]); up=np.cross(r,d); up*=np.sign(up[1]); return np.c_[u0+k*X@r,v0-k*X@up]
def fit(X,U):
    best=None
    for th in (-.8,-.4,.1,.4,.8):
        for ph in (.2,.6,1.0):
            q=least_squares(lambda p:(pr(p,X)-U).ravel(),[1100,th,ph,2500,2500],x_scale=[100,.1,.1,100,100])
            if best is None or q.cost<best.cost: best=q
    return best
def show(t,X):
    q=fit(X,U); e=pr(q.x,X)-U; print("ИТОГ",t,"k %.0f поворот %.1f° наклон %.1f° СКО %.1f пкс"%(q.x[0],*np.degrees(q.x[1:3]),np.sqrt((e**2).mean())))
    for n,d in zip(N,e): print("     ",n,np.round(d,0))
show("рама как есть",X)
for xr in (0.9,0.95,1.0,1.05):
    Y=X.copy(); Y[4:,0]=xr; q=fit(Y,U); e=pr(q.x,Y)-U; print("ИТОГ тройка |x|",xr,"k %.0f %.1f° %.1f° СКО %.1f"%(q.x[0],*np.degrees(q.x[1:3]),np.sqrt((e**2).mean())))
