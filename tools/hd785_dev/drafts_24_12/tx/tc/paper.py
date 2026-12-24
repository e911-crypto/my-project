"""paper.py — проба на бумаге: профили PR поверх разреза 9JB03518 и попарные пересечения (shapely)."""
import sys, re, math, itertools
import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import Polygon, box
T="/tmp/claude-0/s/980377828174/scratchpad/w520/tx/tc/"
src=open(T+"part_a.py",encoding="utf-8").read().split("# ================================================================== помощники в мм")[0].split("def blades(")[0]
src=src.replace('"sleeve": [(-416.6, 57.3)','"sleeve": [(-416.5, 57.3)')
g={"math":math}; exec(src,g); PR=dict(g["PR"])
for i,(a,b) in enumerate(g["DISCS"]): PR["disc%d"%i]=[(a,155.2),(a,200),(b,200),(b,155.2)]
for i,(a,b) in enumerate(g["PLATES"]): PR["plate%d"%i]=[(a,159),(a,210),(b,210),(b,159)]
bt=lambda u,sg,r,d,L,tw=3.2,k=0.62:[(u,r-d),(u+sg*tw,r-d),(u+sg*tw,r-0.85*d),(u+sg*(tw+k*d),r-0.85*d),(u+sg*(tw+k*d),r+0.85*d),(u+sg*tw,r+0.85*d),(u+sg*tw,r+d),(u,r+d),(u,r+d/2),(u+sg*(tw-L),r+d/2),(u+sg*(tw-L),r-d/2),(u,r-d/2)]
B={"b_turb":bt(-250,1,135.2,12,30),"b_pump":bt(-121,1,262.5,10,40),"b_ret":bt(-52.1,1,127.3,10,50),"b_stat":bt(-237.3,-1,102.3,10,25),"b_shaft":bt(6.4,1,137,12,30),"b_hous":bt(-312,-1,240,12,35),"b_in":bt(-361,-1,107.5,16,55,4.5)}
PR["nut1"]=[(-147.2,65),(-147.2,85),(-144.2,88),(-133.7,88),(-130.7,85),(-130.7,65)]
PR["nut2"]=[(-130.5,65),(-130.5,85),(-127.5,88),(-116.7,88),(-113.7,85),(-113.7,65)]
PR["brg71"]=[(-113.7,65),(-113.7,107.35),(-77.35,107.35),(-77.35,65)]
PR["brg11550"]=[(-313.5,42.45),(-313.5,74.95),(-285.5,74.95),(-285.5,42.45)]
PR["pin"]=[(-336,156),(-336,196),(-300.5,196),(-300.5,156)]
PR["inshaft"]=[(-375.6,155.6),(-375.6,140),(-361,126),(-361,70),(-365,58),(-366,57),(-416.5,57),(-416.5,54),(-424,54),(-424,47.5),(-440,47.5),(-440,10),(-390.5,10),(-388,16.5),(-364,43),(-345,43),(-345,50),(-335.5,50),(-335.5,127),(-343.5,140),(-344.5,140),(-344.5,155.6)]
PR["rear"]=[(-125.5,284.5),(-125.5,300),(-118.5,300),(-118.5,294.5),(-110.5,294.5),(-110.5,300),(-102.5,300),(-102.5,340.7),(-89.3,340.7),(-87,277),(-71,258),(-22,258),(-14,270),(-12.5,306),(0,306),(0,242),(11.3,242),(11.3,230),(2.9,230),(-2,227),(-5.7,221.5),(-5.7,158),(-2.9,150),(-2.9,100),(-47,100),(-47,110),(-41.4,113),(-37,117),(-37,121),(-33.6,124),(-29,124.5),(-24.3,127.5),(-21,132),(-21,150),(-16,158.5),(-16.6,227),(-42,250),(-75,250),(-93,256),(-102,268),(-112,284.5)]
if __name__=="__main__":
    P={}
    for k,v in PR.items():
        p=Polygon(v)
        if not p.is_valid: print("НЕВЕРНЫЙ контур",k); p=p.buffer(0)
        P[k]=p
    skip={("pin","housing"),("pin","piston"),("plate0","case"),("plate1","case")}
    for a,b in itertools.combinations(P,2):
        q=P[a].intersection(P[b])
        if q.area>0.02 and (a,b) not in skip and (b,a) not in skip:
            x0,y0,x1,y1=q.bounds; print("ПАРА %-12s %-12s %.2f мм²  u %.1f…%.1f r %.1f…%.1f"%(a,b,q.area,x0,x1,y0,y1))
    hosts={"b_turb":("turbine","boss"),"b_pump":("pump","case"),"b_ret":("retainer","pump","guide"),"b_stat":("stator","race"),"b_shaft":("shaft","rear"),"b_hous":("housing","case"),"b_in":("inshaft","housing")}
    for b,pl in B.items():
        q0=Polygon(pl)
        for k,p in P.items():
            if k in hosts[b]: continue
            q=q0.intersection(p)
            if q.area>0.02: print("БОЛТ %-8s %-10s %.1f мм² %s"%(b,k,q.area,[round(x,1) for x in q.bounds]))
        h=P[hosts[b][-1]]; x=[c for c in pl]; tip=min(x,key=lambda c:c[0])[0] if pl[9][0]<pl[0][0] else max(x,key=lambda c:c[0])[0]
        r=(pl[7][1]+pl[0][1])/2; thr=box(min(tip,pl[0][0]),r-0.5,max(tip,pl[0][0]),r+0.5).intersection(h); print("  резьба %-8s в %-8s %.1f мм; головная часть детали свободна"%(b,hosts[b][-1],thr.area))
    # наложение: K 2,276; X0 1870; YA 1318 (300 dpi)
    im=Image.open(T+"p-0099.pgm").convert("RGB"); K=2.276; X0,YA=1870.0,1318.0; z=2
    def draw(u0,u1,r0,r1,name,s=5.0,low=False):
        sg=-1 if low else 1; v0,v1=(r0,r1) if not low else (-r1,-r0)
        b=(X0+u0*K,YA-v1*K,X0+u1*K,YA-v0*K); g=im.transform((int((u1-u0)*s),int((v1-v0)*s)),Image.EXTENT,b,Image.BICUBIC).convert("L"); a=np.array(g); c=np.full(a.shape+(3,),255,np.uint8); c[a<120]=(170,170,170); c=Image.fromarray(c); d=ImageDraw.Draw(c)
        f=lambda u,r:((u-u0)*s,(v1-sg*r)*s); col=[(220,0,0),(0,0,220),(0,140,0),(200,0,200),(200,120,0),(0,150,170),(120,0,220)]
        for i,(k,v) in enumerate(list(PR.items())+list(B.items())):
            pts=[f(*q) for q in v]; d.line(pts+[pts[0]],fill=col[i%7],width=2)
        for t in range(int(u0/10)*10,int(u1)+1,10): d.line([((t-u0)*s,0),((t-u0)*s,5 if t%50 else 14)],fill=(0,0,0)); d.text(((t-u0)*s+2,4),str(t),fill=(0,0,0))
        for t in range(int(r0/10)*10,int(r1)+1,10): y=f(u0,t)[1]; d.line([(0,y),(5 if t%50 else 14,y)],fill=(0,0,0)); d.text((8,y-5),str(t),fill=(0,0,0))
        c.save(T+name+".png")
    draw(-345,-120,115,280,"pa1"); draw(-345,-120,25,145,"pa2"); draw(-160,25,25,165,"pa3"); draw(-345,-120,115,280,"pa1l",low=True); draw(-345,-120,25,145,"pa2l",low=True)
