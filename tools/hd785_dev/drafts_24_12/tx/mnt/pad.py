# толщина накладки по рис. 442: лицо и задняя кромка — одна и та же дуга, сдвинутая на t по оси x машины
import numpy as np
from PIL import Image
from scipy.optimize import least_squares
from scipy.ndimage import distance_transform_edt as edt
im=np.array(Image.open("/tmp/claude-0/s/980377828174/scratchpad/w520/tx/mnt/442f.png"))<128
def px(x,y,z): return np.array([783.4+154.2*(x-z),980.4+178*((x+z)/2-y)])
def pts(b,cond):
    ys,xs=np.where(im[b[1]:b[3],b[0]:b[2]]); P=np.c_[xs+b[0],ys+b[1]].astype(float); return P[[cond(*p) for p in P]]
def arc(c,r,a):  # a: угол в плоскости (z вперёд, y вверх)
    dz,dy=r*np.cos(a),r*np.sin(a); return np.c_[c[0]-154.2*dz, c[1]+89*dz-178*dy]
def dist(P,Q): return np.sqrt(((P[:,None]-Q[None])**2).sum(2)).min(1)
A=np.linspace(-np.pi,np.pi,721)
sets={"верхняя, передний конец":( [(656,y) for y in range(651,656)]+[(657,650),(657,651),(658,649),(659,648),(659,647),(656,656),(657,656),(658,656),(659,656)],
                               [(654,y) for y in range(650,656)]+[(654,649),(655,649),(654,648)] )}
for n,(F,B) in sets.items():
    F,B=np.array(F,float),np.array(B,float)
    f=lambda q:np.r_[dist(F,arc(q[:2],q[2],A)),dist(B,arc((q[0]-154.2*q[3],q[1]-89*q[3]),q[2],A))]
    for r0 in (.022,.03,.038):
        s=least_squares(f,(661,651,r0,.02),x_scale=(1,1,.01,.01)); J=s.jac; cov=np.linalg.pinv(J.T@J)*max(s.cost*2/(len(s.fun)-4),.08)
        print(n,"центр",s.x[:2].round(2),"r мм %.1f"%(s.x[2]*1e3),"t мм %.1f ± %.1f"%(s.x[3]*1e3,1e3*cov[3,3]**.5),"невязка пкс %.2f"%np.sqrt(np.mean(s.fun**2)))
# верхняя кромка: прямые «лицо» и пара линий лонжерона
def line(P):
    P=np.array(P,float); a,b=np.polyfit(P[:,0],P[:,1],1); return a,b,np.std(P[:,1]-a*P[:,0]-b)
ys,xs=np.where(im[590:665,640:745]); P=np.c_[xs+640,ys+590]
def near(P,p,q,w): 
    a=(q[1]-p[1])/(q[0]-p[0]); d=P[:,1]-(p[1]+a*(P[:,0]-p[0])); return P[(abs(d)<w)&(P[:,0]>=p[0])&(P[:,0]<=q[0])]
L3=line(near(P,(661,645.5),(699,616.5),1.3)); L1=line(near(P,(667,635.5),(706,606.0),.9)); L2=line(near(P,(668,637),(698,613.8),.9))
for q in (670,680,690): print("x",q,"1:%.2f 2:%.2f 3:%.2f"%tuple(l[0]*q+l[1] for l in (L1,L2,L3)))
for n,l in (("от 1-й",L1),("от 2-й",L2)):
    s=L3[0]; d=np.mean([(L3[0]-l[0])*q+L3[1]-l[1] for q in (670,680,690)]); print(n,"t мм %.1f"%(1e3*d/(89-s*154.2)),"наклон",round(s,3))
