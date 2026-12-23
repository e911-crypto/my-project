# подбор трасс масляных трубок турбин по облаку препятствий: rt.py <drain|oil> <ряд>
import bpy,sys,os,json,numpy as np
from scipy.spatial import cKDTree
from scipy.optimize import differential_evolution
import hd785_turbo_pipes as T, hd785_block as HB
from hd785_turbo_pipes import V,fillet,dk,nrm,AX,X_,Y_,HT,GK,XT,GAP_A,GAP_B,NIP,W14,T14
R=os.environ["R"]+"/n8/"; P=np.load(R+"obs.npy"); I=np.load(R+"obs_i.npy"); N=json.load(open(R+"obs_n.json")); w,s=sys.argv[1],int(sys.argv[2]); so=float(s)
c,q=np.cos(np.radians(25)),np.sin(np.radians(25)); E=lambda x,l,h: V(x,(h+474)*c-l*q,so*(l*c+(h+474)*q))
k=np.sign(P[:,2])==s; P,I=P[k],I[k]
def samp(path,st=3.0):
    p=np.array([list(v) for v in path]); d=np.linalg.norm(np.diff(p,axis=0),axis=1); u=np.r_[0,np.cumsum(d)]; t=np.arange(0,u[-1],st); return np.stack([np.interp(t,u,p[:,j]) for j in range(3)],1),t,u[-1]
if w=="drain":
    y,z=AX[s]; x0=XT+HT.PORT_T; f=V(x0,y-HT.PORT_Q,z)-Y_*GK; i,lx,lz,off=GAP_B[s]; p=dk(s,i,lx,lz); a=nrm(HB.bank_ax(s)); zr=264.0; yr=T.cover_line(732.0,zr,s); r=8.65
    B=[(p[0]-10,p[0]+10),(60,100),(236,262),(p[0]-10,p[0]+10),(58,84),(95,150),(30,75)]
    def mk(v): return fillet([f-Y_*9.0,V(x0,y-HT.PORT_Q-30.0,z),V(x0,yr,so*zr),V(v[0],yr,so*zr),E(*v[0:3]),E(*v[3:6]),E(p[0],96.0,v[6]),p+a*7.0],[22.0,34.0,34.0,34.0,26.0,22.0]); 
    e0,e1=60.0,14.0
else:
    y,z=AX[s]; i,lx,lz=GAP_A[s]; p=dk(s,i,lx,lz); a=nrm(HB.bank_ax(s)); inb=nrm(np.cross(a,X_)); inb=inb if inb[2]*so<0 else -inb; hc=NIP+W14+T14/2; cc=p+a*hc; J=V(p[0]+4.0,632.0,so*372.0); r=6.0
    xc={1:-135.0,-1:-110.0}[s]; H4=V(J[0],690.0,so*383.0); d1=nrm(J-H4); lat0=lz
    B=[(lat0-54,lat0-42),(p[0]-12,p[0]+12),(95,130),(95,130),(p[0]-12,p[0]+12),(85,125),(150,215)]
    st=cc+inb*13.0
    def mk(v): return fillet([st,E(p[0],v[0],hc),E(v[1],v[2],v[3]),E(v[4],v[5],v[6]),J+d1*30.0,J+d1*13.0],[18.0,30.0,30.0,25.0])
    e0,e1=36.0,0.0
bb=samp(mk([sum(b)/2 for b in B]))[0]; k=((P>bb.min(0)-60)&(P<bb.max(0)+60)).all(1); P,I=P[k],I[k]; K=cKDTree(P); print(">>",w,s,"p",[round(t) for t in p],len(P))
def cl(v,full=False):
    try: S_,t,L=samp(mk(v))
    except Exception: return 1e3
    m=(t>e0)&(t<L-e1); d,j=K.query(S_[m],distance_upper_bound=40.0); d=np.minimum(d,40)-r
    if full: return S_[m],d,j,L
    b=np.sort(d); return -min(b[0],4.0)-0.05*b[:12].clip(-9,6).mean()+0.002*L
o=differential_evolution(cl,B,maxiter=45,popsize=14,seed=1,tol=1e-6,polish=False); S_,d,j,L=cl(o.x,True); print(">> зазор %.1f"%d.min(),[round(float(t),1) for t in o.x],"длина %.0f"%L)
for g in np.argsort(d)[:60:12]: print(">>  %.1f  x%.0f y%.0f z%.0f  %s"%(d[g],*S_[g],N[I[j[g]]]))
