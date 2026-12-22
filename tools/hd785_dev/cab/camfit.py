import os as _os, sys as _sys
_H = _os.path.dirname(_os.path.abspath(__file__)); _R = _os.path.normpath(_os.path.join(_H, "..", "..", "..")); _sys.path[:0] = [_os.path.join(_R, "tools", "blender"), _H]      # корень проекта — от места файла
import sys; pass
import numpy as np
from scipy.optimize import least_squares
ZS=lambda px:2.85+(1022.0-px)/390.3; YS=lambda py:5.05-(py-78.5)/390.3
A=lambda u,v:np.array([(u-313)*1.7835+460,(v-291)*1.7835+447])      # a.jpg -> dash8
YT,ZA0=4.695,3.982; P1=(4.303,3.640)
d=np.array([0,P1[1]-YT,P1[0]-ZA0]); L=np.linalg.norm(d); d/=L; nf=np.array([0,-d[2],d[1]]); nf=-nf if nf[2]<0 else nf
ws=lambda x,y,h:np.array([x,YT,ZA0])+d*((YT-y)/-d[1])+nf*h
def cam(p):
    F,cu,cv,x,y,z,yaw,pit,rol=p
    cy,sy=np.cos(yaw),np.sin(yaw); cp,sp=np.cos(pit),np.sin(pit); cr,sr=np.cos(rol),np.sin(rol)
    f=np.array([sy*cp,-sp,cy*cp]); r=np.cross(f,[0,1,0]); r/=np.linalg.norm(r)          # right: forward x up
    dn=np.cross(f,r); r2=cr*r+sr*dn; d2=-sr*r+cr*dn
    return F,cu,cv,np.array([x,y,z]),r2,d2,f
def proj(p,X):
    F,cu,cv,C,r,dn,f=cam(p); q=np.asarray(X)-C; w=q@f
    return np.array([cu+F*(q@r)/w,cv+F*(q@dn)/w])
def ldist(p,a,b,m):
    A_,B_=proj(p,a),proj(p,b); t=(B_-A_)/np.linalg.norm(B_-A_); e=np.asarray(m)-A_; return e[0]*t[1]-e[1]*t[0]
XR,XL=1.1296,2.7280
def res(p,full=False):
    r=[]
    for x,pts in ((2.648,[(130,17),(250,250)]),(1.197,[(1862,17),(1742,297)])):
        a,b=ws(x,4.4,-0.03),ws(x,3.8,-0.03)
        r+=[ldist(p,a,b,m) for m in pts]
    cor=(YS(576),ZS(551)); top=(YS(318),ZS(630))
    for x,uv,ln in ((XL-0.046,A(100,243),A(0,93)),(XR+0.046,A(1150,240),A(1225,95))):
        q=proj(p,(x,*cor)); r+=list(q-uv); r.append(ldist(p,(x,*cor),(x,*top),ln))
    r+=[(p[1]-1000)/25,(p[2]-640)/25,p[8]*300,p[6]*60]
    return np.array(r)
if __name__=="__main__":
    best=None
    for F0 in (1100,1400,1800,2300):
        s=least_squares(res,[F0,1000,620,1.93,4.2,2.6,0,0.4,0],loss="soft_l1",f_scale=5)
        print(F0,s.cost,np.round(s.x,4)); 
        if best is None or s.cost<best.cost: best=s
    print(np.round(res(best.x),1)); np.save("cam.npy",best.x)
