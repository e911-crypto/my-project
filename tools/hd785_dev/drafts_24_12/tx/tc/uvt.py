"""uvt.py u0 u1 v0 v1 [пкс/мм] [имя] — кусок разреза 9JB03518 в осях u, v (мм) с сеткой 10/50."""
import sys, numpy as np
from PIL import Image, ImageDraw
T="/tmp/claude-0/s/980377828174/scratchpad/w520/tx/tc/"; K=2.276
im=Image.open(T+"p-0099.pgm")
X0,YA=1870.0,1318.0
def crop(u0,u1,v0,v1,s=4.0,n="uvt",grid=True):
    b=(X0+u0*K,YA-v1*K,X0+u1*K,YA-v0*K); sz=(int((u1-u0)*s),int((v1-v0)*s)); g=im.transform(sz,Image.EXTENT,b,Image.BICUBIC); c=Image.new("RGB",sz,(255,255,255)); d=ImageDraw.Draw(c)
    for t in range(int(np.ceil(u0/10))*10,int(u1)+1,10):
        x=(t-u0)*s; d.line([(x,0),(x,c.height)],fill=(255,110,110) if t%50==0 else (255,218,218))
        if t%50==0: d.text((x+2,2),str(t),fill=(220,0,0))
    for t in range(int(np.ceil(v0/10))*10,int(v1)+1,10):
        y=(v1-t)*s; d.line([(0,y),(c.width,y)],fill=(110,110,255) if t%50==0 else (220,220,255))
        if t%50==0: d.text((2,y+1),str(t),fill=(0,0,220))
    q=np.array(c); q[np.array(g)<120]=0; Image.fromarray(q).save(T+n+".png"); return sz
if __name__=="__main__":
    a=[float(x) for x in sys.argv[1:5]]; print(crop(*a,float(sys.argv[5]) if len(sys.argv)>5 else 4.0,sys.argv[6] if len(sys.argv)>6 else "uvt"))
