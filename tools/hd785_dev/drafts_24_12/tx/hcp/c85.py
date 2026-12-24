import os,sys,numpy as np,cv2
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro
from PIL import Image
W,H=2016,1512; F=np.array([1,-1,-1.]); im=cv2.imread('/home/user/my-project/docs/reference/hd785_customer/IMG_1585.jpg'); hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
def ell(b,c):
    x0,y0,x1,y1=b; m=cv2.inRange(hsv,(14,90,60),(34,255,255)); q=np.zeros_like(m); q[y0:y1,x0:x1]=m[y0:y1,x0:x1]; P=[]
    for a in np.linspace(0,2*np.pi,180,endpoint=False):          # самая дальняя жёлтая точка по лучу из центра
        t=np.arange(0,220); X=(c[0]+t*np.cos(a)).astype(int); Y=(c[1]+t*np.sin(a)).astype(int); ok=(X>=x0)&(X<x1)&(Y>=y0)&(Y<y1); v=np.where(q[Y[ok],X[ok]]>0)[0]
        if len(v): P.append((X[ok][v[-1]],Y[ok][v[-1]]))
    P=np.array(P,np.float32)
    for _ in range(6):
        e=cv2.fitEllipse(P); (cx,cy),(aa,bb),t=e; t=np.radians(t); d=P-[cx,cy]; r=np.hypot((d[:,0]*np.cos(t)+d[:,1]*np.sin(t))/(aa/2),(-d[:,0]*np.sin(t)+d[:,1]*np.cos(t))/(bb/2)); P=P[abs(r-1)<max(.012,2*np.std(r-1))]
    return e,len(P)
e1,n1=ell((895,815,1130,1112),(1013,965)); e2,n2=ell((1385,835,1482,1010),(1437,924)); print('обод перед',np.round(e1[0],1),np.round(e1[1],1),round(e1[2],1),n1,' зад',np.round(e2[0],1),np.round(e2[1],1),round(e2[2],1),n2)
A=np.linspace(0,2*np.pi,24,endpoint=False); circ=lambda x,z:np.c_[np.full(24,x),1.345+.7239*np.sin(A),z+.7239*np.cos(A)]; c1,c2=circ(2.417,2.85),circ(2.357,-2.10)
PT=[((2.749,4.058,-.155),(1332,592)),((2.749,4.058,-2.375),(1450,645)),((2.74,5.05,4.463),(800,172)),((2.74,4.80,4.463),(800,213)),((2.74,4.30,-5.235),(1550,670))]
def pr(v,X): K=np.array([[v[6],0,W/2],[0,v[6],H/2],[0,0,1.]]); return cv2.projectPoints(np.ascontiguousarray(np.atleast_2d(np.array(X,float))*F),v[:3],v[3:6],K,None)[0][:,0]
def el(q,e):
    (cx,cy),(a,b),t=e; t=np.radians(t); d=q-[cx,cy]; x=d[:,0]*np.cos(t)+d[:,1]*np.sin(t); y=-d[:,0]*np.sin(t)+d[:,1]*np.cos(t); r=np.hypot(x/(a/2),y/(b/2)); return (r-1)*np.hypot(x,y)/r
X=np.array([p for p,_ in PT]); U=np.array([q for _,q in PT],float)
res=lambda v:np.r_[el(pr(v,c1),e1),el(pr(v,c2),e2),1.0*(pr(v,X)-U).ravel()]
best=None; Q=np.vstack([X,[(2.417,1.345,2.85),(2.357,1.345,-2.10)]]); Uq=np.vstack([U,[e1[0],e2[0]]])
for f in (900,1100,1400,1700):
    K=np.array([[f,0,W/2],[0,f,H/2],[0,0,1.]]); ok,rv,tv=cv2.solvePnP(Q*F,Uq,K,None,flags=cv2.SOLVEPNP_SQPNP); r=least_squares(res,np.r_[rv.ravel(),tv.ravel(),f],loss='soft_l1',f_scale=2.,max_nfev=4000)
    if best is None or r.cost<best.cost: best=r
v=best.x; Rm=cv2.Rodrigues(v[:3])[0]; C=-(Rm.T@v[3:6])*F; e=res(v); print('f %.0f C %s закраины %.1f / %.1f, точки %s'%(v[6],np.round(C,2),np.sqrt((e[:24]**2).mean()),np.sqrt((e[24:48]**2).mean()),np.round(e[48:].reshape(-1,2),1).tolist()))
def at(p,i,val): d=Rm.T@np.array([(p[0]-W/2)/v[6],(p[1]-H/2)/v[6],1.]); d=d*F; return C+d*(val-C[i])/d[i]
for n,p in (('резина верх',(1235,838)),('резина сер.',(1239,900)),('резина низ',(1239,1000))): print(n,[(z,*np.round(at(p,2,z)[:2],3)) for z in (1.00,1.03,1.06)])
print('скат наружный край: ',[(z,*np.round(at((1185,730),2,z)[:2],3)) for z in (1.3,1.4,1.5)],[(z,*np.round(at((1161,690),2,z)[:2],3)) for z in (1.5,1.6)])
