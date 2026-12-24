# наложение контуров модели (r328.png) на лист стр. 328, вид справа
import os, math, sys, subprocess, numpy as np
from PIL import Image
R=os.environ["R"]; Image.MAX_IMAGE_PIXELS=None
f=R+"/tx/mnt/p328w.png"
x0,y0,w,h=[int(v*2.481*3) for v in (530,670,310,260)]
if not os.path.exists(f):
    subprocess.run(["pdftoppm","-r","900","-f","328","-l","328","-gray","-x",str(x0),"-y",str(y0),"-W",str(w),"-H",str(h),"docs/reference/hd785_manual/HD785-7_shop_manual.pdf",R+"/tx/mnt/p328w"],check=True)
    import glob; Image.open(glob.glob(R+"/tx/mnt/p328w*.pgm")[0]).save(f)
k,ox,oy=map(float,sys.argv[1:4]); ox+=int(540*2.481*3)-x0; oy+=int(790*2.481*3)-y0
P=np.array(Image.open(f)); N=np.array(Image.open(R+"/tx/mnt/r328.png").convert("RGB")).astype(int)
E=(np.abs(np.diff(N,axis=0,prepend=N[:1])).max(2)>40)|(np.abs(np.diff(N,axis=1,prepend=N[:,:1])).max(2)>40)
# пиксель карты: x = (1200-col) мм, z = 200+1000-row мм (1 мм/пкс)
a=math.radians(5.07); H,W=P.shape; Y,X=np.mgrid[0:H,0:W]; dx,dy=(X-ox)/k,(Y-oy)/k
bx,by,ux,uy=-math.cos(a),math.sin(a),-math.sin(a),-math.cos(a)
x=703.5+dx*bx+dy*by; z=79.0+dx*ux+dy*uy
c=np.round(1200-x).astype(int); r=np.round(1200-z).astype(int); ok=(c>=0)&(c<2400)&(r>=0)&(r<2000); M=np.zeros((H,W),bool); M[ok]=E[r[ok],c[ok]]
o=np.stack([P]*3,2).astype(float); o=255-(255-o)*0.8; o[M]=o[M]*0.25+np.array([230,30,30])*0.75; Image.fromarray(o.astype(np.uint8)).save(R+"/tx/mnt/o328w.png"); print(W,H)
