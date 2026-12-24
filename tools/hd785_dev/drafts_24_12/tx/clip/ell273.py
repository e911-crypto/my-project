"""Рис. 273, траверса: подбор изометрических окружностей (плоскость x–y) по линиям; k по шагу глаз 926 мм (или по размеру)."""
import cv2,os,numpy as np
from scipy.ndimage import distance_transform_edt as edt, map_coordinates as mc
a=cv2.imread(os.environ['S']+'/cat/fig_273.png',0); dt=edt(a>128)
t=np.linspace(0,2*np.pi,240,endpoint=False); C,S_=np.cos(t),np.sin(t)
def score(u,v,q):       # q = k·R, пкс
    U=u+.866*q*C; V=v+.5*q*C-q*S_; return np.mean(mc(dt,[V,U],order=1)<.75)
def scan(u0,v0,q0,q1,r=8,top=8,mn=.5):
    L=[]
    for q in np.arange(q0,q1,.25):
        for u in np.arange(u0-r,u0+r+.1,.5):
            for v in np.arange(v0-r,v0+r+.1,.5): L.append((score(u,v,q),u,v,q))
    L.sort(reverse=True); o=[]
    for l in L:
        if l[0]<mn: break
        if all(abs(l[1]-m[1])+abs(l[2]-m[2])>1.6 or abs(l[3]-m[3])>.8 for m in o): o.append(l)
        if len(o)>=top: break
    return o
for n,(u,v,a0,a1) in dict(глаз_R=(871,348,12,20),глаз_L=(1083.6,471,12,20),кольцо=(980,394,26,46)).items():
    print(n)
    for s,u_,v_,q in scan(u,v,a0,a1): print('  доля %.2f  центр %.1f %.1f  kR %.2f  R %.0f мм'%(s,u_,v_,q,q/.2651))
