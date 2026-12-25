# concrete_cast.py — литой бетон: микрорельеф и трещинки с фотоскана hangar_concrete_floor (Poly Haven, CC0), цвет — серый товарный бетон, разводы и поры — расчётные, без стыка
import sys; sys.path.insert(0,'/tmp/claude-0/s/858335381994/scratchpad/cv_site')
import cv2,numpy as np,os
G=sys.argv[1]; I=G+'/assets/textures/hangar_concrete_floor/'; O=G+'/assets/textures/concrete_cast/'; os.makedirs(O,exist_ok=True); N=2048; r=np.random.default_rng(9)
a=cv2.imread(I+'diff.jpg').astype(np.float32); g=a.mean(2); w=lambda x,s: cv2.GaussianBlur(np.pad(x,256,mode='wrap'),(0,0),s)[256:-256,256:-256]; rel=np.clip(g/w(g,60),.6,1.5)
fx,fy=np.meshgrid(np.fft.fftfreq(N)*N,np.fft.fftfreq(N)*N); k=np.hypot(fx,fy); k[0,0]=1
def fbm(b,lo,hi):
    f=np.fft.fft2(r.standard_normal((N,N)))*k**(-b)*(k>=lo)*(k<=hi); q=np.real(np.fft.ifft2(f)); return (q/q.std()).astype(np.float32)
big=fbm(1.6,1,24); mid=fbm(1.2,12,160); fine=fbm(.7,150,900)
por=np.zeros((N,N),np.float32)
for x,y,s in zip(r.integers(0,N,2600),r.integers(0,N,2600),1.0+2.6*r.random(2600)**3): cv2.circle(por,(int(x),int(y)),int(round(s)),1,-1,cv2.LINE_AA)
por=cv2.GaussianBlur(por,(0,0),.7)
m=(rel**1.25)*(1+.050*big+.030*mid+.028*fine)*(1-.42*por); m/=m.mean(); base=np.array([143.,151.,157.],np.float32)/255; lin=base**2.2; warm=np.clip(.5+.35*big,0,1)[...,None]
c=lin*m[...,None]*(1+(np.array([-.05,0,.045],np.float32))*(warm-.5)); d=np.clip(c,0,1)**(1/2.2)*255; cv2.imwrite(O+'diff.jpg',d.astype(np.uint8),[1,95])
n=cv2.imread(I+'nor.jpg').astype(np.float32); gx=cv2.Sobel(np.pad(-por,4,mode='wrap'),cv2.CV_32F,1,0)[4:-4,4:-4]; gy=cv2.Sobel(np.pad(-por,4,mode='wrap'),cv2.CV_32F,0,1)[4:-4,4:-4]; n[...,2]-=gx*22; n[...,1]+=gy*22; cv2.imwrite(O+'nor.jpg',np.clip(n,0,255).astype(np.uint8),[1,95])
ro=np.clip(222+8*mid-10*(rel-1)*10,170,250); arm=np.dstack([np.zeros((N,N)),ro,255-120*por]); cv2.imwrite(O+'arm.jpg',arm.astype(np.uint8),[1,93]); print('ok',d.reshape(-1,3).mean(0)[::-1].round(0),d.std().round(1))
