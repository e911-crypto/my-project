# gridp.py plan|side a0 a1 z0 z1 k out  — лист 9JY03222 с сеткой 0,1 м в осях машины: план — x, z; бок — y, z (привязка аудита рамы: поперечная труба)
import sys
from PIL import Image,ImageDraw
s=243.8; U0=746.1; VT,UT=1022.5,1698.5   # труба: z −2,01; y 2,37
im=Image.open(__import__('os').environ['HD785_WORK']+'/h208-0208.png').convert('L'); m,a0,a1,z0,z1,k,out=sys.argv[1],*map(float,sys.argv[2:6]),int(sys.argv[6]),sys.argv[7]
ua=(lambda a:U0+a*s) if m=='plan' else (lambda a:UT-(a-2.37)*s); vz=lambda z:VT+(z+2.01)*s
u=sorted((ua(a0),ua(a1))); v=(vz(z0),vz(z1)); bx=tuple(int(round(q)) for q in (u[0],v[0],u[1],v[1]))
a=im.crop(bx).resize(((bx[2]-bx[0])*k,(bx[3]-bx[1])*k),Image.LANCZOS).convert('RGB'); d=ImageDraw.Draw(a); W,H=a.size
i=int(round(min(a0,a1)*10))
while i<=max(a0,a1)*10:
    x=(ua(i/10)-bx[0])*k; d.line([(x,0),(x,H)],fill=(255,150,150) if i%5 else (230,0,0)); d.text((x+2,2),'%.1f'%(i/10),fill=(200,0,0)); i+=1
i=int(round(z0*10))
while i<=z1*10:
    y=(vz(i/10)-bx[1])*k; d.line([(0,y),(W,y)],fill=(150,170,255) if i%5 else (0,0,230)); d.text((2,y+1),'%.1f'%(i/10),fill=(0,0,200)); i+=1
a.save(out)
