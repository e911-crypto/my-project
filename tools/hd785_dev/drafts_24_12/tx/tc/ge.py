import bpy, numpy as np, hd785_tc_valve as T
from skimage.measure import euler_number
from scipy import ndimage as ND
st=1.7; u=np.arange(-286,-118,st); v=np.arange(T.V0-6,T.V0+74,st); w=np.arange(-50,266,st); G=np.stack(np.meshgrid(u,v,w,indexing="ij"),-1).reshape(-1,3)
def g():
    d=T.body_field(G).reshape(len(u),len(v),len(w)); d[:, (v<T.V0)]=9; s=np.pad(d<0,1); L,n=ND.label(s); return n, n-euler_number(s,connectivity=1)
print("всё",g()); C,W,P=dict(T.CORE),dict(T.WIN),list(T.PORT)
for k in C:
    T.CORE={k:C[k]}; T.WIN={n:q for n,q in W.items() if q[1]==k}; T.PORT=[]; print(k,list(T.WIN),g())
T.CORE=C; T.WIN={}; T.PORT=P; print("без окон",g())

