import sys,numpy as np; sys.path.insert(0,'@S@/cv_site'); import cv2
m=cv2.imread(sys.argv[1]).astype(np.float32)/255; N=m.shape[0]; ci_=float(sys.argv[3]) if len(sys.argv)>3 else .45
H,W=1080,1920; f=1/np.tan(np.radians(25)); y,x=np.mgrid[0:H,0:W]; dx=(x-W/2)/(H/2); dy=(H*.92-y)/(H/2); d=np.dstack([dx,dy,np.full_like(dx,f)]); d/=np.linalg.norm(d,axis=2,keepdims=True)
el=np.maximum(d[...,1],1e-3); t=9000/(el+.035); a=.9; qx=d[...,0]*t; qz=d[...,2]*t; ux=qx*np.cos(a)+qz*np.sin(a); uz=-qx*np.sin(a)+qz*np.cos(a)
P=np.pad(m,((1,1),(1,1),(0,0)),mode='wrap')
def smp(u,v,s): return cv2.remap(P,((u/s*N)%N+1).astype(np.float32),((v/s*N)%N+1).astype(np.float32),cv2.INTER_LINEAR)
A=smp(ux+9000,uz,40000.); B=smp(ux*.8+uz*.6+3000,-ux*.6+uz*.8+11000,71000.)
g=A[...,1]*.6+B[...,1]*.4; ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
v=ss(.78-ci_*.6,1.12-ci_*.45,g); fib=A[...,2]
c=v*(.12+.88*ss(.35,1.0,fib*.8+v*.3))*.62*ss(.03,.22,el)
sky=np.array([.78,.45,.20])*np.exp(-el*0.2)[...,None]*.6+np.array([.9,.75,.6])*np.exp(-el*7)[...,None]*.5
im=sky*(1-c[...,None])+c[...,None]*np.array([1,.98,.96]); im[d[...,1]<0]=.3
cv2.imwrite(sys.argv[2],(np.clip(im,0,1)**(1/1.6)*255).astype(np.uint8),[1,92])
