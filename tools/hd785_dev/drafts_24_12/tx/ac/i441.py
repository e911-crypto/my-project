import os,sys,numpy as np
import isofit as I
from PIL import Image, ImageDraw
S=os.environ["S"]; im=Image.open(S+"/cat/fig_441.png").convert("RGB")
K=8
def crop(name,sg,pts):
    q=[I.proj((sg*x,y,z))[0] for _,(x,y,z) in pts]; cx=np.mean([p[0] for p in q]); cy=np.mean([p[1] for p in q]); b=(int(cx-75),int(cy-70),int(cx+75),int(cy+70))
    c=im.crop(b).resize((150*K,140*K),3); d=ImageDraw.Draw(c)
    for (n,_),p in zip(pts,q):
        u,v=(p[0]+.5-b[0])*K,(p[1]+.5-b[1])*K; col=(255,0,0) if n[0]=="A" else (0,90,255); d.ellipse((u-5,v-5,u+5,v+5),outline=col,width=2); d.text((u+7,v-5),n,fill=col)
    c.save(os.environ["R"]+"/tx/ac/i441_%s.png"%name)
crop("R_in",-1,[("A0",(.692,2.174,2.932)),("A1",(.692,2.174,2.345)),("B1",(.735,2.174,2.345)),("A2",(.692,2.116,2.345)),("B2",(.735,2.116,2.345))])
crop("L_out",1,[("A0",(1.004,2.174,2.932)),("A1",(1.004,2.174,2.345)),("B1",(.950,2.174,2.345)),("A2",(1.004,2.116,2.345)),("B2",(.950,2.116,2.345)),("A3",(1.004,2.116,2.932))])
