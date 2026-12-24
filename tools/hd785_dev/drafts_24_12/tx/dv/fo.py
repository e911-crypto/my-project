# наложение поля корпуса на разрезы B-B, C-C, A-A и печать габарита (без построения сеток)
import bpy,os,sys; import numpy as np
from PIL import Image
import hd785_hyd_demand as D
R=os.environ["R"]
g=np.meshgrid(np.arange(-6,307,3.),np.arange(-6,258,3.),np.arange(-6,163,3.),indexing="ij"); P=[a.ravel() for a in g]
s=D.body_sdf(*P)<0; print("габарит u,w,v:",[(round(float(a[s].min()),1),round(float(a[s].max()),1)) for a in P],"объём ≈ %.0f см³"%(s.sum()*.027), "место O",D.O)
def ov(img,f,x0,y0,k,name,pts):
    im=np.array(Image.open(R+"/tx/dv/"+img).convert("RGB")); h,w=im.shape[:2]; X,Y=np.meshgrid(np.arange(w),np.arange(h)); a=(X.ravel()-x0)/k; b=(Y.ravel()-y0)/k
    q=(D.body_sdf(*pts(a,b))<0).reshape(h,w); e=np.zeros_like(q); e[1:]|=q[1:]!=q[:-1]; e[:,1:]|=q[:,1:]!=q[:,:-1]
    im[q]=(im[q]*.75+np.array([120,220,120])*.25).astype(np.uint8); e2=e.copy(); e2[1:]|=e[:-1]; im[e2]=(255,0,180); Image.fromarray(im).save(R+"/tx/dv/"+name)
ov("secBB.png",None,487,24,2.952,"o_BB.png",lambda a,b:(a,b,np.full(a.shape,89.3)))
ov("secCC.png",None,487,147,2.952,"o_CC.png",lambda a,b:(a,np.full(a.shape,112.0),b))
ov("secAA.png",None,354,214,5.9,"o_AA.png",lambda a,b:(np.full(a.shape,16.6),b+112.0,a))
