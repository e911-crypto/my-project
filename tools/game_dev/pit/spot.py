import numpy as np, math
from grow import H, lift, F
def L(x,z): return lift[np.round((np.asarray(z)+1000)/2).astype(int),np.round((np.asarray(x)+1000)/2).astype(int)]
def seg(p,a,b):
    a=np.array(a,float);b=np.array(b,float);t=np.clip(((p-a)@(b-a))/max((b-a)@(b-a),1e-9),0,1); return np.hypot(*(p-(a+(b-a)*t)))
def loop(E,f,s,Q):
    S=E+s*9.8-f; g=lambda a,b:S+f*a+s*b
    P=[Q]+[g(*w) for w in [(-27,3),(-22,8),(-18,13.5),(-15,18),(-10,21)]]+[g(-4+11*math.sin(a),11+11*math.cos(a)) for a in np.linspace(0,math.pi,5)]+[g(-17,0),S,g(-17,0),Q]
    return P
def flat(x,z,lev,r):
    a=np.arange(-r,r+.1,2); X,Z=np.meshgrid(x+a,z+a); h=H(X,Z); return abs(h-lev).max()
def find(E,f,s,Q,lev,verb=0):
    P=loop(E,f,s,Q); best=None; n=0
    for a in range(-70,8,2):
        for b in range(-46,62,2):
            p=E+f*a+s*b; d=np.hypot(*(p-E))
            if d<17 or d>60: continue
            if flat(p[0],p[1],lev,8)>.7: continue
            c=min(seg(p,P[i],P[i+1]) for i in range(len(P)-1))
            if c<9: continue
            # подъезд от узла по прямой — по ровному
            m=max(abs(float(H(*(Q+(p-Q)*t)))-lev) for t in np.linspace(0,1,20)); 
            if m>.8: continue
            n+=1; sc=d+max(0,14-c)*2+ (0 if a<-6 else 15)
            if best is None or sc<best[0]: best=(round(sc,1),a,b,p.round(1),round(d,1),round(c,1))
    return best,n
if __name__=='__main__':
    for k,(E,f,s,lev) in F.items():
        Q=E-f+s*9.8-f*33; print(k,'Q',Q.round(1)); print('  лучшее',find(E,f,s,Q,lev))
        for b in range(48,-48,-6): print('%4d'%b,' '.join('%5.1f'%(float(H(*(E+f*a+s*b)))-lev) for a in range(-72,30,6)))
    G={'FUEL':None}
