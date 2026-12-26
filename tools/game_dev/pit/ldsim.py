import math,sys
W=3.3; PI=math.pi
def wrap(a): return (a+PI)%(2*PI)-PI
class A: pass
def go(a,pts,back,vmax,name,log):
    i=0;v=0;t=0;dt=1/60
    while i<len(pts) and t<200:
        t+=dt
        h=a.yaw+(PI if back else 0); hx,hz=math.sin(h),math.cos(h)
        tx,tz=pts[i][0]-a.x,pts[i][1]-a.z; L=math.hypot(tx,tz); dot=tx*hx+tz*hz
        last=i==len(pts)-1
        if L<(0.12 if last else 1.6) or (L<4 and dot<=0.02): i+=1; continue
        rem=L+sum(math.hypot(pts[k][0]-pts[k-1][0],pts[k][1]-pts[k-1][1]) for k in range(i+1,len(pts)))
        al=wrap(math.atan2(tx,tz)-h)
        st=max(-.6,min(.6,math.atan2(2*W*math.sin(al),max(2,L))))
        if abs(al)>PI/2: st=math.copysign(.6,al)
        if back: st=-st
        a.s+=max(-dt*.9,min(dt*.9,st-a.s))
        want=min(vmax,math.sqrt(1.4*rem)+.05)
        v+=max(-2*dt,min(dt,want-v))
        s=-v if back else v
        a.yaw+=s/W*math.tan(a.s)*dt
        a.x+=math.sin(a.yaw)*s*dt; a.z+=math.cos(a.yaw)*s*dt
        log.append((a.x,a.z,a.yaw))
    print(f"{name:10s} t={t:5.1f} x={a.x:7.2f} z={a.z:8.2f} курс={math.degrees(wrap(a.yaw)):6.0f}")
def cycle(a,x,toe,paths,log):
    for n,p,b,v in paths(x,toe): go(a,p,b,v,n,log)
Z=-203.0
def P_old(x,toe):
    return [("подход",[(x,toe-13),(x,toe-8)],0,2.6),("копка",[(x,toe-3.2)],0,1.6),("врез",[(x,toe-2)],0,.7),
    ("назад",[(x+.3,toe-7),(x+2.2,toe-11.5),(x+5.2,toe-15.5)],1,2.4),("к бункеру",[(x-1,toe-9.5),(219,Z-8.5),(215.4,Z-3.9),(212.6,Z-1.2)],0,2.8),
    ("подъезд",[(210.4,Z-.2)],0,1.2),("разгр",[(208.45,Z)],0,.8),("отъезд",[(213.5,Z-.6),(217.8,Z-4.2),(221.5,Z-11),(x+1,toe-16)],1,2.2)]
if __name__=="__main__":
    a=A();a.x,a.z,a.yaw,a.s=225.,-232.,PI/2,0
    for c in range(3):
        print("цикл",c); cycle(a,226+2.2*(c%4),float(sys.argv[1]) if len(sys.argv)>1 else -210,P_old,[])
