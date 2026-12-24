"""vsl.py — проба поля корпуса 76611: сечения по высоте поверх разреза PDF 105 (синий = металл)"""
import bpy, sys, numpy as np
import hd785_tc_valve as T
from PIL import Image
im=np.array(Image.open("vl-0105.png").convert("L")); x0,x1,y0,y1=840,1640,640,1720; st=2; xs=np.arange(x0,x1,st)+.5; ys=np.arange(y0,y1,st)+.5; X,Y=np.meshgrid(xs,ys); out=[]
for h in (float(a) for a in sys.argv[1:]):
    d=T.body_field(np.stack([T.U(X).ravel(),np.full(X.size,T.V0+h),T.W(Y).ravel()],1)).reshape(X.shape)
    b=im[y0:y1:st,x0:x1:st]; b=np.minimum(b,im[y0+1:y1+1:st,x0+1:x1+1:st]); c=np.full(X.shape+(3,),255,np.uint8); c[d<0]=(150,190,255); c[b<140]=(0,0,0); out.append(c)
Image.fromarray(np.concatenate(out,1)).save("vs.png"); print(np.concatenate(out,1).shape)
