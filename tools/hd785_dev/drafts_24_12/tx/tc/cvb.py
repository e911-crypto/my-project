import bpy, numpy as np, hd785_tc_internals as I
from skimage import measure
from scipy import ndimage as N
f=I.cover_field(I.Z_PTO); h=1.5
ax=[np.arange(-470,-360,h),np.arange(-60,110,h),np.arange(-60,100,h)]
G=np.stack(np.meshgrid(*ax,indexing="ij"),-1).reshape(-1,3); d=f(G).reshape([len(a) for a in ax]); m=d<0
# где воздух за приливом: срезы по u
for u in (-464,-460,-457,-455,-452,-448,-440):
    i=np.abs(ax[0]-u).argmin(); L,n=N.label(~m[i]); s=[(int((L==k).sum()*h*h),[round(float(x),0) for x in (np.array(N.center_of_mass(L==k))*h+[-60,-60])]) for k in range(1,n+1)]; print(u,"пустоты (мм², центр v w):",s)
