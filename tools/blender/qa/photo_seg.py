from PIL import Image
import numpy as np, sys
from scipy import ndimage as nd
fn=sys.argv[1]
a=np.asarray(Image.open(fn).convert('L')).astype(float)
bg=a>=232
sil=~bg; lab,n=nd.label(sil); sz=nd.sum(sil,lab,range(1,n+1)); sil=lab==(np.argmax(sz)+1)
filled=nd.binary_fill_holes(sil)
holes=filled&~sil                      # сквозные отверстия (виден фон)
lab,n=nd.label(holes)
print("THROUGH HOLES")
for i in range(1,n+1):
    m=lab==i; s=m.sum()
    if s<80: continue
    ys,xs=np.nonzero(m); cy,cx=ys.mean(),xs.mean()
    print("  c=(%.1f,%.1f) area=%d d_eq=%.1f bbox x%d-%d y%d-%d"%(cx,cy,s,2*np.sqrt(s/np.pi),xs.min(),xs.max(),ys.min(),ys.max()))
m=nd.uniform_filter(a,7); v=nd.uniform_filter(a*a,7)-m*m
mach=filled&(m>128)&(m<185)&(v<60)
mach=nd.binary_opening(mach,iterations=2)
lab,n=nd.label(mach)
print("MACHINED")
for i in range(1,n+1):
    mm=lab==i; s=mm.sum()
    if s<3000: continue
    f=nd.binary_fill_holes(mm); ys,xs=np.nonzero(f)
    print("  area=%d filled=%d bbox x%d-%d y%d-%d"%(s,f.sum(),xs.min(),xs.max(),ys.min(),ys.max()))
    inner=f&~mm; l2,n2=nd.label(inner)
    for j in range(1,n2+1):
        q=l2==j
        if q.sum()<500: continue
        ys,xs=np.nonzero(q); print("     opening area=%d bbox x%d-%d y%d-%d c=(%.1f,%.1f)"%(q.sum(),xs.min(),xs.max(),ys.min(),ys.max(),xs.mean(),ys.mean()))
out=np.zeros(a.shape+(3,),np.uint8); out[...]=255
out[filled]=(150,150,150); out[mach]=(90,170,255); out[holes]=(255,80,80)
Image.fromarray(out).crop((480,780,1520,1220)).save(sys.argv[2])
