"""python3 lst.py x0,y0,z0 x1,y1,z1 [исключить,…] — детали двигателя, у которых есть вершины в коробке (мм)"""
import sys;sys.path.insert(0,'/tmp/claude-0/s/704453742176/scratchpad/eng3/')
import _guard;_guard.cap(1200)
from eq import *; import numpy as np
a=sys.argv[1:]; ex=()
while a:
    lo=[float(q) for q in a[0].split(',')];hi=[float(q) for q in a[1].split(',')];a=a[2:]
    print('==',lo,hi)
    for i in box(np.array(lo)/1e3,np.array(hi)/1e3,('cylinder_block@',)):
        v,_=vt(i); m=((v*1e3>=lo)&(v*1e3<=hi)).all(1)
        if m.sum(): w=v[m]*1e3; print('  ',N[i][:54],np.round(w.min(0)).astype(int).tolist(),np.round(w.max(0)).astype(int).tolist())
