# камера IMG_1585 по закраинам ободьев и контурам шин (размеры шины — каталог, колея и база — мануал)
import io,contextlib,os
b=io.StringIO()
with contextlib.redirect_stdout(b): exec(open(os.environ['R']+'/tx/hcp/c85.py').read())
from scipy.spatial import ConvexHull
S=os.environ['S']; F1=np.array([(747.5,970),(751,920),(772,880),(795,825),(835,785),(875,752),(935,731),(980,724),(1020,729),(1070,745),(1095,765),(1117,785),(1134,807),(1150,835),(1162,865),(1172,905),(1176,940),(1177,980),(1175,1020),(1162,1067),(1145,1105),(1125,1135),(752,1020),(762,1070),(785,1125),(825,1165)],float)
F2=np.array([(1495,920),(1495,960),(1490,1010),(1477,1050),(1400,781),(1435,792),(1460,815),(1480,855),(1490,890)],float)
an=np.linspace(0,2*np.pi,90,endpoint=False)
def tyre(xi,z,xc):   # окружности профиля: |x − xc|, r
    return np.vstack([np.c_[np.full(90,xc+s*d),1.345+r*np.sin(an),z+r*np.cos(an)] for d,r in ((.315,1.345),(.33,1.31),(.345,1.2),(.379,1.0)) for s in (1,-1)])
T1,T2=tyre(0,2.85,2.1625),tyre(0,-2.10,2.196)
def hd(q,P):
    h=q[ConvexHull(q).vertices]; o=[]
    for p in P:
        a=h; bb=np.roll(h,-1,0); ab=bb-a; t=np.clip(((p-a)*ab).sum(1)/(ab**2).sum(1),0,1); c=a+ab*t[:,None]; d=np.linalg.norm(c-p,axis=1); k=d.argmin(); n=np.array([ab[k,1],-ab[k,0]]); o.append(d[k]*np.sign((p-c[k])@n+1e-9))
    return np.array(o)
res2=lambda v:np.r_[el(pr(v,c1),e1),el(pr(v,c2),e2),.7*hd(pr(v,T1),F1),.7*hd(pr(v,T2),F2)]
out=[]
for f in (800,1000,1200,1500,1800,2300):
    K=np.array([[f,0,W/2],[0,f,H/2],[0,0,1.]]); ok,rv,tv=cv2.solvePnP(Q*F,Uq,K,None,flags=cv2.SOLVEPNP_SQPNP)
    r=least_squares(res2,np.r_[rv.ravel(),tv.ravel(),f],loss='soft_l1',f_scale=3.,max_nfev=300,x_scale=[.1,.1,.1,1,1,1,300]); out.append((r.cost,r.x))
    q=r.x; Rm=cv2.Rodrigues(q[:3])[0]; C=-(Rm.T@q[3:6])*F; print('старт %d: f %.0f, C %s, цена %.1f'%(f,q[6],np.round(C,2),r.cost))
v=min(out,key=lambda t:t[0])[1]; Rm=cv2.Rodrigues(v[:3])[0]; C=-(Rm.T@v[3:6])*F; r=res2(v); print('закраины %.1f / %.1f; шина перед %.1f, зад %.1f пкс'%(np.sqrt((r[:24]**2).mean()),np.sqrt((r[24:48]**2).mean()),np.sqrt((r[48:74]**2).mean())/.7,np.sqrt((r[74:]**2).mean())/.7)); print('точки кузова',np.round(pr(v,X)-U,1).tolist())
np.save('cs85.npy',v)
for n,p in (('резина верх',(1235,838)),('резина сер.',(1239,900)),('резина низ',(1239,1000))): print(n,[(z,*np.round(at(p,2,z)[:2],3)) for z in (1.00,1.03,1.06,1.10)])
# вторая модель: поворот колеса δ вокруг шкворня, главная точка снимка свободна
def pr3(v,X):
    K=np.array([[v[6],0,W/2+v[7]*100],[0,v[6],H/2+v[8]*100],[0,0,1.]]); return cv2.projectPoints(np.ascontiguousarray(np.atleast_2d(np.array(X,float))*F),v[:3],v[3:6],K,np.array([v[10],0,0,0]))[0][:,0]
def steer(X,d,xk=1.50):
    X=np.array(X,float); c,s_=np.cos(d),np.sin(d); dx,dz=X[:,0]-xk,X[:,2]-2.85; return np.c_[xk+dx*c+dz*s_,X[:,1],2.85-dx*s_+dz*c]
def go(mask,name):
    def full(p): q=np.zeros(11); q[mask]=p; return q
    def rs(p):
        v=full(p); return np.r_[el(pr3(v,steer(c1,v[9])),e1),el(pr3(v,c2),e2),.7*hd(pr3(v,steer(T1,v[9])),F1),.7*hd(pr3(v,T2),F2),v[7:9]*2,v[9]*5,v[10]*5]
    v0=np.r_[v,0,0,0,0][mask]; b=None
    for f in (800,1500):
        for d in (-.15,0,.15):
            p=v0.copy(); 
            if 9 in mask: p[list(mask).index(9)]=d
            r=least_squares(rs,p,loss='soft_l1',f_scale=3.,max_nfev=400)
            if b is None or r.cost<b.cost: b=r
    q=full(b.x); e=rs(b.x); Rm=cv2.Rodrigues(q[:3])[0]; C=-(Rm.T@q[3:6])*F
    def at3(p,i,val):
        n=cv2.undistortPoints(np.array([[p]],float),np.array([[q[6],0,W/2+q[7]*100],[0,q[6],H/2+q[8]*100],[0,0,1.]]),np.array([q[10],0,0,0]))[0,0]; d=Rm.T@np.r_[n,1.]*F; return C+d*(val-C[i])/d[i]
    print('\n%s: f %.0f C %s центр %s δ %.1f° k1 %.3f цена %.0f; закраины %.1f/%.1f, шины %.1f/%.1f, кузов %s'%(name,q[6],np.round(C,2),np.round(q[7:9]*100),np.degrees(q[9]),q[10],b.cost,*[np.sqrt((x**2).mean()) for x in (e[:24],e[24:48],e[48:74]/.7,e[74:83]/.7)],np.round(pr3(q,X)-U,0).tolist()))
    for n,p in (('верх',(1235,838)),('сер.',(1239,900)),('низ',(1239,1000))): print('  резина',n,[(z,*np.round(at3(p,2,z)[:2],3)) for z in (1.00,1.03,1.06,1.10)])
    return q
q1=go([0,1,2,3,4,5,6,9],'руль'); q2=go([0,1,2,3,4,5,6,7,8,9],'руль + центр'); q3=go(list(range(11)),'руль + центр + дисторсия'); np.save('cs85b.npy',q3)
