import sys
from PIL import Image,ImageDraw
# zg.py fig x0 y0 x1 y1 k out step
f,x0,y0,x1,y1,k,out=sys.argv[1],*map(int,sys.argv[2:7]),sys.argv[7]; st=int(sys.argv[8]) if len(sys.argv)>8 else 10
im=Image.open(f).convert('L').crop((x0,y0,x1,y1)).resize(((x1-x0)*k,(y1-y0)*k),Image.NEAREST).convert('RGB'); d=ImageDraw.Draw(im)
for u in range((x0//st+1)*st,x1,st):
    d.line([((u-x0)*k,0),((u-x0)*k,im.size[1])],fill=(255,190,190) if u%50 else (255,90,90)); d.text(((u-x0)*k+2,2),str(u),fill=(200,0,0))
for v in range((y0//st+1)*st,y1,st):
    d.line([(0,(v-y0)*k),(im.size[0],(v-y0)*k)],fill=(190,190,255) if v%50 else (90,90,255)); d.text((2,(v-y0)*k+2),str(v),fill=(0,0,200))
im.save(out); print(im.size)
