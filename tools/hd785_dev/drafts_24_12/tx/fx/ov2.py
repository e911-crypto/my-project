import bpy,os,numpy as np,cv2
from PIL import Image
import hd785_frame_dims as D
S=os.environ["S"];o_=os.environ["R"]+"/tx/fx/"
XF=float(os.environ.get("XF",-(D.POST_XI-0.0)))
H={(4.309,2.925):(745.6,818.2),(4.309,2.845):(745.7,841.6),(4.309,2.765):(745.4,865.4),(4.481,2.925):(702.6,842.6),(4.481,2.845):(702.4,866.4),(4.481,2.765):(702.2,890.0)}
c=np.cos(np.pi/6); A=[];B=[]
for (z,y),(u,w) in H.items(): A+=[[c*(XF-z),1,0],[.5*(XF+z)-y,0,1]]; B+=[u,w]
s=np.linalg.lstsq(np.array(A),np.array(B),rcond=None)[0]; r=(np.array(A)@s-B).reshape(-1,2); print("ИТОГ масштаб %.1f u0 %.1f v0 %.1f невязка макс %.2f"%(*s,abs(r).max()))
P=np.load(o_+"fr.npy"); x,y,z=P.T; k=4; x0,y0,W,Hh=690,740,460,560
u=(s[1]+s[0]*c*(x-z)-x0)*k; w=(s[2]+s[0]*(.5*(x+z)-y)-y0)*k; d=x*1+(-1)*(-z)*1.0; dep=(x+z)*.5774+y*.5774           # ближе к зрителю — больше x, z, y
m=(u>0)&(u<W*k-1)&(w>0)&(w<Hh*k-1); ui,wi,de=u[m].astype(int),w[m].astype(int),dep[m]; Zb=np.full((Hh*k,W*k),-9.0,np.float32); i=np.argsort(de); Zb[wi[i],ui[i]]=de[i]
Zb=cv2.dilate(Zb,np.ones((7,7),np.uint8)); Zb=cv2.medianBlur(Zb,5)
gx=cv2.Laplacian(cv2.GaussianBlur(Zb,(5,5),0),cv2.CV_32F,ksize=3); E=(abs(gx)>0.02)
b=np.array(Image.open(S+"/cat/fig_664.png").convert("L").crop((x0,y0,x0+W,y0+Hh)).resize((W*k,Hh*k),Image.LANCZOS)); im=np.stack([b]*3,-1); im[E&(im[...,0]>120)]=(255,150,120)
for uu in range(700,x0+W,50): im[:,(uu-x0)*k]=(190,210,255)
for vv in range(750,y0+Hh,50): im[(vv-y0)*k,:]=(190,210,255)
Image.fromarray(im[:360*k,240*k:]).save(o_+"ov2.png"); print("ИТОГ",s)
