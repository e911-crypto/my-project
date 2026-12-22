import numpy as np, sys
from PIL import Image
_c={}
def A(n):
    if n not in _c: _c[n]=np.array(Image.open('n%d.png'%n).convert('L'))<128
    return _c[n]
def runs(v,o=0):
    v=np.concatenate([[0],v.astype(int),[0]]); d=np.diff(v); s=np.where(d==1)[0]; e=np.where(d==-1)[0]
    return [(o+(a+b-1)/2,b-a) for a,b in zip(s,e)]
def row(n,y,x0=0,x1=None):
    a=A(n); return runs(a[y,x0:x1],x0)
def col(n,x,y0=0,y1=None):
    a=A(n); return runs(a[y0:y1,x],y0)
def p(t,r): print(t,' '.join('%.1f/%d'%q for q in r))
