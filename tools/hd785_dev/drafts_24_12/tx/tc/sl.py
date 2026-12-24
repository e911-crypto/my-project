"""sl.py pto|rear u1 u2 … — сечения поля плоскостями u, чёрно-белый лист (a = −w вправо у rear, w у pto)"""
import bpy, sys, numpy as np
import hd785_tc_case as C
from PIL import Image, ImageDraw
n=sys.argv[1]; us=[float(x) for x in sys.argv[2:]]; f=C.pto_field if n=="pto" else C.rear_field; st=2.0; h=int(820/st); a=-430+st*(np.arange(h+20)+.5); v=450-st*(np.arange(h)+.5); A,V=np.meshgrid(a,v); L=[]
for u in us:
    d=f(np.stack([np.full(A.size,u),V.ravel(),(A if n=="pto" else -A).ravel()],1)).reshape(A.shape); im=Image.fromarray(np.where(d<0,90,255).astype(np.uint8)); ImageDraw.Draw(im).text((5,5),"u %.0f"%u,fill=0); L.append(im)
c=3; r=(len(L)+c-1)//c; W,H=L[0].size; S=Image.new("L",(c*W,r*H),255)
for i,im in enumerate(L): S.paste(im,((i%c)*W,(i//c)*H))
S.save("sl.png"); print(S.size)
