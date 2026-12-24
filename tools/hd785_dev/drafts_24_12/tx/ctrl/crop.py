"""crop.py стр x0 y0 x1 y1 масштаб имя [шаг сетки пкс]"""
import sys
from PIL import Image, ImageDraw
p,x0,y0,x1,y1=map(int,sys.argv[1:6]); s=float(sys.argv[6]); n=sys.argv[7]; g=int(sys.argv[8]) if len(sys.argv)>8 else 100
i=Image.open("p-0%d.png"%p).convert("RGB").crop((x0,y0,x1,y1)); i=i.resize((int(i.width*s),int(i.height*s)),Image.LANCZOS); d=ImageDraw.Draw(i)
for t in range((x0//g+1)*g,x1,g): d.line([((t-x0)*s,0),((t-x0)*s,i.height)],fill=(255,150,150)); d.text(((t-x0)*s+2,1),str(t),fill=(220,0,0))
for t in range((y0//g+1)*g,y1,g): d.line([(0,(t-y0)*s),(i.width,(t-y0)*s)],fill=(150,150,255)); d.text((1,(t-y0)*s+1),str(t),fill=(0,0,220))
i.save(n+".png"); print(i.size)
