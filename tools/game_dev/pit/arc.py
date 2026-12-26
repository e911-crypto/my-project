import math
Z=-203.;D=math.radians
def arc(p,yp,q,yq,back,n=200,k=1.0):
    s=-1 if back else 1; L=math.hypot(q[0]-p[0],q[1]-p[1])*k
    m0=(math.sin(yp)*s*L,math.cos(yp)*s*L); m1=(math.sin(yq)*s*L,math.cos(yq)*s*L)
    P=[]
    for i in range(n+1):
        t=i/n; a=2*t**3-3*t*t+1;b=t**3-2*t*t+t;c=-2*t**3+3*t*t;d=t**3-t*t
        P.append((a*p[0]+b*m0[0]+c*q[0]+d*m1[0],a*p[1]+b*m0[1]+c*q[1]+d*m1[1]))
    R=1e9;len_=0
    for i in range(1,n):
        ax,ay=P[i][0]-P[i-1][0],P[i][1]-P[i-1][1];bx,by=P[i+1][0]-P[i][0],P[i+1][1]-P[i][1]
        l=math.hypot(ax,ay);len_+=l;t=abs(math.atan2(ax*by-ay*bx,ax*bx+ay*by))
        if t>1e-6: R=min(R,l/t)
    return R,len_,min(x for x,_ in P),max(x for x,_ in P),min(z for _,z in P),max(z for _,z in P)
for toe in (-210,-206,-200):
  for x in (226,228.2,230.4,232.6):
    dig=(x,toe-2);B=(x+5.5,toe-14.5);G=(212.8,Z);T=(208.45,Z);C=(x,toe-15)
    r=[arc(dig,0,B,D(-45),1),arc(B,D(-45),G,D(-90),0),arc(T,D(-90),C,0,1),arc((216.4,-228.3),D(141),(x,toe-9),0,0,k=1.3)]
    print(toe,x,[f"R{q[0]:.1f} L{q[1]:.0f} x{q[2]:.0f}..{q[3]:.0f} z{q[4]:.0f}..{q[5]:.0f}" for q in r])
