from PIL import Image
import numpy as np
S="/tmp/claude-0/s/980377828174/scratchpad/"
a=np.array(Image.open(S+"cat/fig_81.png").convert("L"))<128; k=.5528
def cen(u,v,r=6):
    # центр малой окружности: рамка тёмных точек в окне
    w=a[v-r:v+r+1,u-r:u+r+1]; y,x=np.nonzero(w); return u-r+(x.min()+x.max())/2, v-r+(y.min()+y.max())/2
b=(200,330)
E=lambda p:(p[0]/2+b[0],p[1]/2+b[1])
# кромки палубы: c = v + 0.57735*u
def edge(pts):
    return [round(E(p)[1]+.57735*E(p)[0],1) for p in pts]
for n,(p) in {"н1":(944,482),"н2":(835,545),"н3":(752,594),"в1":(819,425),"в2":(734,474),"в3":(627,537),"в4":(639,578),"д1":(1220,323),"д2":(1134,372),"д3":(1010,315),"д4":(1118,253),"д5":(1202,205)}.items():
    u,v=E(p); c=cen(int(round(u)),int(round(v))); print(n,c,"c=%.1f"%(c[1]+.57735*c[0]))
# профиль тёмных точек поперёк развала: сумма вдоль направления оси x
H={}
ys,xs=np.nonzero(a[330:900,200:860]); u=xs+200; v=ys+330; m=(u>560)&(u<840); c=v+.57735*u; h,e=np.histogram(c[m],bins=np.arange(840,1080,1)); 
print([(int(e[i]),int(h[i])) for i in np.argsort(-h)[:16]])
