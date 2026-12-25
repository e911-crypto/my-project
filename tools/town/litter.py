# litter.py — мелкий мусор у бордюров: сухие листья (скан, скрученные), окурки, мятый целлофан, фантики, смятый стаканчик → assets/models/town/litter.glb
import sys, os, numpy as np, math
S=os.environ['S']; sys.path.insert(0,S+'/ph'); sys.argv=['x','tree_small_02','zz','1','[]','1','1']
src=open(S+'/ph/leafcard.py').read(); exec(src[:src.index('out_m = {}')]); rng=np.random.default_rng(23); M={}
def nrm(v,f):
    n=np.zeros_like(v); a=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); [np.add.at(n,f[:,i],a) for i in range(3)]; return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
def grid(a,b): i=np.arange(a-1)[:,None]*b+np.arange(b-1)[None]; i=i.ravel(); return np.concatenate([np.stack([i,i+b,i+1],1),np.stack([i+1,i+b,i+b+1],1)])
ln=np.linalg.norm(K[:,1]*2,axis=1); good=np.where((ln>np.percentile(ln,60))&(ln<np.percentile(ln,97))&(cnt>8))[0]
# отдельные листья на картинке leaf_a (доли стороны): раньше бралась целая веточка из восьми листьев, сжатая до размера одного листа
LEAF=[(168,124,262,173),(166,288,290,353),(182,371,299,441),(194,465,301,516),(51,507,164,576),(51,607,139,663)]
def leaf_uv(i,A_,B_): x0,y0,x1,y1=[v/700 for v in LEAF[i]]; return np.column_stack([x0+(np.clip(A_,-1,1)+1)/2*(x1-x0),y0+(np.clip(B_,-1,1)+1)/2*(y1-y0)])
for i in range(6):      # лист: сетка 9×7 по развёртке, скручен вдоль и поперёк, край подсох и загнут
    k=int(rng.choice(good)); A_,B_=np.meshgrid(np.linspace(-1.02,1.02,9),np.linspace(-1.04,1.04,7),indexing='ij'); A_,B_=A_.ravel(),B_.ravel(); L=rng.uniform(.048,.078); W_=L*(LEAF[i][3]-LEAF[i][1])/(LEAF[i][2]-LEAF[i][0])
    c1,c2,tw=rng.uniform(.5,1.7),rng.uniform(.4,1.5),rng.uniform(-.7,.7); x=np.sin(A_*c1)/c1*L/2; y=(1-np.cos(A_*c1))/c1*L/2; b=B_*W_/2*(1-.12*A_**2); z=np.sin(B_*c2)/c2*W_/2; y=y+(1-np.cos(B_*c2))/c2*W_/2+.0016*np.sin(B_*9+A_*5)*np.abs(B_)
    an=tw*A_; v=np.column_stack([x,y*np.cos(an)-z*np.sin(an),y*np.sin(an)+z*np.cos(an)]); v[:,1]-=v[:,1].min(); a=(A_+1)/2*(s1-s0)[k]+s0[k]; bb=(B_+1)/2*(q1-q0)[k]+q0[k]; u=leaf_uv(i,A_,B_); f=grid(9,7); M[f'leaf_{i}']=[('leaf',v,nrm(v,f),u,np.full((63,4),255.),f)]
for i in range(3):      # окурок: фильтр, бумага, обгоревший край; примят и чуть согнут
    N=14; pr=[(0,.0001,0),(0,.0036,0),(.0004,.0039,0),(.0185,.0039,0),(.0187,.0040,0),(.0192,.0039,1),(.0192+rng.uniform(.003,.009),.0039,1)]; e=pr[-1][0]; pr+=[(e+.0008,.0037,2),(e+.0022,.0028,2),(e+.0026,.0001,2)]; V=[];C_=[]; col=[(.62,.36,.16),(.80,.78,.72),(.045,.04,.038)]; sq=rng.uniform(.55,.95); bend=rng.uniform(-14,14)
    for j,(l,r,c) in enumerate(pr):
        for t in range(N):
            a=t*math.tau/N; w=1+.10*rng.normal()*(c==2)+.03*math.sin(3*a+l*700); y=r*math.sin(a)*w*sq; z=r*math.cos(a)*w*(2-sq)**.5; V.append([l-.012,y+(l-.012)**2*bend*.6,z+(l-.012)**2*bend]); q=np.array(col[c])*(1+.12*rng.normal()); 
            if c==0 and rng.random()<.16: q=q*.72
            C_.append([*np.clip(q,0,1),1])
    V=np.array(V); V[:,1]-=V[:,1].min(); f=[]
    for j in range(len(pr)-1):
        for t in range(N): a,b=j*N+t,j*N+(t+1)%N; f+=[[a,a+N,b],[b,a+N,b+N]]
    f=np.array(f); M[f'butt_{i}']=[('butt',V,nrm(V,f),None,np.array(C_)*255,f)]
def crumple(a,b,n,m,folds,lo,hi,flatk):      # лист n×m узлов складывается по случайным линиям на случайные углы — настоящие острые складки
    X,Z=np.meshgrid(np.linspace(-a/2,a/2,n),np.linspace(-b/2,b/2,m),indexing='ij'); p2=np.stack([X.ravel(),Z.ravel()],1); v=np.column_stack([p2[:,0],np.zeros(n*m),p2[:,1]])
    for q in range(folds):
        t=rng.uniform(0,math.tau); d=np.array([math.cos(t),math.sin(t)]); o=p2[rng.integers(len(p2))]*.8; s_=(p2-o)@d; mk=s_>0
        if mk.sum()<4: continue
        near=np.argsort(np.abs(s_))[:max(6,n//2)]; c0=v[near].mean(0); dd=v[near]-c0; axis=np.linalg.svd(dd,full_matrices=False)[2][0]; an=np.radians(rng.uniform(lo,hi))*rng.choice([-1,1]); w=np.clip(s_/(.012*max(a,b)),0,1)*an; r=v-c0; cs,sn=np.cos(w)[:,None],np.sin(w)[:,None]; v=c0+r*cs+np.cross(axis,r)*sn+axis*(r@axis)[:,None]*(1-cs)
    v=v-v.mean(0); e=np.linalg.svd(v,full_matrices=False)[2]; v=v@e.T; v=v[:,[0,2,1]]; v[:,1]*=flatk; v+=rng.normal(0,.0006*a/.2,v.shape); v[:,1]-=np.percentile(v[:,1],2); v[:,1]=np.maximum(v[:,1],.0004); f=grid(n,m); uv=np.stack([X.ravel()/a+.5,Z.ravel()/b+.5],1); return v,nrm(v,f),uv,np.full((n*m,4),255.),f
for i in range(3): v,n_,u,c_,f=crumple(.30,.38,46,56,26,35,150,.75); M[f'bag_{i}']=[('film',v,n_,u,c_,f)]
for i in range(4): v,n_,u,c_,f=crumple(.075,.045,26,16,7,25,130,.9); M[f'wrap_{i}']=[('wrap',v,n_,u,c_,f)]
v=[];N=40;R_=14      # бумажный стаканчик, наступили: сплющен, с заломами
for j in range(R_):
    h=j/(R_-1)*.088; r=.0245+.0125*j/(R_-1)+(.0014 if j==R_-1 else 0)
    for t in range(N): a=t*math.tau/N; v.append([h-.044,r*math.sin(a)*.42*(1+.18*math.sin(h*140+a)),r*math.cos(a)*1.28+.0012*math.sin(h*260+a*3)])
v=np.array(v); v[:,1]-=v[:,1].min(); f=[]
for j in range(R_-1):
    for t in range(N): a,b=j*N+t,j*N+(t+1)%N; f+=[[a,a+N,b],[b,a+N,b+N]]
f=np.array(f); u=np.column_stack([np.tile(np.arange(N)/N,R_),np.repeat(np.arange(R_)/(R_-1),N)]); M['cup_0']=[('cup',v,nrm(v,f),u,np.full((len(v),4),255.),f)]
for i in range(4): v,n_,u,c_,f=crumple(.20+.05*i,.15,38,30,46,70,172,1.0); M[f'paper_{i}']=[('paper',v,n_,u,c_,f)]      # смятый лист, салфетка
def rev(pr,N,dent,lay=True):      # тело вращения лёжа; dent(l,a) — множитель радиуса
    V=[];U=[]
    for j,(l,r) in enumerate(pr):
        for t in range(N+1): a=t*math.tau/N; w=dent(l,a); V.append([l,r*math.sin(a)*w,r*math.cos(a)*(2-w)**.35]); U.append([t/N,j/(len(pr)-1)])
    f=[]
    for j in range(len(pr)-1):
        for t in range(N): a,b=j*(N+1)+t,j*(N+1)+t+1; f+=[[a,b,a+N+1],[b,b+N+1,a+N+1]]
    V=np.array(V); V[:,0]-=V[:,0].mean(); V[:,1]-=V[:,1].min(); f=np.array(f); return V,nrm(V,f),np.array(U),np.full((len(V),4),255.),f
for i in range(2):      # банка 0,33 л: купол дна, шейка, закатка, вмятины
    pr=[(.006,.0002),(.007,.012),(.003,.021),(0,.0235),(.001,.0255),(.004,.0275),(.010,.0325),(.013,.0330)]+[(.013+.085*k/22,.0330) for k in range(1,23)]+[(.102,.0318),(.108,.0282),(.111,.0268),(.1125,.0272),(.1140,.0272),(.1142,.0262),(.1120,.0255),(.1115,.012),(.1115,.0002)]
    q=[(rng.uniform(.03,.085),rng.uniform(0,math.tau),rng.uniform(.10,.42),rng.uniform(.010,.022)) for _ in range(4 if i else 2)]
    v,n_,u,c_,f=rev(pr,48,lambda l,a:1-sum(d*math.exp(-((l-x)/w)**2-((math.remainder(a-t,math.tau))/.75)**2) for x,t,d,w in q)); M[f'can_{i}']=[('can',v,n_,u,c_,f)]
pr=[(.004,.0002),(.002,.014),(0,.024),(.004,.031),(.010,.0325)]+[(.010+.010*k,.0325-(.0016 if k%2 else 0)) for k in range(1,7)]+[(.082,.0318),(.090,.0300),(.100,.0312),(.128,.0325),(.142,.0310),(.158,.0245),(.172,.0165),(.180,.0132),(.186,.0130),(.187,.0158),(.189,.0158),(.190,.0125),(.204,.0122),(.2045,.0105)]
v,n_,u,c_,f=rev(pr,40,lambda l,a:1-.38*math.exp(-((l-.095)/.030)**2-((math.remainder(a-1.6,math.tau))/.95)**2)-.02*math.sin(5*a+l*160)*(l<.15)); M['bottle_0']=[('film',v,n_,u,c_,f)]
pr=[(.0128,.0002),(.0132,.010),(.0125,.0142),(.011,.0150),(0,.0150),(0,.0136),(.0112,.0134),(.0115,.0002)]; v,n_,u,c_,f=rev(pr,48,lambda l,a:1+.025*(math.sin(a*24)>0)); v=v[:,[1,0,2]]; v[:,1]-=v[:,1].min(); M['cap_0']=[('cap',v,-nrm(v,f),u,c_,f[:,::-1])]
glbw.write(os.environ.get('LOUT',O+'litter.glb'),M); print({k:(len(q[0][5]),(q[0][1].max(0)-q[0][1].min(0)).round(4).tolist()) for k,q in M.items()})
