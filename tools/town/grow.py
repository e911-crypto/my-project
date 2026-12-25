# grow.py <выход> <вид> <зерно> — дерево растёт само: точки света в кроне притягивают побеги (space colonization), толщина — по закону труб (сумма сечений),
# ветви — непрерывные трубки с корой скана, листья — отдельные изогнутые пластинки на концевых побегах. Три уровня подробности из одного скелета: ветви нигде не рвутся.
import sys, os, numpy as np, math, time
sys.path.insert(0,'/tmp/claude-0/s/858335381994/scratchpad/cv_site')
S=os.environ['S']; sys.path.insert(0,S+'/ph'); outn,kind,seed=sys.argv[1],sys.argv[2],int(sys.argv[3]); t0=time.time(); sys.argv=['x','tree_small_02','zz','1','[]','1','1']
src=open(S+'/ph/leafcard.py').read(); exec(src[:src.index('out_m = {}')]); rng=np.random.default_rng(seed)
CF={'elm':dict(H=7.4,bole=1.75,R=2.75,base=1.5,clump=30,cr=.80,nat=5200,leaf=.049,nl=100000,tr=.135,lean=.05),'poplar':dict(H=10.2,bole=1.5,R=1.75,base=1.1,clump=40,cr=.72,nat=5600,leaf=.053,nl=96000,tr=.150,lean=.02)}[kind]
H_,B0,R0=CF['H'],CF['bole'],CF['R']
def env(y):      # радиус кроны по высоте
    t=np.clip((y-CF['base'])/(H_-CF['base']),0,1); return R0*np.sqrt(np.clip(1-((t-.42)/.60)**2,0,1))**(1.0 if kind=='elm' else .85)*(1.0 if kind=='elm' else 1-.25*t)
# точки света: шапки листвы на поверхности кроны и редкие внутри — у кроны видны объёмы и просветы между шапками
cy=rng.uniform(CF['base']+.35,H_-.35,400); an=rng.uniform(0,math.tau,400); rr=env(cy)*rng.uniform(.45,.92,400); cc=np.column_stack([rr*np.cos(an),cy,rr*np.sin(an)]); keep=[]
for q in cc:
    if all(np.linalg.norm((q-k)*[1,1.25,1])>CF['cr']*1.05 for k in keep): keep.append(q)
    if len(keep)>=CF['clump']: break
keep=np.array(keep); w=rng.uniform(.75,1.2,len(keep)); idx=rng.choice(len(keep),CF['nat'],p=w/w.sum()); d=rng.normal(size=(CF['nat'],3)); d/=np.linalg.norm(d,axis=1,keepdims=True); A=keep[idx]+d*(rng.random(CF['nat'])**.45)[:,None]*(CF['cr']*w[idx])[:,None]*[1.15,.78,1.15]
A=A[(A[:,1]>CF['base']*.95)]; ST=.105; P_=[np.zeros(3)]; par=[-1]; y=0.0; ld=rng.normal(size=2)*CF['lean']; ph_=rng.uniform(0,6.28)
while y<B0: y+=ST; P_.append(np.array([ld[0]*y+.035*math.sin(y*1.7+ph_),y,ld[1]*y+.035*math.cos(y*1.4+ph_)])); par.append(len(P_)-2)
P_=list(P_); 
from scipy.spatial import cKDTree
A0=A.copy(); vel=[np.array([0,1.,0])]*len(P_)
for it in range(260):
    if len(A)<8: break
    N=np.array(P_); T_=cKDTree(N); dd,ii=T_.query(A,distance_upper_bound=(2.8 if it<45 else 1.1)); ok=np.isfinite(dd); 
    if not ok.any(): break
    G=np.zeros((len(N),3)); u=(A[ok]-N[ii[ok]])/dd[ok][:,None]; np.add.at(G,ii[ok],u); act=np.unique(ii[ok]); g=G[act]; g/=np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-6); g=g+.55*np.array([vel[k] for k in act])+rng.normal(0,.16,g.shape)+[0,.10,0]; g/=np.linalg.norm(g,axis=1,keepdims=True); new=N[act]+g*ST
    dn,_=T_.query(new); fr=dn>ST*.62; 
    if not fr.any(): A=A[dd>ST*3.0] if (dd<=ST*3.0).any() else A[:-max(1,len(A)//20)]; continue
    for k,p,v in zip(act[fr],new[fr],g[fr]): P_.append(p); par.append(int(k)); vel.append(v)
    dk,_=cKDTree(np.array(P_)).query(A); A=A[dk>ST*2.0]
N=np.array(P_); par=np.array(par); n=len(N); ch=[[] for _ in range(n)]; [ch[p].append(i) for i,p in enumerate(par) if p>=0]
rad=np.zeros(n); E_=2.35
for i in range(n-1,-1,-1): rad[i]=.0026 if not ch[i] else (sum(rad[c]**E_ for c in ch[i])+(.0009**E_))**(1/E_)
tr=rad[0]; rad=np.where(rad>.02,rad*(CF['tr']/tr)**np.clip((rad-.004)/(tr-.004),0,1),rad)
for _ in range(2):      # сглаживание углов, кроме корня
    M2=N.copy(); c=np.array([k for k in range(1,n) if ch[k]]); mean_=np.array([(N[par[k]]+N[max(ch[k],key=lambda q:rad[q])])/2 for k in c]); M2[c]=N[c]*.55+mean_*.45; N=M2
N[:,1]-=.0
sag=np.zeros(n)
# доработка прежнего дерева: на том же скелете — боковые прутики 12–45 см, на них сидит листва; ствол и ветви прежние
r2_=np.random.default_rng(seed+100); n0=n; tips=np.zeros(n0); rad0=rad.copy(); P_=[q for q in N]; par=list(par)
for i in range(n0-1,-1,-1): tips[i]=1 if not ch[i] else sum(tips[c] for c in ch[i])
cand=[i for i in range(1,n0) if tips[i]<=9 and N[i][1]>B0*.98]; twig0=len(N); want=5200; per=want/len(cand)
for i in cand:
    pd=N[i]-N[par[i]]; pd/=np.linalg.norm(pd); m_=r2_.poisson(per*(1.0 if tips[i]<=3 else .75))
    for _ in range(m_):
        sd_=r2_.normal(size=3); sd_-=pd*(sd_@pd); sd_/=np.linalg.norm(sd_); d_=pd*r2_.uniform(.25,.9)+sd_*r2_.uniform(.6,1.1)+[0,r2_.uniform(-.10,.35),0]; d_/=np.linalg.norm(d_); p_=N[par[i]]+(N[i]-N[par[i]])*r2_.random(); k_=i; ln_=r2_.uniform(.12,.45)*(1.0 if tips[i]<=3 else .8); ns_=max(2,int(ln_/.075))
        for q in range(ns_): d_=d_+r2_.normal(0,.13,3)+[0,.05,0]; d_/=np.linalg.norm(d_); p_=(N[i] if q==0 else p_)+d_*(ln_/ns_); P_.append(p_); par.append(k_); k_=len(P_)-1
N=np.array(P_); par=np.array(par); n=len(N); ch=[[] for _ in range(n)]; [ch[p].append(i) for i,p in enumerate(par) if p>=0]; rad=np.concatenate([rad0,np.full(n-n0,.0021)])
for i in range(n0,n): rad[i]=.0015 if not ch[i] else .0021
rng=np.random.default_rng(seed+200)
print(kind,'узлов',n,'ствол, м',round(rad[0],3),'высота',N[:,1].max().round(2),'радиус',np.abs(N[:,[0,2]]).max().round(2),round(time.time()-t0),'с',flush=True)
# цепи: от развилки по самой толстой ветви до конца
chains=[];st=[(0,-1)]
while st:
    k,p=st.pop(); c=[p,k] if p>=0 else [k]
    while ch[k]:
        o=sorted(ch[k],key=lambda q:-rad[q]); st+=[(q,k) for q in o[1:]]; k=o[0]; c.append(k)
    chains.append(c)
yt=N[:,1].max(); ctr=np.array([N[:,0].mean(),CF['base']+(yt-CF['base'])*.45,N[:,2].mean()]); 
TA=cKDTree(A0); dens0=np.percentile(TA.query_ball_point(A0[:1500],.55,return_length=True),90)
def ao_(v): q=TA.query_ball_point(v,.55,return_length=True)/dens0; dd=np.linalg.norm((v-ctr)/[R0,(yt-CF['base'])/2,R0],axis=1); return np.clip(1.12-.62*np.clip(q,0,1)*np.clip(1.45-dd,0,1)-.22*np.clip((ctr[1]-v[:,1])/3,0,1),.30,1)
def sway(v): return np.clip(v[:,1]/H_,0,1)**1.7*np.clip(.25+np.linalg.norm(v[:,[0,2]],axis=1)/R0*.6,0,1)
def tubes(rmin,sides,skip):      # трубки по цепям
    Vt={'trunk':[[],[],[],[],0],'branch':[[],[],[],[],0]}; r_=np.random.default_rng(5)
    for c in chains:
        q=[k for k in c if rad[k]>=rmin]
        if len(q)<2: continue
        if c[0]!=0 and len(q)>=1 and rad[c[1]]<rmin: continue
        q=q[:1]+q[1:-1:skip]+q[-1:] if len(q)>3 else q; p=N[q]; r=rad[q].copy(); 
        if c[0]!=0: r[0]=min(r[1]*1.25,rad[q[0]]*.92)
        if len(q)==len(c) and not ch[q[-1]]: r[-1]*=.45
        big=rad[c[1] if len(c)>1 else 0]>.024; m='trunk' if big else 'branch'; ns=sides(r[1] if len(r)>1 else r[0]); L=Vt[m]; tg=np.gradient(p,axis=0); tg/=np.maximum(np.linalg.norm(tg,axis=1,keepdims=True),1e-9); a=np.array([1.,0,0]) if abs(tg[0,0])<.8 else np.array([0,0,1.]); a-=tg[0]*(a@tg[0]); a/=np.linalg.norm(a); s_=0.; rep=max(1,round(math.tau*r[min(1,len(r)-1)]/.42)) if big else 1; base=L[4]; ph=r_.uniform(0,9)
        if c[0]==0:      # комель: корневые лапы
            yy=np.array([-.10,.0,.08,.18,.32,.5]); p=np.concatenate([np.column_stack([np.interp(yy,p[:,1],p[:,0]),yy,np.interp(yy,p[:,1],p[:,2])]),p[p[:,1]>.55]]); r=np.concatenate([r[0]*(1+.75*np.exp(-np.clip(yy,0,9)/.13)),r[-(len(p)-6):]]); tg=np.gradient(p,axis=0); tg/=np.linalg.norm(tg,axis=1,keepdims=True)
        for j in range(len(p)):
            a=a-tg[j]*(a@tg[j]); a/=max(np.linalg.norm(a),1e-9); b=np.cross(tg[j],a); s_+=0 if j==0 else np.linalg.norm(p[j]-p[j-1]); th=np.arange(ns+1)*math.tau/ns
            rk=r[j]*(1+(.05*np.sin(th*3+ph+p[j,1]*2)+.035*np.sin(th*5+ph*2+p[j,1]*4)+(.22*np.exp(-max(p[j,1],0)/.14)*np.sin(th*5+ph) if c[0]==0 else 0) if big else 0)); d=np.cos(th)[:,None]*a+np.sin(th)[:,None]*b; L[0].append(p[j]+d*np.asarray(rk).reshape(-1,1)); L[1].append(d); L[2].append(np.column_stack([np.arange(ns+1)/ns*rep,np.full(ns+1,s_/(.85 if big else .30))]))
        for j in range(len(p)-1):
            i=base+j*(ns+1)+np.arange(ns); L[3].append(np.stack([i,i+1,i+ns+1],1)); L[3].append(np.stack([i+1,i+ns+2,i+ns+1],1))
        L[4]+=len(p)*(ns+1)
    o=[]
    for m,L in Vt.items():
        if not L[0]: continue
        v=np.concatenate(L[0]); o.append((m,v,np.concatenate(L[1]),np.concatenate(L[2]),(np.column_stack([np.full(len(v),.5),sway(v),ao_(v),np.ones(len(v))])*255).round(),np.concatenate(L[3])))
    return o
# листья: вдоль тонких побегов, поочерёдно по сторонам
seg=[(par[k],k) for k in range(1,n) if rad[k]<.0062]; a_=N[[s[0] for s in seg]]; b_=N[[s[1] for s in seg]]; tip=np.array([len(ch[s[1]])==0 for s in seg]); wt=np.where(tip,2.4,1.); nl=CF['nl']; mid=(a_+b_)/2; KT=cKDTree(keep); ec=np.linalg.norm(mid[:,[0,2]],axis=1)/np.maximum(env(mid[:,1]),.3); isT=np.array([s_[1]>=twig0 for s_ in seg]); sl=np.linalg.norm(b_-a_,axis=1); own=np.exp(rng.normal(0,.45,n0+1)); 
root=np.arange(n); 
for i in range(twig0,n): root[i]=root[par[i]]
wt=np.where(isT,1.,.10)*np.where(tip,1.35,1.)*np.clip((ec-.10)/.35,.12,1)*sl*own[np.minimum(root[[s_[1] for s_ in seg]],n0)]; k=np.sort(rng.choice(len(seg),nl,p=wt/wt.sum())); t_=rng.random(nl); dr=b_[k]-a_[k]; dr/=np.linalg.norm(dr,axis=1,keepdims=True); pos=a_[k]+(b_[k]-a_[k])*(t_*np.where(tip[k],1.12,1.))[:,None]
# очерёдность: листья в одной плоскости побега, через один влево и вправо
h=np.cross(dr,np.array([0,1.,0])); h/=np.maximum(np.linalg.norm(h,axis=1,keepdims=True),1e-6); side=h*np.sign(rng.random(nl)-.5)[:,None]+rng.normal(0,.42,(nl,3)); side-=dr*(side*dr).sum(1,keepdims=True); side/=np.linalg.norm(side,axis=1,keepdims=True); L_=dr*rng.uniform(.25,.9,nl)[:,None]+side*.9+[0,-.16,0]; L_/=np.linalg.norm(L_,axis=1,keepdims=True); pos=pos+side*rng.uniform(.004,.016,nl)[:,None]      # черешок
upn=np.array([0,1.,0])+rng.normal(0,.50,(nl,3))+(pos-ctr)/R0*.45; upn-=L_*(upn*L_).sum(1,keepdims=True); upn/=np.maximum(np.linalg.norm(upn,axis=1,keepdims=True),1e-6); W_=np.cross(upn,L_)
ln=np.linalg.norm(K[:,1]*2,axis=1); asp=np.linalg.norm(K[:,2],axis=1)/np.linalg.norm(K[:,1],axis=1); good=np.where((ln>np.percentile(ln,35))&(ln<np.percentile(ln,96))&(asp>.32)&(asp<.75))[0]; gk=rng.choice(good,nl); ls=CF['leaf']*rng.uniform(.62,1.25,nl); rn=rng.random(nl); order=rng.permutation(nl); kd,ki=KT.query(pos); cl=(pos-keep[ki])/CF['cr']; lao=np.clip(ao_(pos)*(.34+.42*np.clip(np.linalg.norm(cl*[1,1.25,1],axis=1),0,1.3)+.26*np.clip(cl[:,1]*1.3,-1,1)),.08,1); lsw=sway(pos)*1.0+.02
def leaves(share,grow,rows):
    q=order[:int(nl*share)]; m=rows*2; aa=np.repeat(np.linspace(-1,1,rows),2); bb=np.tile([-1.,1.],rows); s_=ls[q]*grow; wd=s_*asp[gk[q]]; x=(aa[None]+1)/2*s_[:,None]; z=bb[None]*wd[:,None]/2; cv=-(aa[None]+1)**2/4*s_[:,None]*rng.uniform(.05,.30,len(q))[:,None]+np.abs(bb[None])*wd[:,None]*.10
    v=pos[q][:,None]+L_[q][:,None]*x[...,None]+W_[q][:,None]*z[...,None]+upn[q][:,None]*cv[...,None]; oo=(pos[q]-ctr)/[R0,(yt-CF['base'])/2,R0]; oo/=np.maximum(np.linalg.norm(oo,axis=1,keepdims=True),.25); nn=upn[q]*.62+oo*.28+np.clip(cl[q],-1.2,1.2)*.42; nn=np.repeat((nn/np.linalg.norm(nn,axis=1,keepdims=True))[:,None],m,1)
    kk=gk[q]; a=(aa[None]*1.02+1)/2*(s1-s0)[kk,None]+s0[kk,None]; b=(bb[None]*1.04+1)/2*(q1-q0)[kk,None]+q0[kk,None]; u=um[kk,None]+a[...,None]*ax[kk,None]+b[...,None]*ay[kk,None]
    fl=np.array([[2*r+x_ for x_ in tr_] for r in range(rows-1) for tr_ in ((0,1,2),(1,3,2))]); f=(np.arange(len(q))[:,None,None]*m+fl[None]).reshape(-1,3); C_=np.repeat(np.column_stack([rn[q],np.clip(lsw[q],0,1),lao[q],np.ones(len(q))]),m,0); return ('leaf',v.reshape(-1,3),nn.reshape(-1,3),u.reshape(-1,2),(C_*255).round(),f)
M={}
for l,(sh,gr,rows,rm,sd,sk) in enumerate(((1.,1.,3,0.,lambda r:16 if r>.05 else 9 if r>.02 else 6 if r>.008 else 4 if r>.0024 else 3,1),(.36,1.58,2,.0045,lambda r:10 if r>.05 else 6 if r>.02 else 4,2),(.10,2.95,2,.013,lambda r:7 if r>.05 else 4,3))):
    M[f'lod{l}']=[leaves(sh,gr,rows)]+tubes(rm,sd,sk); print('ур.',l,{q[0]:len(q[5]) for q in M[f'lod{l}']},flush=True)
glbw.write(f'{O}{outn}.glb',M); print(outn,os.path.getsize(f'{O}{outn}.glb')//1024,'КБ',round(time.time()-t0),'с')

# быстрый рисунок: с 14 м, высота глаз 2 м, солнце сзади-слева
import cv2
W_1,H_1=1100,1400; img=np.full((H_1,W_1,3),(232,205,175),np.uint8); cam=np.array([0,2.,14.]); f_=1500; sd=np.array([-.45,.75,-.5]); sd/=np.linalg.norm(sd); T3=[];C3=[]
for m,v,nn_,u,c_,f in M['lod0']:
    t=v[f]; nv=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); nv/=np.maximum(np.linalg.norm(nv,axis=1,keepdims=True),1e-12); nm=nn_[f[:,0]]; ao=c_[f[:,0],2]/255.; fr=nm@sd
    if m=='leaf': b0=np.array([.030,.062,.040])*(.7+.6*c_[f[:,0],:1]/255.); L0=np.clip(fr,0,1)*2.6*ao**1.5+.30*ao+np.clip(-(nv@sd)*np.sign(nv@(cam-t.mean(1).mean(0))),0,1)*.9*ao**2; tt=np.array([[0,1,3],[0,3,2]]); 
    else: b0=np.full((len(f),3),.045)*[.8,.92,1.]; L0=np.clip(nv@sd,0,1)*2.2*ao+.35*ao
    T3.append(t); C3.append(np.clip(b0*L0[:,None]*2.6,0,1)**(1/2.2)*255)
T3=np.concatenate(T3); C3=np.concatenate(C3); z=cam[2]-T3[...,2]; P2=np.stack([W_1/2+T3[...,0]/z*f_,H_1-90-(T3[...,1]-2)/z*f_-60],-1); 
for i in np.argsort(-z.mean(1)): cv2.fillConvexPoly(img,(P2[i]*16).astype(np.int32),C3[i].tolist(),cv2.LINE_8,4)
cv2.imwrite(os.environ['S']+'/m48/v/tree_%s.png'%outn,img); print('рисунок',round(time.time()-t0),'с')
