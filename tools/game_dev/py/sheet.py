import sys,glob
import cv2,numpy as np
out,cols,w,h=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); T=[]
for f in sys.argv[5:]:
    im=cv2.imread(f)
    if im is None: continue
    k=min(w/im.shape[1],h/im.shape[0]); im=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_AREA); c=np.full((h,w,3),30,np.uint8); c[:im.shape[0],:im.shape[1]]=im
    cv2.putText(c,f.split('/')[-1][-22:],(6,h-8),0,0.5,(0,255,255),1); T.append(c)
while len(T)%cols: T.append(np.full((h,w,3),30,np.uint8))
cv2.imwrite(out,np.vstack([np.hstack(T[i:i+cols]) for i in range(0,len(T),cols)]),[1,88])
