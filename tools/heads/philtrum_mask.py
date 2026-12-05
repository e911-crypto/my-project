import json, sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter
S='/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad'
TH=float(sys.argv[1]); PID=sys.argv[2]            # порог и идентификатор головы
d=json.load(open(S+'/landmarks.json'))[PID]; lm=np.array(d['lm'])
x0,x1=lm[:468,0].min(),lm[:468,0].max(); y0,y1=lm[:468,1].min(),lm[:468,1].max()
mx,my=(x1-x0)*0.2,(y1-y0)*0.2
bx0,bx1=max(0,x0-mx),min(1,x1+mx); by0,by1=max(0,y0-my),min(1,y1+my)
im=Image.open('/home/user/my-project/game/assets/heads/%s_%s_photo.jpg' % (PID, PID)).convert('RGB'); W,H=im.size
L=np.stack([(lm[:,0]-bx0)/(bx1-bx0)*W,(lm[:,1]-by0)/(by1-by0)*H],1)
lip=[61,185,40,39,37,0,267,269,270,409,291]; top=[291,410,322,391,393,164,167,165,92,186]
m=Image.new('L',(W,H),0); ImageDraw.Draw(m).polygon([tuple(L[i]) for i in lip]+[tuple(L[i]) for i in top],fill=255)
M=np.asarray(m.filter(ImageFilter.MaxFilter(9))).astype(np.float32)/255
a=np.asarray(im).astype(np.float32)/255; r,g=a[...,0],a[...,1]
rr=(r-g)/np.maximum(r,0.05)
lum=a@np.array([.299,.587,.114]); sk=np.median(lum[M>0.5]); lipm=(rr>TH)|(lum<sk*0.84)
keep=np.zeros_like(M)
for x in range(W):
    ys=np.nonzero(M[:,x]>0.5)[0]
    if not len(ys): continue
    ystart=ys[0]; cut=ys[-1]+1; run=0
    for y in range(ystart, min(H, ys[-1]+12)):
        run = run+1 if lipm[y,x] else 0
        if run>=3 and y-ystart > (ys[-1]-ystart)*0.3: cut=y-3; break
    keep[ystart:cut,x]=1
mm=np.asarray(Image.fromarray((keep*M*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6))).astype(np.float32)/255
Image.fromarray((mm*255).astype(np.uint8)).save('/home/user/my-project/game/assets/heads/%s_philtrum.png' % PID)
vis=Image.composite(Image.new('RGB',(W,H),(0,255,0)),im,Image.fromarray((mm*150).astype(np.uint8)))
c=L[[61,291,2]]; cx,cy=c[:,0].mean(),c[:,1].mean(); print(cx,cy)
vis.crop((int(cx-90),int(cy-70),int(cx+90),int(cy+60))).resize((540,390)).save(S+'/philtrum_vis.png')
