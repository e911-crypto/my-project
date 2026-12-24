import sys,os; sys.path.insert(0,os.environ["R"]+"/tx/ac")
import bpy
import zp, hd785_hyd_accum as A
from PIL import Image, ImageDraw
import inspect
im=Image.open(os.environ["R"]+"/tx/ac/h165-0165.png").convert("RGB"); d=ImageDraw.Draw(im)
def M(sx,u,w,y): return (A.ORG[sx][0]+A.SY*u+A.CY*w)*1000,(A.ORG[sx][1]+A.CY*u-A.SY*w)*1000,(y+A.DY)*1000
oz=zp.oZ
def px(p):
    a,b=zp.uv(-1,p[0],p[1],p[2]); return a+oz[0]+763, b+oz[1]+1629
top=[(0,2.176),(-.3575,2.176)]
P=[px(M(1,u,0,y)) for u,y in ((0,2.176),(-.3575,2.176),(-.3575,1.265),(0,1.265),(0,2.176))]
print("УГЛЫ",[tuple(round(t) for t in q) for q in P])
xs=[p[0] for p in P]; ys=[p[1] for p in P]
b=(int(min(xs)-350),int(min(ys)-450),int(max(xs)+350),int(min(ys)+750))
im.crop(b).save(os.environ["R"]+"/tx/ac/zv0.png")
d.line(P,fill=(255,0,0),width=2)
im.crop(b).save(os.environ["R"]+"/tx/ac/zv1.png"); print("КАДР",b)
