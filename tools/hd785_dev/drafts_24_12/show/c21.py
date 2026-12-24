"""Камера IMG_1621 (левый борт): ободья, верх борта, нижний пояс; низ балки за шарниром"""
import numpy as np, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from cam3 import Cam, prj, c19, circ
import cam3
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro
k=2016/1300.
# точки фото 1300 px: центры и края закраин Ø1448 (верх/низ/лево/право), углы кузова — из модели (вид слева)
F=(376.5,614.5); 
P=[((2.417,1.345+.7239,2.85),(377,531)),((2.417,1.345-.7239,2.85),(377,671)),((2.417,1.345,2.85+.7239),(307,600)),((2.417,1.345,2.85-.7239),(446,602)),
   ((2.444,1.345+.7239,-2.10),(858,538)),((2.444,1.345-.7239,-2.10),(858,682)),((2.444,1.345,-2.10+.7239),(787,608)),((2.444,1.345,-2.10-.7239),(931,611))]
P=[(a,(b[0]*k,b[1]*k)) for a,b in P]
X=np.array([p[0] for p in P]); U=np.array([p[1] for p in P]); best=None
for f in (900,1300,1700):
    Rm=Ro.from_euler('y',90,degrees=True); t=-Rm.apply(np.array((11.,1.5,.5))*[1,-1,-1])
    r=least_squares(lambda v:(prj(v,X)-U).ravel(),np.r_[Rm.as_rotvec(),t,f],loss='soft_l1',f_scale=3,max_nfev=2000)
    if best is None or r.cost<best.cost: best=r
v=best.x; C=-(Ro.from_rotvec(v[:3]).inv().apply(v[3:6]))*[1,-1,-1]
print('f %.0f C %s невязка %.1f пкс'%(v[6],np.round(C,2),np.sqrt(((prj(v,X)-U)**2).sum(1).mean())))
def at(p,x):
    d=np.array([(p[0]-1008)/v[6],(p[1]-756)/v[6],1.0]); d=Ro.from_rotvec(v[:3]).inv().apply(d)*[1,-1,-1]; return C+d*(x-C[0])/d[0]
T=lambda u,w:(u/3+1330,w/3+540)
print('контроль: верх борта хвост (z -5.0..-5.6; y 4.29)',np.round(at((1168*k,321*k),2.584),3),'низ балки у шарнирн. пальца блокировки:')
for q in ((360,575),(500,531),(650,486),(800,440),(900,412)): print('  низ балки',q,np.round(at(T(*q),0.8065),3))
print('  хвостовой блок: перед-низ у борта',np.round(at(T(1258,212),2.60),3),' торец у борта низ-зад',np.round(at(T(1392,183),2.60),3))
