import cv2,os,numpy as np
S=os.environ['S']; a=cv2.imread(S+'/cat/fig_346.png',0); D=a[20:240,160:450].copy(); D[100:220,160-160:195-160]=255
M=a[390:580,240:470]
g=lambda im,s: cv2.GaussianBlur((im<128).astype(np.float32),(0,0),s)
# правая часть детали A: щит, ушко, болты — без кабеля
best=[]
for r in np.arange(1.45,1.85,.01):
    d=cv2.resize((D<128).astype(np.float32),None,fx=1/r,fy=1/r,interpolation=cv2.INTER_AREA); d=cv2.GaussianBlur(d,(0,0),1.0); m=g(M,1.0)
    if d.shape[0]>m.shape[0] or d.shape[1]>m.shape[1]: 
        m=cv2.copyMakeBorder(m,20,20,20,20,cv2.BORDER_CONSTANT); off=20
    else: off=0
    q=cv2.matchTemplate(m,d,cv2.TM_CCOEFF_NORMED); _,v,_,p=cv2.minMaxLoc(q); best.append((v,round(r,2),p[0]-off+240,p[1]-off+390))
best.sort(reverse=True); print(best[:6]); v,r,x0,y0=best[0]
f=lambda u,v:(x0+(u-160)/r,y0+(v-20)/r)
import sys; sys.path.insert(0,'tools/hd785_dev/frame'); import isofit as I
w=(1.77981417,-186.66367572,-469.59601182); bk=lambda u,v:((u-w[1])/w[0],(v-w[2])/w[0])
for n,(u,v_,z) in dict(бобышка=(286,62,2.926),бобышка30=(286,62,2.944),площ_лев=(292.2,57.5,2.926),площ_прав=(315.3,71.1,2.926)).items(): p=f(u,v_); print(n,np.round(p,1),np.round(I.solve(bk(*p),z=z),4))
k=124.248*1.77981417*r; print('k детали A',k,' полуширина прилива мм',15.2/2/k*1000,' толщина прилива',4/.866/k*1000,' вылет бобышки',6.2/.866/k*1000,4.5/.5/k*1000)
d=cv2.resize(D,None,fx=1/r,fy=1/r,interpolation=cv2.INTER_AREA); o=np.stack([a]*3,-1); 
for j in range(d.shape[0]):
    for i in range(d.shape[1]):
        if d[j,i]<170 and y0+j<1500: o[y0+j,x0+i]=(0,0,255) if o[y0+j,x0+i,0]>128 else (0,150,0)
cv2.imwrite(S+'/cat/regA.png',cv2.resize(o[385:570,240:470],None,fx=5,fy=5,interpolation=cv2.INTER_NEAREST))
