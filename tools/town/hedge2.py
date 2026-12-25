# hedge2.py — изгородь и кусты из отдельных изогнутых листьев (4–8 треугольников на лист) с плотной тёмной сердцевиной: сквозь куст не видно
import sys, os, numpy as np
S=os.environ['S']; sys.path.insert(0,S+'/ph'); a=sys.argv[:]; sys.argv=['x','tree_small_02','zz','1','[]','1','1']
src=open(S+'/ph/leafcard.py').read(); exec(src[:src.index('out_m = {}')]); rng=np.random.default_rng(11)
ln=np.linalg.norm(K[:,1]*2,axis=1); good=np.where((ln>np.percentile(ln,35))&(ln<np.percentile(ln,95)))[0]; med=np.median(ln[good]); print('лист скана, мм',round(med*1e3))
def rots(n):
    q=rng.normal(size=(n,4)); q/=np.linalg.norm(q,axis=1,keepdims=True); a,b,c_,d_=q.T
    return np.stack([1-2*(c_*c_+d_*d_),2*(b*c_-a*d_),2*(b*d_+a*c_),2*(b*c_+a*d_),1-2*(b*b+d_*d_),2*(c_*d_-a*b),2*(b*d_-a*c_),2*(c_*d_+a*b),1-2*(b*b+c_*c_)],1).reshape(-1,3,3)
def surf(n,dim,ell):      # точки у поверхности куста: плотный слой 0…9 см вглубь, отдельные побеги наружу
    L,H_,W=dim; dep=np.abs(rng.normal(0,.045,n)); shoot=rng.random(n)<.07; dep=np.where(shoot,-rng.uniform(.01,.085,n),dep)
    if ell:
        p=rng.normal(size=(n,3)); p/=np.linalg.norm(p,axis=1,keepdims=True); lump=1+.10*np.sin(p[:,0]*7+1)*np.sin(p[:,2]*6)+.06*np.sin(p[:,1]*11); o=p.copy(); pos=np.column_stack([p[:,0]*(L/2*lump-dep),H_*.52+p[:,1]*(H_*.48*lump-dep),p[:,2]*(W/2*lump-dep)]); return pos,o,dep
    ar=np.array([L*H_,L*H_,L*W]); f=rng.choice(3,n,p=ar/ar.sum()); u,v_=rng.uniform(-1,1,n),rng.uniform(0,1,n); o=np.zeros((n,3)); pos=np.zeros((n,3)); rr=.05
    lump=.022*np.sin(u*9+f*2)*np.sin(v_*8)+.014*np.sin(u*23)
    for s_,ff in((1,0),(-1,1)): m=f==ff; pos[m]=np.column_stack([u[m]*L/2,.03+v_[m]*(H_-.03),s_*(W/2-dep[m]+lump[m]-rr*(v_[m]>.94))]); o[m]=[0,.12,s_]
    m=f==2; pos[m]=np.column_stack([u[m]*L/2,H_-dep[m]+lump[m],(v_[m]*2-1)*W/2]); o[m]=[0,1,0]; e=m&(np.abs(v_*2-1)>.85); o[e]+=np.column_stack([np.zeros(e.sum()),np.zeros(e.sum()),np.sign(v_[e]*2-1)*.8]); return pos,o/np.linalg.norm(o,axis=1,keepdims=True),dep
def bush(n,dim,ell,size,rows):
    k=rng.choice(good,n); v,nn,u,f,r=cards(k,1.0,rows); m=len(v)//n; v=v.reshape(n,m,3); nn=nn.reshape(n,m,3); v=(v-v.mean(1,keepdims=True))*(size/ln[k]*rng.uniform(.7,1.25,n))[:,None,None]
    pos,o,dep=surf(n,dim,ell); R_=rots(n); N0=np.einsum('nij,nj->ni',R_,nn.mean(1)); 
    # лист разворачивается к свету: нормаль ближе к направлению наружу
    t_=o+rng.normal(0,.55,(n,3)); t_/=np.linalg.norm(t_,axis=1,keepdims=True); N0/=np.maximum(np.linalg.norm(N0,axis=1,keepdims=True),1e-6); s_=np.sign((N0*t_).sum(1)); s_[s_==0]=1; N0*=s_[:,None]; ax_=np.cross(N0,t_); sn=np.linalg.norm(ax_,axis=1); cs=(N0*t_).sum(1); ax_/=np.maximum(sn,1e-6)[:,None]; X=np.zeros((n,3,3)); X[:,0,1]=-ax_[:,2]; X[:,0,2]=ax_[:,1]; X[:,1,0]=ax_[:,2]; X[:,1,2]=-ax_[:,0]; X[:,2,0]=-ax_[:,1]; X[:,2,1]=ax_[:,0]
    A_=np.eye(3)[None]+sn[:,None,None]*X+(1-cs)[:,None,None]*(X@X); R2=A_@R_; v=np.einsum('nij,nmj->nmi',R2,v)+pos[:,None]; nn=np.einsum('nij,nmj->nmi',R2,nn)*s_[:,None,None]; nn=nn*.55+o[:,None]*.6; nn/=np.linalg.norm(nn,axis=2,keepdims=True)
    tp=np.clip((pos[:,1]/dim[1]-.80)/.18,0,1); ao=np.clip(1-dep/(.050+.03*tp),.09,1)*(.26+.30*np.clip(pos[:,1]/dim[1],0,1)+.44*tp); sw=pos[:,1]/dim[1]*.10; C_=np.column_stack([rng.random(n),sw,ao,np.ones(n)]); return v.reshape(-1,3),nn.reshape(-1,3),u,f,np.repeat(C_,m,0)
def core(dim,ell):      # сердцевина: тёмная, на 6–7 см глубже листвы; цвет — точка внутри листа
    L,H_,W=dim; g=14 if ell else 10; V=[];N_=[];F_=[]
    if ell:
        for i in range(g+1):
            for j in range(g*2): t_=math.pi*i/g; p_=math.tau*j/(g*2); q=np.array([math.sin(t_)*math.cos(p_),math.cos(t_),math.sin(t_)*math.sin(p_)]); V.append([q[0]*(L/2-.09),H_*.52+q[1]*(H_*.48-.09),q[2]*(W/2-.09)]); N_.append(q)
        for i in range(g):
            for j in range(g*2): a_=i*g*2+j; b_=i*g*2+(j+1)%(g*2); F_+=[[a_,b_,a_+g*2],[b_,b_+g*2,a_+g*2]]
    else:
        x,y,z=L/2+.0,H_-.075,W/2-.075
        for q in ([(-x,0,z),(x,0,z),(x,y,z),(-x,y,z),(0,0,1)],[(x,0,-z),(-x,0,-z),(-x,y,-z),(x,y,-z),(0,0,-1)],[(-x,y,z),(x,y,z),(x,y,-z),(-x,y,-z),(0,1,0)],[(x,0,z),(x,0,-z),(x,y,-z),(x,y,z),(1,0,0)],[(-x,0,-z),(-x,0,z),(-x,y,z),(-x,y,-z),(-1,0,0)]):
            b_=len(V); V+=q[:4]; N_+=[q[4]]*4; F_+=[[b_,b_+2,b_+1],[b_,b_+3,b_+2]]
    n=len(V); return np.array(V,float),np.array(N_,float),np.repeat(um[good[:1]],n,0),np.array(F_),np.tile([.02,.0,.02,1.],(n,1))
import math; M={}
for name,dim,ell,n in (('hedge_a',(1.02,.86,.60),False,6800),('hedge_b',(1.02,.88,.62),False,6800),('bush_a',(1.1,1.0,1.1),True,6000),('bush_b',(1.5,1.35,1.3),True,8200)):
    for l,(q,sz,rows) in enumerate(((1.0,.046,3),(.34,.074,2),(.10,.130,2))):
        P1=bush(int(n*q),dim,ell,sz,rows); P2=core(dim,ell); o=len(P1[0]); V=np.concatenate([P1[0],P2[0]]); N_=np.concatenate([P1[1],P2[1]]); U=np.concatenate([P1[2],P2[2]]); F_=np.concatenate([P1[3],P2[3]+o]); C_=np.concatenate([P1[4],P2[4]]); M[f'{name}_l{l}']=[('leaf',V,N_,U,(C_*255).round(),F_)]; print(name,l,len(F_),'тр',flush=True)
glbw.write(O+'hedge2.glb',M); print(os.path.getsize(O+'hedge2.glb')//1024,'КБ')
