# Бесшовный снимок: края накладываются с нахлёстом, разрез идёт по линии наименьшей разницы, шов растушёван на 12 точек. python3 -I seamless.py цвет.jpg [нормали.jpg …] — одна линия разреза на все карты
import sys,os,numpy as np
sys.path.insert(0,'/tmp/claude-0/s/858335381994/scratchpad/cv_site')
import cv2
F=sys.argv[1:]; I=[cv2.imread(f).astype(np.float32) for f in F]; h,w=I[0].shape[:2]; o=w//5
def flat(a):      # крупный перепад яркости убирается, чтобы края сошлись по тону
    m=cv2.GaussianBlur(a,(0,0),w/7,borderType=cv2.BORDER_REFLECT); return a*(a.mean((0,1))/np.maximum(m,1))
I[0]=flat(I[0])
def cut(E):      # путь наименьшей ошибки сверху вниз
    C=E.copy()
    for y in range(1,len(C)): l=np.r_[1e18,C[y-1,:-1]]; r=np.r_[C[y-1,1:],1e18]; C[y]+=np.minimum(np.minimum(l,C[y-1]),r)
    x=int(C[-1].argmin()); P=[x]
    for y in range(len(C)-2,-1,-1): a=max(0,x-1); x=a+int(C[y,a:x+2].argmin()); P.append(x)
    return np.array(P[::-1])
def wrap(I,ax):
    if ax: I=[a.transpose(1,0,2) for a in I]
    W=I[0].shape[1]; L=[a[:,:o] for a in I]; R=[a[:,W-o:] for a in I]; E=((L[0]-R[0])**2).sum(2); E[:,:14]=1e9; E[:,-14:]=1e9; E=cv2.GaussianBlur(np.minimum(E,1e6),(0,0),1.5)+np.where(E>1e8,1e9,0); P=cut(E); x=np.arange(o)[None]; m=np.clip((x-P[:,None])/12.0+0.5,0,1)[...,None]; out=[]
    for a,l,r in zip(I,L,R): b=a[:,:W-o].copy(); b[:,:o]=r*(1-m)+l*m; out.append(b)
    return [a.transpose(1,0,2) for a in out] if ax else out
I=wrap(I,0); I=wrap(I,1)
for f,a in zip(F,I):
    a=cv2.resize(a,(w,h),interpolation=cv2.INTER_CUBIC).clip(0,255); print(os.path.basename(f),'шов верх/низ %.1f бок %.1f, рядом %.1f'%(np.abs(a[0]-a[-1]).mean(),np.abs(a[:,0]-a[:,-1]).mean(),np.abs(a[1:]-a[:-1]).mean())); t=f+'.tmp.jpg'; cv2.imwrite(t,a.astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,95]); os.replace(t,f)
