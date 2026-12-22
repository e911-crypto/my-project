import os as _os, sys as _sys
_H = _os.path.dirname(_os.path.abspath(__file__)); _R = _os.path.normpath(_os.path.join(_H, "..", "..", "..")); _sys.path[:0] = [_os.path.join(_R, "tools", "blender"), _H]      # корень проекта — от места файла
import numpy as np, sys
from scipy.optimize import least_squares
from camfit import cam,proj,ZS,YS
XG=2.690
PT=[((XG,3.7754+.006,3.206+.006),(581,299),1),((XG,4.4364-.006,3.206+.006),(592,38),1),((XG,3.7754+.006,4.057-.008),(934,326),1),((XG,4.4364-.006,3.854-.004),(893,22),1),
    ((1.811,3.6900,3.097),(342,405),1),((1.811+.080,3.647,3.352),(491,441),1),((1.811-.085,3.6195,3.352),(448,476),1)]
E0=np.radians(49.5); W0=np.array((2.230,3.841,3.707)); ax=np.array((0,np.sin(E0),-np.cos(E0))); e1=np.array((1.,0,0)); e2=np.array((0,np.cos(E0),np.sin(E0)))
def rim(p):
    q=np.array([proj(p,W0+(e1*np.cos(t)+e2*np.sin(t))*0.210) for t in np.linspace(0,2*np.pi,73)]); a=q[q[:,0].argmin()]; b=q[q[:,0].argmax()]; return a,b
def res(p):
    r=[]
    for X_,m,w in PT: r+=list((proj(p,X_)-np.array(m))*w)
    a,b=rim(p); r+=[(a[0]-686)*.3,(a[1]-325)*.0,(b[0]-919)*.3,(b[1]-230)*.0]
    r+=[(p[1]-550)/10,(p[2]-366)/10,p[8]*150]
    return np.array(r)
def fit():
    best=None
    for F0 in (600,800,1000):
        for yaw in (0.6,1.0,1.4):
            for y in (4.0,4.2): 
                s=least_squares(res,[F0,550,366,1.3,y,3.9 if yaw>1.2 else 3.4,yaw,0.25,0],loss="soft_l1",f_scale=6,max_nfev=400)
                s2=least_squares(res,s.x,loss="soft_l1",f_scale=6)
                if best is None or s2.cost<best.cost: best=s2
    return best
if __name__=="__main__":
    b=fit(); p=b.x; print("cost",round(b.cost,1),"p",np.round(p,4)); np.save("camam.npy",p)
    for (X_,m,w) in PT: print(m,np.round(proj(p,X_)-np.array(m),1))
    print("rim",[np.round(q,0) for q in rim(p)])
    F,cu,cv,C,r,dn,f=cam(p)
    def at(u,v,x):
        d=f+r*((u-cu)/F)+dn*((v-cv)/F); t=(x-C[0])/d[0]; return np.round(C+d*t,3)
    print("камера",np.round(C,3)); 
    for n,u,v in (("верх подголовника",418,103),("низ подголовника",420,205),("верх спинки",430,205),("стык спинки и подушки",452,422),("передний край подушки, низ",640,500),("верх подушки у переда",660,420)): print(n,"в плоскости оси x=2,225 →",at(u,v,2.225))
    print("подголовник слева/справа (глубина плоскости)")
