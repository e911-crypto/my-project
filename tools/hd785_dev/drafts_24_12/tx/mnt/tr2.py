# ось кольца траверсы над осью глаз: общая подгонка с наклоном агрегата 5,07 (и без него)
import numpy as np, json
from PIL import Image
from scipy.ndimage import gaussian_filter as G, map_coordinates as M
S="/tmp/claude-0/s/980377828174/scratchpad/"
z=json.load(open(S+"cat/zdata.json")); f=[q for q in z["figs"] if q["no"].startswith("F3300-008026")][0]
im=np.array(Image.open(S+"cat/fig_%s.png"%f["im"][0]["id"]).convert("L")).astype(float); B=G((im<128)*1.0,.6); k=.2645; a=np.radians(np.arange(0,360,1.5))
for t in (5.07,0.0):
    s,c=np.sin(np.radians(t)),np.cos(np.radians(t)); eb,eu,ew=np.array([.866,-.5])*k,np.array([0,-1.0])*k,np.array([.866,.5])*k
    U,V,W=eb*c-eu*s,-eb*s+eu*c,ew
    def sc(C,R): P=C[None]+R*np.cos(a)[:,None]*W+R*np.sin(a)[:,None]*V; return np.minimum(M(B,(P[:,1],P[:,0]),order=1),.45).mean()/.45
    E=[]
    for x,y in ((872,347),(1083.5,470)):
        o=[(sum(max(sc(np.array([X,Y])+U*q,R) for q in (0,4,8)) for R in (54,75)),X,Y) for X in np.arange(x-5,x+5.1,.5) for Y in np.arange(y-5,y+5.1,.5)]; o.sort(reverse=True); E.append(o[0]); print("  глаз %.2f %.1f %.1f"%o[0])
    m=np.array([(E[0][1]+E[1][1])/2,(E[0][2]+E[1][2])/2]); print("наклон %.2f, шаг глаз по x %.0f, по y %.0f"%(t,(E[1][1]-E[0][1])/W[0],(E[1][2]-E[0][2])/W[1]))
    for h in range(34,76,3):
        T=np.array([[sc(m+V*h+U*q,R) for q in range(-60,64,4)] for R in range(108,172,2)]); b=T.max(1); i=np.argsort(b)[::-1][:6]
        print("  h %d сумма %.2f | "%(h,(T**4).sum()),"; ".join("R%d u%+d %.2f"%(108+2*j,-60+4*T[j].argmax(),b[j]) for j in i))
