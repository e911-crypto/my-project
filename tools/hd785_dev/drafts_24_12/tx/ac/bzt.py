import sys,os; sys.path.insert(0,os.environ["R"]+"/tx/ac")
import bpy, zp, numpy as np, hd785_frame_v3 as F
o=zp.oZ
def pt(x,y): return (x/3+130+671-763, y/3+190+1486-1629)
for n,(x,y) in {"ребро 1":(1200,340),"ребро 2":(1090,473),"ребро 3":(985,600),"верх 1":(1060,300),"верх 2":(1140,345)}.items():
    r=[]
    for X0 in (800,900,950,1000,1012):
        X,z,Y=zp.solve(-1,o,pt(x,y),"X",X0); r.append("x%d: z%4.0f y%4.0f"%(X0,z,Y))
    print("Т %-9s"%n," | ".join(r))
print("Т контур UP (z,y):",[tuple(np.round(p,3)) for p in F.UP])
print("Т контур LOW (z,y):",[tuple(np.round(p,3)) for p in F.LOW])
# сечение наружной грани модели по полю на высотах
fn=F.tower_fn(False)
for y in (1.9,2.0,2.1,2.145,2.18,2.25,2.33,2.45):
    r=[]
    for z in (2.30,2.35,2.40,2.47,2.55,2.69,2.85):
        X=np.arange(1.12,0.70,-0.001); d=fn(np.c_[X,np.full_like(X,y),np.full_like(X,z)]); i=np.where(d<0)[0]; r.append("%.3f"%X[i[0]] if len(i) else "  —  ")
    print("Т y %.3f |x| при z 2.30 2.35 2.40 2.47 2.55 2.69 2.85:"%y,*r)
