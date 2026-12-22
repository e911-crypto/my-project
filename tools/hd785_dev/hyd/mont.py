import sys
from PIL import Image,ImageOps
ims=[]
for a in sys.argv[2:]:
    im=Image.open(f'fig/f{a}.png').convert('L'); b=ImageOps.invert(im).getbbox(); im=im.crop((max(0,b[0]-10),max(0,b[1]-10),b[2]+10,b[3]+10)); ims.append(im)
W=sum(i.size[0] for i in ims)+20*(len(ims)-1); H=max(i.size[1] for i in ims)
o=Image.new('L',(W,H),255); x=0
for i in ims: o.paste(i,(x,0)); x+=i.size[0]+20
o.save(sys.argv[1])
