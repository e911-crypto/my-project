# Пара вырезов «эталон / игра»: para.py <кадр.png> <mashiny|zebra> <имя> x0 y0 x1 y1 [dx dy] — рамка в пикселях эталона 1344×756
import sys; sys.path.insert(0,'@S@/cv_site')
import cv2,numpy as np
S='@S@/'; f,k,nm=sys.argv[1:4]; x0,y0,x1,y1=map(int,sys.argv[4:8]); dx,dy=(map(int,sys.argv[8:10]) if len(sys.argv)>9 else (0,0))
g=cv2.imread(f); r=cv2.imread(S+'ref/cel/%s.jpg'%k); q=g.shape[1]/1344
a=r[y0:y1,x0:x1]; b=g[int((y0+dy)*q):int((y1+dy)*q),int((x0+dx)*q):int((x1+dx)*q)]; z=1500/(x1-x0); W,H=1500,int((y1-y0)*z)
a=cv2.resize(a,(W,H),interpolation=cv2.INTER_CUBIC); b=cv2.resize(b,(W,H),interpolation=cv2.INTER_AREA if b.shape[1]>W else cv2.INTER_CUBIC); cv2.imwrite(S+'m48/v/%s.png'%nm,np.vstack([a,np.full((8,W,3),255,np.uint8),b]))
