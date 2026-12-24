# траверса 10 рис. 273: окружности в плоскости v–w (ось — вдоль машины); ищем центры и радиусы по черноте вдоль эллипса
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as G, map_coordinates as M
import glob,json
S="/tmp/claude-0/s/980377828174/scratchpad/"
z=json.load(open(S+"cat/zdata.json")); f=[q for q in z["figs"] if q["no"].startswith("F3300-008026")][0]; p=S+"cat/fig_%s.png"%f["im"][0]["id"]
im=np.array(Image.open(p).convert("L")).astype(float); print(f["no"],im.shape); B=G((im<128)*1.0,.7); k=.2645
a=np.radians(np.arange(0,360,2.0))
def ell(cx,cy,R): return cx+.866*k*R*np.cos(a), cy+.5*k*R*np.cos(a)-k*R*np.sin(a)
def find(x,y,Rs,d=9,n=6):
    o=[]
    for R in Rs:
        for cx in np.arange(x-d,x+d+.1,.5):
            for cy in np.arange(y-d,y+d+.1,.5):
                X,Y=ell(cx,cy,R); o.append((np.minimum(M(B,(Y,X),order=1),.5).mean(),cx,cy,R))
    o.sort(reverse=True); r=[]
    for q in o:
        if all(abs(q[3]-t[3])>3 or abs(q[1]-t[1])>1.6 or abs(q[2]-t[2])>1.6 for t in r): r.append(q)
        if len(r)>=n: break
    return r
for nm,x,y,Rs in (("глаз левый",870,344,range(44,92,2)),("глаз правый",1083,467,range(44,92,2)),("кольцо",978,394,range(100,160,2))):
    print(nm); [print("   чернота %.3f центр %.1f %.1f R %d"%q) for q in find(x,y,Rs)]
