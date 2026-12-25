# Распределение яркости внутри крон и изгороди: krona.py <кадр.png|jpg> <x0 y0 x1 y1 …> (пиксели 1344×756)
import sys; sys.path.insert(0,'@S@/cv_site')
import cv2,numpy as np
im=cv2.imread(sys.argv[1]); im=cv2.resize(im,(1344,756),interpolation=cv2.INTER_AREA) if im.shape[1]!=1344 else im; B=list(map(int,sys.argv[2:]))
for i in range(0,len(B),4):
    x0,y0,x1,y1=B[i:i+4]; l=cv2.cvtColor(im[y0:y1,x0:x1].astype(np.float32)/255,cv2.COLOR_BGR2LAB).reshape(-1,3); L=l[:,0]; q=np.percentile(L,[5,15,25,50,75,90]).round(0); d=l[L<np.percentile(L,40)].mean(0).round(0); print(B[i:i+4],'L 5/15/25/50/75/90',q.astype(int).tolist(),'доля темнее 20: %.0f %%'%(100*(L<20).mean()),'тёмное ab',d[1:],'светлое ab',l[(L>np.percentile(L,60))].mean(0).round(0)[1:])
