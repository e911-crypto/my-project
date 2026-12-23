import bpy, sys, os
import numpy as np
import hd785_fuel_rails as F
from PIL import Image, ImageDraw
S=os.environ["S"]; im=Image.open(S+"/cat/fig_83.png").convert("RGB"); Z=2; im=im.resize((im.width*Z,im.height*Z)); d=ImageDraw.Draw(im)
def pj(s,p):
    x,y,z=p; q0,q1=s*x,s*z; K=F.K83; return F.O83[s][0]+K[0]*(q0+q1), F.O83[s][1]+K[1]*(q1-q0)-K[2]*y
OLD={1:(0.5,125.,327.),-1:(58.,185.,418.)}
for s in (1,-1):
    for nm,r,c in (("new",None,"red"),("old",OLD[s],"blue")):
        sv=dict(F.RAIL[s])
        if r: F.RAIL[s]=dict(xc=r[0],y=r[1],z=r[2])
        for n in range(1,7):
            o,X,U,_,A=F.axes(s); p=o+X*((n-3.5)*F.PITCH)
            a=pj(s,p+A*74); b=pj(s,p+A*97); d.line([a[0]*Z,a[1]*Z,b[0]*Z,b[1]*Z],fill=c,width=4)
            if n in(1,6): print(s,nm,n,np.round(a,1))
        F.RAIL[s]=sv
im.save(os.environ["R"]+"/n8/px/f83o.png"); print(im.size)
