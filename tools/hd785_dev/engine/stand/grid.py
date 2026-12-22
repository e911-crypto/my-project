import sys
from PIL import Image,ImageDraw,ImageFont
i,b,z,o=sys.argv[1],[int(q) for q in sys.argv[2].split(',')],float(sys.argv[3]),sys.argv[4]; st=int(sys.argv[5]) if len(sys.argv)>5 else 10
im=Image.open('figs/%s.png'%i).convert('RGB').crop(b);im=im.resize((int(im.width*z),int(im.height*z)),Image.LANCZOS);d=ImageDraw.Draw(im)
f=ImageFont.load_default(13)
for x in range((b[0]//st+1)*st,b[2],st):
    X=(x-b[0])*z; d.line([(X,0),(X,im.height)],fill=(255,170,170) if x%50 else (255,60,60),width=1); (x%50==0 or st<10) and d.text((X+2,2),str(x),fill=(200,0,0),font=f)
for y in range((b[1]//st+1)*st,b[3],st):
    Y=(y-b[1])*z; d.line([(0,Y),(im.width,Y)],fill=(170,190,255) if y%50 else (60,90,255),width=1); (y%50==0 or st<10) and d.text((2,Y+2),str(y),fill=(0,0,200),font=f)
im.save(o)
