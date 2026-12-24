import bpy, numpy as np, hd785_tc_valve as T
from skimage.measure import euler_number
from scipy import ndimage as ND
st=1.5; u=np.arange(-286,-118,st); v=np.arange(T.V0-6,T.V0+74,st); w=np.arange(-50,266,st); G=np.stack(np.meshgrid(u,v,w,indexing="ij"),-1).reshape(-1,3)
d=T.body_field(G).reshape(len(u),len(v),len(w)); d[:, (v<T.V0)]=9; d[u<T.U(T.X0)]=9; d[u>T.U(T.X1)]=9; UU,VV,WW=np.meshgrid(u,v,w,indexing="ij")
def g(d): s=np.pad(d<0,1); L,n=ND.label(s); return n, n-euler_number(s,connectivity=1)
print("0",g(d))
d0=d.copy()
for y,r,seg in ((T.Ym,12.5,[(930,1000),(1000,1040),(1040,1060),(1060,1075),(1075,1085),(1085,1100),(1100,1120),(1120,1210),(1210,1300),(1300,1400)]),(T.Yt,16,[(930,1070),(1070,1200),(1200,1300),(1300,1420),(1420,1520)]),(T.Ys,16,[(930,1020),(1020,1140),(1140,1250),(1250,1350),(1350,1520)])):
    if y!=T.Ym: break
    q=np.hypot(VV-T.V0-T.HA,WW-T.W(y))-r
    for a,b in seg: d=np.where((q<0)&(UU>T.U(a))&(UU<T.U(b)),9,d); print(y,a,b,g(d))
from PIL import Image
o=[]
for x in (1070,1085,1100,1130):
    i=int(np.argmin(abs(u-T.U(x)))); s=(d0[i]<0); o.append(np.kron(s[::-1],np.ones((4,4)))*200)
Image.fromarray(np.concatenate(o,0).astype(np.uint8)).save("g3.png")
