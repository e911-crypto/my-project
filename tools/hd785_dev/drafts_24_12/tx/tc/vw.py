"""vw.py <front|rear|side|top> a0 a1 b0 b1 [пкс/мм] [имя] — виды 9JB03517 (900 dpi, 2,139 пкс/мм) в осях узла; a — вправо по листу (w / −w / u / −w), b — вверх (v; у вида сверху −u)."""
import sys, numpy as np
from PIL import Image, ImageDraw
T="/tmp/claude-0/s/980377828174/scratchpad/w520/tx/tc/"; K=2.139   # по точёным окружностям 83111 и шейке (scr/circ.py); было 2,1735
KX={"side":2.16}; KY={"top":2.217}   # у вида сбоку и сверху масштаб вдоль u подобран по двум фланцам (−424 и −102,5)
import glob; im=Image.open(glob.glob(T+"v9-*.pgm")[0])
C={"front":(1112.75,3608.5,1),"rear":(4728.0,3608.0,-1),"side":(3513.9,3608.0,1),"top":(4728.0,1704.0+102.5*2.217,-1)}
def crop(v,a0,a1,b0,b1,s=3.0,n="vw"):
    x0,y0,_=C[v]; kx=KX.get(v,K); ky=KY.get(v,K); b=(x0+a0*kx,y0-b1*ky,x0+a1*kx,y0-b0*ky); sz=(int((a1-a0)*s),int((b1-b0)*s)); g=im.transform(sz,Image.EXTENT,b,Image.BICUBIC); c=Image.new("RGB",sz,(255,255,255)); d=ImageDraw.Draw(c)
    for t in range(int(np.ceil(a0/10))*10,int(a1)+1,10):
        x=(t-a0)*s; d.line([(x,0),(x,c.height)],fill=(255,110,110) if t%50==0 else (255,222,222))
        if t%50==0: d.text((x+2,2),str(t),fill=(220,0,0))
    for t in range(int(np.ceil(b0/10))*10,int(b1)+1,10):
        y=(b1-t)*s; d.line([(0,y),(c.width,y)],fill=(110,110,255) if t%50==0 else (222,222,255))
        if t%50==0: d.text((2,y+1),str(t),fill=(0,0,220))
    q=np.array(c); q[np.array(g)<120]=0; Image.fromarray(q).save(T+n+".png"); return sz
if __name__=="__main__":
    a=[float(x) for x in sys.argv[2:6]]; print(crop(sys.argv[1],*a,float(sys.argv[6]) if len(sys.argv)>6 else 3.0,sys.argv[7] if len(sys.argv)>7 else "vw"))
