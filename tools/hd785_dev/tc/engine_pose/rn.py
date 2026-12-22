from ell import L
import numpy as np
def runs(v,o):
    v=np.concatenate([[0],v.astype(int),[0]]); d=np.diff(v); s=np.where(d==1)[0]; e=np.where(d==-1)[0]
    return ' '.join('%.1f/%d'%(o+(a+b-1)/2,b-a) for a,b in zip(s,e))
def row(f,y,a,b): return runs(L(f)[y,a:b],a)
def col(f,x,a,b): return runs(L(f)[a:b,x],a)
