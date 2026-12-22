"""Камеры IMG_1612 / 1591 / 1584 / 1619 без cv2: точки + закраины ободьев Ø1448; пересечение лучей"""
import io,contextlib,re,numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro
W,H=2016,1512; S0='/home/user/my-project/tools/hd785_dev/hyd/'
gz=lambda y: 3.982+(4.695-y)*(4.303-3.982)/(4.695-3.640)
src=open(S0+'cam.py').read(); i=src.index('P1612='); j=src.index('OFF='); exec(src[i:j]); s4=open(S0+'cam4.py').read(); i=s4.index('P1619='); j=s4.index('if __name__'); exec(s4[i:j])
P1612=[(p[0],(p[1][0]+230,p[1][1]+180)) for p in P1612 if abs(abs(p[0][0])-2.688)>1e-6]
P1584=[p for p in P1584 if abs(p[0][1]-1.345)>.01 and p[0][1]!=3.10 and abs(abs(p[0][0])-2.688)>1e-6]; P1619=[p for p in P1619 if abs(p[0][1]-1.345)>.01 and p[0][1]!=3.10 and abs(abs(p[0][0])-2.688)>1e-6]
P1591=[((-.99,y,4.96),q) for y,q in ((3.19,(1346,557.5)),(2.786,(1360,659)),(2.384,(1371.5,768.5)),(1.567,(1402.5,1012.5)))]+[((-1.005,3.25,4.96),(1344,544)),((1.005,3.25,4.96),(1535,655)),((-1.005,1.357,4.96),(1410,1077.5))]
RIM91=[(636.5,1095),(795,1085),(722.5,894),(709,1296.5),(661,975),(681,930),(774,957),(778,1200),(658,1220),(745,900),(700,908)]
A=np.linspace(0,2*np.pi,24,endpoint=False)
def circ(s,x,z): return np.c_[np.full(24,s*x),1.345+0.7239*np.sin(A),z+0.7239*np.cos(A)]
EL={'1584':(((1394.6,1028.3),(340.9,382.8),127),((478.8,990.1),(201.7,264.3),14)),'1619':(((1484.1,966.7),(263.9,290.3),119),((624.3,981.3),(246.8,258.0),21))}
def prj(v,X): q=Ro.from_rotvec(v[:3]).apply(np.atleast_2d(X)*[1,-1,-1])+v[3:6]; return q[:,:2]/q[:,2:]*v[6]+[W/2,H/2]
def el(q,e):
    (cx,cy),(a,b),t=e; t=np.radians(t); d=q-[cx,cy]; x=d[:,0]*np.cos(t)+d[:,1]*np.sin(t); y=-d[:,0]*np.sin(t)+d[:,1]*np.cos(t); r=np.hypot(x/(a/2),y/(b/2)); return (r-1)*np.hypot(x,y)/r
def poly(q,P):                                   # расстояние точек фото до ломаной проекции окружности
    Q=np.array(P,float); a=q; b=np.roll(q,-1,0); o=[]
    for p in Q:
        ab=b-a; t=np.clip(((p-a)*ab).sum(1)/(ab**2).sum(1),0,1); c=a+ab*t[:,None]; k=np.argmin(((c-p)**2).sum(1)); n=np.array([ab[k,1],-ab[k,0]]); n/=np.linalg.norm(n); o.append((p-c[k])@n)
    return np.array(o)
class Cam:
    def __init__(s,n,P,yaw,cen,wp=1.0):
        X=np.array([p[0] for p in P],float); U=np.array([p[1] for p in P],float); best=None
        def res(v):
            r=[wp*(prj(v,X)-U).ravel()]
            if n in EL: r+=[el(prj(v,circ(-1,2.417,2.85)),EL[n][0]),el(prj(v,circ(-1,2.357,-2.10)),EL[n][1])]
            if n=='1591': r+=[poly(prj(v,circ(-1,2.417,2.85)),RIM91)]
            return np.concatenate(r)
        for f in (850,1200,1600):
            Rm=Ro.from_euler('y',yaw,degrees=True); t=-Rm.apply(np.array(cen)*[1,-1,-1])
            try: r=least_squares(res,np.r_[Rm.as_rotvec(),t,f],loss='soft_l1',f_scale=4,max_nfev=800)
            except Exception: continue
            if best is None or r.cost<best.cost: best=r
        s.v=best.x; s.C=-(Ro.from_rotvec(s.v[:3]).inv().apply(s.v[3:6]))*[1,-1,-1]; e=res(s.v); m=2*len(P); s.info='%s f %.0f C %s точки %.1f пкс, закраины %.1f'%(n,s.v[6],np.round(s.C,2),np.sqrt((e[:m]**2).mean()*2)/wp,np.sqrt((e[m:]**2).mean()) if len(e)>m else 0)
    def ray(s,p): d=np.array([(p[0]-W/2)/s.v[6],(p[1]-H/2)/s.v[6],1.0]); d=Ro.from_rotvec(s.v[:3]).inv().apply(d)*[1,-1,-1]; return s.C,d/np.linalg.norm(d)
    def at(s,p,ax,val): C,d=s.ray(p); i='xyz'.index(ax); return C+d*(val-C[i])/d[i]
    def proj(s,X): return prj(s.v,X)
def tri(*cp):
    A=np.zeros((3,3)); b=np.zeros(3); L=[]
    for c,p in cp: C,d=c.ray(p); M=np.eye(3)-np.outer(d,d); A+=M; b+=M@C; L.append((C,d))
    X=np.linalg.solve(A,b); return X,[round(1e3*float(np.linalg.norm(np.cross(X-C,d)))) for C,d in L]
c12=Cam('1612',P1612,0,(0.8,2.1,10.1)); c91=Cam('1591',P1591,-35,(-4.5,1.5,7.5),1.0); c84=Cam('1584',P1584,-90,(-6.4,1.6,2.2),0.35); c19=Cam('1619',P1619,-90,(-10.3,1.7,0.9),0.35)
if __name__=='__main__':
    for c in (c12,c91,c84,c19): print(c.info)
    K=lambda x,y:(780+x/3,470+y/3); Q=lambda x,y:(260+x/2.6,700+y/2.6)
    T={'короб: верх наружн. перед':(K(618,215),Q(125,225)),'короб: верх внутр. перед':(K(783,280),Q(250,226)),'короб: низ внутр. перед':(K(768,466),Q(250,340)),'короб: низ наружн. перед':(K(598,395),Q(126,340)),
       'стекло центр':(K(688,325),Q(190,276)),'LED наружн. центр':(K(570,575),Q(207,422)),'LED внутр. центр':(K(671,606),Q(282,423)),'красный центр':(K(431,527),Q(115,415)),'окно LED верх внутр.':(K(720,535),Q(320,365)),'окно LED низ внутр.':(K(717,667),Q(316,458)),'ниша: верх внутр.':(K(830,568),Q(400,363)),'скос: низ внутр.':(K(912,722),Q(424,466)),'ниша: верх наружн. угол':(K(375,430),Q(77,366)),'губа: верх наружн.':(K(392,572),Q(72,448)),'угол низ':(K(425,690),Q(40,522)),'щиток верх угол':(K(342,95),Q(127,149))}
    for k,(p,q) in T.items(): X,e=tri((c91,p),(c12,q)); print(k.ljust(28),np.round(X,3),'невязка мм',e)
