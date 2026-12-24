import os,io,contextlib,math,numpy as np
R=os.environ["R"]; g={}
with contextlib.redirect_stdout(io.StringIO()): exec(open(R+"/tx/ac/zp.py").read().split("R_=58.0")[0],g)
uv=g["uv"]; yaw=math.radians(21.3); c,s=math.cos(yaw),math.sin(yaw); P0=np.array(uv(1,1100,2450,2150))
def scr(w,y,u): return (np.array(uv(1,1100+(s*u+c*w)*100,2450+(c*u-s*w)*100,2150+y*100))-P0)/100
def iso(w,y,u): o=s*u+c*w; z=c*u-s*w; return np.array((0.866*(z-o),0.5*(z+o)-y))
print("цель на виде P: направление (0.72, 0.69), угол %.0f"%math.degrees(math.atan2(33.5,35)))
for dy in (0.0,0.707,0.94):
    h=math.sqrt(1-dy*dy); print("наклон вниз %.2f"%dy)
    for th in range(0,360,20):
        w,u=h*math.cos(math.radians(th)),h*math.sin(math.radians(th)); q=scr(w,-dy,u); i=iso(w,-dy,u); o=s*u+c*w; z=c*u-s*w; r=abs(o+z-dy)/math.sqrt(3)
        print("  θ %3d (w %.2f u %.2f): вид P угол %4.0f длина %.2f | изометрия угол %4.0f длина %.2f, кольцо b/a %.2f"%(th,w,u,math.degrees(math.atan2(q[1],q[0])),np.hypot(*q),math.degrees(math.atan2(i[1],i[0])),np.hypot(*i)*0.8165,r))
