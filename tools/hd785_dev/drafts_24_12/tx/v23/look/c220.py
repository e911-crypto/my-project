import cv2,os,sys,numpy as np
S=os.environ['S']; a=cv2.imread(S+'/man/p600-0220.png',0)
u0,u1,v0,v1,k=map(float,sys.argv[1:6]); b=cv2.resize(a[int(v0):int(v1),int(u0):int(u1)],None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC); b=cv2.cvtColor(b,cv2.COLOR_GRAY2BGR)
for u in range(int(u0)//50*50+50,int(u1),50): cv2.line(b,(int((u-u0)*k),0),(int((u-u0)*k),8),(0,0,255),2); cv2.putText(b,str(u),(int((u-u0)*k)-14,22),0,.45,(0,0,255),1)
for v in range(int(v0)//50*50+50,int(v1),50): cv2.line(b,(0,int((v-v0)*k)),(8,int((v-v0)*k)),(0,0,255),2); cv2.putText(b,str(v),(10,int((v-v0)*k)+5),0,.45,(0,0,255),1)
cv2.imwrite(sys.argv[6],b); print(b.shape)
