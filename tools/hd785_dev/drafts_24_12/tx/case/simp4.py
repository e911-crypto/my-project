import os,time,numpy as np
exec(open(os.environ["R"]+"/tx/case/simp2.py").read().split("def run(")[0])
def unit(g): return g/np.maximum(np.linalg.norm(g,axis=1),1e-9)[:,None]
def proj(f,P,n=2,lim=.6):
    for _ in range(n):
        v=f(P); g=grad(f,P); d=-(v/np.maximum((g*g).sum(1),.09))[:,None]*g; l=np.linalg.norm(d,axis=1); P=P+d*np.minimum(1,lim/np.maximum(l,1e-9))[:,None]
    return P
def refine(P,F,N,f,ang=3.,tol=.04,lmin=1.2,rounds=6):
    F=F.astype(np.int64)
    for k in range(rounds):
        E=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); U,inv=np.unique(E,axis=0,return_inverse=True); inv=inv.reshape(3,-1).T
        A,B=P[U[:,0]],P[U[:,1]]; L=np.linalg.norm(A-B,axis=1); c=np.where(L>lmin)[0]; M=(A[c]+B[c])/2; gm=unit(grad(f,M)); ni=unit(N[U[c,0]]+N[U[c,1]]); a=np.degrees(np.arccos(np.clip((gm*ni).sum(1),-1,1)))
        fv=np.abs(f(M)); m=((a>ang)|(fv>tol))&(fv<.6); c=c[m]
        if not len(c): break
        Q=proj(f,M[m]); idx=np.full(len(U),-1); idx[c]=len(P)+np.arange(len(c)); P=np.r_[P,Q]; N=np.r_[N,unit(grad(f,Q))]
        e=idx[inv]; cnt=(e>=0).sum(1); out=[F[cnt==0]]
        z=cnt==3; a_,b_,c_=F[z].T; x,y,w=e[z].T; out+= [np.stack(t,1) for t in ((a_,x,w),(x,b_,y),(w,y,c_),(x,y,w))]
        for r in range(3):                                   # одно деление: ребро r; два: рёбра r и r+1
            i0,i1,i2=r,(r+1)%3,(r+2)%3
            z=(cnt==1)&(e[:,r]>=0); a_,b_,c_=F[z][:,i0],F[z][:,i1],F[z][:,i2]; x=e[z][:,r]; out+=[np.stack((a_,x,c_),1),np.stack((x,b_,c_),1)]
            z=(cnt==2)&(e[:,i2]<0); a_,b_,c_=F[z][:,i0],F[z][:,i1],F[z][:,i2]; x,y=e[z][:,i0],e[z][:,i1]; out+=[np.stack((x,b_,y),1)]
            s=np.linalg.norm(P[a_]-P[y],axis=1)<np.linalg.norm(P[x]-P[c_],axis=1); out+=[np.stack((a_[s],x[s],y[s]),1),np.stack((a_[s],y[s],c_[s]),1),np.stack((a_[~s],x[~s],c_[~s]),1),np.stack((x[~s],y[~s],c_[~s]),1)]
        F=np.concatenate(out)
    return P,F,N
def rep(name,P,F,N,f,b0,b1,s):
    Q=P[F]; c=Q.mean(1); k=((c>b0+3)&(c<b1-3)).all(1); Q=Q[k]; c=c[k]; ar=np.linalg.norm(np.cross(Q[:,1]-Q[:,0],Q[:,2]-Q[:,0]),axis=1)/2; ni=unit(N[F[k]].mean(1)); a=np.degrees(np.arccos(np.clip((ni*unit(grad(f,c))).sum(1),-1,1))); w=lambda t:100*ar[a>t].sum()/ar.sum()
    print("%-34s граней %6d | ошибка нормали >2° %.1f%% >5° %.1f%% >15° %.1f%% | %.0f с"%(name,k.sum(),w(2),w(5),w(15),time.time()-s),flush=True)

f=variant(3.0); s=time.time(); X,F,G=raw(f); P=X*1e3; b0=G.lo*1e3+4; b1=(G.lo+(np.array(G.n)-1)*G.step)*1e3-4; ins=((P>b0)&(P<b1)).all(1); P[ins]=proj(f,P[ins],3); N=unit(grad(f,P))
import sys
for dn,err in ((0,.05),(.03,.05),(.005,.05)):
    H=SD.slim_np((P/1e3).astype(np.float32),F,err*1e-3,nor=N.astype(np.float32),dn=dn) if dn else SD.slim_np((P/1e3).astype(np.float32),F,err*1e-3)
    H=H[((P[H].mean(1)>b0)&(P[H].mean(1)<b1)).all(1)]
    for ang,lmin,tol in ((4,1.6,.05),(6,1.6,.05),(8,2.0,.05),(6,2.4,.08)):
        P2,F2,N2=refine(P,H,N,f,ang=ang,lmin=lmin,tol=tol); rep("dn %g угол %g край %.1f доп %.2f"%(dn,ang,lmin,tol),P2,F2,N2,f,b0,b1,s)
