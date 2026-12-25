import cv2,os,numpy as np
S=os.environ['S']; a=cv2.imread('/home/user/my-project/tools/hd785_dev/frame/ref/p208_9JY03222.png',0); K,C0=243.8,542.3; k=7
def crop(u0,u1,z0,z1,fu):
    v0,v1=int(607.24+K*(z0+2.01)),int(607.24+K*(z1+2.01)); u0,u1=int(u0),int(u1); b=cv2.cvtColor(cv2.resize(a[v0:v1,u0:u1],None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC),cv2.COLOR_GRAY2BGR)
    for z in np.arange(np.ceil(z0*10)/10,z1,.1): v=(607.24+K*(z+2.01)-v0)*k; cv2.line(b,(0,int(v)),(12,int(v)),(0,0,255),2); cv2.putText(b,'z%.1f'%z,(14,int(v)+5),0,.5,(0,0,255),1)
    for q in fu(u0,u1): cv2.line(b,(int((q[0]-u0)*k),0),(int((q[0]-u0)*k),12),(255,0,0),2); cv2.putText(b,q[1],(int((q[0]-u0)*k)-10,26),0,.5,(255,0,0),1)
    return b
fx=lambda s:(lambda u0,u1:[(C0+K*s*x,'x%.1f'%x) for x in np.arange(.4,1.1,.1) if u0<C0+K*s*x<u1])
fy=lambda u0,u1:[(1494.27+(2.37-y)*K,'y%.1f'%y) for y in np.arange(1.6,3.1,.1) if u0<1494.27+(2.37-y)*K<u1]
L=[crop(C0+K*.45,C0+K*.95,2.1,2.75,fx(1)),crop(1494.27+(2.37-2.75)*K,1494.27+(2.37-1.9)*K,2.1,2.75,fy)]
f=cv2.imread(S+'/cat/fig_379.png',0)
h=max(i.shape[0] for i in L); o=np.hstack([np.pad(i,((0,h-i.shape[0]),(0,10),(0,0)),constant_values=255) for i in L]); cv2.imwrite(S+'/cat/br7_208.png',o); print(o.shape)
g=cv2.imread(S+'/cat/fig_230.png',0)[350:475,450:520]; cv2.imwrite(S+'/cat/t7z.png',cv2.resize(g,None,fx=14,fy=14,interpolation=cv2.INTER_CUBIC)[::1,::1]); print(f.shape)
