# Номерные знаки Казахстана (520×112 мм): белое поле, слева флаг и KZ, три цифры, три буквы, код области за чертой. Номера вымышленные
import sys,random
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np
F=sys.argv[1]; O=sys.argv[2]; r=random.Random(7); W,H=1040,224
def fit(tx,h,wmax):
    s=h; f=ImageFont.truetype(F,s); b=f.getbbox(tx); f=ImageFont.truetype(F,int(s*h/(b[3]-b[1]))); return f
def txt(im,tx,x,y,h,sx,col):
    f=fit(tx,h,0); b=f.getbbox(tx); g=Image.new('L',(b[2]-b[0]+8,b[3]-b[1]+8),0); ImageDraw.Draw(g).text((4-b[0],4-b[1]),tx,font=f,fill=255); g=g.resize((int(g.width*sx),g.height),Image.LANCZOS); im.paste(Image.new('RGB',g.size,col),(int(x-g.width/2),int(y-g.height/2)),g); return g.width
for i in range(14):
    im=Image.new('RGB',(W,H),(236,236,232)); d=ImageDraw.Draw(im); d.rounded_rectangle((5,5,W-6,H-6),20,outline=(24,24,26),width=6)
    d.rectangle((30,44,112,96),fill=(0,152,186)); d.ellipse((58,57,84,83),fill=(244,208,40)); txt(im,'KZ',71,140,46,0.95,(24,24,26))
    n='%03d'%r.randint(101,989); L='ABCDEHKMOPTXYZ'; s=''.join(r.choice(L) for _ in range(3)); txt(im,n,280,112,126,0.90,(18,18,20)); txt(im,s,612,112,126,0.85,(18,18,20)); d.line((826,6,826,H-7),fill=(24,24,26),width=6); txt(im,r.choice(['16','16','18','18','10','02']),925,112,112,0.95,(18,18,20))
    a=np.asarray(im).astype(float); rn=np.random.RandomState(i); z=np.asarray(Image.fromarray((rn.rand(9,40)*255).astype('uint8')).resize((W,H),Image.BICUBIC)).astype(float)/255; e=np.linspace(0,1,H)[:,None]; k=0.05+0.16*z*(0.4+0.9*e); a=a*(1-k[...,None])+np.array([118,104,84])*k[...,None]      # дорожная пыль, снизу гуще
    Image.fromarray(a.clip(0,255).astype('uint8')).save('%s/pl_%02d.png'%(O,i))
