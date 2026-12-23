from PIL import Image, ImageDraw
import math
S="/tmp/claude-0/s/980377828174/scratchpad/"
im=Image.open(S+"cat/fig_81.png").convert("RGB"); k=.5528; u0,v0=480.3,914.2
P=lambda x,y,z:(u0+.8660*k*(x+z), v0+.5*k*(z-x)-k*y)
print([tuple(round(q) for q in P(*p)) for p in ((-631,478,87),(631,478,87),(631,478,-87),(-631,478,-87))])
b=(200,330,860,900); Z=2; c=im.crop(b).resize(((b[2]-b[0])*Z,(b[3]-b[1])*Z),3); d=ImageDraw.Draw(c)
def L(pts,col):
    q=[((P(*p)[0]-b[0])*Z,(P(*p)[1]-b[1])*Z) for p in pts]; d.line(q,fill=col,width=1)
for y,col in ((478.5,(255,0,0)),(464,(0,140,255))):
    L([(-631.5,y,87),(631.5,y,87),(631.5,y,-87),(-631.5,y,-87),(-631.5,y,87)],col)
    for xc in (-398,0,398): L([(xc+a*85.5,y,e*52.5) for a,e in ((-1,-1),(1,-1),(1,1),(-1,1),(-1,-1))],col)
c.save(S+"w520/n8/new/val81.png"); print(c.size)
