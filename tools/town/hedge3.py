# hedge3.py — изгородь и кусты, как на эталоне заказчика: стволики от земли, пучки листвы на веточках, сверху гуще, внизу просветы насквозь. Без сплошной сердцевины
import os,math,numpy as np
S=os.environ['S']; src=open(S+'/ph/hedge2.py').read(); exec(src[:src.index('def surf(')]); M={}; rng=np.random.default_rng(23)
def stick(a,b,ra,rb,n=3):      # веточка: призма
    d=b-a; L=np.linalg.norm(d)+1e-9; d=d/L; s=np.cross(d,[0,1,0] if abs(d[1])<.9 else [1,0,0]); s/=np.linalg.norm(s); t=np.cross(d,s); V=[];N_=[];F_=[]
    for c,r in((a,ra),(b,rb)):
        for i in range(n): q=s*math.cos(math.tau*i/n)+t*math.sin(math.tau*i/n); V.append(c+q*r); N_.append(q)
    for i in range(n): j=(i+1)%n; F_+=[[i,j,i+n],[j,j+n,i+n]]
    return V,N_,F_
def frame(dim,ell,step,nc):
    L,H_,W=dim; ST=[]; C=[]
    base=[np.array([x+rng.normal(0,.02),0,rng.normal(0,.05)]) for x in np.arange(-L/2+step/2,L/2,step)] if not ell else [np.array([rng.normal(0,.05),0,rng.normal(0,.05)]) for _ in range(4)]
    tips=[]
    for b in base:
        for _ in range(6 if not ell else 9):
            u=rng.uniform(-1,1,2); e=np.array([b[0]+u[0]*step*.75,H_*rng.uniform(.72,.93),u[1]*(W/2-.08)]) if not ell else None
            if ell: q=rng.normal(size=3); q[1]=abs(q[1])+.35; q/=np.linalg.norm(q); e=np.array([q[0]*(L/2-.1),H_*.45+q[1]*(H_*.52-.08),q[2]*(W/2-.1)])
            m=(b+e)/2+np.array([rng.normal(0,.03),-.05,rng.normal(0,.03)]); m[[0,2]]=b[[0,2]]*.6+m[[0,2]]*.4; ST+=[(b,m,.0058,.0042),(m,e,.0042,.0022)]; tips+=[b*(1-t)**2+2*m*t*(1-t)+e*t*t for t in np.linspace(.35,1,7)]
    tips=np.array(tips)
    while len(C)<nc:      # пучки: у верха и по бокам густо, внизу редко
        if ell:
            q=rng.normal(size=3); q/=np.linalg.norm(q); rr=rng.uniform(.35,1)**.45; p=np.array([q[0]*(L/2-.03)*rr,H_*.52+q[1]*(H_*.48-.03)*rr,q[2]*(W/2-.03)*rr]); k=np.clip((p[1]/H_-.10)/.45,.10,1)
        else:
            top=rng.random()<.34; p=np.array([rng.uniform(-L/2,L/2),H_-abs(rng.normal(0,.045))-.02+.02*math.sin(rng.uniform(0,6)) if top else rng.uniform(.06,H_-.05),rng.uniform(-1,1)*(W/2-.03) if top else (rng.choice([-1,1])*(W/2-.03-abs(rng.normal(0,.07))) if rng.random()<.72 else rng.uniform(-1,1)*(W/2-.1))]); k=1 if top else np.clip((p[1]/H_-.02)/.36,.22,1)
        if rng.random()<k: C.append(p)
    C=np.array(C)
    for p in C:
        d=np.linalg.norm(tips-p,axis=1)+np.maximum(0,tips[:,1]-p[1]+.02)*1.5; t=tips[d.argmin()]; ST.append((t,p,.0026,.0014))
    return ST,C
def leaves(C,n,dim,ell,size,rows):
    L,H_,W=dim; k=rng.choice(good,n); v,nn,u,f,r=cards(k,1.0,rows); m=len(v)//n; v=v.reshape(n,m,3); nn=nn.reshape(n,m,3); v=(v-v.mean(1,keepdims=True))*(size/ln[k]*rng.uniform(.65,1.25,n))[:,None,None]
    c=C[rng.integers(len(C),size=n)]; g=rng.normal(size=(n,3)); g/=np.linalg.norm(g,axis=1,keepdims=True); pos=c+g*(.058*rng.random(n)**.42)[:,None]*[1.1,.85,1.0]
    if not ell: pos[:,1]=np.minimum(pos[:,1],H_+np.where(rng.random(n)<.06,rng.uniform(0,.05,n),.004)); pos[:,2]=np.clip(pos[:,2],-W/2-.02,W/2+.02)
    pos[:,1]=np.maximum(pos[:,1],.03)
    if ell: q=(pos-[0,H_*.52,0])/[L/2,H_*.48,W/2]; rr=np.linalg.norm(q,axis=1); dep=np.clip(1-rr,0,1)*W/2; o=q/np.maximum(rr,1e-3)[:,None]; top=np.clip(o[:,1],0,1)
    else: dt=H_-pos[:,1]; ds=W/2-np.abs(pos[:,2]); dep=np.minimum(dt,ds); top=np.clip(1-dt/.12,0,1); o=np.column_stack([np.zeros(n),.25+1.3*top,np.sign(pos[:,2])*(1.1-top)])
    o=o+g*.55; o/=np.linalg.norm(o,axis=1,keepdims=True); R_=rots(n); N0=np.einsum('nij,nj->ni',R_,nn.mean(1)); N0/=np.maximum(np.linalg.norm(N0,axis=1,keepdims=True),1e-6)
    t_=o+rng.normal(0,.50,(n,3)); t_/=np.linalg.norm(t_,axis=1,keepdims=True); s_=np.sign((N0*t_).sum(1)); s_[s_==0]=1; N0*=s_[:,None]; ax_=np.cross(N0,t_); sn=np.linalg.norm(ax_,axis=1); cs=(N0*t_).sum(1); ax_/=np.maximum(sn,1e-6)[:,None]
    X=np.zeros((n,3,3)); X[:,0,1],X[:,0,2],X[:,1,0],X[:,1,2],X[:,2,0],X[:,2,1]=-ax_[:,2],ax_[:,1],ax_[:,2],-ax_[:,0],-ax_[:,1],ax_[:,0]; A_=np.eye(3)[None]+sn[:,None,None]*X+(1-cs)[:,None,None]*(X@X); R2=A_@R_
    v=np.einsum('nij,nmj->nmi',R2,v)+pos[:,None]; nn=np.einsum('nij,nmj->nmi',R2,nn)*s_[:,None,None]; nn=nn*.6+o[:,None]*.55; nn/=np.linalg.norm(nn,axis=2,keepdims=True)
    y=np.clip(pos[:,1]/H_,0,1); ao=np.clip(1-dep/.13,.14,1)*(.34+.30*y+.36*top); ao=np.maximum(ao,.09); C_=np.column_stack([rng.random(n),y*.10,ao,np.ones(n)]); return v.reshape(-1,3),nn.reshape(-1,3),u,f,np.repeat(C_,m,0),pos,ao
import sys; sys.path.insert(0,S+'/cv_site'); import cv2; pv=[]
for name,dim,ell,n,nc in (('hedge_a',(1.02,.86,.60),False,6600,360),('hedge_b',(1.02,.88,.62),False,6600,360),('bush_a',(1.1,1.0,1.1),True,5000,290),('bush_b',(1.5,1.35,1.3),True,7200,420)):
    ST,C=frame(dim,ell,.204,nc)
    for l,(q,sz,rows) in enumerate(((1.0,.047,3),(.34,.074,2),(.10,.130,2))):
        P1=leaves(C,int(n*q),dim,ell,sz,rows); V=[P1[0]];N_=[P1[1]];F_=[P1[3]];U=[P1[2]];C_=[P1[4]]; o=len(P1[0]); sv=[]; ss=ST if l==0 else [t for t in ST if t[2]>.0040]
        for t in ss: a,b,c=stick(*t); sv.append((np.array(a),np.array(b),np.array(c)+o)); o+=6
        k=len(sv)*6; V+=[t[0] for t in sv]; N_+=[t[1] for t in sv]; F_+=[t[2] for t in sv]; U.append(np.repeat(um[good[:1]],k,0)); C_.append(np.tile([.02,.0,.02,1.],(k,1)))
        V,N_,U,F_,C_=map(np.concatenate,(V,N_,U,F_,C_)); M[f'{name}_l{l}']=[('leaf',V,N_,U,(C_*255).round(),F_)]; print(name,l,len(F_),'тр',flush=True)
        if l==0: pv.append((V,N_,F_,C_))
glbw.write(O+'hedge3.glb',M); print(os.path.getsize(O+'hedge3.glb')//1024,'КБ')
# быстрый просмотр: четыре секции подряд, взгляд сбоку-сверху
W_,Hh=1500,420; im=np.full((Hh,W_,3),(150,155,160),np.uint8); T_=[]
for i in range(5):
    V,N_,F_,C_=pv[i%2]; p=V+[(i-2)*1.02,0,0]; c,s=math.cos(.28),math.sin(.28); z=p[:,2]*c+p[:,1]*s; y=p[:,1]*c-p[:,2]*s; x=p[:,0]+p[:,2]*.25; lit=np.clip(N_@np.array([.35,.8,.48]),0,1); T_.append((np.column_stack([W_/2+x*285,Hh*.88-y*285]),z,F_,(C_[:,2]*(.25+.75*lit)),C_[:,2]<.03))
Q=[]; [Q.append((z[f].mean(1),xy[f],b[f].mean(1),d[f[:,0]])) for xy,z,f,b,d in T_]; z=np.concatenate([q[0] for q in Q]); xy=np.concatenate([q[1] for q in Q]); b=np.concatenate([q[2] for q in Q]); d=np.concatenate([q[3] for q in Q])
for k in np.argsort(z): cv2.fillConvexPoly(im,xy[k].astype(np.int32),(22,26,30) if d[k] else (int(20+75*b[k]),int(26+185*b[k]),int(22+150*b[k])))
cv2.imwrite(S+'/m48/v/hedge3.png',im)
