import bpy, numpy as np, hd785_tc_valve as T
from skimage.measure import euler_number
from scipy import ndimage as ND
st=1.7; u=np.arange(-286,-118,st); v=np.arange(T.V0-6,T.V0+74,st); w=np.arange(-50,266,st); G=np.stack(np.meshgrid(u,v,w,indexing="ij"),-1).reshape(-1,3)
def g():
    d=T.body_field(G).reshape(len(u),len(v),len(w)); d[:, (v<T.V0)]=9; s=np.pad(d<0,1); L,n=ND.label(s); return n, n-euler_number(s,connectivity=1)
W=dict(T.WIN); T.WIN={}; P=T.PORT; 
d=T.body_field(G).reshape(len(u),len(v),len(w)); d[:, (v<T.V0)]=9; vd=~np.pad(d<0,1); L,n=ND.label(vd)
for k,pl in T.CORE.items():
    m=T.SD.poly2d(np.stack([G[:,2],G[:,0]],1),T.poly_wu(pl)).reshape(d.shape)<-2; j=int(np.argmin(abs(v-T.V0-36))); q=L[1:-1,1:-1,1:-1][:,j,:][m[:,j,:]]; print(k,np.unique(q,return_counts=True))
j=int(np.argmin(abs(v-T.V0-36))); k=L[1:-1,1:-1,1:-1]; print("K7",k[np.argmin(abs(u-T.U(1450))),j,np.argmin(abs(w-T.W(1110)))], n)
