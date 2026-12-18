import cv2,sys
im=cv2.imread(sys.argv[1],0)
x0,y0,x1,y1,f=map(float,sys.argv[2:7]); x0,y0,x1,y1=map(int,(x0,y0,x1,y1))
st=int(sys.argv[8]) if len(sys.argv)>8 else 20
c=im[y0:y1,x0:x1]; c=cv2.resize(c,None,fx=f,fy=f,interpolation=cv2.INTER_CUBIC)
c=cv2.cvtColor(c,cv2.COLOR_GRAY2BGR)
for y in range((y0//st+1)*st,y1,st):
    Y=int((y-y0)*f); cv2.line(c,(0,Y),(c.shape[1],Y),(255,200,200) if y%100 else (255,120,120),1)
    cv2.putText(c,str(y),(2,Y-2),0,0.35,(0,0,255),1)
for x in range((x0//st+1)*st,x1,st):
    X=int((x-x0)*f); cv2.line(c,(X,0),(X,c.shape[0]),(200,255,200) if x%100 else (120,255,120),1)
    cv2.putText(c,str(x),(X+2,10),0,0.35,(0,140,0),1)
cv2.imwrite(sys.argv[7],c)
