import os,io,contextlib,numpy as np
from PIL import Image,ImageDraw
Image.MAX_IMAGE_PIXELS=None
R=os.environ["R"]; g={}
with contextlib.redirect_stdout(io.StringIO()): exec(open(R+"/tx/ac/zp.py").read().split("R_=58.0")[0],g)
uv=g["uv"]; o=g["oP"]+np.array((2596,1985))+np.array((3,14))
A=np.radians(21.3); s,c=np.sin(A),np.cos(A); T=19.0
def pr(u,w,y): return uv(1,1061.5+T+s*u+c*w,2619.7+T+c*u-s*w,y+T)+o
C=[(2,-212),(2,-226),(10,-262),(24,-303),(48,-331),(80,-337),(203,-337),(203,-99),(128,-95),(92,-80),(70,-52),(68,-18),(10,-18)]
im=Image.open(R+"/tx/ac/h165-0165.png").convert("RGB"); b=(2820,1700,3420,2150); z=3; q=im.crop(b).resize(((b[2]-b[0])*z,(b[3]-b[1])*z),Image.LANCZOS); D=ImageDraw.Draw(q)
f=lambda p:((p[0]-b[0])*z,(p[1]-b[1])*z)
D.line([f(pr(u,w,2308)) for w,u in C+C[:1]],fill=(220,0,0),width=2)
# стенка башни |x| 1012: задний контур [190]
U=[(1812,2707),(1962,2642),(2091,2577),(2143,2545),(2241,2473),(2299,2408),(2331,2330),(2351,2266),(2344,2168)]
for X,col in ((1012,(0,90,255)),(1030,(0,170,90))): D.line([f(uv(1,X,a,y)+o) for a,y in U],fill=col,width=2)
for y in (2174,2116): D.line([f(uv(1,1005,a,y)+o) for a in (2344,2900)],fill=(200,120,0),width=2)
q.save(R+"/tx/ac/pltP.png"); print(q.size)
