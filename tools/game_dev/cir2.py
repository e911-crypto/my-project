import sys,numpy as np; sys.path.insert(0,'@S@/cv_site'); import cv2
S='@S@/m48/'; m=cv2.imread(S+'game/assets/sky/cirrus.png').astype(np.float32)/255
py=[m]
while py[-1].shape[0]>4: py.append(cv2.resize(py[-1],None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA))
def lv(u,v,l):
    p=py[l]; n=p.shape[0]; P=np.pad(p,((1,1),(1,1),(0,0)),mode='wrap'); return cv2.remap(P,((u*n-.5)%n+1).astype(np.float32),((v*n-.5)%n+1).astype(np.float32),cv2.INTER_LINEAR)
def lod(u,v,L):
    o=0
    for l in range(0,8): w=np.clip(1-abs(L-l),0,1)[...,None]; o=o+(lv(u,v,l)*w if w.max()>0 else 0)
    return o
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); mix=lambda a,b,t:a+(b-a)*t
def view(yaw,ci_,lo,hi,off=(0,0),kf=(.45,1.),mul=.24):
    H,W=540,960; f=1/np.tan(np.radians(25)); y,x=np.mgrid[0:H,0:W]; dx=(x-W/2)/(H/2); dy=(H*.94-y)/(H/2); a=np.radians(yaw); X=dx*np.cos(a)+f*np.sin(a); Z=-dx*np.sin(a)+f*np.cos(a); n=np.sqrt(X*X+Z*Z+dy*dy); dX,dY,dZ=X/n,dy/n,Z/n
    el=np.maximum(dY,1e-3); t=9000/(el+.035); qx=dX*t+off[0]; qz=dZ*t+off[1]; ux=qx*.94+qz*.34; uy=-qx*.34+qz*.94
    L=mix(lo,hi,ss(.08,.75,el)); A=lod(ux/40000+.22,uy/40000,L); B=lod((ux*.8+uy*.6)/71000+.04,(uy*.8-ux*.6)/71000+.15,L)
    v=ss(.70-ci_*.55,1.10-ci_*.40,A[...,1]*.6+B[...,1]*.4); fib=A[...,2]*.6+B[...,2]*.4; c=v*mix(kf[0],kf[1],ss(.38,.72,fib))*mul*ss(.03,.26,el)
    sky=np.array([.78,.45,.20])*np.exp(-el*.2)[...,None]*.6+np.array([.9,.75,.6])*np.exp(-el*7)[...,None]*.5; im=sky*(1-c[...,None])+c[...,None]*np.array([1,.98,.96]); im[dY<0]=.3; return (np.clip(im,0,1)**(1/1.6)*255).astype(np.uint8)
r=[np.hstack([view(y,ci,5.2,3.4) for y in(140,40)]) for ci in(.3,.6)]; cv2.imwrite(S+'v/cir2.jpg',np.vstack(r),[1,92])
