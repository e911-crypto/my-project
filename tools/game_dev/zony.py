# zony.py <эталон> <кадр> имя:x0,y0,x1,y1 … — яркость и цвет (Lab) по участкам, координаты в точках эталона
import sys; sys.path.insert(0,'@S@/cv_site')
import cv2,numpy as np
r=cv2.imread(sys.argv[1]); a=cv2.imread(sys.argv[2]); a=cv2.resize(a,(r.shape[1],r.shape[0]),interpolation=cv2.INTER_AREA)
def lab(x):
    q=cv2.cvtColor(x.astype(np.float32)/255,cv2.COLOR_BGR2LAB).reshape(-1,3); return '%s %s'%(q.mean(0).round(0).astype(int).tolist(),np.percentile(q[:,0],[5,50,95]).round(0).astype(int).tolist())
for z in sys.argv[3:]:
    n,b=z.split(':'); x0,y0,x1,y1=map(int,b.split(',')); print(f'{n:14s} эталон {lab(r[y0:y1,x0:x1]):38s} игра {lab(a[y0:y1,x0:x1])}')
