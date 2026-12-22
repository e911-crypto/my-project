"""Камеры IMG_1621 / 1584 / 1619, уточнённые по закраинам ободьев Ø1448 (перед x 2,417, зад x 2,357; y 1,345; z 2,85 / −2,10)"""
import sys,io,contextlib; sys.path.insert(0,'.')
import numpy as np, cv2
from scipy.optimize import least_squares
with contextlib.redirect_stdout(io.StringIO()):
    import cam4; from cam import W,H,full,OFF
from cam4 import P1619,P1621,P1584
EL={'1621':(1,((583.8,931.6),(212.2,221.5),38),((1327.8,942.5),(220.4,222.9),75)),
    '1584':(-1,((1394.6,1028.3),(340.9,382.8),127),((478.8,990.1),(201.7,264.3),14)),
    '1619':(-1,((1484.1,966.7),(263.9,290.3),119),((624.3,981.3),(246.8,258.0),21))}
A=np.linspace(0,2*np.pi,24,endpoint=False)
def circ(s,x,z): return np.c_[np.full(24,s*x),1.345+0.7239*np.sin(A),z+0.7239*np.cos(A)]
class C2:
    def __init__(s,n,free_x=False,wp=0.35):
        s.n=n; sg,e1,e2=EL[n]; P={'1619':P1619,'1621':P1621,'1584':P1584}[n]; P=[p for p in P if abs(p[0][1]-1.345)>.01]
        X=np.array([p[0] for p in P],float)*[1,-1,-1]; U=np.array([full(n,p[1]) for p in P])
        c1=circ(sg,2.417,2.85)*[1,-1,-1]; c2=circ(sg,2.357,-2.10)*[1,-1,-1]
        def pr(v,X): K=np.array([[v[6],0,W/2],[0,v[6],H/2],[0,0,1.]]); return cv2.projectPoints(np.ascontiguousarray(X),v[:3],v[3:6],K,None)[0][:,0]
        def el(q,e):
            (cx,cy),(a,b),t=e; t=np.radians(t); d=q-[cx,cy]; x=d[:,0]*np.cos(t)+d[:,1]*np.sin(t); y=-d[:,0]*np.sin(t)+d[:,1]*np.cos(t); r=np.hypot(x/(a/2),y/(b/2)); return (r-1)*np.hypot(x,y)/r
        s.pr_=pr
        def res(v): return np.r_[wp*(pr(v,X)-U).ravel(), el(pr(v,c1),e1), el(pr(v,c2),e2)]
        with contextlib.redirect_stdout(io.StringIO()): o=getattr(cam4,'c'+n[2:])
        r=least_squares(res,o.v,loss='soft_l1',f_scale=4.0); s.v=r.x; R,_=cv2.Rodrigues(s.v[:3]); s.R=R; s.C=(-(R.T@s.v[3:6]))*[1,-1,-1]
        e=res(s.v); m=2*len(P); s.info='%s f=%.0f C=(%.2f %.2f %.2f) точки %.1f пкс, закраины перед %.1f зад %.1f пкс'%(n,s.v[6],*s.C,np.sqrt(((e[:m]/wp)**2).mean()*2),np.sqrt((e[m:m+24]**2).mean()),np.sqrt((e[m+24:]**2).mean()))
        s.dp=[(p[0],tuple(np.round(q,0))) for p,q in zip(P,(e[:m]/wp).reshape(-1,2))]
    def ray(s,p): d=np.array([(p[0]-W/2)/s.v[6],(p[1]-H/2)/s.v[6],1.0]); d=s.R.T@d; d=d*[1,-1,-1]; return s.C,d/np.linalg.norm(d)
    def at(s,p,ax,val): C,d=s.ray(p); i="xyz".index(ax); return C+d*(val-C[i])/d[i]
    def proj(s,X): return s.pr_(s.v,np.atleast_2d(np.array(X,float))*[1,-1,-1])
def tri(*cp):
    A=np.zeros((3,3)); b=np.zeros(3); L=[]
    for c,p in cp:
        C,d=c.ray(p); M=np.eye(3)-np.outer(d,d); A+=M; b+=M@C; L.append((C,d))
    X=np.linalg.solve(A,b); return X,[round(float(np.linalg.norm(np.cross(X-C,d))),3) for C,d in L]
k21,k84,k19=C2('1621'),C2('1584'),C2('1619')
if __name__=='__main__':
    for k in (k21,k84,k19):
        print(k.info); [print('   ',a,b) for a,b in k.dp]
    print('ГИДРОБАК, грань наружной стенки при x=1,517 и 1,70')
    N={'ЗВ (зад, верх под скосом)':(1032,874),'ПВ':(951.5,873),'ЗН':(1031,960),'ПН':(951,960),'щуп':(991.5,902.5)}
    for x in (1.517,1.70):
        print(x,{a:tuple(np.round(k21.at(p,'x',x),3)) for a,p in N.items()})
    print('ТОПЛИВНЫЙ БАК: пары 84 / 19')
    T={'верх зад':((849.5,836),(980,824)),'датчик':((887.5,942),(1028.5,925)),'скоба верх зад':((883,869),(1021,858)),'скоба верх перед':((944,872),(1082,857)),'горловина центр':((976,989),(1118,965)),'скоба низ зад':((877,973),(1023,953)),'скоба низ перед':((938,973),(1085,951)),'лестница нижн. ступень зад':((863,987),(1018,966)),'лестница нижн. ступень перед':((924,988),(1080,965))}
    for a,(p,q) in T.items(): X,e=tri((k84,p),(k19,q)); print('  %-28s'%a,np.round(X,3),e)
