import bpy,numpy as np,sys
import hd785_frame_v3 as F
fn=F.tower_fn(False)
zc,yc=float(sys.argv[1]),float(sys.argv[2])
ys=np.arange(yc+0.060,yc-0.045,-0.005); xs=np.arange(0.86,1.04,0.006)
print("z",zc,"x от",xs[0]);
for y in ys:
    P=np.c_[xs,np.full(len(xs),y),np.full(len(xs),zc)]; v=fn(P)*1e3
    print("%.3f "%y+" ".join("%4.0f"%q for q in v))
