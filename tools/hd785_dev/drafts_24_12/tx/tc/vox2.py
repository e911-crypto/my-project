import numpy as np, bpy
from scipy import ndimage as ND
import hd785_tc_valve as T
z=np.load("vox.npz"); sol,body,u,v,w=[z[k] for k in ("sol","body","u","v","w")]
em=~sol; ins=np.zeros_like(em); hu=ND.binary_fill_holes
U,V,W=np.meshgrid(u,v,w,indexing="ij"); em&=(V>T.V0+0.5)&(V<T.V0+60)&(U>T.U(T.X0)-100)
# снаружи: пустота, сообщающаяся с краем области
import hd785_sdf as SD
plan=[(975,666),(975,712),(950,720),(950,801),(977,810),(977,958),(950,968),(950,1684),(1060,1684),(1163,1696),(1335,1684),(1342,1701),(1422,1701),(1455,1672),(1470,1645),(1492,1645),(1492,713),(1460,690),(1440,676),(1322,666)]
WU=np.stack([W[:,0,:].ravel(),U[:,0,:].ravel()],1); p=SD.poly2d(WU,T.poly_wu(plan)).reshape(len(u),len(w))<-0.8; em&=p[:,None,:]
em=ND.distance_transform_edt(em)>1.05          # щели посадок ≤ 1 мм не считаются
L,n=ND.label(em); s=ND.sum(em,L,range(1,n+1)); print("полостей",n,[(i+1,int(q)) for i,q in enumerate(s) if q>150])
def at(uu,h,ww):
    i,j,k=[int(np.argmin(abs(a-b))) for a,b in ((u,uu),(v,T.V0+h),(w,ww))]; q=L[max(i-2,0):i+3,max(j-2,0):j+3,max(k-2,0):k+3]; q=q[q>0]; return int(np.bincount(q).argmax()) if len(q) else 0
for i,q in enumerate(s):
    if q>150:
        a=np.argwhere(L==i+1); print("полость",i+1,"см³ %.1f"%(q/1e3),"u",u[a[:,0]].min().round(),u[a[:,0]].max().round(),"h",(v[a[:,1]].min()-T.V0).round(),(v[a[:,1]].max()-T.V0).round(),"w",w[a[:,2]].min().round(),w[a[:,2]].max().round())
for nme,(pl,k) in T.WIN.items():
    c=np.mean(pl,0); print("окно",nme,k,at(c[1],4,c[0]))
for i,(y,x) in enumerate(T.PORT): print("порт",i,at(T.U(x),50,T.W(y)))
for k,pl in T.CORE.items():
    pt=np.array(T.poly_wu(pl)); cnt={}
    m=SD.poly2d(np.stack([W[:,40,:].ravel(),U[:,40,:].ravel()],1),T.poly_wu(pl)).reshape(len(u),len(w))<-1; q=L[:,int(np.argmin(abs(v-T.V0-20))),:][m]; print("ядро",k,dict(zip(*np.unique(q,return_counts=True))))
for nm,x,y,h in (("760 перед",1080,760,36),("760 зад",1400,760,36),("833",1200,833,36),("датчик XQ",1016,900,36),("рукав 1417",1417,833,50),("низ 1329",1329,1216,6),("низ y833",1238,833,5),("низ 1290",1290,1088,5)): print(nm,at(T.U(x),h,T.W(y)))
print("---- пути между ядрами (самое узкое место)")
from skimage.graph import MCP_Geometric
D=ND.distance_transform_edt(em); cost=np.where(em,1+60/np.maximum(D,.5)**2,-1.0)
def seed(k):
    m=SD.poly2d(np.stack([W[:,40,:].ravel(),U[:,40,:].ravel()],1),T.poly_wu(T.CORE[k])).reshape(len(u),len(w)); j=int(np.argmin(abs(v-T.V0-20))); d=np.where((m<0)&em[:,j,:],D[:,j,:],0); i=np.unravel_index(d.argmax(),d.shape); return (i[0],j,i[1])
K=list(T.CORE); sd={k:seed(k) for k in K}
for a in range(len(K)):
    M=MCP_Geometric(cost); M.find_costs([sd[K[a]]])
    for b in range(a+1,len(K)):
        try: pa=np.array(M.traceback(sd[K[b]]))
        except ValueError: print(K[a],K[b],"не сообщаются"); continue
        d=D[tuple(pa.T)]; i=int(d.argmin()); q=pa[i]; x=(u[q[0]]+194.5)*T.S+1246.25; y=(w[q[2]]-148)*T.S+1313.5; print(K[a],K[b],"длина",len(pa),"узко %.1f мм в x %.0f y %.0f h %.0f"%(d[i],x,y,v[q[1]]-T.V0), "второе", [ (round((u[p[0]]+194.5)*T.S+1246),round((w[p[2]]-148)*T.S+1313.5),round(v[p[1]]-T.V0),round(float(D[tuple(p)]),1)) for p in pa if D[tuple(p)]<2.2][:6])
