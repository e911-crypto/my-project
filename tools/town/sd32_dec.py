import sys, numpy as np
from PIL import Image, ImageFont, ImageDraw, ImageFilter
Image.MAX_IMAGE_PIXELS=None
S='/tmp/claude-0/s/858335381994/scratchpad/'; import glob
im=Image.open(glob.glob(S+'sd32/out/hi*.png')[0]).convert('RGB'); W,H=im.size; print(W,H)
c=im.crop((int(W*620/1039),int(H*1076/1400),int(W*955/1039),int(H*1136/1400))); a=np.asarray(c).astype(float)
k=np.clip((190-a[...,0])/120,0,1); ys,xs=np.where(k>0.5); print(xs.min(),xs.max(),ys.min(),ys.max(),k.shape)
k=k[ys.min()-6:ys.max()+7, xs.min()-6:xs.max()+7]
A=Image.fromarray((k*255).astype('uint8')); w=1536; A=A.resize((w,int(A.size[1]*w/A.size[0])),Image.LANCZOS)
o=Image.new('RGBA',A.size,(255,255,255,0)); o.putalpha(A); o.save(S+'m48/game/assets/models/sd32/shantui.png'); print(o.size)
p=np.asarray(Image.open(S+'sd32/out/p1_s.jpg').convert('RGB'))
for n,(x,y) in {'отвал':(740,810),'капот бок':(560,620),'балка':(360,830),'палуба':(350,685),'бак':(320,655),'фара-короб':(585,530)}.items(): print(n,p[y-5:y+6,x-5:x+6].reshape(-1,3).mean(0).round())
q=np.asarray(Image.open('/home/user/my-project/docs/reference/sd32_2.jpg').convert('RGB'))
for n,(x,y) in {'щит':(48,230),'балка':(200,256),'капот':(155,195),'бак':(300,170)}.items(): print('фото2',n,q[y-3:y+4,x-3:x+4].reshape(-1,3).mean(0).round())
