import cv2, numpy as np, sys
from cam import proj
P='/home/user/my-project/docs/reference/hd785_site/'
name,side,f,x0,Z0,Z1,Y0,Y1,S,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5]),float(sys.argv[6]),float(sys.argv[7]),float(sys.argv[8]),int(sys.argv[9]),sys.argv[10]
p=np.load(f'{name}_camf{f}.npy')
W,H=int((Z1-Z0)*S),int((Y1-Y0)*S)
uu,vv=np.meshgrid(np.arange(W),np.arange(H))
z=(Z1-uu/S) if side>0 else (Z0+uu/S); y=Y1-vv/S
X=np.stack([np.full(z.size,side*x0),y.ravel(),z.ravel()],1)
q=proj(p,X).astype(np.float32)
im=cv2.imread(P+name+'.jpg')
o=cv2.remap(im,q[:,0].reshape(H,W),q[:,1].reshape(H,W),cv2.INTER_CUBIC)
if side>0:
    lab=cv2.cvtColor(o,cv2.COLOR_BGR2LAB); cl=cv2.createCLAHE(3.0,(6,6)); lab[...,0]=cl.apply(lab[...,0]); o=cv2.cvtColor(lab,cv2.COLOR_LAB2BGR)
for zz in np.arange(np.ceil(Z0*5)/5,Z1,0.2):
    u=int(round((Z1-zz)*S)) if side>0 else int(round((zz-Z0)*S))
    cv2.line(o,(u,H-12),(u,H-1),(0,0,255),2); cv2.putText(o,'%.1f'%zz,(u+3,H-3),0,0.45,(0,0,255),1)
for yy in np.arange(np.ceil(Y0*5)/5,Y1,0.2):
    v=int(round((Y1-yy)*S)); cv2.line(o,(0,v),(12,v),(0,0,255),2); cv2.putText(o,'%.1f'%yy,(14,v+4),0,0.45,(0,0,255),1)
cv2.imwrite(out,o); print(out,W,H)
