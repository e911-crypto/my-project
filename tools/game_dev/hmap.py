import sys,numpy as np; sys.path.insert(0,'@S@/cv_site'); import cv2
S='@S@/m48/'; b=open(S+'h.bin','rb').read(); n=1001; h=np.frombuffer(b[:n*n*4],np.float32).reshape(n,n); z=np.frombuffer(b[n*n*4:],np.uint8).reshape(n,n)
def ij(x,zz): return int((zz+1000)/2),int((x+1000)/2)
a,b0=ij(-560,-270); c,d=ij(-280,-90); f=h[a:c,b0:d]; print('дно: мин',f.min(),'площадь ниже -95:',(f<-95).sum()*4,'ниже -94',(f<-94).sum()*4)
im=np.clip((f+97.5)/5,0,1)*255; im=cv2.applyColorMap(im.astype(np.uint8),cv2.COLORMAP_TURBO); im[z[a:c,b0:d]==3]=(255,255,255); im=cv2.resize(im,None,fx=8,fy=8,interpolation=cv2.INTER_NEAREST)
for x in range(-560,-280,20): cv2.putText(im,str(x),((x+560)*4,12),0,.4,(0,0,0),1); cv2.line(im,((x+560)*4,0),((x+560)*4,im.shape[0]),(90,90,90),1)
for y in range(-270,-90,20): cv2.putText(im,str(y),(0,(y+270)*4+12),0,.4,(0,0,0),1); cv2.line(im,(0,(y+270)*4),(im.shape[1],(y+270)*4),(90,90,90),1)
cv2.imwrite(S+'v/hmap.png',im)
# пруд: ровная степь у бровки
g=np.hypot(*np.gradient(h,2.)); nat=(z==0)
import itertools
best=[]
for x,y in itertools.product(range(-900,60,20),range(-560,240,20)):
    i,j=ij(x,y); w=h[i-14:i+15,j-22:j+23]
    if w.shape!=(29,45) or not nat[i-18:i+19,j-26:j+27].all(): continue
    best.append((float(w.max()-w.min()),x,y,float(w.mean())))
best.sort(); print([tuple(round(q,1) for q in b) for b in best[:14]])
print('--- пруд у СВ бровки')
q=[b for b in best if -330<b[1]<60 and -480<b[2]<-330]; print([tuple(round(v,1) for v in b) for b in q[:12]])
P=lambda x,zz: h[ij(x,zz)]
# труба: от зумпфа вверх по борту
import math
for x1,y1 in[(-150,-430),(-200,-430),(-250,-440),(-100,-420)]:
    L=math.hypot(x1+338,y1+226); s=[]; 
    for k in range(int(L/6)+1): t=k*6/L; x=-338+(x1+338)*t; y=-226+(y1+226)*t; s.append((round(float(P(x,y)),0),int(z[ij(x,y)])))
    print((x1,y1),s)
