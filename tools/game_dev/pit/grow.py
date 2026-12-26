import numpy as np, math
f=open('/tmp/claude-0/s/718508550657/scratchpad/m48/pit/h.bin','rb'); n=int(np.frombuffer(f.read(4),'<u4')[0])
A=np.frombuffer(f.read(),'<f4').reshape(3,n,n); h,orig,lift=A[0].copy(),A[1],A[2]
X,Z=np.meshgrid(-1000+2*np.arange(n),-1000+2*np.arange(n))
def H(x,z):
    u=(np.asarray(x)+1000)/2; v=(np.asarray(z)+1000)/2; i=np.floor(u).astype(int); j=np.floor(v).astype(int); a=u-i; b=v-j
    return (h[j,i]*(1-a)+h[j,i+1]*a)*(1-b)+(h[j+1,i]*(1-a)+h[j+1,i+1]*a)*b
PIT=dict(cx=-420,cz=-180,rx=420,rz=230,fe=.28)
def rp(t):
    th=-t*5; e=1-.72*t; return PIT['cx']+e*420*math.cos(th),PIT['cz']+e*230*math.sin(th)
def face(q,fv): 
    fv=np.array(fv)/np.hypot(*fv); s=np.array([-fv[1],fv[0]]); S=np.array(q)+fv*33; return S-s*9.8+fv,fv,s
th=-.375*5-.45; q2=(-420+.83*420*math.cos(th),-180+.83*230*math.sin(th))
F={'EX1':face((-472,-172),(-47,-7))+(-96,),'EX2':face(q2,(420*math.sin(th),-230*math.cos(th)))+(-36,)}
F['EX2']=face(q2,(420*math.sin(th),-230*math.cos(th)))+(-36,)
def prof(u):
    st=12/3.73+8; k=np.floor(u/st); return np.where(u<=0,0,k*12+np.minimum(12,(u-k*st)*3.73))
def toe(E,fv,s,lev,p):
    for fa in range(-6,160):
        P=[E+fv*fa+s*(p+(i-3)*4) for i in range(7)]
        if sum(H(x,z)>lev+2.5 for x,z in P)>=4: return fa
def meas(E,fv,s,lev,p,t,cut=False):
    o=E+fv*t+s*p; fa=(X-o[0])*fv[0]+(Z-o[1])*fv[1]; sb=(X-o[0])*s[0]+(Z-o[1])*s[1]
    u1=np.hypot(np.maximum(0,np.maximum(fa,-27-fa)),np.maximum(0,np.abs(sb)-17))
    u2=np.hypot(np.maximum(0,np.maximum(fa+33,-74-fa)),np.maximum(0,np.maximum(-6-sb,sb-42)))   # площадка: петля самосвала
    u=np.minimum(u1,u2); lim=lev+prof(u); near=np.hypot(X-o[0],Z-o[1])<120; m=near&(h>lim+.3)
    road=(m&(lift>0)).any() or (near&(u<9)&(lift>0)&(np.abs(h-lev)>2)).any(); v=((h-lim)[m]).sum()*4
    if cut: h[m]=lim[m]
    return v,road,m
def room(E,fv,s,lev,p,t):
    b=0;a=0
    for i in np.arange(-39,2.1,4):
        for j in np.arange(-4,42.1,4):
            x,z=E+fv*(t-35+i)+s*(p+j); a+=1; b+=lev-H(x,z)>1.6
    return b,a
if __name__=='__main__':
    for k,(E,fv,s,lev) in F.items():
        print(k,'E',E.round(1),'f',fv.round(3),'s',s.round(3))
        for p in (-34,0,34): print('  полоса',p,'профиль',[round(float(H(*(E+fv*a+s*p)))-lev,1) for a in range(0,120,6)], 'lift',[a for a in range(0,120,4) if lift[int((E[1]+fv[1]*a+s[1]*p+1000)/2),int((E[0]+fv[0]*a+s[0]*p+1000)/2)]>0])
        st=dict(a=0,p=0); tot=0
        for b in range(30):
            best=None; NO=[]
            for p in (0,-17,17,-34,34,-51,51,-68,68):
                t0=toe(E,fv,s,lev,p)
                if t0 is None: continue
                lo,hi=t0,t0+26
                for _ in range(6):
                    m=(lo+hi)/2
                    if meas(E,fv,s,lev,p,m)[0]<3460: lo=m
                    else: hi=m
                v,road,_=meas(E,fv,s,lev,p,hi); rm=room(E,fv,s,lev,p,hi)
                if road or v<2000 or v>6500 or rm[0]*25>rm[1]: 
                    NO.append((p,t0,round(hi,1),'дорога' if road else '',int(v),rm[0])); continue
                sc=t0+abs(p-st['p'])*.02
                if best is None or sc<best[0]: best=(sc,p,t0,hi)
            if best is None: print('  блок',b+1,'не берётся',NO); break
            _,p,t0,t=best; v,_,m=meas(E,fv,s,lev,p,t,True); st['p']=p; tot+=v
            print('  блок',b+1,'полоса',p,'подошва',t0,'→',round(t,1),'объём',int(v),'верх выемки',round(float(orig[m].max()),1),'E',(E+fv*(t-35)+s*p).round())
        print('  всего',int(tot))
