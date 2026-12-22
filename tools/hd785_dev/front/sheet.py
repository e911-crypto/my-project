"""Лист 9JY03190 (Shop Manual стр. 159) в точках 300 dpi: серии тёмных пикселей и подгонка прямых. Растр: pdftoppm -r 300 -f 159 -l 159 -gray -png <мануал> $WORK/p159"""
import os
import numpy as np
from PIL import Image
im=np.array(Image.open(os.path.join(os.environ.get('WORK', 'front_work'), 'p159-0159.png')).convert('L'))<128
def runs(line,o=0):
    p=np.nonzero(line)[0]
    if len(p)==0: return []
    g=np.split(p,np.nonzero(np.diff(p)>1)[0]+1); return [(int(a[0]+o),int(a[-1]+o)) for a in g]
def edge(y0,y1,x0,x1,tol=1.5,step=1,horiz=False,it=6):
    """Прямая по тёмным пикселям в наклонной полосе: (y0,x0)->(y1,x1) - ожидаемые концы, полоса +-6 пкс, робастная подгонка. Возврат: x(y0), x(y1), сигма, число строк."""
    P=[]
    for y in range(min(y0,y1),max(y0,y1)+1,step):
        xc=x0+(x1-x0)*(y-y0)/(y1-y0); a=int(round(xc-6)); row=im[y,a:a+13] if not horiz else im[a:a+13,y]
        for r in runs(row,a):
            if r[1]-r[0]<=4: P.append((y,(r[0]+r[1])/2+0.5))
    P=np.array(P); k=np.polyfit(P[:,0],P[:,1],1); m=np.ones(len(P),bool)
    for _ in range(it):
        d=P[:,1]-np.polyval(k,P[:,0]); m=np.abs(d)<tol
        k=np.polyfit(P[m,0],P[m,1],1)
    d=P[m,1]-np.polyval(k,P[m,0]); return k,float(d.std()),int(m.sum())
