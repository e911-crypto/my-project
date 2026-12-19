import cv2, numpy as np, sys
from cam import proj
from cam2 import solve, P, XSIDE
name,side,f=sys.argv[1],int(sys.argv[2]),float(sys.argv[3])
x0=float(sys.argv[4]) if len(sys.argv)>4 else XSIDE
tag=sys.argv[5] if len(sys.argv)>5 else ''
import os
cf=f'{name}_camf{int(f)}.npy'
if os.path.exists(cf): p=np.load(cf)
else:
    p=solve(name,side,ffix=f); np.save(cf,p)
S=250; Z0,Z1,Y0,Y1=-5.6,2.4,2.0,5.25
W,H=int((Z1-Z0)*S),int((Y1-Y0)*S)
uu,vv=np.meshgrid(np.arange(W),np.arange(H))
# слева на картинке — перед (z растёт влево) для вида слева; для правого борта перед справа
z=(Z1-uu/S) if side>0 else (Z0+uu/S)
y=Y1-vv/S
X=np.stack([np.full(z.size,side*x0),y.ravel(),z.ravel()],1)
q=proj(p,X).astype(np.float32)
im=cv2.imread(P+name+'.jpg')
out=cv2.remap(im,q[:,0].reshape(H,W),q[:,1].reshape(H,W),cv2.INTER_CUBIC)
# шкала по краям: метки через 0,5 м
for zz in np.arange(-5.5,2.5,0.5):
    u=int((Z1-zz)*S) if side>0 else int((zz-Z0)*S)
    cv2.line(out,(u,H-14),(u,H-1),(0,0,255),2); cv2.putText(out,'%.1f'%zz,(u+3,H-3),0,0.4,(0,0,255),1)
for yy in np.arange(2.5,5.25,0.5):
    v=int((Y1-yy)*S); cv2.line(out,(0,v),(14,v),(0,0,255),2); cv2.putText(out,'%.1f'%yy,(16,v+4),0,0.4,(0,0,255),1)
cv2.imwrite(f'rect_{name}{tag}.png',out); print('ok',W,H)
