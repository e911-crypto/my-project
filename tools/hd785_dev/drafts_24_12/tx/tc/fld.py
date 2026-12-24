"""fld.py — дешёвая проба полей корпусов: сечения поля поверх листа. python3 fld.py pto|rear"""
import bpy, sys, numpy as np, time
import hd785_tc_case as C, uvt, vw
from PIL import Image
T=uvt.T; what=sys.argv[1]; f=C.pto_field if what=="pto" else C.rear_field
def tint(im,mask,col):
    a=np.array(im).astype(int); w=mask&(a.min(2)>150); a[w]=(a[w]*0.55+np.array(col)*0.45); Image.fromarray(a.clip(0,255).astype(np.uint8)).save(T+"tmp.png"); return Image.open(T+"tmp.png").copy()
def fld(P,H,W,kz=3):
    """Поле на прореженной сетке: узлы — уже прореженные; растянуть маску."""
    return f(P).reshape(H,W)
KZ=3
def sec_uv(w0,u0,u1,v0,v1,s,n):
    uvt.crop(u0,u1,v0,v1,s,"_a"); im=Image.open(T+"_a.png"); W,H=im.size; w,h=W//KZ,H//KZ; U,V=np.meshgrid(u0+(np.arange(w)+.5)*KZ/s,v1-(np.arange(h)+.5)*KZ/s); P=np.stack([U.ravel(),V.ravel(),np.full(U.size,float(w0))],1); d=f(P).reshape(h,w)
    d=np.array(Image.fromarray(d.astype(np.float32)).resize((W,H),Image.BILINEAR)); tint(im,d<0,(60,140,255)).save(T+n)
def sec_wv(u,a0,a1,b0,b1,s,n,view="front"):
    sg=1 if view=="front" else -1; vw.crop(view,a0,a1,b0,b1,s,"_a"); im=Image.open(T+"_a.png"); W,H=im.size; w,h=W//KZ,H//KZ; A,V=np.meshgrid(a0+(np.arange(w)+.5)*KZ/s,b1-(np.arange(h)+.5)*KZ/s); P=np.stack([np.full(A.size,float(u)),V.ravel(),sg*A.ravel()],1); d=f(P).reshape(h,w)
    d=np.array(Image.fromarray(d.astype(np.float32)).resize((W,H),Image.BILINEAR)); tint(im,d<0,(60,140,255)).save(T+n)
if __name__=="__main__":
    t=time.time()
    if what=="pto":
        sec_uv(0,-515,-95,-360,360,2.2,"g1.png"); sec_uv(-231.6,-515,-95,-360,450,1.6,"g6.png")
        for i,u in ((2,-405),(3,-355),(4,-200),(5,-110)): sec_wv(u,-430,430,-360,450,1.4,"g%d.png"%i,"front" if i<4 else "rear")
    else:
        sec_uv(0,-140,20,-360,360,3.0,"g1.png")
        for i,u in ((2,-100),(3,-60),(4,-20),(5,-3)): sec_wv(u,-430,430,-360,450,1.4,"g%d.png"%i,"rear")
    print("%.0f с"%(time.time()-t))
