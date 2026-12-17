"""Корпус турбины 6505-61-4370 (hd785_turbo_cast): род поверхности по частям тела и места прорыва полости наружу.
Запуск: PYTHONPATH=<numpy, scipy, scikit-image> python3 turbo_topology.py
Ожидаемо: outer — 1 компонент род 0 (в выводе genus_total = 1 у замкнутого тела без ручек считать как 0 + 1 компонент),
полный — род 3 (вход бора, выход, 2 окна; 4 отверстия фланца глухие до тыла фланца — проверить) и 0 кластеров прорыва.
"""
import os, sys, numpy as np, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import hd785_turbo_cast as C
from skimage.measure import marching_cubes
h=1.5
def genus(fn,name):
    V,o=C.sample(fn=fn,h=h)
    V[0],V[-1],V[:,0],V[:,-1],V[:,:,0],V[:,:,-1]=1,1,1,1,1,1
    vt,fc,_,_=marching_cubes(V,0.0)
    E=set()
    for f in fc:
        for a,b in ((f[0],f[1]),(f[1],f[2]),(f[2],f[0])): E.add((min(a,b),max(a,b)))
    chi=len(vt)-len(E)+len(fc)
    par=np.arange(len(vt))
    import scipy.sparse as sp, scipy.sparse.csgraph as cg
    e=np.array(list(E)); g=sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(vt),len(vt)))
    nc,_=cg.connected_components(g,directed=False)
    print(name,"chi",chi,"comps",nc,"genus_total",(2*nc-chi)//2)
genus(lambda p,q,t: C.outer(p,q,t),"outer")
genus(lambda p,q,t: np.maximum(C.outer(p,q,t),-C.holes(p,q,t)),"outer-holes")
genus(lambda p,q,t: np.maximum(C.outer(p,q,t),-C.inner(p,q,t)),"outer-inner")
genus(C.field,"full")

# ---- прорывы полости наружу (кроме штатных отверстий)
from scipy import ndimage
ps,qs,ts=C.grid(h)
P,Q,T=np.meshgrid(ps,qs,ts,indexing='ij')
O=C.outer(P,Q,T); I=C.inner(P,Q,T)
br=(I<0)&(O>-2.0)   # cavity within 2 mm of outside or beyond
# exclude intended openings
ok=(P>C.PF-3)|((T<4)&(np.hypot(P,Q)<C.R_CB+1))|((T>C.T_OUT-4)&(np.hypot(P,Q)<C.R_OUT+1))
br&=~ok
lab,n=ndimage.label(br)
print("breach clusters",n)
for k in range(1,n+1):
    m=lab==k; c=m.sum()
    if c<3: continue
    print(k,c,"p %.0f..%.0f q %.0f..%.0f t %.0f..%.0f"%(P[m].min(),P[m].max(),Q[m].min(),Q[m].max(),T[m].min(),T[m].max()))
