import sys; sys.path.insert(0,sys.argv[1]); import cv2,numpy as np
f,o,x0,y0,x1,y1,k,g,st=sys.argv[2:11]; x0,y0,x1,y1,st=map(int,(x0,y0,x1,y1,st)); k=float(k); im=cv2.imread(f)[y0:y1,x0:x1]; im=np.clip((im/255.)**float(g)*255,0,255).astype('u1'); im=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC); h,w=im.shape[:2]
for x in range((x0+st-1)//st*st,x1,st): u=int((x-x0)*k); cv2.line(im,(u,0),(u,h),(0,220,255) if x%(st*5)==0 else (130,130,40),1); cv2.putText(im,str(x),(u+2,11),0,.42,(0,255,255),1)
for y in range((y0+st-1)//st*st,y1,st): u=int((y-y0)*k); cv2.line(im,(0,u),(w,u),(0,220,255) if y%(st*5)==0 else (130,130,40),1); cv2.putText(im,str(y),(2,u+12),0,.42,(0,255,255),1)
cv2.imwrite(o,im,[1,90]); print(im.shape)
