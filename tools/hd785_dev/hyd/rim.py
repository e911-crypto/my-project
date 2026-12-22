from phot import *
import cv2
S={'21':[(560,930),(1365,930)],'84':[(1378,1025),(495,1025)],'19':[(1484,968),(690,975)]}
def load(k):
    c,f=F[k]; im=Image.open(R+f).convert('RGB'); return np.asarray(im.resize((2016,1512),Image.LANCZOS) if im.size[0]!=2016 else im)
for k in S:
    a=load(k); h=cv2.cvtColor(a,cv2.COLOR_RGB2HSV); H,Sx,V=h[...,0],h[...,1],h[...,2]
    m=((H>12)&(H<33)&(Sx>95)&(V>45)).astype('uint8')
    for (u,v) in S[k]:
        r=190; x0,y0=u-r,v-r; q=m[y0:y0+2*r,x0:x0+2*r]
        q=cv2.morphologyEx(q,cv2.MORPH_CLOSE,np.ones((9,9),'uint8')); q=cv2.morphologyEx(q,cv2.MORPH_OPEN,np.ones((5,5),'uint8'))
        n,l,st,ce=cv2.connectedComponentsWithStats(q); i=1+np.argmax([st[j,4]*(np.hypot(ce[j][0]-r,ce[j][1]-r)<70) for j in range(1,n)])
        cs,_=cv2.findContours((l==i).astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); c=max(cs,key=len)[:,0,:]; hu=cv2.convexHull(c)[:,0,:]
        e=cv2.fitEllipse(hu.astype('float32')); print(k,(u,v),'центр %.1f %.1f'%(e[0][0]+x0,e[0][1]+y0),'оси %.1f %.1f угол %.0f'%(e[1][0],e[1][1],e[2]),'площадь',st[i,4])
        o=a[y0:y0+2*r,x0:x0+2*r].copy(); cv2.ellipse(o,e,(0,255,0),1); Image.fromarray(o).resize((760,760)).save('rim_%s_%d.png'%(k,u))
