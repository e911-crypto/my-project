"""python3 vb.py шаблон[,…] вид центр(мм) высота(мм) выход [W H] — рендер деталей двигателя из кэша"""
import sys;sys.path.insert(0,'/tmp/claude-0/s/704453742176/scratchpad/eng3/')
import _guard;_guard.cap(1200)
import numpy as np
from eq import *
pats=sys.argv[1].split(',');w=[float(q) for q in sys.argv[2].split(',')];c=np.array([float(q) for q in sys.argv[3].split(',')])/1e3;h=float(sys.argv[4])/1e3;W,H=(int(sys.argv[6]),int(sys.argv[7])) if len(sys.argv)>7 else (1200,900)
import os
it=[]
pal=[(0.82,0.82,0.80),(0.30,0.55,0.85),(0.90,0.60,0.25),(0.40,0.72,0.40),(0.85,0.40,0.40),(0.62,0.50,0.82),(0.30,0.72,0.74),(0.88,0.78,0.30)]
for k,p in enumerate(pats):
    for i in find(p): it.append((*vt(i),pal[k%8]))
clip=float(os.environ['CLIP'])/1e3 if 'CLIP' in os.environ else None
up=(0,1,0) if abs(w[1])<0.95*np.linalg.norm(w) else (1,0,0)
render(it,w,up,None,c,h,W,H,clip=clip,edge=0.0015).save(S+sys.argv[5])
