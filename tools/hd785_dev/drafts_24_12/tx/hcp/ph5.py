import os,sys; D='/home/user/my-project/tools/hd785_dev/hyd'; os.chdir(D); sys.path.insert(0,D)
import numpy as np, cv2
from scipy.optimize import least_squares
from cam6 import k21,EL
F=np.array([1,-1,-1.]); W,H=2016,1512
def pr(v,X): K=np.array([[v[6],0,W/2],[0,v[6],H/2],[0,0,1.]]); return cv2.projectPoints(np.ascontiguousarray(np.atleast_2d(np.array(X,float))*F),v[:3],v[3:6],K,None)[0][:,0]
A=np.linspace(0,2*np.pi,24,endpoint=False); circ=lambda x,z:np.c_[np.full(24,x),1.345+.7239*np.sin(A),z+.7239*np.cos(A)]
def el(q,e):
    (cx,cy),(a,b),t=e; t=np.radians(t); d=q-[cx,cy]; x=d[:,0]*np.cos(t)+d[:,1]*np.sin(t); y=-d[:,0]*np.sin(t)+d[:,1]*np.cos(t); r=np.hypot(x/(a/2),y/(b/2)); return (r-1)*np.hypot(x,y)/r
c1,c2=circ(2.417,2.85),circ(2.357,-2.10); e1,e2=EL['1621'][1:]
V=[((1.517,1.65,.505),951.5),((1.517,1.65,-.100),1032.0)]                       # кромки бака: только px x
fl=lambda z:(1.48+.09,1.87,z-.103)                                               # задний край фланца фильтра
V+=[(fl(.863),840+555/7),(fl(.624),840+770/7)]
def res(v,usef=True):
    Rm=cv2.Rodrigues(v[:3])[0]; h=Rm@(np.array([-1.,0,-.55])*F); hy=H/2+v[6]*h[1]/h[2]
    u=pr(v,[p for p,_ in V])[:,0]-[q for _,q in V]
    return np.r_[el(pr(v,c1),e1),el(pr(v,c2),e2),2.0*u,1.0*(hy-902)]

for f in (1350,1500,1700,2095):
    v0=k21.v.copy(); s=f/v0[6]; v0[5]*=s; v0=v0[:6]
    r=least_squares(lambda q:res(np.r_[q,f]),v0,loss='soft_l1',f_scale=2.0,max_nfev=4000); v=np.r_[r.x,f]
    Rm=cv2.Rodrigues(v[:3])[0]; C=-(Rm.T@v[3:6])*F; e=res(v); print('f %.0f C %s стоимость %.0f закраины %.1f / %.1f пкс, бак и фильтры %s, горизонт %.1f'%(v[6],np.round(C,2),r.cost,np.sqrt((e[:24]**2).mean()),np.sqrt((e[24:48]**2).mean()),np.round(e[48:52]/2,1),e[52]))
    def at(p,x): d=Rm.T@np.array([(p[0]-W/2)/v[6],(p[1]-H/2)/v[6],1.]); d=d*F; return C+d*(x-C[0])/d[0]
    print('   резина наружная кромка, z при x 2,54: верх %.3f сер. %.3f низ %.3f (y низа %.3f)'%(at((861,823),2.54)[2],at((861,909),2.54)[2],at((861,1001),2.54)[2],at((861,1001),2.54)[1]),' внутр. низ при x 1,06: y %.3f z %.3f; при x 1,30: %.3f %.3f'%(*at((880.7,988),1.06)[1:],*at((880.7,988),1.30)[1:]))
    print('   бак: перед z %.3f зад z %.3f; фланцы фильтров задний край z %.3f %.3f; низ листа y %.3f верх %.3f'%(at((951.5,900),1.517)[2],at((1032,900),1.517)[2],at((919.3,858),1.57)[2],at((950,858),1.57)[2],at((980,960),1.517)[1],at((980,873),1.517)[1]))
