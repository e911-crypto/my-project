import numpy as np, cv2
from scipy.optimize import least_squares
W,H=2016,1512
gz=lambda y: 3.982+(4.695-y)*(4.303-3.982)/(4.695-3.640)
# --- IMG_1612 (кадр p1612: смещение 230,180)
P1612=[((2.74,5.05,4.463),(1387,56)),((2.74,4.80,4.463),(1390,103)),((-2.74,5.05,4.463),(113,122)),((-2.74,4.80,4.463),(111,176)),
 ((2.663,4.567,gz(4.567)),(1340,216)),((2.663,3.655,gz(3.655)),(1364,396)),((1.18,3.655,gz(3.655)),(1002,406)),
 ((2.688,2.366,4.57),(1435,709)),((-2.688,2.366,4.57),(46,723)),((-.314,3.139,4.962),(613,506)),((.316,3.139,4.962),(779,504)),
 ((1.07,3.371,4.93),(980,447)),((-1.07,3.371,4.93),(428,458)),((1.575,1.315,5.0),(1157,1011)),((1.575,1.05,5.0),(1159,1093))]
OFF={"1612":(230,180,1.0),"1591":(400,0,1.0),"1585":(250,150,0.625),"1618":(0,0,1.26)}
def full(n,p): o=OFF[n]; return (o[0]+p[0]*o[2],o[1]+p[1]*o[2])
def fit(n,P,f0=1500.,fix=None,verb=True):
    X=np.array([p[0] for p in P],float); U=np.array([full(n,p[1]) for p in P],float); X=X*[1,-1,-1]   # x влево → вправо кадра (вид спереди), y вниз, z от камеры
    best=None
    for f in ([fix] if fix else (1000,1300,1600,2000)):
        K=np.array([[f,0,W/2],[0,f,H/2],[0,0,1.]]); ok,r,t=cv2.solvePnP(X,U,K,None,flags=cv2.SOLVEPNP_SQPNP)
        x0=np.r_[r.ravel(),t.ravel(),f]
        def res(v):
            K=np.array([[v[6],0,W/2],[0,v[6],H/2],[0,0,1.]]); q,_=cv2.projectPoints(X,v[:3],v[3:6],K,None); return (q[:,0]-U).ravel()
        s=least_squares(res,x0,loss='soft_l1',f_scale=6.0)
        if best is None or s.cost<best.cost: best=s
    v=best.x; e=res(v).reshape(-1,2)
    R,_=cv2.Rodrigues(v[:3]); C=-(R.T@v[3:6]); C=C*[1,-1,-1]
    if verb:
        print(n,"f=%.0f C=(%.2f,%.2f,%.2f) rms %.1f"%(v[6],*C,np.sqrt((e**2).sum(1).mean())))
        for p,q in zip(P,e): print("  ",p[0],"%.0f %.0f"%tuple(q))
    return v,R,C
class Cam:
    def __init__(s,n,P,**k): s.n=n; s.v,s.R,s.C=fit(n,P,**k)
    def ray(s,p):
        u=full(s.n,p); d=np.array([(u[0]-W/2)/s.v[6],(u[1]-H/2)/s.v[6],1.0]); d=s.R.T@d; d=d*[1,-1,-1]; return s.C,d/np.linalg.norm(d)
    def at(s,p,ax,val): C,d=s.ray(p); i="xyz".index(ax); return C+d*(val-C[i])/d[i]
    def proj(s,X):
        X=np.atleast_2d(np.array(X,float))*[1,-1,-1]; K=np.array([[s.v[6],0,W/2],[0,s.v[6],H/2],[0,0,1.]]); q,_=cv2.projectPoints(X,s.v[:3],s.v[3:6],K,None); o=OFF[s.n]; return (q[:,0]-[o[0],o[1]])/o[2]
def tri(*cp):
    A=np.zeros((3,3)); b=np.zeros(3); L=[]
    for c,p in cp:
        C,d=c.ray(p); M=np.eye(3)-np.outer(d,d); A+=M; b+=M@C; L.append((C,d))
    X=np.linalg.solve(A,b); return X,[float(np.linalg.norm(np.cross(X-C,d))) for C,d in L]
if __name__=="__main__": c=Cam("1612",P1612)
