import sys,os; sys.path.insert(0,os.path.dirname(__file__)); import numpy as np, hil_ph as H
from scipy.optimize import least_squares
# уточнение камеры по экрану, ступице руля и строчке рамки
A=np.array([[-.108,1.204,.662],[.108,1.204,.662],[.108,1.080,.682],[-.108,1.080,.682],[.385,1.150,.505]]); B=np.array([[791,361],[1088,363],[1085,536],[792,529],[1545,460]],float)
f=lambda c:(H.proj(A,np.r_[c,1790.])-B).ravel(); c=np.r_[.12,1.318,-.62,10.5,-5.3,0,1790.]; print(np.abs(f(c[:6])).max())
import glb_pts  # noqa
sys.path.insert(0,"/tmp/claude-0/s/718508550657/scratchpad/m48/tools_py"); from coarse import load
T=[]
for nm,mt,V,F in load(sys.argv[1]):
    if nm.endswith("dash") and mt=="dash": T.append(V[F])
T=np.concatenate(T); m=(np.abs(T[:,:,0]).max(1)>.5)&(T[:,:,0].max(1)<0); T=T[m]; v0=T[:,0]; e1=T[:,1]-v0; e2=T[:,2]-v0
def hit(px):
    e,d=H.ray(np.array([px],float),c); d=d[0]; h=np.cross(d,e2); a=(e1*h).sum(1); a=np.where(abs(a)<1e-12,1e-12,a); s=e-v0; u=(s*h).sum(1)/a; q=np.cross(s,e1); w=(q@d)/a; t=(e2*q).sum(1)/a; ok=(u>=-1e-6)&(w>=-1e-6)&(u+w<=1+1e-6)&(t>.2); return e+d*t[ok].min() if ok.any() else np.full(3,np.nan)
O=[(104,346),(97,360),(92,375),(92,395),(97,410),(110,430),(130,450),(155,466),(190,475),(230,481),(262,482)]; I=[(127,354),(118,365),(114,380),(116,400),(125,420),(140,438),(160,454),(200,461),(240,468),(258,474),(244,455),(234,437),(226,418),(221,400),(219,385),(221,370),(228,357)]
for n,L in (("наруж",O),("нутро",I),("верх полосы",[(130,340),(250,343)]),("низ",[(130,492),(250,505)])): print(n,[tuple(hit(p).round(3)) for p in L])
