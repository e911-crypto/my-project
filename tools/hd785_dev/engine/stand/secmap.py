"""python3 secmap.py деталь ось=значение u0,u1 v0,v1 шаг — карта «металл» в сечении (мм), через лучи вдоль оси"""
import sys;sys.path.insert(0,'/tmp/claude-0/s/704453742176/scratchpad/eng3/')
import _guard;_guard.cap(1200)
from eq import *; import numpy as np
part,ax,ur,vr,st=sys.argv[1:6]; ax,val=ax.split('=');val=float(val);A='xyz'.index(ax);u0,u1=map(float,ur.split(','));v0,v1=map(float,vr.split(','));st=float(st)
i=[k for k,n in enumerate(N) if part in n][0]; b=bvh(i); O=[q for q in range(3) if q!=A]; D=np.array([0.013,0.017,0.011]);D[A]=1.0;D/=np.linalg.norm(D)
def ins(p):
    k=0;q=p.copy()
    for _ in range(300):
        h=b.ray_cast(q.tolist(),D.tolist())
        if h[0] is None: break
        k+=1;q=np.array(h[0])+D*2e-6
    return k%2
us=np.arange(u0,u1+.1,st);vs=np.arange(v1,v0-.1,-st)
print(N[i],'сечение',ax,val,'по горизонтали','xyz'[O[1]],u0,'…',u1,'по вертикали','xyz'[O[0]])
for v in vs:
    s=''
    for u in us:
        p=np.zeros(3);p[A]=val;p[O[1]]=u;p[O[0]]=v;s+='#' if ins(p/1e3+np.array([1e-7,2e-7,3e-7])) else '.'
    print('%7.0f %s'%(v,s))
