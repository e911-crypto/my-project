import bpy, numpy as np, hd785_tx_case as C
from scipy import ndimage as N
st=1.0
u=np.arange(150,370,st); v=np.arange(-265,-20,st); U,V=np.meshgrid(u,v,indexing="ij")
for w in (305.0,311.0,312.0,313.0):
    d=C.case_field(np.stack([U.ravel(),V.ravel(),np.full(U.size,w)],1).astype(float)).reshape(U.shape)
    a,n=N.label(d<0); b,m=N.label(d>=0)
    print("w",w,"тело:",n,"пустоты:",m)
    for i in range(1,m+1):
        q=b==i; ij=np.argwhere(q); print("   пустота",q.sum(),"u",u[ij[:,0].min()],u[ij[:,0].max()],"v",v[ij[:,1].min()],v[ij[:,1].max()])
